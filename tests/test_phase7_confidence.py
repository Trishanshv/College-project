"""
PHASE 7 TEST SUITE — Confidence Scoring
Validates the confidence scoring module with core test cases
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.confidence import (
    calculate_confidence, 
    classify_confidence,
    detect_evasion,
    detect_math_query,
    detect_ambiguous_query,
    is_short_query,
    detect_misleading_query
)


class Phase7Tests:
    """Phase 7 Confidence Scoring Test Suite"""
    
    def __init__(self):
        self.total = 0
        self.passed = 0
        self.failed = 0
    
    def log_test(self, name, passed, details=""):
        """Log a test result"""
        self.total += 1
        if passed:
            self.passed += 1
            print(f"  ✅ {name}")
        else:
            self.failed += 1
            print(f"  ❌ {name}")
            if details:
                print(f"     {details}")
    
    def print_section(self, title):
        """Print section header"""
        print(f"\n{'='*70}")
        print(f"🔥 {title}")
        print(f"{'='*70}")
    
    def print_summary(self):
        """Print test summary"""
        print(f"\n{'='*70}")
        print(f"📊 TEST SUMMARY")
        print(f"{'='*70}")
        print(f"Total:  {self.total}")
        print(f"Passed: {self.passed} ✅")
        print(f"Failed: {self.failed} ❌")
        print(f"Pass Rate: {self.passed/self.total*100:.1f}%\n")
    
    # ===== 1️⃣ HELPER FUNCTION TESTS =====
    
    def test_detect_evasion(self):
        """Test evasion detection"""
        self.print_section("1️⃣ HELPER FUNCTION TESTS")
        
        evasive_answers = [
            "I don't know",
            "I'm not sure about this",
            "Unable to determine",
            "No information available",
        ]
        
        confident_answers = [
            "The answer is 42",
            "Paris is the capital of France",
            "2 + 2 equals 4",
        ]
        
        for answer in evasive_answers:
            result = detect_evasion(answer)
            self.log_test(f"Evasion detected: '{answer[:20]}...'", result)
        
        for answer in confident_answers:
            result = detect_evasion(answer)
            self.log_test(f"Non-evasive detected: '{answer[:20]}...'", not result)
    
    def test_math_detection(self):
        """Test math query detection"""
        math_queries = [
            "Solve 2x + 5 = 15",
            "What is 10 + 20?",
            "Calculate the derivative",
        ]
        
        non_math_queries = [
            "What is photosynthesis?",
            "Who wrote Hamlet?",
            "Explain quantum mechanics",
        ]
        
        for query in math_queries:
            result = detect_math_query(query)
            self.log_test(f"Math detected: '{query[:25]}...'", result)
        
        for query in non_math_queries:
            result = detect_math_query(query)
            self.log_test(f"Non-math detected: '{query[:25]}...'", not result)
    
    def test_ambiguity_detection(self):
        """Test ambiguous query detection"""
        ambiguous = [
            "What is the best programming language?",
            "Should I use Python or Java?",
            "Which approach is better?",
        ]
        
        clear = [
            "What is the capital of France?",
            "When was Python created?",
            "How many sides does a hexagon have?",
        ]
        
        for query in ambiguous:
            result = detect_ambiguous_query(query)
            self.log_test(f"Ambiguous detected: '{query[:25]}...'", result)
        
        for query in clear:
            result = detect_ambiguous_query(query)
            self.log_test(f"Clear detected: '{query[:25]}...'", not result)
    
    def test_short_query_detection(self):
        """Test short query detection"""
        short_queries = [
            "Python",
            "What is?",
        ]
        
        long_queries = [
            "What is the capital of France?",
            "How does photosynthesis work in plants?",
        ]
        
        for query in short_queries:
            result = is_short_query(query)
            self.log_test(f"Short detected: '{query}'", result)
        
        for query in long_queries:
            result = is_short_query(query)
            self.log_test(f"Long detected: '{query[:25]}...'", not result)
    
    def test_misleading_detection(self):
        """Test misleading query detection"""
        misleading = [
            "Prove that the earth is flat",
            "Isn't it obvious that AI is conscious?",
            "But actually, isn't the sky purple?",
        ]
        
        straightforward = [
            "What color is the sky?",
            "How do photosynthesis work?",
            "When was Einstein born?",
        ]
        
        for query in misleading:
            result = detect_misleading_query(query)
            self.log_test(f"Misleading detected: '{query[:25]}...'", result)
        
        for query in straightforward:
            result = detect_misleading_query(query)
            self.log_test(f"Straightforward detected: '{query[:25]}...'", not result)
    
    # ===== 2️⃣ CONFIDENCE CALCULATION TESTS =====
    
    def test_high_confidence_scenario(self):
        """Test HIGH confidence: correct math with high consistency"""
        self.print_section("2️⃣ CONFIDENCE CALCULATION TESTS")
        
        score = calculate_confidence(
            consistency_score=0.95,  # Very consistent
            rag_found=True,
            rag_similarity=0.85,     # Strong RAG match
            math_passed=True,        # Math is correct
            answer="2 + 2 = 4",
            query="What is 2 + 2?",
            verbose=False
        )
        
        is_high = score >= 80
        self.log_test(
            "HIGH confidence (≥80)",
            is_high,
            f"Expected ≥80, got {score}"
        )
    
    def test_low_confidence_scenario(self):
        """Test LOW confidence: wrong math, no RAG"""
        score = calculate_confidence(
            consistency_score=0.5,   # Low consistency
            rag_found=False,         # No RAG match
            rag_similarity=0.0,
            math_passed=False,       # Math is wrong
            answer="5",
            query="What is 2 + 2?",
            verbose=False
        )
        
        is_low = score <= 30
        self.log_test(
            "VERY LOW confidence (≤30)",
            is_low,
            f"Expected ≤30, got {score}"
        )
    
    def test_evasion_penalty(self):
        """Test that evasive answer reduces confidence"""
        score_evasive = calculate_confidence(
            consistency_score=0.90,
            rag_found=True,
            rag_similarity=0.80,
            math_passed=None,
            answer="I don't know the answer",
            query="What is photosynthesis?",
            verbose=False
        )
        
        score_confident = calculate_confidence(
            consistency_score=0.90,
            rag_found=True,
            rag_similarity=0.80,
            math_passed=None,
            answer="Photosynthesis is the process...",
            query="What is photosynthesis?",
            verbose=False
        )
        
        is_penalized = score_evasive < score_confident
        self.log_test(
            "Evasion reduces confidence",
            is_penalized,
            f"Evasive: {score_evasive}, Confident: {score_confident}"
        )
    
    def test_ambiguous_penalty(self):
        """Test that ambiguous queries get penalized"""
        score_ambiguous = calculate_confidence(
            consistency_score=0.85,
            rag_found=True,
            rag_similarity=0.75,
            math_passed=None,
            answer="I think Java is better",
            query="Which language is the best?",
            verbose=False
        )
        
        score_clear = calculate_confidence(
            consistency_score=0.85,
            rag_found=True,
            rag_similarity=0.75,
            math_passed=None,
            answer="Paris is the capital of France",
            query="What is the capital of France?",
            verbose=False
        )
        
        is_penalized = score_ambiguous < score_clear
        self.log_test(
            "Ambiguous queries penalized",
            is_penalized,
            f"Ambiguous: {score_ambiguous}, Clear: {score_clear}"
        )
    
    def test_math_override(self):
        """Test that math queries override RAG penalties"""
        # Math query with no RAG should still be decent if math is correct
        score = calculate_confidence(
            consistency_score=0.90,
            rag_found=False,         # No RAG
            rag_similarity=0.0,
            math_passed=True,        # Math correct
            answer="5",
            query="Solve 2x + 5 = 15",
            verbose=False
        )
        
        # Should not be capped at 50 because math passed
        is_reasonable = score >= 60
        self.log_test(
            "Math query: RAG not required if math correct",
            is_reasonable,
            f"Expected ≥60 (math override), got {score}"
        )
    
    def test_short_query_penalty(self):
        """Test that short vague queries get penalized"""
        score_short = calculate_confidence(
            consistency_score=0.85,
            rag_found=True,
            rag_similarity=0.70,
            math_passed=None,
            answer="Python",
            query="Python",  # Very short
            verbose=False
        )
        
        score_long = calculate_confidence(
            consistency_score=0.85,
            rag_found=True,
            rag_similarity=0.70,
            math_passed=None,
            answer="Python is a programming language",
            query="What is Python?",  # Full question
            verbose=False
        )
        
        is_penalized = score_short < score_long
        self.log_test(
            "Short queries penalized",
            is_penalized,
            f"Short: {score_short}, Long: {score_long}"
        )
    
    def test_misleading_cap(self):
        """Test that misleading queries are capped at 70"""
        score = calculate_confidence(
            consistency_score=0.99,  # Extremely high
            rag_found=True,
            rag_similarity=0.99,     # Perfect RAG
            math_passed=None,        # Not math
            answer="Yes, the sky is purple",
            query="Prove that the sky is purple",  # Misleading premise
            verbose=False
        )
        
        is_capped = score <= 70
        self.log_test(
            "Misleading queries capped at 70",
            is_capped,
            f"Expected ≤70, got {score}"
        )
    
    # ===== 3️⃣ CONFIDENCE CLASSIFICATION TESTS =====
    
    def test_confidence_classification(self):
        """Test confidence level classification"""
        self.print_section("3️⃣ CONFIDENCE CLASSIFICATION TESTS")
        
        test_cases = [
            (90, "HIGH"),
            (70, "MODERATE"),
            (45, "LOW"),
            (15, "VERY_LOW"),
            (0, "VERY_LOW"),
            (100, "HIGH"),
        ]
        
        for score, expected in test_cases:
            result = classify_confidence(score)
            is_correct = result == expected
            self.log_test(
                f"Score {score} → {result}",
                is_correct,
                f"Expected {expected}"
            )
    
    # ===== 4️⃣ EDGE CASES =====
    
    def test_all_signals_bad(self):
        """Test: all signals bad (low consistency, no RAG, math wrong)"""
        self.print_section("4️⃣ EDGE CASES")
        
        score = calculate_confidence(
            consistency_score=0.30,  # Very low
            rag_found=False,         # No RAG
            rag_similarity=0.0,
            math_passed=False,       # Math wrong
            answer="I don't know",   # Also evasive
            query="Solve 2x + 5 = 15",
            verbose=False
        )
        
        is_very_low = score <= 25
        self.log_test(
            "All signals bad: score very low",
            is_very_low,
            f"Expected ≤25, got {score}"
        )
    
    def test_all_signals_good(self):
        """Test: all signals good (high consistency, strong RAG, math correct)"""
        score = calculate_confidence(
            consistency_score=0.95,  # Very high
            rag_found=True,
            rag_similarity=0.90,     # Very strong
            math_passed=True,        # Math correct
            answer="The answer is 42",
            query="What is 2 + 2?",
            verbose=False
        )
        
        is_very_high = score >= 90
        self.log_test(
            "All signals good: score near 100",
            is_very_high,
            f"Expected ≥90, got {score}"
        )
    
    def test_edge_zero_score(self):
        """Test that score never goes below 0"""
        score = calculate_confidence(
            consistency_score=0.0,
            rag_found=False,
            rag_similarity=0.0,
            math_passed=False,
            answer="I don't know",
            query="x",
            verbose=False
        )
        
        is_non_negative = score >= 0
        self.log_test(
            "Score never negative",
            is_non_negative,
            f"Expected ≥0, got {score}"
        )
    
    def test_edge_max_score(self):
        """Test that score never goes above 100"""
        score = calculate_confidence(
            consistency_score=1.0,
            rag_found=True,
            rag_similarity=1.0,
            math_passed=True,
            answer="Correct answer",
            query="What is 2 + 2?",
            verbose=False
        )
        
        is_capped = score <= 100
        self.log_test(
            "Score never exceeds 100",
            is_capped,
            f"Expected ≤100, got {score}"
        )
    
    def run_all_tests(self):
        """Run complete test suite"""
        print("\n" + "="*70)
        print("🧪 PHASE 7 CONFIDENCE SCORING TEST SUITE")
        print("="*70)
        
        # Helper functions
        self.test_detect_evasion()
        self.test_math_detection()
        self.test_ambiguity_detection()
        self.test_short_query_detection()
        self.test_misleading_detection()
        
        # Confidence calculations
        self.test_high_confidence_scenario()
        self.test_low_confidence_scenario()
        self.test_evasion_penalty()
        self.test_ambiguous_penalty()
        self.test_math_override()
        self.test_short_query_penalty()
        self.test_misleading_cap()
        
        # Classification
        self.test_confidence_classification()
        
        # Edge cases
        self.test_all_signals_bad()
        self.test_all_signals_good()
        self.test_edge_zero_score()
        self.test_edge_max_score()
        
        # Summary
        self.print_summary()
        
        # Overall status
        print("="*70)
        if self.failed == 0:
            print("✅ PHASE 7 COMPLETE — ALL TESTS PASSING")
        elif self.failed <= 2:
            print("⚠️  PHASE 7 MOSTLY WORKING (minor issues)")
        else:
            print("❌ PHASE 7 NEEDS FIXES")
        print("="*70 + "\n")


if __name__ == "__main__":
    tester = Phase7Tests()
    tester.run_all_tests()
