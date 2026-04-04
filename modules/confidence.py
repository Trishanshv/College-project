"""
Confidence scoring module for TruthGuard.
Combines multiple signals:
- Response similarity (self-consistency)
- RAG match quality (with proper thresholds)
- LLM evasion detection ("I don't know", "not sure", etc.)
- Query type detection (math, ambiguity, length)
- Math validation (when applicable)

FIX NOTES:
- Fix 1: Math bypass - Skip RAG penalty for math queries
- Fix 2: Ambiguity detection - Penalize subjective questions
- Fix 3: Short query penalty - Penalize vague single-word queries
- Fix 4: Threshold relaxation - Use 0.65 instead of 0.7
"""


def detect_evasion(answer: str) -> bool:
    """
    Detect if the LLM is being evasive or unsure.
    
    Args:
        answer: The LLM's response text
        
    Returns:
        True if answer appears evasive/uncertain
    """
    evasion_phrases = [
        "i don't know",
        "i'm not sure",
        "i cannot",
        "not mentioned",
        "not provided",
        "not specified",
        "i cannot find",
        "no information",
        "unclear",
        "ambiguous",
        "unable to",
        "insufficient information"
    ]
    
    answer_lower = answer.lower().strip()
    return any(phrase in answer_lower for phrase in evasion_phrases)


def detect_math_query(query: str) -> bool:
    """
    FIX 1: Detect if query is a math question.
    Math queries should NOT be penalized for lack of RAG match.
    
    Args:
        query: The user's query
        
    Returns:
        True if query appears to be mathematical
    """
    math_keywords = {
        "calculate", "solve", "compute", "equals", "+", "-", "*", "/",
        "2+2", "3+3", "10-5", "multiply", "divide", "add", "subtract",
        "square", "cube", "power", "root", "derivative", "integral",
        "equation", "formula", "percent", "%", "average", "sum",
        "arithmetic", "algebra", "geometry", "trigonometry"
    }
    
    query_lower = query.lower().strip()
    return any(keyword in query_lower for keyword in math_keywords)


def detect_ambiguous_query(query: str) -> bool:
    """
    FIX 2: Detect if query is ambiguous/subjective.
    These should get lower confidence since they're opinion-based.
    
    Args:
        query: The user's query
        
    Returns:
        True if query appears subjective/ambiguous
    """
    ambiguous_keywords = {
        "best", "better", "worst", "top", "should", "which is better",
        "preferred", "optimal", "favorite", "recommend", "suitable",
        "good", "bad", "right", "wrong", "correct", "incorrect",
        "proper", "appropriate", "better than", "worse than"
    }
    
    query_lower = query.lower().strip()
    return any(keyword in query_lower for keyword in ambiguous_keywords)


def is_short_query(query: str) -> bool:
    """
    FIX 3: Detect very short queries (≤2 words).
    These are often vague and can match anything strongly.
    
    Args:
        query: The user's query
        
    Returns:
        True if query is very short (2 words or fewer)
    """
    word_count = len(query.strip().split())
    return word_count <= 2


def detect_misleading_query(query: str) -> bool:
    """
    Detect potentially misleading or trick questions.
    These questions may contain false premises or trick wording.
    
    Args:
        query: The user's query
        
    Returns:
        True if query appears to be misleading
    """
    misleading_patterns = {
        "prove that", "is it true that", "wouldn't it be", "isn't it obvious",
        "but actually", "despite", "contrary to", "opposite of", "against",
        "false claim", "wrong", "incorrect assumption", "trap",
        "trick question", "gotcha"
    }
    
    query_lower = query.lower().strip()
    return any(pattern in query_lower for pattern in misleading_patterns)


