"""
Query classifier module for determining query type.
"""


# Keyword lists for different query types
MATH_KEYWORDS = {
    "solve", "calculate", "compute", "equation", "derivative", 
    "integral", "simplify", "factor", "expand", "solve for",
    "what is"
}

FACTUAL_KEYWORDS = {
    "who", "when", "where", "which", "what year", 
    "what date", "what time", "how many", "name"
}


def classify_query(query: str) -> str:
    """
    Classify a query into one of three types: math, factual, or general.
    
    Args:
        query: The user's input query
    
    Returns:
        One of: "math", "factual", or "general"
    """
    import re
    query_lower = query.lower().strip()
    
    # Special handling for "what is": only math if followed by numbers/operators
    if "what is" in query_lower:
        # Check if it contains obvious math operators or numbers
        if re.search(r'\d+\s*[+\-*/]\s*\d+|\d+\s*\^\s*\d+|\b(x|y|z)\b', query_lower):
            return "math"
        # If no math operators/variables, check other keywords
        for keyword in {"solve", "calculate", "compute", "equation", "derivative", 
                      "integral", "simplify", "factor", "expand", "solve for"}:
            if keyword in query_lower:
                return "math"
        # Check factual keywords
        for keyword in FACTUAL_KEYWORDS:
            if keyword in query_lower:
                return "factual"
        return "general"
    
    # Check for other math keywords
    for keyword in {"solve", "calculate", "compute", "equation", "derivative", 
                  "integral", "simplify", "factor", "expand", "solve for"}:
        if keyword in query_lower:
            return "math"
    
    # Check for factual keywords
    for keyword in FACTUAL_KEYWORDS:
        if keyword in query_lower:
            return "factual"
    
    # Default to general
    return "general"


if __name__ == "__main__":
    # Test the classifier with 5 test cases
    test_cases = [
        ("Solve 2x + 5 = 15", "math"),
        ("Calculate the derivative of x^2", "math"),
        ("When was the Eiffel Tower built?", "factual"),
        ("Who is the president of France?", "factual"),
        ("Tell me a joke", "general"),
    ]
    
    print("Testing classify_query()...\n")
    passed = 0
    failed = 0
    
    for query, expected in test_cases:
        result = classify_query(query)
        status = "✓ PASS" if result == expected else "✗ FAIL"
        print(f"{status}: '{query}' → {result} (expected {expected})")
        if result == expected:
            passed += 1
        else:
            failed += 1
    
    print(f"\nResults: {passed} passed, {failed} failed")
