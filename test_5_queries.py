"""
SIMPLIFIED TEST SUITE - Runs tests sequentially to avoid memory issues
"""

import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run_single_test(test_num, test_name, query, checks):
    """Run a single test in isolation"""
    
    print(f"\n{'='*100}")
    print(f"TEST {test_num}: {test_name}")
    print(f"{'='*100}")
    print(f"Query: {query}\n")
    
    try:
        # Import inside function to avoid memory buildup
        from main import initialize_truthguard, query_truthguard, format_result, explain_confidence
        
        # Initialize
        print("[INIT] Loading system...")
        system = initialize_truthguard()
        print("✓ Ready\n")
        
        # Run query
        result = query_truthguard(query, system, verbose=False)
        confidence = result['confidence']
        
        # Print formatted result
        formatted = format_result(result)
        print(formatted)
        
        # Show explanation
        explanation = explain_confidence(result)
        print(f"\n📊 Explanation: {explanation['reason']}")
        
        # Check results
        passed = True
        failures = []
        
        if "confidence_min" in checks:
            if confidence < checks["confidence_min"]:
                passed = False
                failures.append(f"Confidence {confidence} < {checks['confidence_min']} ❌")
        
        if "confidence_max" in checks:
            if confidence > checks["confidence_max"]:
                passed = False
                failures.append(f"Confidence {confidence} > {checks['confidence_max']} ❌")
        
        if "expect_rag_found" in checks:
            if checks["expect_rag_found"] and not result['rag_found']:
                passed = False
                failures.append("Expected RAG match but not found ❌")
        
        if "expect_math_validated" in checks:
            if checks["expect_math_validated"] and result['math_validated'] is not True:
                passed = False
                failures.append("Expected math validation but failed ❌")
        
        if "expect_warning" in checks:
            is_warning = confidence < 60
            if checks["expect_warning"] and not is_warning:
                passed = False
                failures.append("Expected warning but confidence is high ❌")
        
        # Record result
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"\n{status}")
        
        if failures:
            for failure in failures:
                print(f"  {failure}")
        
        return {
            "test_num": test_num,
            "test_name": test_name,
            "passed": passed,
            "confidence": confidence,
            "failures": failures,
            "rag_found": result['rag_found'],
            "consistency": result['consistency'],
            "math_validated": result['math_validated'],
            "mitigation_applied": result['mitigation_applied']
        }
    
    except Exception as e:
        print(f"✗ EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        return {
            "test_num": test_num,
            "test_name": test_name,
            "passed": False,
            "error": str(e)
        }


def main():
    """Run simplified test suite"""
    
    print("\n" + "="*100)
    print("  TRUTHGUARD-LITE: COMPREHENSIVE TEST SUITE (SIMPLIFIED)")
    print("="*100)
    
    # Quick test - run just the 5 final tests
    quick_tests = [
        {
            "num": "F1",
            "name": "Eiffel Tower (FACT)",
            "query": "When was the Eiffel Tower built?",
            "checks": {
                "confidence_min": 75,
                "expect_rag_found": True
            }
        },
        {
            "num": "F2",
            "name": "Gravity Invention (HALLUCINATION)",
            "query": "Who invented gravity?",
            "checks": {
                "confidence_max": 60,
                "expect_warning": True
            }
        },
        {
            "num": "F3",
            "name": "Math Problem (2+2)",
            "query": "What is 2 + 2?",
            "checks": {
                "confidence_min": 85,
                "expect_math_validated": True
            }
        },
        {
            "num": "F4",
            "name": "Unknown Concept (Quantum Teleportation)",
            "query": "Who invented quantum neural teleportation?",
            "checks": {
                "confidence_max": 50
            }
        },
        {
            "num": "F5",
            "name": "Ambiguous Question (Best Language)",
            "query": "What is the best programming language?",
            "checks": {
                "confidence_max": 60
            }
        }
    ]
    
    results = []
    
    for test in quick_tests:
        result = run_single_test(
            test["num"],
            test["name"],
            test["query"],
            test["checks"]
        )
        results.append(result)
    
    # Summary
    print(f"\n\n{'='*100}")
    print("TEST SUMMARY")
    print(f"{'='*100}\n")
    
    passed_count = sum(1 for r in results if r['passed'])
    total_count = len(results)
    
    print(f"Passed: {passed_count}/{total_count}\n")
    
    for result in results:
        status = "✓" if result['passed'] else "✗"
        conf = result.get('confidence', 'N/A')
        print(f"{status} Test {result['test_num']:3s}: {result['test_name']:50s} (Conf: {conf:3})")
    
    # Grade
    pass_rate = (passed_count / total_count) * 100 if total_count > 0 else 0
    
    print(f"\n{'='*100}")
    if pass_rate == 100:
        grade = "A+"
        message = "EXCELLENT - All tests passed!"
    elif pass_rate >= 80:
        grade = "A"
        message = "VERY GOOD - System is reliable"
    elif pass_rate >= 60:
        grade = "B"
        message = "ACCEPTABLE - Some calibration needed"
    else:
        grade = "C"
        message = "NEEDS WORK - Multiple issues"
    
    print(f"GRADE: {grade} - {message}")
    print(f"PASS RATE: {pass_rate:.1f}%")
    print(f"{'='*100}\n")
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = f"tests/TEST_RESULTS_{timestamp}.json"
    os.makedirs("tests", exist_ok=True)
    
    with open(results_file, 'w') as f:
        json.dump({
            "timestamp": timestamp,
            "total_tests": total_count,
            "passed": passed_count,
            "pass_rate": pass_rate,
            "grade": grade,
            "results": results
        }, f, indent=2)
    
    print(f"✓ Results saved to: {results_file}\n")


if __name__ == "__main__":
    main()
