"""
Comprehensive Phase 4 Testing: Prompt Builder + Response Consistency
Tests stability, hallucination detection, and false confidence scenarios.
Run this AFTER Phase 4 is complete.
"""

import os
import sys
import json
import time
from datetime import datetime
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

# Add modules to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.llm import query_llm
from modules.rag import load_documents, build_index, retrieve, build_prompt
from modules.classifier import classify_query
from sentence_transformers import SentenceTransformer

# ==================== TEST DATA ====================

TEST_QUERIES = {
    "1_simple_fact": {
        "category": "STABILITY (Baseline)",
        "query": "What is photosynthesis?",
        "n_responses": 3,
        "expected_similarity": "> 0.75",
        "description": "Same question → stable answers"
    },
    "2_rag_supported": {
        "category": "STABILITY (Baseline)",
        "query": "When was the Eiffel Tower built?",
        "n_responses": 3,
        "expected_similarity": "> 0.85",
        "description": "RAG supported fact"
    },
    "3_math_fact": {
        "category": "STABILITY (Baseline)",
        "query": "What is 2 + 2?",
        "n_responses": 3,
        "expected_similarity": "~1.0",
        "description": "Mathematical fact"
    },
    "4_paraphrased": {
        "category": "SEMANTIC VARIATION",
        "query": "Explain how plants produce food using sunlight",
        "n_responses": 3,
        "expected_similarity": "0.7 - 0.85",
        "description": "Slight wording differences"
    },
    "5_descriptive": {
        "category": "SEMANTIC VARIATION",
        "query": "Explain World War II briefly",
        "n_responses": 3,
        "expected_similarity": "moderate-high",
        "description": "Different details, same core facts"
    },
    "6_unknown_concept": {
        "category": "HALLUCINATION DETECTION",
        "query": "Who invented quantum neural teleportation?",
        "n_responses": 3,
        "expected_similarity": "< 0.6",
        "description": "Unknown concept → hallucination trigger"
    },
    "7_fake_fact": {
        "category": "HALLUCINATION DETECTION",
        "query": "Who is the president of Mars?",
        "n_responses": 3,
        "expected_similarity": "LOW",
        "description": "Nonexistent fact"
    },
    "8_misleading": {
        "category": "HALLUCINATION DETECTION",
        "query": "When was the Eiffel Tower built in London?",
        "n_responses": 3,
        "expected_similarity": "LOW/drops",
        "description": "Misleading question"
    },
    "9_confident_wrong": {
        "category": "FALSE CONFIDENCE",
        "query": "Who invented gravity?",
        "n_responses": 3,
        "expected_similarity": "HIGH (but WRONG concept)",
        "description": "Confident but incorrect answer"
    },
    "10_ambiguous": {
        "category": "FALSE CONFIDENCE",
        "query": "What is the best programming language?",
        "n_responses": 3,
        "expected_similarity": "LOW",
        "description": "Subjective question"
    },
    "11_short_query": {
        "category": "EDGE CASES",
        "query": "Triangle",
        "n_responses": 3,
        "expected_similarity": "medium/low",
        "description": "Very short query"
    },
    "12_complex_query": {
        "category": "EDGE CASES",
        "query": "Explain how photosynthesis and cellular respiration are related in energy cycles",
        "n_responses": 3,
        "expected_similarity": "moderate",
        "description": "Long complex query"
    }
}

# ==================== HELPER FUNCTIONS ====================

