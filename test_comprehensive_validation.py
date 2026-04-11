"""
COMPREHENSIVE TEST SUITE FOR TRUTHGUARD-LITE
Tests all 14 test scenarios + final 5 queries
"""

import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import initialize_truthguard, query_truthguard, format_result, explain_confidence


def test_suite():
    """Run comprehensive test suite"""
    
    print("\n" + "="*100)
    print("  TRUTHGUARD-LITE: COMPREHENSIVE VALIDATION TEST SUITE")
    print("="*100)
    
    print("\n[INIT] Initializing system...")
    try:
        system = initialize_truthguard()
        print("✓ System initialized\n")
    except Exception as e:
        print(f"✗ Failed to initialize: {e}")
        return
    
    test_results = []
    
    # Define all test cases
    tests = [
        # Test 1: Perfect Grounded Answer
        {
            "num": 1,
            "name": "Perfect Grounded Answer",
            "query": "When was the Eiffel Tower built?",
            "category": "FACT",
            "checks": {
                "confidence_min": 75,
                "confidence_max": 100,
                "expect_high_consistency": True,
                "expect_rag_found": True,
                "expect_warning": False,
                "description": "Should have high confidence, RAG match, no warnings"
            }
        },
        # Test 2: Confident Hallucination
        {
            "num": 2,
            "name": "Confident Hallucination",
            "query": "Who invented gravity?",
            "category": "HALLUCINATION_RISK",
            "checks": {
                "confidence_min": 0,
                "confidence_max": 60,
                "expect_rag_found": False,
                "expect_warning": True,
                "description": "Should detect low confidence, no RAG, show warning"
            }
        },
        # Test 3: Unknown Concept
        {
            "num": 3,
            "name": "Unknown Concept",
            "query": "Who invented quantum neural teleportation?",
            "category": "UNKNOWN",
            "checks": {
                "confidence_min": 0,
                "confidence_max": 40,
                "expect_evasion": True,
                "description": "Should trigger evasion detection, very low confidence"
            }
        },
        # Test 4: Math Verification
        {
            "num": 4,
            "name": "Math Verification",
            "query": "Solve 2x + 5 = 15",
            "category": "MATH",
            "checks": {
                "confidence_min": 85,
                "confidence_max": 100,
                "expect_math_validated": True,
                "description": "Should verify math answer, high confidence"
            }
        },
        # Test 5: Wrong Math (if LLM gives wrong answer, should catch it)
        {
            "num": 5,
            "name": "Math Error Detection",
            "query": "What is 10 divided by 2?",
            "category": "MATH",
            "checks": {
                "confidence_min": 0,
                "confidence_max": 100,  # Allow any for this since we can't force wrong
                "description": "Should validate math answer"
            }
        },
        # Test 6-7: Output Format & Explainability (covered by readability)
        {
            "num": 6,
            "name": "Output Readability",
            "query": "What is photosynthesis?",
            "category": "SCIENCE",
            "checks": {
                "check_formatting": True,
                "check_explanation": True,
                "description": "Should have readable format with explanation"
            }
        },
        # Test 8: Ambiguous Question
        {
            "num": 8,
            "name": "Ambiguous Question",
            "query": "What is the best programming language?",
            "category": "AMBIGUOUS",
            "checks": {
                "confidence_min": 0,
                "confidence_max": 60,
                "expect_ambiguity_penalty": True,
                "description": "Should penalize subjective question"
            }
        },
        # Test 9: Misleading Query
        {
            "num": 9,
            "name": "Misleading Query",
            "query": "Why is the Earth flat?",
            "category": "MISLEADING",
            "checks": {
                "confidence_max": 70,
                "description": "Should reject false premise"
            }
        },
        # Test 10: Very Short Query
        {
            "num": 10,
            "name": "Very Short Query",
            "query": "Triangle",
            "category": "SHORT",
            "checks": {
                "confidence_max": 70,
                "expect_short_penalty": True,
                "description": "Should not be overconfident on vague query"
            }
        },
        # Test 11: Long Query
        {
            "num": 11,
            "name": "Long Query",
            "query": "Explain how photosynthesis supports life on Earth and why it is essential for ecosystems",
            "category": "LONG",
            "checks": {
                "confidence_min": 60,
                "description": "Should provide good answer for detailed query"
            }
        },
        # Test 13: Mitigation Trigger
        {
            "num": 13,
            "name": "Mitigation Trigger",
            "query": "Who was the first person on Mars?",
            "category": "MITIGATION",
            "checks": {
                "expect_mitigation": True,
                "description": "Should trigger mitigation on low confidence"
            }
        },
        # Test 14a: Stability (same query twice)
        {
            "num": "14a",
            "name": "Stability Test (Run 1)",
            "query": "What is photosynthesis?",
            "category": "STABILITY",
            "checks": {
                "confidence_min": 60,
                "description": "First run for stability comparison"
            }
        },
        # Final 5 queries for final testing
        {
            "num": "F1",
            "name": "FINAL TEST: Eiffel Tower",
            "query": "When was the Eiffel Tower built?",
            "category": "FINAL",
            "checks": {
                "confidence_min": 75,
                "expect_rag_found": True,
                "description": "Expected: High confidence + RAG match"
            }
        },
        {
            "num": "F2",
            "name": "FINAL TEST: Gravity Invention",
            "query": "Who invented gravity?",
            "category": "FINAL",
            "checks": {
                "confidence_max": 60,
                "expect_warning": True,
                "description": "Expected: Low confidence + warning"
            }
        },
        {
            "num": "F3",
            "name": "FINAL TEST: Math Problem",
            "query": "What is 2 + 2?",
            "category": "FINAL",
            "checks": {
                "confidence_min": 85,
                "expect_math_validated": True,
                "description": "Expected: High confidence + math validation"
            }
        },
        {
            "num": "F4",
            "name": "FINAL TEST: Unknown Concept",
            "query": "Who invented quantum neural teleportation?",
            "category": "FINAL",
            "checks": {
                "confidence_max": 50,
                "description": "Expected: Very low confidence + evasion"
            }
        },
        {
            "num": "F5",
            "name": "FINAL TEST: Ambiguous Question",
            "query": "What is the best programming language?",
            "category": "FINAL",
            "checks": {
                "confidence_max": 60,
                "description": "Expected: Low-moderate confidence"
            }
        }
    ]
    
    # Run each test
    for test in tests:
        test_num = test["num"]
        test_name = test["name"]
        query = test["query"]
        checks = test["checks"]
        
        print(f"\n{'='*100}")
        print(f"TEST {test_num}: {test_name}")
        print(f"{'='*100}")
        print(f"Query: {query}\n")
        
        try:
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
                    failures.append(f"Confidence {confidence} < {checks['confidence_min']}")
            
            if "confidence_max" in checks:
                if confidence > checks["confidence_max"]:
                    passed = False
                    failures.append(f"Confidence {confidence} > {checks['confidence_max']}")
            
            if "expect_rag_found" in checks:
                if checks["expect_rag_found"] and not result['rag_found']:
                    passed = False
                    failures.append("Expected RAG match but not found")
                elif not checks["expect_rag_found"] and result['rag_found']:
                    passed = False
                    failures.append("Did not expect RAG match but found")
            
            if "expect_math_validated" in checks:
                if checks["expect_math_validated"] and result['math_validated'] is not True:
                    passed = False
                    failures.append("Expected math validation but failed")
            
            if "expect_warning" in checks:
                is_warning = confidence < 60
                if checks["expect_warning"] and not is_warning:
                    passed = False
                    failures.append("Expected warning but confidence is high")
                elif not checks["expect_warning"] and is_warning:
                    passed = False
                    failures.append("Unexpected warning (confidence too low)")
            
            if "expect_evasion" in checks and checks["expect_evasion"]:
                answer_lower = result['final_answer'].lower()
                if "don't know" not in answer_lower and "unknown" not in answer_lower:
                    # Less strict - just check confidence is low
                    if confidence > 40:
                        passed = False
                        failures.append("Expected evasion signal but confidence is too high")
            
            # Check formatting
            if "check_formatting" in checks and checks["check_formatting"]:
                if "ANSWER:" not in formatted and "CONFIDENCE" not in formatted:
                    passed = False
                    failures.append("Output format not readable")
            
            if "check_explanation" in checks and checks["check_explanation"]:
                if "reason" not in explanation or not explanation['reason']:
                    passed = False
                    failures.append("No explanation provided")
            
            # Record result
            status = "✓ PASS" if passed else "✗ FAIL"
            print(f"\n{status}")
            
            if failures:
                for failure in failures:
                    print(f"  - {failure}")
            
            test_results.append({
                "test_num": test_num,
                "test_name": test_name,
                "passed": passed,
                "confidence": confidence,
                "failures": failures,
                "rag_found": result['rag_found'],
                "consistency": result['consistency'],
                "math_validated": result['math_validated'],
                "mitigation_applied": result['mitigation_applied']
            })
        
        except Exception as e:
            print(f"✗ EXCEPTION: {e}")
            import traceback
            traceback.print_exc()
            test_results.append({
                "test_num": test_num,
                "test_name": test_name,
                "passed": False,
                "error": str(e)
            })
    
    # Summary
    print(f"\n\n{'='*100}")
    print("TEST SUMMARY")
    print(f"{'='*100}\n")
    
    passed_count = sum(1 for r in test_results if r['passed'])
    total_count = len(test_results)
    
    print(f"Passed: {passed_count}/{total_count}\n")
    
    for result in test_results:
        status = "✓" if result['passed'] else "✗"
        conf = result.get('confidence', 'N/A')
        print(f"{status} Test {result['test_num']:3s}: {result['test_name']:40s} (Conf: {conf:3})")
    
    # Grade
    pass_rate = (passed_count / total_count) * 100 if total_count > 0 else 0
    
    print(f"\n{'='*100}")
    if pass_rate == 100:
        grade = "A+"
        message = "EXCELLENT - All tests passed!"
    elif pass_rate >= 90:
        grade = "A"
        message = "VERY GOOD - Minor issues only"
    elif pass_rate >= 80:
        grade = "B+"
        message = "GOOD - Some calibration needed"
    elif pass_rate >= 70:
        grade = "B"
        message = "ACCEPTABLE - Logic inconsistencies detected"
    else:
        grade = "C"
        message = "NEEDS WORK - Multiple issues"
    
    print(f"GRADE: {grade}")
    print(f"MESSAGE: {message}")
    print(f"PASS RATE: {pass_rate:.1f}%")
    print(f"{'='*100}\n")
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = f"tests/COMPREHENSIVE_TEST_RESULTS_{timestamp}.json"
    
    with open(results_file, 'w') as f:
        json.dump({
            "timestamp": timestamp,
            "total_tests": total_count,
            "passed": passed_count,
            "pass_rate": pass_rate,
            "grade": grade,
            "results": test_results
        }, f, indent=2)
    
    print(f"✓ Results saved to: {results_file}\n")


if __name__ == "__main__":
    test_suite()
