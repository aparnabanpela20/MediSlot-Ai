from fastapi import FastAPI
from pydantic import BaseModel
from agent import DoctorAppointmentAgent
from langchain_core.messages import HumanMessage, AIMessage
import os

os.environ.pop("SSL_CERT_FILE", None)

app = FastAPI(title="Doctor Appointment API", version="1.0")

# Define Pydantic model to accept request body
class UserQuery(BaseModel):
    id_number: int
    messages: str

agent = DoctorAppointmentAgent()

def serialize_message(msg):
    """Convert LangChain message to serializable dict."""
    if isinstance(msg, dict):
        return msg
    msg_type = type(msg).__name__
    content = getattr(msg, 'content', str(msg))
    name = getattr(msg, 'name', None)
    return {
        "type": msg_type.lower().replace("message", "").replace("human", "human").replace("ai", "ai"),
        "name": name,
        "content": content,
    }

@app.post("/execute")
def execute_agent(user_input: UserQuery):
    app_graph = agent.workflow()
    
    # Prepare agent state as expected by the workflow
    input_messages = [
        HumanMessage(content=user_input.messages)
    ]
    query_data = {
        "messages": input_messages,
        "id_number": user_input.id_number,
        "next": "",
        "query": "",
        "current_reasoning": "",
    }

    response = app_graph.invoke(query_data, config={"recursion_limit": 20})
    
    # Serialize messages for JSON response
    serialized = [serialize_message(m) for m in response["messages"]]
    return {"messages": serialized}

@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Doctor Appointment API is running"}
