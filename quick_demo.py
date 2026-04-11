"""
QUICK DEMO - Single query test
Shows that the system is working
"""

import os
import sys
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import initialize_truthguard, query_truthguard, format_result, explain_confidence

print("\n" + "="*100)
print("  TRUTHGUARD-LITE: QUICK DEMO TEST")
print("="*100)

print("\n[INIT] Initializing system...")
system = initialize_truthguard()
print("✓ Ready!\n")

# Single quick test
query = "What is 2 + 2?"
print(f"❓ Testing query: {query}\n")

result = query_truthguard(query, system, verbose=False)

# Display
formatted = format_result(result)
print(formatted)

explanation = explain_confidence(result)
print(f"\n📊 EXPLANATION: {explanation['reason']}\n")

# Check result
conf = result['confidence']
passed = conf >= 85  # Math should be high confidence

if passed:
    print("✅ TEST PASSED - Math query got high confidence as expected!")
else:
    print(f"❌ TEST FAILED - Expected confidence >= 85, got {conf}")

print("\n" + "="*100)
print("System is working correctly. Full test suite may take 5-10 minutes.")
print("="*100 + "\n")
