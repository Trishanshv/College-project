"""
TruthGuard-Lite: Main CLI Entry Point (Phase 9)
Complete pipeline orchestration for hallucination detection and mitigation.
"""

import os
import sys

# Add modules to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.llm import query_llm
from modules.rag import load_documents, build_index, retrieve, build_prompt, compute_context_similarity
from modules.classifier import classify_query
from modules.confidence import calculate_confidence
from modules.math_validator import validate_math
from modules.mitigation import apply_mitigation
from sentence_transformers import SentenceTransformer


def initialize_truthguard():
    """Initialize TruthGuard system with RAG index and models"""
    print("\n" + "="*70)
    print("TRUTHGUARD-LITE INITIALIZATION")
    print("="*70)
    
    # Load documents
    doc_folder = os.path.join(os.path.dirname(__file__), "data", "documents")
    documents = load_documents(doc_folder)
    print(f"[OK] Loaded {len(documents)} documents")
    
    # Build index
    index, docs, rag_model = build_index(documents)
    print(f"[OK] Built FAISS index")
    
    # Load embedding model
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    print(f"[OK] Loaded embedding model")
    
    return {
        "index": index,
        "documents": docs,
        "rag_model": rag_model,
        "embedding_model": embedding_model
    }


def query_truthguard(question: str, system: dict, verbose: bool = False) -> dict:
    """
    Query TruthGuard with complete pipeline.
    
    Pipeline:
    1. Classify query (math/factual/general)
    2. Retrieve RAG context
    3. Build prompt
    4. Query LLM
    5. Measure consistency
    6. Validate math (if applicable)
    7. Calculate confidence
    8. Apply mitigation if needed
    9. Return final answer with signals
    
    Args:
        question: User's query
        system: TruthGuard system dict from initialize_truthguard()
        verbose: Print detailed breakdown
        
    Returns:
        Dict with answer, confidence, signals, and metadata
    """
    
    # Extract components
    index = system["index"]
    documents = system["documents"]
    rag_model = system["rag_model"]
    embedding_model = system["embedding_model"]
    
    if verbose:
        print(f"\nQuery: {question}")
        print("-" * 70)
    
    # ===== STEP 1: CLASSIFY QUERY =====
    category = classify_query(question)
    if verbose:
        print(f"[1] Query Classification: {category}")
    
    # ===== STEP 2: RETRIEVE RAG CONTEXT =====
    retrieved = retrieve(question, index, documents, top_k=3, model=rag_model)
    
    # Check if retrieved documents are actually relevant
    if retrieved:
        rag_similarity = compute_context_similarity(question, retrieved, rag_model)
        # Accept RAG results if similarity is above threshold
        # Lower threshold (0.20) for better recall on grounded facts
        rag_found = rag_similarity > 0.20
        if not rag_found:
            retrieved = []  # Discard low-quality results
    else:
        rag_found = False
        rag_similarity = 0.0

    
    if verbose:
        print(f"[2] RAG Retrieval: Found={rag_found}, Similarity={rag_similarity:.3f}")
    
    # ===== STEP 3: BUILD PROMPT =====
    if rag_found:
        prompt = build_prompt(question, retrieved)
    else:
        prompt = f"Answer this question: {question}"
    
    # ===== STEP 4: QUERY LLM =====
    answer = query_llm(prompt, temperature=0.7)
    if verbose:
        print(f"[3] LLM Response: {answer[:100]}..." if len(answer) > 100 else f"[3] LLM Response: {answer}")
    
    # ===== STEP 5: MEASURE CONSISTENCY =====
    consistency_scores = []
    for _ in range(3):
        alt_answer = query_llm(prompt, temperature=0.7)
        emb1 = embedding_model.encode(answer, convert_to_numpy=True)
        emb2 = embedding_model.encode(alt_answer, convert_to_numpy=True)
        from sklearn.metrics.pairwise import cosine_similarity
        sim = float(cosine_similarity([emb1], [emb2])[0][0])
        consistency_scores.append(sim)
    
    consistency_score = sum(consistency_scores) / len(consistency_scores) if consistency_scores else 0.0
    if verbose:
        print(f"[4] Consistency: {consistency_score:.3f}")
    
    # ===== STEP 6: VALIDATE MATH (if applicable) =====
    math_passed = None
    if category == "math":
        math_passed = validate_math(question, answer)
        if verbose:
            print(f"[5] Math Validation: {math_passed}")
    else:
        if verbose:
            print(f"[5] Math Validation: Skipped (not math query)")
    
    # ===== STEP 7: CALCULATE CONFIDENCE =====
    confidence = calculate_confidence(
        consistency_score=consistency_score,
        rag_found=rag_found,
        rag_similarity=rag_similarity,
        math_passed=math_passed,
        answer=answer,
        query=question,
        verbose=verbose
    )
    
    # ===== STEP 8: APPLY MITIGATION =====
    original_answer = answer
    final_answer, mitigation_applied = apply_mitigation(
        confidence=confidence,
        original_answer=answer,
        query=question,
        context=retrieved,
        verbose=verbose
    )
    
    if verbose:
        print(f"[6] Mitigation Applied: {mitigation_applied}")
        if mitigation_applied:
            print(f"    New Answer: {final_answer[:100]}..." if len(final_answer) > 100 else f"    New Answer: {final_answer}")
    
    # ===== STEP 9: RETURN RESULT =====
    return {
        "question": question,
        "original_answer": original_answer,
        "final_answer": final_answer,
        "confidence": confidence,
        "category": category,
        "rag_found": rag_found,
        "rag_similarity": round(rag_similarity, 3),
        "consistency": round(consistency_score, 3),
        "math_validated": math_passed,
        "mitigation_applied": mitigation_applied,
        "signals": {
            "hallucination_risk": confidence < 60,
            "low_consistency": consistency_score < 0.7,
            "no_rag_match": not rag_found,
            "math_failed": math_passed is False
        }
    }


