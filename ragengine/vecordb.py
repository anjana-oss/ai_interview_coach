import chromadb
client = chromadb.Client()
collection = client.get_or_create_collection(
    name="resume_collection"
)


def store_embeddings(chunks, embeddings):
    ids = [str(i) for i in range(len(chunks))]
    collection.add(
        ids=ids,
        documents=chunks,
        embeddings=embeddings
    )
    data=collection.get()



def retrieve_chunks(query_embedding, top_k=3):
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    documents = results.get("documents")

    if not documents:
        return []

    return documents[0]
