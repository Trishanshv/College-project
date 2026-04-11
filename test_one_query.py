"""
QUICK TEST - Run one test at a time to minimize memory
Usage: python test_one_query.py "Your question here"
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    from main import initialize_truthguard, query_truthguard, format_result, explain_confidence
    
    print("\n" + "="*100)
    print("  TRUTHGUARD-LITE: QUICK TEST")
    print("="*100)
    
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        query = input("\nEnter your question: ").strip()
    
    if not query:
        print("No query provided.")
        return
    
    print("\n[INIT] Initializing system...")
    try:
        system = initialize_truthguard()
        print("✓ System ready\n")
    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print(f"[QUERY] Processing: {query}\n")
    
    try:
        result = query_truthguard(query, system, verbose=False)
        
        # Display formatted result
        formatted = format_result(result)
        print(formatted)
        
        # Display explanation
        explanation = explain_confidence(result)
        print(f"\n{'-'*100}")
        print("📊 CONFIDENCE EXPLANATION:")
        print(f"  Consistency: {explanation['consistency']}")
        print(f"  RAG Evidence: {explanation['rag']}")
        print(f"  Math Validation: {explanation['math']}")
        print(f"  Overall Reason: {explanation['reason']}")
        print(f"{'-'*100}\n")
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
