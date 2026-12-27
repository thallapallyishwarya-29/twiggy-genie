
import os
from dotenv import load_dotenv
from google import genai

# Load API key from backend/.env
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: Gemini API key not found. Check your .env file.")
else:
    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents="You are Genie, a friendly food ordering assistant. Introduce yourself in one sentence."
        )

        print("\nGemini connection successful!")
        print("Genie's response:")
        print(response.text)

    except Exception as error:
        print("\nGemini connection failed.")
        print("Error:", error)