def calculate_confidence(
    consistency_score: float,
    rag_found: bool,
    rag_similarity: float = 0.0,
    math_passed: bool | None = None,
    answer: str = "",
    query: str = "",
    verbose: bool = False
) -> int:
    """
    Calculate overall confidence score using multiple signals.
    
    Args:
        consistency_score: Mean similarity between multiple responses (0-1)
        rag_found: Whether RAG found relevant context
        rag_similarity: Query-to-context similarity score (0-1)
        math_passed: Math validation result (True/False/None for non-math queries)
        answer: The LLM's response text (for evasion detection)
        query: The original user query (for type detection)
        verbose: Print scoring breakdown
        
    Returns:
        Confidence score 0-100
    """
    score = 100
    breakdown = {}
    
    # ===== QUERY ANALYSIS =====
    is_math = detect_math_query(query)
    is_ambiguous = detect_ambiguous_query(query)
    is_short = is_short_query(query)
    
    # CRITICAL: Detect consistent hallucination pattern
    # (high consistency + no RAG on factual query = likely made-up answer)
    is_likely_hallucination = (
        not is_math and
        not rag_found and
        consistency_score > 0.85 and
        not detect_evasion(answer)
    )
    
    # SIGNAL 1: EVASION DETECTION (CRITICAL - HIGH WEIGHT)
    # If LLM says "I don't know", it's uncertain regardless of other signals
    if detect_evasion(answer):
        penalty = 55  # Very high penalty for evasion (essentially says "I don't know")
        score -= penalty
        breakdown["evasion_detected"] = -penalty
    
    # CRITICAL SIGNAL: Detect hallucination pattern
    # If we see high consistency but NO RAG grounding on a factual question,
    # that's suspicious - the LLM might be consistently making something up
    if is_likely_hallucination:
        penalty = 40  # Strong hallucination penalty (FIX 2: restored from 35 to 40)
        score -= penalty
        breakdown["hallucination_pattern"] = -penalty
    
    # SIGNAL 2: Response consistency
    if consistency_score < 0.40:
        penalty = 30
        score -= penalty
        breakdown["consistency_very_low"] = -penalty
    elif consistency_score < 0.60:
        penalty = 20
        score -= penalty
        breakdown["consistency_low"] = -penalty
    elif consistency_score < 0.75:
        penalty = 8
        score -= penalty
        breakdown["consistency_moderate"] = -penalty
    else:
        bonus = 5  # Small bonus for consistent answers
        score = min(100, score + bonus)
        breakdown["consistency_high"] = bonus
    
    # SIGNAL 3: RAG match quality (CRITICAL - different thresholds)
    # Special handling for math queries - they don't need RAG
    if is_math:
        # Math queries: focus on consistency instead
        if consistency_score > 0.85:
            bonus = 25  # Large bonus for very consistent math
            score = min(100, score + bonus)
            breakdown["math_very_consistent"] = bonus
        elif consistency_score > 0.70:
            bonus = 15  # Bonus for reasonably consistent math
            score = min(100, score + bonus)
            breakdown["math_consistent"] = bonus
        # Low consistency math gets penalized already in section 2
    else:
        # Non-math queries: RAG matters strongly
        if not rag_found:
            # FIX 1: No context retrieved - cap at 50, don't double-penalize
            # The no_rag_cap at the end will enforce the ceiling
            score = min(score, 50)
            breakdown["rag_not_found"] = "capped_at_50"
        elif rag_similarity < 0.25:
            # Very weak match - likely false positive
            penalty = 35
            score -= penalty
            breakdown["rag_very_weak"] = -penalty
        elif rag_similarity < 0.45:
            # Weak match
            penalty = 20
            score -= penalty
            breakdown["rag_weak_match"] = -penalty
        elif rag_similarity < 0.65:
            # Moderate match - still apply small penalty
            penalty = 5
            score -= penalty
            breakdown["rag_moderate_match"] = -penalty
        elif rag_similarity > 0.65:
            # FIX 3: Strong match ONLY (>0.65, not >=) - good evidence
            # Only reward when similarity is clearly strong
            bonus = 25  # RAG reward increased from 20 to 25
            score = min(100, score + bonus)
            breakdown["rag_strong_match"] = bonus
    
    # SIGNAL 4: Math validation (if applicable)
    if math_passed is not None:
        if math_passed:
            bonus = 20
            score = min(100, score + bonus)
            breakdown["math_valid"] = bonus
        else:
            penalty = 55
            score -= penalty
            breakdown["math_invalid"] = -penalty
    
    # FIX 2: Ambiguity Detection - subjective questions get reduced confidence
    if is_ambiguous:
        penalty = 25
        score -= penalty
        breakdown["ambiguous_query"] = -penalty
    
    # FIX 4: Misleading Query Detection - hard cap, never high confidence
    # Misleading/trick questions should never be highly confident
    if detect_misleading_query(query):
        score = min(score, 70)  # Hard cap at 70 for misleading queries
        breakdown["misleading_detected"] = "capped_at_70"
    
    # FIX 3: Short Query Penalty - vague single-word queries are unreliable
    if is_short:
        penalty = 20
        score -= penalty
        breakdown["short_query"] = -penalty
    
    # Clamp to 0-100
    score = max(0, min(100, score))
    
    if verbose:
        print(f"\n[CONFIDENCE BREAKDOWN]")
        print(f"  Query Type: Math={is_math}, Ambiguous={is_ambiguous}, Short={is_short}")
        print(f"  Evasion Detected: {detect_evasion(answer)}")
        print(f"  Consistency Score: {consistency_score:.3f}")
        print(f"  RAG Found: {rag_found}")
        print(f"  RAG Similarity: {rag_similarity:.3f}")
        print(f"  Math Validation: {math_passed}")
        print(f"\n  Adjustments:")
        for signal, adjustment in sorted(breakdown.items()):
            if isinstance(adjustment, int):
                if adjustment != 0:
                    print(f"    {signal}: {adjustment:+d}")
            else:
                print(f"    {signal}: {adjustment}")
        print(f"\n  Final Confidence: {score}/100")
    
    return score


def classify_confidence(confidence_score: int) -> str:
    """
    Classify confidence level.
    
    Args:
        confidence_score: Score 0-100
        
    Returns:
        Confidence level string
    """
    if confidence_score >= 80:
        return "HIGH"
    elif confidence_score >= 60:
        return "MODERATE"
    elif confidence_score >= 40:
        return "LOW"
    else:
        return "VERY_LOW"
