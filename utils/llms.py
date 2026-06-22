import os
from dotenv import load_dotenv
load_dotenv()

class LLMModel:
    def __init__(self, model_name=None):
        # Determine model based on environment variables
        if os.getenv("OPENAI_API_KEY"):
            from langchain_openai import ChatOpenAI
            self.model_name = model_name or "gpt-4o"
            self.model = ChatOpenAI(model=self.model_name)
            print(f"Using OpenAI model: {self.model_name}")
        elif os.getenv("GROQ_API_KEY"):
            from langchain_groq import ChatGroq
            self.model_name = model_name or "llama-3.3-70b-versatile"
            self.model = ChatGroq(model=self.model_name)
            print(f"Using Groq model: {self.model_name}")
        elif os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
            from langchain_google_genai import ChatGoogleGenerativeAI
            # Set GOOGLE_API_KEY env var if only GEMINI_API_KEY is provided
            if os.getenv("GEMINI_API_KEY") and not os.getenv("GOOGLE_API_KEY"):
                os.environ["GOOGLE_API_KEY"] = os.getenv("GEMINI_API_KEY")
            self.model_name = model_name or "gemini-2.5-flash"
            self.model = ChatGoogleGenerativeAI(model=self.model_name)
            print(f"Using Gemini model: {self.model_name}")
        else:
            raise ValueError("No LLM API keys found. Please set OPENAI_API_KEY, GROQ_API_KEY, or GEMINI_API_KEY/GOOGLE_API_KEY in your environment or .env file.")
        
    def get_model(self):
        return self.model

if __name__ == "__main__":
    llm_instance = LLMModel()  
    llm_model = llm_instance.get_model()
    response=llm_model.invoke("hi")
    print(response)