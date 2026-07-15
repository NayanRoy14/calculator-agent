import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Determine active provider
SIMULATION_MODE_ENV = os.getenv("SIMULATION_MODE", "").lower()

if SIMULATION_MODE_ENV in ("true", "1", "yes"):
    PROVIDER = "simulation"
elif OPENAI_API_KEY:
    PROVIDER = "openai"
elif GEMINI_API_KEY:
    PROVIDER = "gemini"
else:
    PROVIDER = "simulation"

# Toggling flags
SIMULATION_MODE = (PROVIDER == "simulation")

# Model configuration based on provider
if PROVIDER == "openai":
    DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
elif PROVIDER == "gemini":
    DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
else:
    DEFAULT_MODEL = "simulation"

def init_ai():
    """Initializes the active AI provider's client library."""
    if PROVIDER == "simulation":
        return None
    elif PROVIDER == "openai":
        from openai import OpenAI
        # Instantiating client verifies API key availability
        client = OpenAI(api_key=OPENAI_API_KEY)
        return client
    elif PROVIDER == "gemini":
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        return genai
