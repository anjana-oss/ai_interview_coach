from pathlib import Path
from pypdf import PdfReader
from google import genai
from dotenv import load_dotenv
from ragengine.vecordb import store_embeddings
import os
load_dotenv()
from ragengine.vecordb import retrieve_chunks 
api_key = os.getenv("GEMINI_KEY")
client = genai.Client(api_key=api_key) if api_key else None


def extract_pdf_text(pdf_path):
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text


def chunk_text(text, chunk_size=1000):
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunk = text[i : i + chunk_size]
        if len(chunk.strip()) >= 50:
            chunks.append(chunk)
    return chunks


def create_embeddings(chunks):
    embeddings = []
    for chunk in chunks:
        response = client.models.embed_content(
            model="gemini-embedding-001", contents=chunk
        )

        embeddings.append(response.embeddings[0].values)
    return embeddings





def create_query_embedding(question):
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=question
    )
    return response.embeddings[0].values




def ask_llm(question, retrieved_chunks):
    context = "\n\n".join(retrieved_chunks)
    prompt = f"""
Answer the question using ONLY the context below.
Context:
{context}
Question:
{question}
Answer:
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text



def generate_resume_question(
    role,
    experience_level,
    difficulty,
    personality,
    retrieved_chunks
):
    context = "\n".join(
    chunk["text"] if isinstance(chunk, dict) else str(chunk)
    for chunk in retrieved_chunks
)

    prompt = f"""
You are an AI technical interviewer.

Candidate role: {role}
Experience level: {experience_level}
Difficulty: {difficulty}
Interview personality: {personality}

Candidate resume context:
{context}

Generate ONE interview question based specifically on the candidate's
resume and the target role.

Rules:
- The question must be relevant to the candidate's resume.
- Do not invent projects, skills, or experience not present in the context.
- Match the requested difficulty.
- Match the candidate's experience level.
- Return ONLY the interview question.
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    return response.text