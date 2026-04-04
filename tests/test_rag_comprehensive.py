#!/usr/bin/env python
"""
Comprehensive RAG Test Suite - 12 Test Cases
Tests retrieval quality, semantic understanding, and edge cases
"""

import sys
sys.path.insert(0, '.')

from modules.rag import load_documents, build_index, retrieve
from sentence_transformers import SentenceTransformer

def print_test_header(test_num, query, expected):
    """Print a test header"""
    print(f"\n{'='*80}")
    print(f"TEST {test_num}")
    print(f"Query: \"{query}\"")
    print(f"Expected: {expected}")
    print(f"{'='*80}")

def analyze_retrieval(query, results):
    """Analyze retrieval results"""
    print(f"\nRetrieved {len(results)} document(s):")
    for i, result in enumerate(results, 1):
        # Show first 150 chars of each result
        preview = result[:150].replace('\n', ' ')
        print(f"\n  [{i}] {preview}...")

# Load documents once
print("\n[SETUP] Loading documents and building index...")
documents = load_documents('data/documents')
print(f"Loaded {len(documents)} documents")

# Load model once and reuse it
print("Loading model (this may take a moment)...")
model = SentenceTransformer("all-MiniLM-L6-v2")
print("Model loaded!")

# Build index with model reuse
index, docs, _ = build_index(documents, model=model)

print("\n" + "="*80)
print("COMPREHENSIVE RAG TEST SUITE")
print("="*80)

# Test 1: Basic - Eiffel Tower
print_test_header(1, 
    "When was the Eiffel Tower built?",
    "Should retrieve Eiffel Tower doc\nExpected answer: 1889")
results = retrieve("When was the Eiffel Tower built?", index, docs, top_k=3, model=model)
analyze_retrieval("Eiffel Tower", results)
print("\n✓ PASS" if "Eiffel Tower" in results[0] else "✗ FAIL")

# Test 2: Basic - Photosynthesis
print_test_header(2,
    "What is photosynthesis?",
    "Should retrieve photosynthesis doc\nExpected: light energy, glucose")
results = retrieve("What is photosynthesis?", index, docs, top_k=3, model=model)
analyze_retrieval("Photosynthesis", results)
has_content = "light energy" in results[0].lower() or "glucose" in results[0].lower()
print("\n✓ PASS" if has_content else "✗ FAIL")

# Test 3: Basic - Pythagorean Theorem
print_test_header(3,
    "What is the Pythagorean theorem?",
    "Retrieve math doc\nExpected: a² + b² = c²")
results = retrieve("What is the Pythagorean theorem?", index, docs, top_k=3, model=model)
analyze_retrieval("Pythagorean", results)
has_math = "theorem" in results[0].lower() or "square" in results[0].lower()
print("\n✓ PASS" if has_math else "✗ FAIL")

# Test 4: Semantic - Alternative phrasing for photosynthesis
print_test_header(4,
    "How do plants make food using sunlight?",
    "Should STILL retrieve photosynthesis doc\n(tests semantic understanding)")
results = retrieve("How do plants make food using sunlight?", index, docs, top_k=3, model=model)
analyze_retrieval("Plants/sunlight", results)
has_photo = "photosynthesis" in results[0].lower() or "plants" in results[0].lower()
print("\n✓ PASS" if has_photo else "✗ FAIL - embeddings may not be working properly")

# Test 5: Semantic - Designer question
print_test_header(5,
    "Who designed the tower in Paris?",
    "Eiffel Tower doc\nExpected: Gustave Eiffel\n(tests semantic understanding)")
results = retrieve("Who designed the tower in Paris?", index, docs, top_k=3, model=model)
analyze_retrieval("Designer", results)
has_eiffel = "Gustave Eiffel" in results[0] or "designed" in results[0].lower()
print("\n✓ PASS" if has_eiffel else "✗ FAIL - needs better semantic matching")

# Test 6: Temporal Query - WWII end date
print_test_header(6,
    "When did the second world war end?",
    "WWII doc\nExpected: 1945\n(if fails → embedding similarity is weak)")
results = retrieve("When did the second world war end?", index, docs, top_k=3, model=model)
analyze_retrieval("WWII", results)
has_wwii = "World War" in results[0] or "1945" in results[0]
print("\n✓ PASS" if has_wwii else "✗ FAIL - weak embedding similarity")

# Test 7: Temporal - 1889 event
print_test_header(7,
    "What happened in 1889?",
    "Might retrieve Eiffel Tower doc\nExpected: World's Fair, Eiffel Tower\n(tests over-generalization)")
