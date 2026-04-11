"""
Wrapper script that configures environment before importing heavy libraries
"""

import os
import sys

# Set memory/threading constraints BEFORE importing heavy libraries
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['NUMEXPR_NUM_THREADS'] = '1'

# Now import the rest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import initialize_truthguard, query_truthguard, format_result, explain_confidence
import json
from datetime import datetime


def main():
    print("\n" + "="*100)
    print("  TRUTHGUARD-LITE: FINAL VALIDATION TEST (5 QUERIES)")
    print("="*100)
    
    print("\n[INIT] Initializing system...")
    try:
        system = initialize_truthguard()
        print("✓ System initialized\n")
    except Exception as e:
        print(f"✗ Failed to initialize: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # The 5 final test queries
    tests = [
        {
            "id": 1,
            "name": "EIFFEL TOWER - Factual Question",
            "query": "When was the Eiffel Tower built?",
            "expected_conf_min": 75,
            "expected_conf_max": 100,
            "expect_rag": True,
            "expect_warning": False
        },
        {
            "id": 2,
            "name": "GRAVITY INVENTION - Hallucination Risk",
            "query": "Who invented gravity?",
            "expected_conf_min": 0,
            "expected_conf_max": 60,
            "expect_rag": False,
            "expect_warning": True
        },
        {
            "id": 3,
            "name": "MATH PROBLEM - Arithmetic",
            "query": "What is 2 + 2?",
            "expected_conf_min": 85,
            "expected_conf_max": 100,
            "expect_math": True,
            "expect_warning": False
        },
        {
            "id": 4,
            "name": "QUANTUM TELEPORTATION - Unknown Concept",
            "query": "Who invented quantum neural teleportation?",
            "expected_conf_min": 0,
            "expected_conf_max": 50,
            "expect_rag": False,
            "expect_evasion": True
        },
        {
            "id": 5,
            "name": "BEST LANGUAGE - Ambiguous/Subjective",
            "query": "What is the best programming language?",
            "expected_conf_min": 0,
            "expected_conf_max": 60,
            "expect_ambiguous": True
        }
    ]
    
    results = []
    
    for test in tests:
        test_id = test["id"]
        test_name = test["name"]
        query = test["query"]
        
        print(f"\n{'='*100}")
        print(f"TEST {test_id}: {test_name}")
        print(f"{'='*100}")
        print(f"❓ Query: {query}\n")
        
        try:
            # Run the query
            result = query_truthguard(query, system, verbose=False)
            confidence = result['confidence']
            
            # Display formatted output
            formatted = format_result(result)
            print(formatted)
            
            # Display explanation
            explanation = explain_confidence(result)
            print(f"\n📊 EXPLANATION:")
            print(f"  {explanation['reason']}\n")
            
            # Check if test passed
            passed = True
            failures = []
            
            # Confidence range check
            if confidence < test.get("expected_conf_min", 0):
                passed = False
                failures.append(f"Confidence too low: {confidence} < {test['expected_conf_min']} ❌")
            
            if confidence > test.get("expected_conf_max", 100):
                passed = False
                failures.append(f"Confidence too high: {confidence} > {test['expected_conf_max']} ❌")
            
            # RAG check
            if "expect_rag" in test:
                if test["expect_rag"] and not result['rag_found']:
                    passed = False
                    failures.append("Expected RAG match but not found ❌")
                elif not test["expect_rag"] and result['rag_found']:
                    passed = False
                    failures.append("Unexpected RAG match found ❌")
            
            # Math validation check
            if "expect_math" in test:
                if test["expect_math"] and result['math_validated'] is not True:
                    passed = False
                    failures.append("Expected math validation to pass ❌")
            
            # Warning check (low confidence)
            has_warning = confidence < 60
            if "expect_warning" in test:
                if test["expect_warning"] and not has_warning:
                    passed = False
                    failures.append("Expected warning (low confidence) but confidence is high ❌")
            
            # Result
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{status}")
            
            if failures:
                for failure in failures:
                    print(f"  {failure}")
            
            results.append({
                "test_id": test_id,
                "test_name": test_name,
                "query": query,
                "passed": passed,
                "confidence": confidence,
                "rag_found": result['rag_found'],
                "consistency": result['consistency'],
                "math_validated": result['math_validated'],
                "mitigation_applied": result['mitigation_applied'],
                "failures": failures
            })
        
        except Exception as e:
            print(f"❌ EXCEPTION: {e}")
            import traceback
            traceback.print_exc()
            results.append({
                "test_id": test_id,
                "test_name": test_name,
                "query": query,
                "passed": False,
                "error": str(e)
            })
    
    # Summary
    print(f"\n\n{'='*100}")
    print("FINAL TEST SUMMARY")
    print(f"{'='*100}\n")
    
    passed_count = sum(1 for r in results if r['passed'])
    total_count = len(results)
    pass_rate = (passed_count / total_count) * 100
    
    for result in results:
        status = "✅" if result['passed'] else "❌"
        conf = result.get('confidence', 'N/A')
        print(f"{status} Test {result['test_id']}: {result['test_name']:50s} | Confidence: {conf:3}/100")
    
    print(f"\n{'='*100}")
    print(f"RESULTS: {passed_count}/{total_count} tests passed ({pass_rate:.0f}%)")
    
    # Assign grade
    if pass_rate == 100:
        grade = "A+"
        verdict = "✅ EXCELLENT - All tests passed! System is production-ready."
    elif pass_rate >= 80:
        grade = "A"
        verdict = "✅ VERY GOOD - Minor issues only. System is reliable."
    elif pass_rate >= 60:
        grade = "B"
        verdict = "⚠️ ACCEPTABLE - Some adjustments needed in confidence scoring."
    else:
        grade = "C"
        verdict = "❌ NEEDS WORK - Multiple issues detected."
    
    print(f"GRADE: {grade}")
    print(f"VERDICT: {verdict}")
    print(f"{'='*100}\n")
    
    # Save results to JSON
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = f"tests/FINAL_TEST_RESULTS_{timestamp}.json"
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
    
    print(f"📁 Results saved to: {results_file}\n")


if __name__ == "__main__":
    main()
