import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq

# Resolve .env relative to this file so the path works on any machine
_ENV_PATH = Path(__file__).parent.parent / "trip-planner" / ".env"
load_dotenv(_ENV_PATH)

GROQ_API_KEY   = os.getenv("GROQ_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

llm = ChatGroq(model="llama-3.1-8b-instant", api_key=GROQ_API_KEY, max_tokens=300)
