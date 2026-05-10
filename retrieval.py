# retrieval.py — add this after your existing BM25 search
from sentence_transformers import CrossEncoder

# Load once at startup (278MB, CPU only, free)
reranker = CrossEncoder("BAAI/bge-reranker-base")

def retrieve_with_rerank(query: str, bm25_results: list, top_k: int = 3) -> list:
    """
    Stage 1: BM25 gets top 20 candidates (fast keyword match)
    Stage 2: Reranker scores each by semantic relevance (precise)
    """
    if not bm25_results:
        return []
    
    pairs = [[query, chunk["text"]] for chunk in bm25_results]
    scores = reranker.predict(pairs)
    
    ranked = sorted(
        zip(scores, bm25_results), 
        key=lambda x: x[0], 
        reverse=True
    )
    return [chunk for _, chunk in ranked[:top_k]]