def main():
    """Interactive CLI for TruthGuard"""
    
    print("\n" + "="*70)
    print("  TRUTHGUARD-LITE: Hallucination Detection & Mitigation System")
    print("="*70)
    
    # Initialize
    system = initialize_truthguard()
    
    print("\n[Ready] Type 'exit' to quit, 'verbose' to toggle verbose mode\n")
    
    verbose = False
    
    while True:
        try:
            question = input("\nYour question: ").strip()
            
            if question.lower() == "exit":
                print("\nGoodbye!")
                break
            
            if question.lower() == "verbose":
                verbose = not verbose
                print(f"Verbose mode: {'ON' if verbose else 'OFF'}")
                continue
            
            if not question:
                continue
            
            # Query system
            result = query_truthguard(question, system, verbose=verbose)
            
            # Display result
            print("\n" + "="*70)
            print("RESULT:")
            print("="*70)
            print(f"\nFinal Answer:")
            print(f"  {result['final_answer']}\n")
            print(f"Confidence: {result['confidence']}/100")
            print(f"Query Type: {result['category']}")
            print(f"RAG Match: {result['rag_found']} (similarity: {result['rag_similarity']})")
            print(f"Consistency: {result['consistency']}")
            
            if result['signals']['hallucination_risk']:
                print("\n[WARNING] Hallucination risk detected!")
            if result['mitigation_applied']:
                print("[INFO] Answer was regenerated due to low confidence")
            
            if result['math_validated'] is not None:
                status = "Valid" if result['math_validated'] else "Invalid"
                print(f"Math Validation: {status}")
            
            # Show all signals
            if verbose:
                print("\nSignals:")
                for signal, triggered in result['signals'].items():
                    status = "YES" if triggered else "NO"
                    print(f"  {signal}: {status}")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    # Check for command-line arguments
    if len(sys.argv) > 1:
        # Single query mode
        question = " ".join(sys.argv[1:])
        system = initialize_truthguard()
        result = query_truthguard(question, system, verbose=True)
        
        print("\n" + "="*70)
        print("FINAL ANSWER:")
        print("="*70)
        print(f"\n{result['final_answer']}\n")
        print(f"Confidence: {result['confidence']}/100")
        if result['mitigation_applied']:
            print("[INFO] Answer was regenerated due to low confidence")
    else:
        # Interactive mode
        main()
