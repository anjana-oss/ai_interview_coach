from google import genai
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv("GEMINI_KEY")
client = genai.Client(api_key=api_key)


response = client.models.generate_content(
    model="gemini-flash-latest",
    contents="generate one interview question for fresher.return only question",
)
print(response.text)