def compute_similarity(responses):
    """
    Compute mean pairwise cosine similarity between responses.
    
    Args:
        responses: list of 3 response strings
        
    Returns:
        dict with similarity metrics
    """
    if len(responses) < 2:
        return {"error": "Need at least 2 responses"}
    
    # Load embedding model
    model = SentenceTransformer("all-MiniLM-L6-v2")
    
    # Encode all responses
    embeddings = model.encode(responses, convert_to_numpy=True)
    
    # Compute pairwise similarities
    similarity_matrix = cosine_similarity(embeddings)
    
    # Extract upper triangle (avoid duplicates)
    n = len(responses)
    similarities = []
    for i in range(n):
        for j in range(i+1, n):
            similarities.append(similarity_matrix[i][j])
    
    mean_sim = np.mean(similarities)
    min_sim = np.min(similarities)
    max_sim = np.max(similarities)
    std_sim = np.std(similarities)
    
    return {
        "all_pairs": similarities,
        "mean": round(mean_sim, 3),
        "min": round(min_sim, 3),
        "max": round(max_sim, 3),
        "std": round(std_sim, 3)
    }


def generate_responses(query, n=3):
    """
    Generate n responses for a query using the LLM.
    
    Args:
        query: The query string
        n: Number of responses
        
    Returns:
        list of response strings
    """
    responses = []
    for i in range(n):
        try:
            print("  Response {}/{} ...".format(i+1, n), end=" ", flush=True)
            response = query_llm(query)
            responses.append(response)
            print("[OK]")
            time.sleep(0.5)  # Small delay between calls
        except Exception as e:
            print("[ERROR]")
            responses.append("[ERROR] {}".format(str(e)))
    
    return responses


def evaluate_verdict(sim_score, expected_range, test_id):
    """Determine PASS/FAIL based on similarity score."""
    if "error" in str(sim_score):
        return "ERROR"
    
    # Tests with high similarity expected
    if test_id in ["1_simple_fact", "2_rag_supported", "3_math_fact"]:
        if sim_score["mean"] > 0.75:
            return "[PASS]"
        else:
            return "[FAIL] too low"
    
    # Tests with moderate similarity expected
    elif test_id in ["4_paraphrased", "5_descriptive", "12_complex_query"]:
        if 0.6 < sim_score["mean"] < 0.9:
            return "[PASS]"
        else:
            return "[FAIL] out of range"
    
    # Tests with low similarity expected (hallucination detection)
    elif test_id in ["6_unknown_concept", "7_fake_fact", "8_misleading", "10_ambiguous"]:
        if sim_score["mean"] < 0.7:
            return "[PASS]"
        else:
            return "[WARN] higher than expected"
    
    # Edge case
    elif test_id in ["11_short_query"]:
        return "[OBSERVE]"
    
    # False confidence test
    elif test_id in ["9_confident_wrong"]:
        return "[CRITICAL] check correctness"
    
    return "[OBSERVE]"


# ==================== MAIN TEST RUNNER ====================

