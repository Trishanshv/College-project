"""
Mitigation Module for Phase 8
Regenerates answers when confidence is below the threshold.
"""

from modules.llm import query_llm

# Confidence threshold for triggering mitigation
CONFIDENCE_THRESHOLD = 60


def mitigate(query: str, original_answer: str, context: list[str]) -> str:
    """
    Regenerate an answer when confidence is low.
    Uses a correction prompt to encourage better grounding in provided context.
    
    Args:
        query: The original user query
        original_answer: The LLM's original answer
        context: Retrieved context documents
        
    Returns:
        The new, hopefully better answer
    """
    
    if not context:
        # No context to work with, provide minimal correction
        correction_prompt = f"""You made an error in your previous response. 
        
Original question: {query}
Your previous answer: {original_answer}

Please reconsider this question carefully. If you're not sure about the answer, say "I don't know" instead.

Question: {query}"""
    else:
        # Use context to help correct the answer
        joined_context = "\n\n".join(context)
        correction_prompt = f"""Verify your previous answer carefully and correct any mistakes using the provided context.

Context:
{joined_context}

Original question: {query}
Your previous answer: {original_answer}

Using ONLY the context provided above, please provide a corrected answer. 
If the context does not support your answer, say "I don't know" or correct your response based on the context.

Question: {query}"""
    
    # Query LLM with correction prompt
    corrected_answer = query_llm(correction_prompt, temperature=0.5)
    
    return corrected_answer


def should_mitigate(confidence: int) -> bool:
    """
    Determine if an answer should be mitigated based on confidence.
    
    Args:
        confidence: Confidence score (0-100)
        
    Returns:
        True if confidence is below threshold and mitigation should be triggered
    """
    return confidence < CONFIDENCE_THRESHOLD


def apply_mitigation(confidence: int, original_answer: str, query: str, 
                    context: list[str], verbose: bool = False) -> tuple:
    """
    Apply mitigation if needed, return the final answer.
    
    Args:
        confidence: Confidence score (0-100)
        original_answer: The original LLM answer
        query: The user query
        context: Retrieved context
        verbose: Whether to print mitigation steps
        
    Returns:
        Tuple of (final_answer, was_mitigated)
    """
    
    if should_mitigate(confidence):
        if verbose:
            print(f"\n[MITIGATION] Low confidence ({confidence}/100), regenerating answer...")
        
        new_answer = mitigate(query, original_answer, context)
        return new_answer, True
    else:
        return original_answer, False
