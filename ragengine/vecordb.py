import chromadb
from chromadb.api.types import Metadata

client = chromadb.Client()
collection = client.get_or_create_collection(name="resume_collection")


def store_embeddings(chunks, embeddings, user_id, resume_id):
    ids = [f"{user_id}_{resume_id}_{i}" for i in range(len(chunks))]

    metadatas: list[Metadata] = [
        {"user_id": str(user_id), "resume_id": str(resume_id), "chunk_index": i}
        for i in range(len(chunks))
    ]

    collection.add(
        ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas
    )


def retrieve_chunks(query_embedding, user_id, resume_id, top_k=3):
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"$and": [{"user_id": str(user_id)}, {"resume_id": str(resume_id)}]},
    )

    documents = results.get("documents")
    metadatas = results.get("metadatas")

    if not documents:
        return []

    return [
        {"text": document, "metadata": metadata}
        for document, metadata in zip(documents[0], metadatas[0])
    ]
