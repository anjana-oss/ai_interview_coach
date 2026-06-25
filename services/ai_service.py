from google import genai
from dotenv import load_dotenv
import os

load_dotenv()


api_key = os.getenv("GEMINI_KEY")
client = genai.Client(api_key=api_key)


def generate_question(role, experience_level, difficulty):
    prompt = f"""generate one{difficulty}interview question for a {experience_level}{role}.return only the question"""
    response = client.models.generate_content(
        model="gemini-2.5-flash", contents=prompt
    )
    return response.text