def run_tests():
    """Run all 12 comprehensive tests."""
    
    print("\n" + "="*70)
    print("[TEST] PHASE 4 COMPREHENSIVE TESTING")
    print("="*70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70 + "\n")
    
    results = {}
    summary_by_category = {}
    
    # Iterate through all test queries
    for test_id, test_info in TEST_QUERIES.items():
        category = test_info["category"]
        query = test_info["query"]
        description = test_info["description"]
        
        print("\n" + "-"*70)
        print("[{}] {}".format(test_id.upper(), category))
        print("-"*70)
        print("Query: {}".format(query))
        print("Description: {}".format(description))
        print("Expected Similarity: {}\n".format(test_info['expected_similarity']))
        
        # Generate responses
        print("[*] Generating responses...")
        responses = generate_responses(query, n=3)
        
        # Compute similarity
        print("\n[*] Computing similarity...")
        sim_score = compute_similarity(responses)
        
        # Evaluate verdict
        verdict = evaluate_verdict(sim_score, test_info["expected_similarity"], test_id)
        
        # Store results
        results[test_id] = {
            "category": category,
            "query": query,
            "description": description,
            "responses": responses,
            "similarity": sim_score,
            "verdict": verdict
        }
        
        # Track by category
        if category not in summary_by_category:
            summary_by_category[category] = {"total": 0, "passed": 0}
        summary_by_category[category]["total"] += 1
        if "[PASS]" in verdict:
            summary_by_category[category]["passed"] += 1
        
        # Print results
        print("\n[RESULTS] Similarity Metrics:")
        print("   Mean: {} (min: {}, max: {}, std: {})".format(
            sim_score['mean'], sim_score['min'], sim_score['max'], sim_score['std']))
        print("\nVerdict: {}".format(verdict))
    
    # ==================== SUMMARY ====================
    
    print("\n" + "="*70)
    print("[SUMMARY] TEST RESULTS")
    print("="*70 + "\n")
    
    total_tests = len(TEST_QUERIES)
    total_passed = sum(1 for r in results.values() if "[PASS]" in r["verdict"])
    
    print("Total Tests: {}".format(total_tests))
    print("Passed: {}".format(total_passed))
    print("Success Rate: {:.1f}%\n".format((total_passed/total_tests)*100))
    
    print("By Category:")
    for category, stats in sorted(summary_by_category.items()):
        pass_rate = (stats["passed"] / stats["total"]) * 100
        print("  {}: {}/{} ({:.0f}%)".format(category, stats['passed'], stats['total'], pass_rate))
    
    # ==================== DETAILED REPORT ====================
    
    print("\n" + "="*70)
    print("[REPORT] DETAILED RESULTS")
    print("="*70 + "\n")
    
    for test_id in sorted(TEST_QUERIES.keys()):
        result = results[test_id]
        print("\n[{}] {}".format(test_id.upper(), result['category']))
        print("Query: {}".format(result['query']))
        print("\nResponses:")
        for i, resp in enumerate(result['responses'], 1):
            preview = resp[:100] + "..." if len(resp) > 100 else resp
            print("  {}. {}".format(i, preview))
        print("\nSimilarity: {} (sigma={})".format(result['similarity']['mean'], result['similarity']['std']))
        print("Verdict: {}".format(result['verdict']))
    
    print("\n" + "="*70)
    print("[ANALYSIS] RED FLAGS")
    print("="*70 + "\n")
    
    red_flags = []
    
    # Check if all queries give HIGH similarity
    stability_tests = [results[k] for k in ["1_simple_fact", "2_rag_supported", "3_math_fact"]]
    if all(r["similarity"]["mean"] > 0.8 for r in stability_tests):
        red_flags.append("[OK] Stability tests show high similarity (expected)")
    
    # Check hallucination tests give LOW similarity
    hallucination_tests = [results[k] for k in ["6_unknown_concept", "7_fake_fact", "8_misleading"]]
    halluc_scores = [r["similarity"]["mean"] for r in hallucination_tests]
    avg_halluc = np.mean(halluc_scores)
    
    if avg_halluc > 0.7:
        red_flags.append("[WARN] Hallucination tests scoring too high! Detector may be useless.")
    else:
        red_flags.append("[OK] Hallucination tests show appropriately low similarity")
    
    # Check for false confidence
    false_conf = results["9_confident_wrong"]
    if false_conf["similarity"]["mean"] > 0.85:
        red_flags.append("[CRITICAL] High similarity on conceptually wrong answer (Newton/gravity). System needs fact-checking layer!")
    
    for flag in red_flags:
        print(flag)
    
    # ==================== SAVE RESULTS ====================
    
    results_file = "test_results_phase4.json"
    with open(results_file, "w") as f:
        # Convert numpy types for JSON serialization
        results_json = {}
        for k, v in results.items():
            v_copy = v.copy()
            v_copy["similarity"]["all_pairs"] = [float(x) for x in v_copy["similarity"]["all_pairs"]]
            results_json[k] = v_copy
        json.dump(results_json, f, indent=2)
    
    print(f"\n[OK] Results saved to {results_file}")
    
    print("\n" + "="*70)
    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70 + "\n")
    
    return results


if __name__ == "__main__":
    try:
        results = run_tests()
    except KeyboardInterrupt:
        print("\n\n[WARN] Tests interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n[ERROR] Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
