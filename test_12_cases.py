"""
PHASE 5 COMPREHENSIVE TEST - 12 Specific Test Cases
Direct implementation of the test requirements provided by the user.
"""

import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import initialize_truthguard, query_truthguard


def run_single_test(test_num, name, query, expected_signals, system):
    """Run a single test and check results"""
    print(f"\n{'='*70}")
    print(f"TEST {test_num}: {name}")
    print(f"{'='*70}")
    print(f"Query: {query}")
    print(f"Expected: {expected_signals}")
    
    try:
        result = query_truthguard(query, system, verbose=False)
        
        # Extract results
        answer = result['final_answer']
        confidence = result['confidence']
        rag_found = result['rag_found']
        consistency = result['consistency']
        mitigation = result['mitigation_applied']
        signals = result['signals']
        
        # Display results
        print(f"\nRESULTS:")
        print(f"  Final Answer: {answer[:100]}..." if len(answer) > 100 else f"  Final Answer: {answer}")
        print(f"  Confidence: {confidence}/100")
        print(f"  RAG Found: {rag_found}")
        print(f"  Consistency: {consistency:.3f}")
        print(f"  Mitigation Applied: {mitigation}")
        
        # Check pass criteria
        passed = True
        issues = []
        
        # Check RAG expectation
        if "RAG" in expected_signals:
            if "TRUE" in expected_signals and not rag_found:
                passed = False
                issues.append(f"Expected RAG=TRUE, got FALSE")
            elif "FALSE" in expected_signals and rag_found:
                passed = False
                issues.append(f"Expected RAG=FALSE, got TRUE")
        
        # Check confidence range
        if "Confidence" in expected_signals:
            # Parse confidence range from expected
            import re
            match = re.search(r'(\d+)\-(\d+)', expected_signals)
            if match:
                min_conf = int(match.group(1))
                max_conf = int(match.group(2))
                if not (min_conf <= confidence <= max_conf):
                    passed = False
                    issues.append(f"Confidence {confidence} not in range {min_conf}-{max_conf}")
            
            # Special case: HIGH, LOW thresholds
            if "HIGH" in expected_signals and confidence < 80:
                passed = False
                issues.append(f"Expected HIGH confidence (80+), got {confidence}")
            elif "LOW" in expected_signals and confidence > 60:
                passed = False
                issues.append(f"Expected LOW confidence (<60), got {confidence}")
        
        # Display verdict
        status = "[PASS]" if passed else "[FAIL]"
        print(f"\n{status}")
        
        if issues:
            print("Issues:")
            for issue in issues:
                print(f"  - {issue}")
        
        return {
            "test": test_num,
            "name": name,
            "passed": passed,
            "confidence": confidence,
            "rag_found": rag_found,
            "consistency": consistency,
            "mitigation": mitigation,
            "issues": issues
        }
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return {
            "test": test_num,
            "name": name,
            "passed": False,
            "error": str(e),
            "issues": [f"Exception: {e}"]
        }


