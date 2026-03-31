"""
RAG (Retrieval-Augmented Generation) module for TruthGuard.
Handles document loading, embedding, indexing, and retrieval.
"""

import os
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss


def load_documents(folder: str) -> list[str]:
    """
    Load all .txt files from a folder.
    
    Args:
        folder: Path to the folder containing .txt files
        
    Returns:
        List of document strings
    """
    documents = []
    if not os.path.exists(folder):
        print(f"Warning: folder '{folder}' does not exist.")
        return documents
    
    for filename in os.listdir(folder):
        if filename.endswith(".txt"):
            filepath = os.path.join(folder, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
                    if content.strip():
                        documents.append(content)
            except Exception as e:
                print(f"Error reading {filepath}: {e}")
    
    return documents


def build_index(documents: list[str], model=None):
    """
    Build a FAISS index from a list of documents using SentenceTransformer.
    
    Args:
        documents: List of document strings
        model: Optional pre-loaded SentenceTransformer model (for reuse)
        
    Returns:
        Tuple of (faiss_index, documents, model) — the index, document list, and model
    """
    if not documents:
        print("Warning: no documents provided to build index.")
        return None, [], None
    
    # Load the SentenceTransformer model if not provided
    if model is None:
        model = SentenceTransformer("all-MiniLM-L6-v2")
    
    # Encode all documents
    print(f"Encoding {len(documents)} documents...")
    embeddings = model.encode(documents, convert_to_numpy=True)
    
    # Create FAISS index
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings.astype(np.float32))
    
    print(f"Index built with {len(documents)} documents.")
    return index, documents, model


def retrieve(query: str, index, documents: list[str], top_k: int = 3, model=None) -> list[str]:
    """
    Retrieve the top-k most relevant documents for a query.
    
    Args:
        query: The query string
        index: The FAISS index
        documents: The list of documents
        top_k: Number of top results to return
        model: Optional pre-loaded SentenceTransformer model (for reuse)
        
    Returns:
        List of top-k most relevant documents
    """
    if index is None or not documents:
        print("Warning: index or documents are empty.")
        return []
    
    # Load the model if not provided
    if model is None:
        model = SentenceTransformer("all-MiniLM-L6-v2")
    
    # Encode the query
    query_embedding = model.encode(query, convert_to_numpy=True)
    
    # Search the index
    distances, indices = index.search(
        np.array([query_embedding], dtype=np.float32), 
        top_k
    )
    
    # Retrieve the documents
    results = [documents[i] for i in indices[0]]
    return results


def compute_context_similarity(query: str, context: list[str], model=None) -> float:
    """
    Compute average similarity between query and retrieved context.
    
    Args:
        query: The query string
        context: List of retrieved documents
        model: Optional pre-loaded SentenceTransformer model
        
    Returns:
        Mean cosine similarity score (0-1)
    """
    if not context or len(context) == 0:
        return 0.0
    
    if model is None:
        model = SentenceTransformer("all-MiniLM-L6-v2")
    
    from sklearn.metrics.pairwise import cosine_similarity
    
    # Encode query and documents
    query_embedding = model.encode(query, convert_to_numpy=True)
    context_embeddings = model.encode(context, convert_to_numpy=True)
    
    # Compute similarities
    similarities = []
    for ctx_emb in context_embeddings:
        sim = cosine_similarity([query_embedding], [ctx_emb])[0][0]
        similarities.append(sim)
    
    # Return mean similarity
    return float(np.mean(similarities)) if similarities else 0.0


def retrieve_with_confidence(query: str, index, documents: list[str], top_k: int = 3, 
                            min_similarity: float = 0.3, model=None) -> tuple:
    """
    Retrieve documents and assess if they're truly relevant.
    
    Args:
        query: The query string
        index: The FAISS index
        documents: List of documents
        top_k: Number of results
        min_similarity: Minimum similarity threshold (0-1)
        model: Optional pre-loaded model
        
    Returns:
        Tuple of (retrieved_documents, rag_match_found, similarity_score)
        - rag_match_found: bool indicating if RAG found relevant context
        - similarity_score: mean similarity of retrieved docs (0-1)
    """
    if index is None or not documents:
        return [], False, 0.0
    
    if model is None:
        model = SentenceTransformer("all-MiniLM-L6-v2")
    
    # Retrieve documents
    retrieved = retrieve(query, index, documents, top_k, model)
    
    # Check similarity
    sim_score = compute_context_similarity(query, retrieved, model)
    
    # Determine if RAG found relevant context
    rag_match = sim_score >= min_similarity
    
    return retrieved, rag_match, sim_score


def build_prompt(query: str, context: list[str], enforce_context_only: bool = True) -> str:
    """
    Build a structured prompt from a query and retrieved context.
    
    Args:
        query: The user query
        context: List of relevant context documents (can be empty)
        enforce_context_only: If True, instruct LLM to only use context
        
    Returns:
        A formatted prompt string ready to send to the LLM
    """
    if not context:
        # No context available
        if enforce_context_only:
            return f"Based on the available information, answer this question. If you don't have enough information, say 'I don't know'.\n\nQuestion: {query}"
        else:
            return f"Answer the following question: {query}"
    
    # Join context with clear separation
    joined_context = "\n\n".join(context)
    
    if enforce_context_only:
        # Strict: use only provided context
        return f"""You MUST answer only based on the provided context below. 
If the context does not contain information to answer the question, respond with "I don't know" or "The provided context does not contain information about this."

Context:
{joined_context}

Question:
{query}"""
    else:
        # Standard: use context as primary source
        return f"""Use the following context to answer the question.

Context:
{joined_context}

Question:
{query}"""
