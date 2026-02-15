from google import genai
import os
from dotenv import load_dotenv

# Load API key from .env file
load_dotenv()
api_key = os.getenv("API_KEY")

if not api_key:
    print("API_KEY not found in environment variables. Please check your .env file.")
else:
    try:
        client = genai.Client(api_key=api_key)
        print("Checking available Gemini 3.0 models...")
        found = False
        for m in client.models.list():
            if "gemini-3" in m.name:
                print(f"- {m.name}")
                found = True
        
        if not found:
            print("No Gemini 3.0 models found. You may need to wait for rollout or check your API key permissions.")
            
    except Exception as e:
        print(f"Error accessing Gemini API: {e}")
