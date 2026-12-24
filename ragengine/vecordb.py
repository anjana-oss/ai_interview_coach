import chromadb
from chromadb.api.types import Metadata
from rank_bm25 import BM25Okapi

client = chromadb.PersistentClient(path="./chroma_data")
collection = client.get_or_create_collection(name="resume_collection")

from sentence_transformers import CrossEncoder


_reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")


def rerank_chunks(query_text: str, chunks: list, top_k: int = 5) -> list:
    if not chunks:
        return []
    
    pairs = [
        (query_text, c["text"] if isinstance(c, dict) else str(c))
        for c in chunks
    ]
    scores = _reranker.predict(pairs)
    
    ranked = sorted(zip(scores, chunks), key=lambda x: x[0], reverse=True)
    return [chunk for _, chunk in ranked[:top_k]]


def store_embeddings(chunks, embeddings, user_id, resume_id):
    ids = [f"{user_id}_{resume_id}_{i}" for i in range(len(chunks))]
    metadatas: list[Metadata] = [
        {"user_id": str(user_id), "resume_id": str(resume_id), "chunk_index": i}
        for i in range(len(chunks))
    ]
    collection.add(
        ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas
    )


def retrieve_chunks_hybrid(query_text, query_embedding, user_id, resume_id, top_k=5):
    where_filter = {"$and": [{"user_id": str(user_id)}, {"resume_id": str(resume_id)}]}


    dense_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=20,
        where=where_filter,
    )
    dense_docs = dense_results.get("documents", [[]])[0]
    dense_metas = dense_results.get("metadatas", [[]])[0]
    dense_ids = dense_results.get("ids", [[]])[0]

    if not dense_ids:
        return []

    
    all_user_data = collection.get(where=where_filter)
    corpus_ids = all_user_data.get("ids", [])
    corpus_docs = all_user_data.get("documents", [])
    corpus_metas = all_user_data.get("metadatas", [])

    tokenized_corpus = [doc.lower().split() for doc in corpus_docs]
    bm25 = BM25Okapi(tokenized_corpus)
    bm25_scores = bm25.get_scores(query_text.lower().split())

    bm25_ranked = sorted(
        zip(corpus_ids, corpus_docs, corpus_metas, bm25_scores),
        key=lambda x: x[3],
        reverse=True,
    )

    rrf_k = 60
    scores = {}
    doc_map = {}

    for rank, (doc_id, doc, meta) in enumerate(zip(dense_ids, dense_docs, dense_metas)):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (rrf_k + rank + 1)
        doc_map[doc_id] = {"text": doc, "metadata": meta}

    for rank, (doc_id, doc, meta, _) in enumerate(bm25_ranked[:20]):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (rrf_k + rank + 1)
        doc_map[doc_id] = {"text": doc, "metadata": meta}

    fused_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)[: max(top_k * 3, 15)]
    top_candidates = [doc_map[doc_id] for doc_id in fused_ids]
    return rerank_chunks(query_text, top_candidates, top_k=top_k)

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