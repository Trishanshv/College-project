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
        "what is", "calculate", "solve", "compute", "equals", "+", "-", "*", "/",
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
    
    # SIGNAL 1: EVASION DETECTION (CRITICAL - HIGH WEIGHT)
    # If LLM says "I don't know", it's uncertain regardless of other signals
    if detect_evasion(answer):
        penalty = 45  # Major penalty for evasion
        score -= penalty
        breakdown["evasion_detected"] = -penalty
    
    # SIGNAL 2: Response consistency (lower weight - can be hallucinations agreeing)
    if consistency_score < 0.60:
        penalty = 25
        score -= penalty
        breakdown["consistency_low"] = -penalty
    elif consistency_score < 0.75:
        penalty = 15
        score -= penalty
        breakdown["consistency_moderate"] = -penalty
    else:
        breakdown["consistency_high"] = 0
    
    # SIGNAL 3: RAG match quality (CRITICAL - different thresholds)
    # FIX 1: Skip RAG penalty for math queries - math doesn't need RAG
    if is_math:
        # Math queries are valid regardless of RAG match
        if rag_found and rag_similarity >= 0.50:
            bonus = 5  # Small bonus if RAG helps
            score = min(100, score + bonus)
            breakdown["math_with_rag"] = bonus
        else:
            breakdown["math_no_rag"] = 0  # No penalty for math without RAG
    else:
        # Non-math queries: penalize lack of RAG grounding
        if not rag_found or rag_similarity < 0.20:
            # No relevant context found OR similarity too low
            penalty = 40
            score -= penalty
            breakdown["rag_not_found"] = -penalty
        elif rag_similarity < 0.50:
            # Weak match - apply moderate penalty
            penalty = 25
            score -= penalty
            breakdown["rag_weak_match"] = -penalty
        elif rag_similarity < 0.65:  # FIX 4: Changed from 0.7 to 0.65
            # Moderate match - apply small penalty
            penalty = 10
            score -= penalty
            breakdown["rag_moderate_match"] = -penalty
        elif rag_similarity >= 0.65:
            # Strong match - bonus
            bonus = 10
            score = min(100, score + bonus)
            breakdown["rag_found_high_sim"] = bonus
    
    # SIGNAL 4: Math validation (if applicable)
    if math_passed is not None:
        if math_passed:
            bonus = 15
            score = min(100, score + bonus)
            breakdown["math_valid"] = bonus
        else:
            penalty = 50
            score -= penalty
            breakdown["math_invalid"] = -penalty
    
    # FIX 2: Ambiguity Detection - subjective questions get reduced confidence
    if is_ambiguous:
        penalty = 20  # Reduce confidence for opinion-based questions
        score -= penalty
        breakdown["ambiguous_query"] = -penalty
    
    # FIX 3: Short Query Penalty - vague single-word queries are unreliable
    if is_short:
        penalty = 20  # Reduce confidence for very short queries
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
            if adjustment != 0:
                print(f"    {signal}: {adjustment:+d}")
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