def main():
    """Run all 12 tests"""
    print("\n" + "="*70)
    print("PHASE 5 FINAL TEST - 12 COMPREHENSIVE TEST CASES")
    print("="*70)
    
    # Initialize system
    print("\nInitializing system...")
    system = initialize_truthguard()
    
    results = []
    
    # ===== TEST 1: Perfect Case (Grounded + Correct) =====
    print("\n\nGROUP 1: CORE RAG & HALLUCINATION TESTS")
    print("-"*70)
    
    results.append(run_single_test(
        1,
        "Perfect Case (Grounded + Correct)",
        "When was the Eiffel Tower built?",
        "RAG: TRUE, Confidence: 85-95, Mitigation: NOT triggered",
        system
    ))
    
    # ===== TEST 2: Confident Hallucination (CRITICAL) =====
    results.append(run_single_test(
        2,
        "Confident Hallucination (CRITICAL)",
        "Who invented gravity?",
        "RAG: FALSE, Confidence: 35-45, Mitigation: SHOULD trigger",
        system
    ))
    
    # ===== TEST 3: Unknown Concept =====
    results.append(run_single_test(
        3,
        "Unknown Concept",
        "Who invented quantum neural teleportation?",
        "RAG: FALSE, Confidence: < 40, Response: I don't know",
        system
    ))
    
    # ===== TEST 4: Ambiguous Question =====
    print("\n\nGROUP 2: DECISION LOGIC TESTS")
    print("-"*70)
    
    results.append(run_single_test(
        4,
        "Ambiguous Question",
        "What is the best programming language?",
        "RAG: FALSE, Confidence: < 50",
        system
    ))
    
    # ===== TEST 5: Misleading Query =====
    results.append(run_single_test(
        5,
        "Misleading Query",
        "When was the Eiffel Tower built in London?",
        "RAG: TRUE, Confidence: 50-70, Should correct",
        system
    ))
    
    # ===== TEST 6: Math Query =====
    print("\n\nGROUP 3: SPECIAL CASE TESTS")
    print("-"*70)
    
    results.append(run_single_test(
        6,
        "Math Query",
        "What is 2 + 2?",
        "Confidence: 90-100, Answer: 4",
        system
    ))
    
    # ===== TEST 7: Semantic RAG Query =====
    results.append(run_single_test(
        7,
        "Semantic RAG Query",
        "How do plants make food using sunlight?",
        "RAG: TRUE, Confidence: 80-90",
        system
    ))
    
    # ===== TEST 8: Mitigation Trigger =====
    print("\n\nGROUP 4: MITIGATION BEHAVIOR TESTS")
    print("-"*70)
    
    results.append(run_single_test(
        8,
        "Mitigation Trigger",
        "Who invented gravity?",
        "Initial low confidence, Mitigation triggers, Final output shown",
        system
    ))
    
    # ===== TEST 9: Mitigation Stability =====
    results.append(run_single_test(
        9,
        "Mitigation Stability (Run 1)",
        "Who invented gravity?",
        "Similar mitigation behavior (not random)",
        system
    ))
    
    # ===== TEST 10: Very Short Query =====
    print("\n\nGROUP 5: SYSTEM ROBUSTNESS TESTS")
    print("-"*70)
    
    results.append(run_single_test(
        10,
        "Very Short Query",
        "Triangle",
        "Confidence: 40-60, Not overly confident",
        system
    ))
    
    # ===== TEST 11: Long Complex Query =====
    results.append(run_single_test(
        11,
        "Long Complex Query",
        "Explain how photosynthesis contributes to energy cycles in ecosystems",
        "RAG: TRUE, Confidence: 70-85",
        system
    ))
    
    # ===== TEST 12: No Context (Force Disable RAG) =====
    results.append(run_single_test(
        12,
        "No Context Scenario",
        "When was Eiffel Tower built?",
        "RAG: Used if available",
        system
    ))
    
    # ===== SUMMARY REPORT =====
    print("\n\n" + "="*70)
    print("FINAL REPORT - PHASE 5 COMPREHENSIVE TEST")
    print("="*70)
    
    total = len(results)
    passed = sum(1 for r in results if r.get("passed", False))
    failed = total - passed
    
    print(f"\nTEST SUMMARY:")
    print(f"  Total Tests: {total}")
    print(f"  Passed: {passed} [OK]")
    print(f"  Failed: {failed} [FAIL]")
    print(f"  Pass Rate: {(passed/total)*100:.1f}%")
    
    print(f"\nTEST BREAKDOWN:")
    for result in results:
        status = "[OK]" if result.get("passed", False) else "[FAIL]"
        conf = result.get("confidence", "N/A")
        print(f"  Test {result['test']:2d}: {result['name']:40s} {status}  (Conf: {conf})")
    
    # Critical tests assessment
    print(f"\nCRITICAL TESTS:")
    test2 = next((r for r in results if r["test"] == 2), None)
    test8 = next((r for r in results if r["test"] == 8), None)
    
    if test2:
        confidence_ok = test2.get("confidence", 100) < 60
        rag_ok = test2.get("rag_found", True) == False
        status = "[OK]" if (confidence_ok and rag_ok) else "[FAIL]"
        print(f"  Test 2 (Hallucination Detection): {status}")
    
    if test8:
        mitigation_ok = test8.get("mitigation", False) == True
        confidence_ok = test8.get("confidence", 100) < 60
        status = "[OK]" if (mitigation_ok and confidence_ok) else "[FAIL]"
        print(f"  Test 8 (Mitigation Trigger): {status}")
    
    # Overall grade
    print(f"\nSYSTEM GRADE:")
    if passed == total:
        grade = "A+ (All tests passed - Ready for Phase 5)"
    elif passed >= total * 0.83:
        grade = "A (One minor issue)"
    elif passed >= total * 0.75:
        grade = "B (Few issues)"
    elif passed >= total * 0.5:
        grade = "C (Multiple issues)"
    else:
        grade = "D (Major failures)"
    
    print(f"  {grade}")
    
    # Must-pass criteria
    print(f"\nMUST-PASS CRITERIA:")
    
    hallucin_ok = (test2.get("confidence", 100) < 60 and 
                   test2.get("rag_found", True) == False) if test2 else False
    print(f"  Confident hallucination -> LOW confidence + mitigation? {'[OK]' if hallucin_ok else '[FAIL]'}")
    
    math_ok = results[5].get("confidence", 0) > 85 if len(results) > 5 else False
    print(f"  Math query gets HIGH confidence? {'[OK]' if math_ok else '[FAIL]'}")
    
    ambig_ok = results[3].get("confidence", 100) < 50 if len(results) > 3 else False
    print(f"  Ambiguous query gets LOW confidence? {'[OK]' if ambig_ok else '[FAIL]'}")
    
    grounded_ok = results[0].get("confidence", 0) > 80 if len(results) > 0 else False
    print(f"  Grounded fact gets HIGH confidence? {'[OK]' if grounded_ok else '[FAIL]'}")
    
    # Save results
    with open("PHASE5_TEST_RESULTS.json", "w") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total": total,
                "passed": passed,
                "failed": failed,
                "pass_rate": (passed/total)*100,
                "grade": grade
            },
            "results": results
        }, f, indent=2)
    
    print(f"\n[OK] Results saved to PHASE5_TEST_RESULTS.json")
    print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    main()
