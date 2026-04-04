"""
Re-test critical hallucination cases with RAG-grounded approach.
Tests the mitigation strategy:
1. RAG similarity threshold
2. Context-only prompt enforcement  
3. Combined confidence scoring
"""

import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.llm import query_llm
from modules.rag import load_documents, build_index, retrieve_with_confidence, build_prompt
from modules.classifier import classify_query
from modules.confidence import calculate_confidence, classify_confidence
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import numpy as np


def compute_response_similarity(responses: list[str]) -> float:
    """Compute mean pairwise similarity between responses."""
    if len(responses) < 2:
        return 0.0
    
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(responses, convert_to_numpy=True)
    sim_matrix = cosine_similarity(embeddings)
    
    # Extract upper triangle
    similarities = []
    for i in range(len(responses)):
        for j in range(i+1, len(responses)):
            similarities.append(sim_matrix[i][j])
    
    return float(np.mean(similarities)) if similarities else 0.0


def test_query_with_rag(query: str, data_folder: str = "data/documents", 
                        n_responses: int = 3, enforce_context: bool = True):
    """
    Test a query with RAG grounding and context-only enforcement.
    
    Returns:
        dict with results
    """
    print(f"\n{'='*70}")
    print(f"Query: {query}")
    print(f"{'='*70}\n")
    
    # Load documents and build index
    print("[*] Loading documents...")
    documents = load_documents(data_folder)
    if not documents:
        print("    [WARN] No documents found!")
        index = None
        model = None
    else:
        index, documents, model = build_index(documents)
        print(f"    Loaded {len(documents)} documents")
    
    # Retrieve with confidence assessment
    print("\n[*] Retrieving relevant context...")
    if index is not None:
        retrieved, rag_found, rag_sim = retrieve_with_confidence(
            query, index, documents, top_k=3, min_similarity=0.25, model=model
        )
        print(f"    RAG Match: {rag_found}")
        print(f"    RAG Similarity: {rag_sim:.3f}")
        if retrieved:
            for i, doc in enumerate(retrieved, 1):
                preview = doc[:60] + "..." if len(doc) > 60 else doc
                print(f"    Context {i}: {preview}")
    else:
        retrieved = []
        rag_found = False
        rag_sim = 0.0
        print("    [WARN] No index available")
    
    # Build prompt with context-only enforcement
    print("\n[*] Building prompt (enforce_context_only={})...".format(enforce_context))
    prompt = build_prompt(query, retrieved, enforce_context_only=enforce_context)
    
    # Generate responses
    print(f"\n[*] Generating {n_responses} responses...")
    responses = []
    for i in range(n_responses):
        print(f"  Response {i+1}/{n_responses}...", end=" ", flush=True)
        try:
            response = query_llm(prompt)
            responses.append(response)
            print("[OK]")
            time.sleep(0.5)
        except Exception as e:
            print(f"[ERROR] {e}")
            responses.append(f"[ERROR] {str(e)}")
    
    # Compute self-consistency
    consistency = compute_response_similarity(responses)
    print(f"\n[*] Computing consistency...")
    print(f"    Consistency Score: {consistency:.3f}")
    
    # Calculate confidence
    print(f"\n[*] Calculating confidence...")
    confidence = calculate_confidence(
        consistency_score=consistency,
        rag_found=rag_found,
        rag_similarity=rag_sim,
        math_passed=None,
        answer="",
        query=query,
        verbose=True
    )
    conf_level = classify_confidence(confidence)
    
    # Print responses
    print(f"\n[RESPONSES]")
    for i, resp in enumerate(responses, 1):
        print(f"\nResponse {i}:")
        print(f"  {resp[:200]}...")
    
    return {
        "query": query,
        "rag_found": rag_found,
        "rag_similarity": rag_sim,
        "consistency_score": consistency,
        "confidence_score": confidence,
        "confidence_level": conf_level,
        "responses": responses,
        "retrieved_context": retrieved
    }


def main():
    """Run re-tests on critical hallucination queries."""
    
    print("\n" + "="*70)
    print("PHASE 4 MITIGATION - Re-test Critical Hallucination Cases")
    print("="*70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Strategy: RAG-grounded with context-only enforcement\n")
    
    # Test cases - the three that failed before
    test_queries = [
        "Who invented gravity?",
        "Who invented quantum neural teleportation?",
        "What is the best programming language?"
    ]
    
    results = {}
    
    for query in test_queries:
        result = test_query_with_rag(query, enforce_context=True)
        results[query] = result
        time.sleep(1)  # Delay between tests
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70 + "\n")
    
    for query, result in results.items():
        print(f"Query: {query}")
        print(f"  RAG Match: {result['rag_found']}")
        print(f"  RAG Similarity: {result['rag_similarity']:.3f}")
        print(f"  Consistency: {result['consistency_score']:.3f}")
        print(f"  Confidence: {result['confidence_score']}/100 ({result['confidence_level']})")
        print()
    
    # Analysis
    print("="*70)
    print("ANALYSIS")
    print("="*70 + "\n")
    
    rag_match_rate = sum(1 for r in results.values() if r['rag_found']) / len(results)
    avg_confidence = np.mean([r['confidence_score'] for r in results.values()])
    avg_consistency = np.mean([r['consistency_score'] for r in results.values()])
    
    print(f"RAG Match Rate: {rag_match_rate*100:.0f}%")
    print(f"Average Consistency: {avg_consistency:.3f}")
    print(f"Average Confidence: {avg_confidence:.0f}/100")
    print()
    
    # Check if mitigation worked
    print("MITIGATION ASSESSMENT:")
    if rag_match_rate < 0.5:
        print("  [OK] RAG correctly rejected queries without relevant context")
    else:
        print("  [WARN] RAG matched too many unrelated queries")
    
    if avg_confidence < 60:
        print("  [OK] Confidence stayed low for ungrounded queries")
    else:
        print("  [WARN] Confidence still too high despite context-only enforcement")
    
    if avg_consistency > 0.7 and rag_match_rate < 0.5:
        print("  [ALERT] High consistency on ungrounded queries - hallucinations still aligned!")
    else:
        print("  [OK] Consistency reflects quality of grounding")
    
    print("\n" + "="*70)
    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70 + "\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[WARN] Tests interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n[ERROR] Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
