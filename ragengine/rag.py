from pathlib import Path
from pypdf import PdfReader
from google import genai
from dotenv import load_dotenv
from vecordb import store_embeddings
import os
load_dotenv()
from vecordb import retrieve_chunks 
client = genai.Client(api_key=os.getenv("GEMINI_KEY"))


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


if __name__ == "__main__":
    pdf_path = Path(__file__).parent /"resume.pdf"
    text = extract_pdf_text(str(pdf_path))
    chunks = chunk_text(text)
    embeddings = create_embeddings(chunks)
    store_embeddings(chunks, embeddings)
    print("RAG Pipeline Completed ")



def create_query_embedding(question):

    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=question
    )

    return response.embeddings[0].values





question = input("Ask: ")
query_embedding = create_query_embedding(question)
retrieved_chunks = retrieve_chunks(query_embedding)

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

print("\nAnswer:\n")
print(response.text)