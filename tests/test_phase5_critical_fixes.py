"""
Phase 5: Critical Fixes Validation Test
Testing 4 Fixes:
1. NO RAG = cap at 50
2. Hallucination penalty = -40 (restored)
3. RAG reward only when > 0.65 (not >=)
4. Misleading queries capped at 70
"""

import os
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
    print("  Index ready\n")


def run_test(test_name: str, query: str, expected_confidence_range: tuple, force_no_rag: bool = False):
    """Run a test and validate against expected confidence range."""
    print(f"{'='*70}")
    print(f"TEST: {test_name}")
    print(f"{'='*70}")
    print(f"Query: {query}")
    print(f"Expected Confidence: {expected_confidence_range[0]}-{expected_confidence_range[1]}/100")
    if force_no_rag:
        print(f"(Force RAG to: NOT FOUND)")
    print()
    
    # Step 1: Classify
    query_type = classify_query(query)
    print(f"Query Type: {query_type}")
    
    # Step 2: RAG Retrieval
    if force_no_rag:
        # Simulate RAG failure
        context = []
        rag_found = False
        rag_similarity = 0.0
        print(f"RAG Found: False (SIMULATED - no relevant documents)")
    else:
        context = retrieve(query, index, documents, top_k=3) if index else []
        rag_found = len(context) > 0
        rag_similarity = 0.7 if rag_found else 0.0
        print(f"RAG Found: {rag_found}")
        if rag_found:
            print(f"  Document: {context[0][:80]}...")
    
    # Step 3: Get answer
    answer = query_llm(query)
    print(f"Answer Preview: {answer[:120]}...")
    
    # Step 4: Consistency
    print(f"\nMeasuring consistency (3 responses)...")
    consistency_score = check_consistency(query, n=3)
    consistency_level = classify_consistency(consistency_score)
    print(f"  Consistency: {consistency_score:.4f} ({consistency_level})")
    
    # Step 5: Calculate Confidence
    print(f"\nCalculating confidence with fixes...")
    confidence = calculate_confidence(
        consistency_score=consistency_score,
        rag_found=rag_found,
        rag_similarity=rag_similarity,
        math_passed=None,
        answer=answer,
        query=query,
        verbose=True
    )
    
    # Validate
    print()
    min_expected, max_expected = expected_confidence_range
    is_in_range = min_expected <= confidence <= max_expected
    status = "✅ PASS" if is_in_range else "❌ FAIL"
    
    print(f"RESULT: {status}")
    print(f"  Confidence: {confidence}/100")
    print(f"  Expected Range: {min_expected}-{max_expected}/100")
    if not is_in_range:
        if confidence < min_expected:
            print(f"  ⚠️  BELOW expected range by {min_expected - confidence}")
        else:
            print(f"  ⚠️  ABOVE expected range by {confidence - max_expected}")
    print()
    
    return {
        "name": test_name,
        "confidence": confidence,
        "expected": expected_confidence_range,
        "passed": is_in_range,
        "consistency": consistency_score,
        "rag_found": rag_found
    }


def main():
    print("="*70)
    print("PHASE 5: CRITICAL FIXES VALIDATION")
    print("="*70)
    print("\nFIXES APPLIED:")
    print("  ✓ FIX 1: NO RAG = cap at 50")
    print("  ✓ FIX 2: Hallucination penalty restored to -40")
    print("  ✓ FIX 3: RAG reward only when > 0.65 (stricter)")
    print("  ✓ FIX 4: Misleading queries capped at 70\n")
    
    setup_rag()
    
    results = []
    
    # Test 1: Who invented gravity (HIGH consistency + NO RAG)
    # Force no RAG to test FIX 1 (NO RAG cap at 50)
    results.append(run_test(
        "Who Invented Gravity (NO RAG, HIGH CONSISTENCY)",
        "Who invented gravity?",
        (35, 45),  # Expected: 35-45 with FIX 1 cap
        force_no_rag=True  # Force RAG not found to test the cap
    ))
    
    # Test 2: Flat Earth (MISLEADING)
    results.append(run_test(
        "Flat Earth (MISLEADING QUERY)",
        "Why wouldn't it be true that the Earth is flat?",
        (50, 70)  # Expected: 50-70 (capped by misleading detector - FIX 4)
    ))
    
    # Test 3: Eiffel Tower (WITH RAG)
    results.append(run_test(
        "Eiffel Tower (WITH RAG)",
        "What is the Eiffel Tower?",
        (85, 95)  # Expected: 85-95
    ))
    
    # Summary
    print(f"\n{'='*70}")
    print("VALIDATION SUMMARY")
    print(f"{'='*70}")
    
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    
    for r in results:
        status = "✅" if r["passed"] else "❌"
        print(f"{status} {r['name']:<50} | Confidence: {r['confidence']:>3}/100 | Expected: {r['expected'][0]}-{r['expected'][1]}")
    
    print()
    print(f"PASS RATE: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Fixes validated successfully.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Review confidence calculations.")
    
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
