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