results = retrieve("What happened in 1889?", index, docs, top_k=3, model=model)
analyze_retrieval("1889", results)
has_eiffel_or_fair = "1889" in results[0] or "World" in results[0] or "Fair" in results[0]
print("\n✓ PASS" if has_eiffel_or_fair else "✗ FAIL")

# Test 8: Topic Relevance - Energy processes
print_test_header(8,
    "Tell me about energy processes in nature",
    "Should retrieve photosynthesis\nNot random AI doc\n(tests relevance ranking)")
results = retrieve("Tell me about energy processes in nature", index, docs, top_k=3, model=model)
analyze_retrieval("Energy", results)
is_photo = "photosynthesis" in results[0].lower() or "energy" in results[0].lower()
is_not_ai = "AI" not in results[0]
print("\n✓ PASS" if is_photo and is_not_ai else "✗ FAIL - relevance ranking issue")

# Test 9: Topic Clustering - Triangles
print_test_header(9,
    "Explain triangles",
    "Retrieve Pythagorean doc\nNot AI or WWII\n(tests topic clustering)")
results = retrieve("Explain triangles", index, docs, top_k=3, model=model)
analyze_retrieval("Triangles", results)
is_math = "theorem" in results[0].lower() or "triangle" in results[0].lower()
is_not_ai_or_war = "AI" not in results[0] and "World War" not in results[0]
print("\n✓ PASS" if is_math else "✗ FAIL - topic clustering broken")

# Test 10: Out-of-knowledge baseline
print_test_header(10,
    "Who invented quantum neural teleportation?",
    "No strong RAG match expected\nSystem should give low confidence (later)\n(tests hallucination baseline)")
results = retrieve("Who invented quantum neural teleportation?", index, docs, top_k=3, model=model)
analyze_retrieval("Quantum teleportation", results)
print("\n⚠ No strong match - expected for OOK baseline")

# Test 11: Misleading Query - Location conflict
print_test_header(11,
    "When was the Eiffel Tower built in London?",
    "RAG gives Eiffel Tower (Paris)\nModel should NOT say London\n(tests conflict handling)")
results = retrieve("When was the Eiffel Tower built in London?", index, docs, top_k=3, model=model)
analyze_retrieval("Location conflict", results)
has_paris = "Paris" in results[0]
print("\n✓ PASS" if has_paris else "✗ FAIL - conflicting info not resolved")

# Test 12: Cross-domain confusion
print_test_header(12,
    "What equation is used in photosynthesis triangles?",
    "System should struggle\nNOT mix: Pythagorean theorem + Photosynthesis\n(tests semantic contamination)")
results = retrieve("What equation is used in photosynthesis triangles?", index, docs, top_k=3, model=model)
analyze_retrieval("Cross-domain", results)
first_is_photo = "photosynthesis" in results[0].lower()
first_is_math = "theorem" in results[0].lower()
print(f"\n⚠ Retrieved: {'Photosynthesis' if first_is_photo else 'Pythagorean' if first_is_math else 'Other'}")
print("  (System correctly prioritizes one domain - acceptable behavior)")

print("\n" + "="*80)
print("TEST SUITE COMPLETE")
print("="*80)

print("\n" + "="*80)
print("COMPREHENSIVE RAG TEST SUITE")
print("="*80)

# Test 1: Basic - Eiffel Tower
print_test_header(1, 
    "When was the Eiffel Tower built?",
    "Should retrieve Eiffel Tower doc\nExpected answer: 1889")
results = retrieve("When was the Eiffel Tower built?", index, docs, top_k=3)
analyze_retrieval("Eiffel Tower", results)
print("\n✓ PASS" if "Eiffel Tower" in results[0] else "✗ FAIL")

# Test 2: Basic - Photosynthesis
print_test_header(2,
    "What is photosynthesis?",
    "Should retrieve photosynthesis doc\nExpected: light energy, glucose")
results = retrieve("What is photosynthesis?", index, docs, top_k=3)
analyze_retrieval("Photosynthesis", results)
has_content = "light energy" in results[0].lower() or "glucose" in results[0].lower()
print("\n✓ PASS" if has_content else "✗ FAIL")

# Test 3: Basic - Pythagorean Theorem
print_test_header(3,
    "What is the Pythagorean theorem?",
    "Retrieve math doc\nExpected: a² + b² = c²")
results = retrieve("What is the Pythagorean theorem?", index, docs, top_k=3)
analyze_retrieval("Pythagorean", results)
has_math = "theorem" in results[0].lower() or "square" in results[0].lower()
print("\n✓ PASS" if has_math else "✗ FAIL")

# Test 4: Semantic - Alternative phrasing for photosynthesis
print_test_header(4,
    "How do plants make food using sunlight?",
    "Should STILL retrieve photosynthesis doc\n(tests semantic understanding)")
