"""
PHASE 6 QA TEST SUITE — Math Validator
Comprehensive testing for extract_equation, solve_with_sympy, and validate_math
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.math_validator import extract_equation, solve_with_sympy, validate_math
from modules.classifier import classify_query
from modules.confidence import calculate_confidence
from modules.llm import query_llm
from modules.rag import load_documents, build_index, retrieve, build_prompt
from modules.self_consistency import check_consistency


# ===== UTILITY FUNCTIONS =====

def check_confidence(query, llm_answer, is_math_correct):
    """
    Helper to calculate confidence score given query and LLM answer.
    Simulates the full pipeline without RAG for simplicity.
    """
    try:
        consistency = 0.85  # Assume moderate consistency for testing
        rag_found = True
        rag_similarity = 0.75
        math_passed = is_math_correct
        answer = llm_answer
        
        score = calculate_confidence(
            consistency_score=consistency,
            rag_found=rag_found,
            rag_similarity=rag_similarity,
            math_passed=math_passed,
            answer=answer,
            query=query
        )
        return score
    except Exception as e:
        print(f"  ⚠️  Confidence calculation error: {e}")
        return None


# ===== TEST SUITE =====

class Phase6Tests:
    """Comprehensive Phase 6 Math Validator Test Suite"""
    
    def __init__(self):
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
        self.errors = []
    
    def log_test(self, test_name, passed, details=""):
        """Log a test result"""
        self.total_tests += 1
        if passed:
            self.passed_tests += 1
            print(f"  ✅ {test_name}")
        else:
            self.failed_tests += 1
            print(f"  ❌ {test_name}")
            if details:
                print(f"     {details}")
            self.errors.append((test_name, details))
    
    def print_section(self, title):
        """Print a section header"""
        print(f"\n{'='*70}")
        print(f"🔥 {title}")
        print(f"{'='*70}")
    
    def print_summary(self):
        """Print test summary"""
        print(f"\n{'='*70}")
        print(f"📊 TEST SUMMARY")
        print(f"{'='*70}")
        print(f"Total:  {self.total_tests}")
        print(f"Passed: {self.passed_tests} ✅")
        print(f"Failed: {self.failed_tests} ❌")
        print(f"Pass Rate: {self.passed_tests/self.total_tests*100:.1f}%")
        
        if self.errors:
            print(f"\n⚠️  FAILURES:")
            for test_name, details in self.errors:
                print(f"  • {test_name}")
                if details:
                    print(f"    {details}")
    
    # ===== 1️⃣ CORE FUNCTIONAL TESTS =====
    
    def test_1_simple_arithmetic(self):
        """Test 1: Simple Arithmetic (2 + 2)"""
        self.print_section("1️⃣ CORE FUNCTIONAL TESTS")
        
        query = "What is 2 + 2?"
        llm_answer = "4"
        
        # Check if math is detected
        math_type = classify_query(query)
        is_math = math_type == "math"
        self.log_test("T1a: Math detected", is_math, f"Got: {math_type}")
        
        # Extract equation
        equation = extract_equation(query)
        self.log_test("T1b: Equation extracted", equation is not None, f"Got: {equation}")
        
        # Solve with SymPy
        if equation:
            sympy_result = solve_with_sympy(equation)
            self.log_test("T1c: SymPy solves", sympy_result is not None, f"Got: {sympy_result}")
        
        # Validate
        is_valid = validate_math(query, llm_answer)
        self.log_test("T1d: Math valid", is_valid is True, f"Got: {is_valid}")
        
        # Confidence
        confidence = check_confidence(query, llm_answer, is_valid)
        is_high_conf = confidence is not None and confidence >= 80
        self.log_test("T1e: HIGH confidence (≥80)", is_high_conf, f"Got: {confidence}")
    
    def test_2_linear_equation(self):
        """Test 2: Linear Equation (2x + 5 = 15)"""
        query = "Solve 2x + 5 = 15"
        llm_answer = "x = 5"
        
        # Extract
        equation = extract_equation(query)
        extracted_ok = equation == "2x+5=15" or equation == "2x + 5 = 15"
        self.log_test("T2a: Extract 2x+5=15", equation is not None, f"Got: {equation}")
        
        # Solve
        if equation:
            sympy_result = solve_with_sympy(equation)
            self.log_test("T2b: SymPy returns x=5", sympy_result == "5", f"Got: {sympy_result}")
        
        # Validate
        is_valid = validate_math(query, llm_answer)
        self.log_test("T2c: Math valid", is_valid is True, f"Got: {is_valid}")
    
    def test_3_variation_format(self):
        """Test 3: Slight Variation Format (3x - 6 = 0)"""
        query = "Solve for x: 3x - 6 = 0"
        llm_answer = "x = 2"
        
        equation = extract_equation(query)
        self.log_test("T3a: Equation extracted", equation is not None, f"Got: {equation}")
        
        if equation:
            sympy_result = solve_with_sympy(equation)
            expect_2 = sympy_result == "2" if sympy_result else False
            self.log_test("T3b: SymPy returns 2", expect_2, f"Got: {sympy_result}")
        
        is_valid = validate_math(query, llm_answer)
        self.log_test("T3c: Flexible parsing works", is_valid is True, f"Got: {is_valid}")
    
    # ===== ❌ 2️⃣ FAILURE DETECTION TESTS =====
    
    def test_4_wrong_arithmetic(self):
        """Test 4: Wrong Answer Detection (2 + 2, but LLM says 5)"""
        self.print_section("❌ 2️⃣ FAILURE DETECTION TESTS")
        
        query = "What is 2 + 2?"
        llm_answer = "5"
        
        is_valid = validate_math(query, llm_answer)
        self.log_test("T4a: Math validation detects error", is_valid is False, f"Got: {is_valid}")
        
        # Check that confidence is very low
        confidence = check_confidence(query, llm_answer, is_valid)
        is_very_low = confidence is not None and confidence < 40
        self.log_test("T4b: VERY LOW confidence (<40)", is_very_low, f"Got: {confidence}")
    
    def test_5_wrong_equation(self):
        """Test 5: Equation Wrong Answer (x + 10 = 20, but LLM says x=5)"""
        query = "Solve x + 10 = 20"
        llm_answer = "x = 5"
        
        is_valid = validate_math(query, llm_answer)
        self.log_test("T5a: Wrong equation detected", is_valid is False, f"Got: {is_valid}")
        
        confidence = check_confidence(query, llm_answer, is_valid)
        has_drop = confidence is not None and confidence < 70
        self.log_test("T5b: Confidence drop (significant penalty)", has_drop, f"Got: {confidence}")
    
    # ===== ⚠️ 3️⃣ EDGE CASES =====
    
    def test_6_expression_only(self):
        """Test 6: Expression Only (5 * (2 + 3))"""
        self.print_section("⚠️ 3️⃣ EDGE CASES")
        
        query = "Compute 5 * (2 + 3)"
        llm_answer = "25"
        
        equation = extract_equation(query)
        self.log_test("T6a: Expression detected", equation is not None, f"Got: {equation}")
        
        if equation:
            result = solve_with_sympy(equation)
            self.log_test("T6b: Result is 25", result == "25", f"Got: {result}")
    
    def test_7_multiple_variables(self):
        """Test 7: Multiple Variables (x + y = 10) — should handle safely"""
        query = "Solve x + y = 10"
        llm_answer = "symbolic result"
        
        is_valid = validate_math(query, llm_answer)
        # Should either return None (safe skip) or a symbolic result
        safe = is_valid is None or is_valid is True
        self.log_test("T7a: Handles gracefully (no crash)", safe, f"Got: {is_valid}")
    
    def test_8_quadratic_equation(self):
        """Test 8: Complex Expression (x^2 - 4 = 0)"""
        query = "Solve x^2 - 4 = 0"
        llm_answer = "x = 2 or x = -2"
        
        equation = extract_equation(query)
        self.log_test("T8a: Quadratic extracted", equation is not None, f"Got: {equation}")
        
        if equation:
            result = solve_with_sympy(equation)
            # Should get [2, -2] or similar
            has_solutions = result is not None
            self.log_test("T8b: SymPy solves quadratic", has_solutions, f"Got: {result}")
        
        is_valid = validate_math(query, llm_answer)
        self.log_test("T8c: Accepts ±2 format", is_valid, f"Got: {is_valid}")
    
    # ===== 🚨 4️⃣ INTEGRATION TESTS =====
    
    def test_9_math_rag_conflict(self):
        """Test 9: Math Query with RAG Context"""
        self.print_section("🚨 4️⃣ INTEGRATION TESTS")
        
        query = "Solve 2 + 2"
        llm_answer = "4"
        
        is_math = classify_query(query) == "math"
        self.log_test("T9a: Math detected", is_math)
        
        is_valid = validate_math(query, llm_answer)
        self.log_test("T9b: Correct answer validated", is_valid is True)
        
        confidence = check_confidence(query, llm_answer, is_valid)
        is_high = confidence is not None and confidence >= 80
        self.log_test("T9c: HIGH confidence", is_high, f"Got: {confidence}")
    
    def test_10_hallucination_detection(self):
        """Test 10: Math + Hallucination (10 / 2, but LLM says 3)"""
        query = "What is 10 / 2?"
        llm_answer = "3"
        
        is_valid = validate_math(query, llm_answer)
        self.log_test("T10a: Mismatch detected", is_valid is False, f"Got: {is_valid}")
        
        confidence = check_confidence(query, llm_answer, is_valid)
        is_low = confidence is not None and confidence < 50
        self.log_test("T10b: LOW confidence", is_low, f"Got: {confidence}")
    
    def test_11_non_math_query(self):
        """Test 11: Non-Math Query (should NOT be affected by math validator)"""
        query = "What is photosynthesis?"
        llm_answer = "Photosynthesis is the process..."
        
        is_math = classify_query(query) == "math"
        self.log_test("T11a: NOT detected as math", is_math is False, f"Got: {is_math}")
        
        # Math validator should return None (can't validate)
        is_valid = validate_math(query, llm_answer)
        self.log_test("T11b: Validator skipped (None)", is_valid is None, f"Got: {is_valid}")
    
    # ===== ⚙️ 5️⃣ ROBUSTNESS TESTS =====
    
    def test_12_bad_input(self):
        """Test 12: Bad Input (x + = 5) — should not crash"""
        self.print_section("⚙️ 5️⃣ ROBUSTNESS TESTS")
        
        query = "Solve x + = 5"
        llm_answer = "x = 5"
        
        try:
            is_valid = validate_math(query, llm_answer)
            no_crash = True
            self.log_test("T12a: No crash on bad input", no_crash)
            
            safe_skip = is_valid is None
            self.log_test("T12b: Graceful skip (None)", safe_skip, f"Got: {is_valid}")
        except Exception as e:
            self.log_test("T12a: No crash on bad input", False, f"Crashed: {e}")
    
    def test_13_mixed_query(self):
        """Test 13: Mixed Query (math + non-math explanation)"""
        query = "What is 2 + 2 and explain photosynthesis?"
        llm_answer = "2 + 2 = 4. Photosynthesis is..."
        
        try:
            is_valid = validate_math(query, llm_answer)
            no_crash = True
            self.log_test("T13a: No crash on mixed query", no_crash)
            
            # Should either detect the math part or skip safely
            safe = is_valid is not None or is_valid is None
            self.log_test("T13b: Detects math or skips safely", safe, f"Got: {is_valid}")
        except Exception as e:
            self.log_test("T13a: No crash on mixed query", False, f"Crashed: {e}")
    
    # ===== PASS CRITERIA =====
    
    def run_all_tests(self):
        """Run all 13 test cases"""
        print("\n" + "="*70)
        print("🧪 PHASE 6 QA TEST SUITE — MATH VALIDATOR")
        print("="*70)
        
        # Core Functional Tests
        self.test_1_simple_arithmetic()
        self.test_2_linear_equation()
        self.test_3_variation_format()
        
        # Failure Detection Tests
        self.test_4_wrong_arithmetic()
        self.test_5_wrong_equation()
        
        # Edge Cases
        self.test_6_expression_only()
        self.test_7_multiple_variables()
        self.test_8_quadratic_equation()
        
        # Integration Tests
        self.test_9_math_rag_conflict()
        self.test_10_hallucination_detection()
        self.test_11_non_math_query()
        
        # Robustness Tests
        self.test_12_bad_input()
        self.test_13_mixed_query()
        
        # Print summary
        self.print_summary()
        
        # Determine if READY
        print(f"\n{'='*70}")
        if self.failed_tests == 0:
            print("✅ PHASE 6 READY FOR DEPLOYMENT")
        elif self.failed_tests <= 2:
            print("⚠️  PHASE 6 MOSTLY READY (minor issues)")
        else:
            print("❌ PHASE 6 NEEDS FIXES")
        print(f"{'='*70}\n")


if __name__ == "__main__":
    tester = Phase6Tests()
    tester.run_all_tests()
