from typing import Literal, List, Any
from langchain_core.tools import tool
from langgraph.types import Command
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict, Annotated
from langchain_core.prompts.chat import ChatPromptTemplate
from langgraph.graph import START, StateGraph, END
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from prompt_library.prompt import system_prompt
from utils.llms import LLMModel
from toolkit.toolkits import *
import re

from pydantic import BaseModel, Field

class Router(BaseModel):
    next: Literal["information_node", "booking_node", "FINISH"] = Field(
        description="The next node to call: 'information_node', 'booking_node', or 'FINISH'"
    )
    reasoning: str = Field(description="The reasoning behind selecting this next node")

class AgentState(TypedDict):
    messages: Annotated[list[Any], add_messages]
    id_number: int
    next: str
    query: str
    current_reasoning: str

def parse_routing_from_text(text: str) -> str:
    """Fallback: parse routing decision from plain text response."""
    text_lower = text.lower()
    
    # Check for booking-related keywords
    booking_keywords = ['book', 'cancel', 'reschedule', 'appointment', 'schedule', 'set appointment']
    info_keywords = ['availability', 'available', 'schedule', 'faq', 'information', 'check', 'doctor available']
    finish_keywords = ['finish', 'done', 'complete', 'resolved', 'answered']
    
    if any(kw in text_lower for kw in ['booking_node', 'book', 'cancel', 'reschedule']):
        if 'booking_node' in text_lower:
            return "booking_node"
    
    if 'information_node' in text_lower:
        return "information_node"
    
    if any(kw in text_lower for kw in ['finish', 'FINISH', '__end__']):
        return "FINISH"
    
    # Default fallback based on content
    if any(kw in text_lower for kw in ['cancel', 'book an appointment', 'reschedule', 'set appointment']):
        return "booking_node"
    elif any(kw in text_lower for kw in ['availability', 'available slots', 'check availability']):
        return "information_node"
    
    return "FINISH"

class DoctorAppointmentAgent:
    def __init__(self):
        llm_model = LLMModel()
        self.llm_model = llm_model.get_model()
    
    def supervisor_node(self, state: AgentState) -> Command[Literal['information_node', 'booking_node', '__end__']]:
        # Build history text
        history_text = f"System: User ID is {state['id_number']}\n"
        
        for msg in state["messages"]:
            if isinstance(msg, dict):
                role = msg.get("role", "user")
                content = msg.get("content", "")
                history_text += f"{role.capitalize()}: {content}\n"
            elif isinstance(msg, HumanMessage):
                history_text += f"User: {msg.content}\n"
            elif isinstance(msg, AIMessage):
                name = getattr(msg, 'name', None) or 'Assistant'
                history_text += f"{name}: {msg.content}\n"
            else:
                history_text += f"Assistant: {msg.content}\n"
        
        # Count AI responses already in the conversation (loop detection)
        ai_response_count = sum(
            1 for msg in state["messages"] 
            if isinstance(msg, AIMessage) and getattr(msg, 'name', None) in ['information_node', 'booking_node']
        )
        
        # If we already have 2+ agent responses, finish to prevent loops
        if ai_response_count >= 2:
            return Command(goto=END, update={'next': 'FINISH', 'current_reasoning': 'Task completed.'})
        
        prompt_content = (
            f"Here is the current conversation history:\n"
            f"=========================================\n"
            f"{history_text}\n"
            f"=========================================\n\n"
            f"Based on the conversation, decide which worker to call next:\n"
            f"- 'information_node': for checking doctor availability, FAQs, schedules\n"
            f"- 'booking_node': to book, cancel, or reschedule appointments\n"
            f"- 'FINISH': if the user's query has been completely answered\n\n"
            f"IMPORTANT: If the last message is from information_node or booking_node and they have provided a complete answer, choose FINISH.\n"
            f"Respond with ONLY one of: information_node, booking_node, or FINISH"
        )
        
        cleaned_messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=prompt_content)
        ]
        
        query = ''
        if len(state['messages']) == 1:
            query = state['messages'][0].content
        
        # Try structured output first, fall back to plain text parsing
        goto = "FINISH"
        reasoning = ""
        
        try:
            response = self.llm_model.with_structured_output(Router).invoke(cleaned_messages)
            result = response.model_dump()
            goto = result["next"]
            reasoning = result.get("reasoning", "")
        except Exception as e:
            print(f"[Supervisor] Structured output failed ({e}), trying plain text fallback...")
            try:
                plain_response = self.llm_model.invoke(cleaned_messages)
                text = plain_response.content if hasattr(plain_response, 'content') else str(plain_response)
                goto = parse_routing_from_text(text)
                reasoning = text
                print(f"[Supervisor] Plain text routing result: {goto}")
            except Exception as e2:
                print(f"[Supervisor] Plain text fallback also failed: {e2}")
                goto = "FINISH"
        
        if goto == "FINISH":
            goto = END
            
        if query:
            return Command(goto=goto, update={
                'next': goto,
                'query': query,
                'current_reasoning': reasoning
            })
        return Command(goto=goto, update={
            'next': goto,
            'current_reasoning': reasoning
        })

    def information_node(self, state: AgentState) -> Command[Literal['supervisor']]:
        agent_system_prompt = (
            "You are a specialized agent to provide information related to availability of doctors "
            "or any FAQs related to the hospital based on the query. You have access to tools.\n"
            "Make sure to ask the user politely if you need any further information to execute the tool.\n"
            "For your information, always consider the current year is 2024.\n"
            f"The user's ID number is: {state['id_number']}"
        )
        
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", agent_system_prompt),
            ("placeholder", "{messages}"),
        ])
        
        information_agent = create_react_agent(
            model=self.llm_model,
            tools=[check_availability_by_doctor, check_availability_by_specialization],
            prompt=prompt_template
        )
        
        result = information_agent.invoke(state)
        
        return Command(
            update={
                "messages": state["messages"] + [
                    AIMessage(content=result["messages"][-1].content, name="information_node")
                ]
            },
            goto="supervisor",
        )

    def booking_node(self, state: AgentState) -> Command[Literal['supervisor']]:
        agent_system_prompt = (
            "You are a specialized agent to set, cancel, or reschedule appointments based on the query. "
            "You have access to tools.\n"
            "Make sure to ask the user politely if you need any further information to execute the tool.\n"
            "For your information, always consider the current year is 2024.\n"
            f"The user's ID number is: {state['id_number']}"
        )
        
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", agent_system_prompt),
            ("placeholder", "{messages}"),
        ])
        
        booking_agent = create_react_agent(
            model=self.llm_model,
            tools=[set_appointment, cancel_appointment, reschedule_appointment],
            prompt=prompt_template
        )

        result = booking_agent.invoke(state)
        
        return Command(
            update={
                "messages": state["messages"] + [
                    AIMessage(content=result["messages"][-1].content, name="booking_node")
                ]
            },
            goto="supervisor",
        )

    def workflow(self):
        self.graph = StateGraph(AgentState)
        self.graph.add_node("supervisor", self.supervisor_node)
        self.graph.add_node("information_node", self.information_node)
        self.graph.add_node("booking_node", self.booking_node)
        self.graph.add_edge(START, "supervisor")
        self.app = self.graph.compile()
        return self.app
