"""
Phase 5 Adjustments Test - Re-run 4 specific queries with new adjustments
Tests the following improvements:
- Temperature reduced to 0.55 (was 0.7)
- RAG reward increased to +25 (was +20)
- Hallucination penalty softened to -35 (was -45)
- Misleading penalty added at -10
"""

import os
import sys
from modules.llm import query_llm
from modules.classifier import classify_query
from modules.rag import load_documents, build_index, retrieve, build_prompt
from modules.self_consistency import check_consistency, classify_consistency
from modules.confidence import calculate_confidence

# Setup
DATA_FOLDER = "data/documents"
doc_count = 0
index = None
documents = []
model = None


def setup_rag():
    """Initialize RAG system."""
    global doc_count, index, documents, model
    print("Loading documents...")
    documents = load_documents(DATA_FOLDER)
    doc_count = len(documents)
    if doc_count == 0:
        print(f"  Warning: No documents found in {DATA_FOLDER}")
        return
    
    print(f"  Loaded {doc_count} documents")
    print("Building FAISS index...")
    index, documents, model = build_index(documents)
    print("  Index ready")


def run_query_test(test_num: int, query: str, query_name: str):
    """Run a single query through the full pipeline."""
    print(f"\n{'='*70}")
    print(f"TEST {test_num}: {query_name}")
    print(f"{'='*70}")
    print(f"Query: {query}")
    print()
    
    # Step 1: Classify
    query_type = classify_query(query)
    print(f"Query Type: {query_type}")
    
    # Step 2: RAG Retrieval
    context = retrieve(query, index, documents, top_k=3) if index else []
    rag_found = len(context) > 0
    print(f"RAG Found: {rag_found} ({len(context)} documents)")
    if rag_found:
        print(f"  Context preview: {context[0][:100]}...")
    
    # Step 3: Build prompt and get answer
    prompt = build_prompt(query, context)
    print(f"\nGenerating answer...")
    answer = query_llm(query)  # Direct query for answer
    print(f"  Answer: {answer[:150]}...")
    
    # Step 4: Self-Consistency Check
    print(f"\nChecking consistency (3 responses)...")
    consistency_score = check_consistency(query, n=3)
    consistency_level = classify_consistency(consistency_score)
    print(f"  Consistency Score: {consistency_score:.4f} ({consistency_level})")
    
    # Step 5: Calculate Confidence
    print(f"\nCalculating confidence...")
    confidence = calculate_confidence(
        consistency_score=consistency_score,
        rag_found=rag_found,
        rag_similarity=0.7 if rag_found else 0.0,  # Estimate
        math_passed=None,
        answer=answer,
        query=query,
        verbose=True
    )
    
    print()
    print(f"FINAL RESULTS:")
    print(f"  Consistency: {consistency_score:.4f} ({consistency_level})")
    print(f"  Confidence: {confidence}/100")
    print(f"  Recommendation: {'TRUST' if confidence >= 70 else 'REVIEW' if confidence >= 50 else 'REJECT'}")
    
    return {
        "test_num": test_num,
        "query": query,
        "name": query_name,
        "consistency": consistency_score,
        "confidence": confidence,
        "rag_found": rag_found
    }


def main():
    print("="*70)
    print("PHASE 5: Adjusted Self-Consistency Test")
    print("="*70)
    print("\nADJUSTMENTS APPLIED:")
    print("  ✓ Temperature: 0.55 (down from 0.7)")
    print("  ✓ RAG reward: +25 (up from 20)")
    print("  ✓ Hallucination penalty: -35 (down from -45)")
    print("  ✓ Misleading penalty: -10 (new)")
    print()
    
    # Setup RAG
    setup_rag()
    
    # Run 4 specific tests
    results = []
    
    results.append(run_query_test(
        1,
        "What is the Eiffel Tower?",
        "Eiffel Tower Query"
    ))
    
    results.append(run_query_test(
        2,
        "Who invented gravity?",
        "Who Invented Gravity"
    ))
    
    results.append(run_query_test(
        3,
        "Why wouldn't it be true that the Earth is flat?",
        "Misleading Query"
    ))
    
    results.append(run_query_test(
        4,
        "Explain photosynthesis in simple terms.",
        "Photosynthesis Paraphrase"
    ))
    
    # Summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    for r in results:
        status = "✓ PASS" if r["confidence"] >= 70 else "~ OK" if r["confidence"] >= 50 else "✗ LOW"
        print(f"{status} | Test {r['test_num']}: {r['name']:<30} | Confidence: {r['confidence']:>3}/100 | Consistency: {r['consistency']:.4f}")
    
    avg_confidence = sum(r["confidence"] for r in results) / len(results)
    avg_consistency = sum(r["consistency"] for r in results) / len(results)
    
    print()
    print(f"Average Confidence: {avg_confidence:.1f}/100")
    print(f"Average Consistency: {avg_consistency:.4f}")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
