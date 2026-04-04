"""
Self-Consistency Detector Module for Phase 5
Generates multiple responses and measures similarity to detect unreliable answers.
"""

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
from modules.llm import query_llm


# Consistency thresholds
HIGH = 0.85
MEDIUM = 0.70
LOW = 0.50


def check_consistency(query: str, n: int = 3, model=None) -> float:
    """
    Generate multiple responses to a query and measure their consistency.
    
    This implements self-consistency sampling: generate n independent responses
    to the same query, encode them, and measure mean pairwise cosine similarity.
    
    Args:
        query: The query to ask
        n: Number of times to generate response (default 3)
        model: Optional pre-loaded SentenceTransformer model
        
    Returns:
        Mean pairwise cosine similarity score (0-1)
        High score (>0.85) indicates consistent/reliable answers
        Low score (<0.70) suggests hallucination or uncertainty
    """
    if model is None:
        model = SentenceTransformer("all-MiniLM-L6-v2")
    
    # Step 1: Generate n responses
    responses = []
    for i in range(n):
        response = query_llm(query)
        # Filter out error messages
        if response and not response.startswith("Error:"):
            responses.append(response)
        else:
            print(f"  [Response {i+1}] skipped (error or empty)")
    
    # Step 2: Handle edge cases
    if len(responses) < 2:
        print("  Warning: Could not generate enough valid responses for consistency check")
        return 0.0
    
    if len(responses) == 1:
        return 1.0
    
    # Step 3: Encode all responses
    embeddings = model.encode(responses, convert_to_numpy=True)
    
    # Step 4: Compute pairwise cosine similarity
    similarities = []
    for i in range(len(embeddings)):
        for j in range(i + 1, len(embeddings)):
            sim = cosine_similarity([embeddings[i]], [embeddings[j]])[0][0]
            similarities.append(float(sim))
    
    # Step 5: Return mean similarity
    mean_sim = float(np.mean(similarities)) if similarities else 0.0
    return mean_sim


def classify_consistency(score: float) -> str:
    """
    Classify consistency score into a level.
    
    Args:
        score: Consistency score (0-1)
        
    Returns:
        One of: "HIGH" (>=0.85), "MEDIUM" (0.70-0.84), "LOW" (<0.70)
    """
    if score >= HIGH:
        return "HIGH"
    elif score >= MEDIUM:
        return "MEDIUM"
    else:
        return "LOW"


if __name__ == "__main__":
    # Test the self-consistency detector
    print("=" * 60)
    print("PHASE 5: Self-Consistency Detector Test")
    print("=" * 60)
    print()
    
    # Test Query 1: Factual question (expected high consistency)
    test_query_1 = "What is the capital of France?"
    print(f"Test Query 1 (Factual): {test_query_1}")
    print("Generating 3 responses and measuring consistency...")
    score_1 = check_consistency(test_query_1, n=3)
    level_1 = classify_consistency(score_1)
    print(f"✓ Consistency Score: {score_1:.4f}")
    print(f"✓ Consistency Level: {level_1}")
    print()
    
    # Test Query 2: Definition question
    test_query_2 = "What is photosynthesis?"
    print(f"Test Query 2 (Definition): {test_query_2}")
    print("Generating 3 responses and measuring consistency...")
    score_2 = check_consistency(test_query_2, n=3)
    level_2 = classify_consistency(score_2)
    print(f"✓ Consistency Score: {score_2:.4f}")
    print(f"✓ Consistency Level: {level_2}")
    print()
    
    # Test Query 3: Creative question (expected lower consistency)
    test_query_3 = "Write a short poem about the moon."
    print(f"Test Query 3 (Creative): {test_query_3}")
    print("Generating 3 responses and measuring consistency...")
    score_3 = check_consistency(test_query_3, n=3)
    level_3 = classify_consistency(score_3)
    print(f"✓ Consistency Score: {score_3:.4f}")
    print(f"✓ Consistency Level: {level_3}")
    print()
    
    # Summary
    print("=" * 60)
    print("Phase 5 Test Summary:")
    print(f"  Factual Question: {level_1} (score: {score_1:.4f})")
    print(f"  Definition Question: {level_2} (score: {score_2:.4f})")
    print(f"  Creative Question: {level_3} (score: {score_3:.4f})")
    print("=" * 60)