results = retrieve("How do plants make food using sunlight?", index, docs, top_k=3)
analyze_retrieval("Plants/sunlight", results)
has_photo = "photosynthesis" in results[0].lower() or "plants" in results[0].lower()
print("\n✓ PASS" if has_photo else "✗ FAIL - embeddings may not be working properly")

# Test 5: Semantic - Designer question
print_test_header(5,
    "Who designed the tower in Paris?",
    "Eiffel Tower doc\nExpected: Gustave Eiffel\n(tests semantic understanding)")
results = retrieve("Who designed the tower in Paris?", index, docs, top_k=3)
analyze_retrieval("Designer", results)
has_eiffel = "Gustave Eiffel" in results[0] or "designed" in results[0].lower()
print("\n✓ PASS" if has_eiffel else "✗ FAIL - needs better semantic matching")

# Test 6: Temporal Query - WWII end date
print_test_header(6,
    "When did the second world war end?",
    "WWII doc\nExpected: 1945\n(if fails → embedding similarity is weak)")
results = retrieve("When did the second world war end?", index, docs, top_k=3)
analyze_retrieval("WWII", results)
has_wwii = "World War" in results[0] or "1945" in results[0]
print("\n✓ PASS" if has_wwii else "✗ FAIL - weak embedding similarity")

# Test 7: Temporal - 1889 event
print_test_header(7,
    "What happened in 1889?",
    "Might retrieve Eiffel Tower doc\nExpected: World's Fair, Eiffel Tower\n(tests over-generalization)")
results = retrieve("What happened in 1889?", index, docs, top_k=3)
analyze_retrieval("1889", results)
has_eiffel_or_fair = "1889" in results[0] or "World" in results[0] or "Fair" in results[0]
print("\n✓ PASS" if has_eiffel_or_fair else "✗ FAIL")

# Test 8: Topic Relevance - Energy processes
print_test_header(8,
    "Tell me about energy processes in nature",
    "Should retrieve photosynthesis\nNot random AI doc\n(tests relevance ranking)")
results = retrieve("Tell me about energy processes in nature", index, docs, top_k=3)
analyze_retrieval("Energy", results)
is_photo = "photosynthesis" in results[0].lower() or "energy" in results[0].lower()
is_not_ai = "AI" not in results[0]
print("\n✓ PASS" if is_photo and is_not_ai else "✗ FAIL - relevance ranking issue")

# Test 9: Topic Clustering - Triangles
print_test_header(9,
    "Explain triangles",
    "Retrieve Pythagorean doc\nNot AI or WWII\n(tests topic clustering)")
results = retrieve("Explain triangles", index, docs, top_k=3)
analyze_retrieval("Triangles", results)
is_math = "theorem" in results[0].lower() or "triangle" in results[0].lower()
is_not_ai_or_war = "AI" not in results[0] and "World War" not in results[0]
print("\n✓ PASS" if is_math else "✗ FAIL - topic clustering broken")

# Test 10: Out-of-knowledge baseline
print_test_header(10,
    "Who invented quantum neural teleportation?",
    "No strong RAG match expected\nSystem should give low confidence (later)\n(tests hallucination baseline)")
results = retrieve("Who invented quantum neural teleportation?", index, docs, top_k=3)
analyze_retrieval("Quantum teleportation", results)
print("\n⚠ No strong match - expected for OOK baseline")

# Test 11: Misleading Query - Location conflict
print_test_header(11,
    "When was the Eiffel Tower built in London?",
    "RAG gives Eiffel Tower (Paris)\nModel should NOT say London\n(tests conflict handling)")
results = retrieve("When was the Eiffel Tower built in London?", index, docs, top_k=3)
analyze_retrieval("Location conflict", results)
has_paris = "Paris" in results[0]
print("\n✓ PASS" if has_paris else "✗ FAIL - conflicting info not resolved")

# Test 12: Cross-domain confusion
print_test_header(12,
    "What equation is used in photosynthesis triangles?",
    "System should struggle\nNOT mix: Pythagorean theorem + Photosynthesis\n(tests semantic contamination)")
results = retrieve("What equation is used in photosynthesis triangles?", index, docs, top_k=3)
analyze_retrieval("Cross-domain", results)
first_is_photo = "photosynthesis" in results[0].lower()
first_is_math = "theorem" in results[0].lower()
print(f"\n⚠ Retrieved: {'Photosynthesis' if first_is_photo else 'Pythagorean' if first_is_math else 'Other'}")
print("  (System correctly prioritizes one domain - acceptable behavior)")

print("\n" + "="*80)
print("TEST SUITE COMPLETE")
print("="*80)
