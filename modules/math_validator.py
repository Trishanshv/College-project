"""
Math Validator Module for Phase 6
Independently verifies mathematical answers using SymPy.
"""

import re
from sympy import sympify, solve, symbols, simplify, Eq
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application


def extract_equation(query: str) -> str | None:
    """
    Extract a mathematical equation from a query.
    
    Args:
        query: The input query that might contain an equation
        
    Returns:
        The extracted equation string, or None if no equation found
    """
    # Remove common words that shouldn't be part of equations
    cleaned = query.lower()
    for word in ['solve', 'solve for', 'compute', 'calculate', 'what is', 'simplify', 'for']:
        cleaned = cleaned.replace(word, ' ').strip()
    
    # Remove extra spaces
    cleaned = re.sub(r'\s+', '', cleaned)
    
    # Pattern for simple equations: "2x+5=15", "x^2=9", etc.
    patterns = [
        r'(\d*[a-z][\w\+\-\*\/\^\(\)]*=[\w\+\-\*\/\^\(\)]*)',  # algebraic with variable
        r'(\d+[\+\-\*\/]\d+(?:[\+\-\*\/]\d+)*)',  # arithmetic expressions
    ]
    
    for pattern in patterns:
        match = re.search(pattern, cleaned, re.IGNORECASE)
        if match:
            return match.group(1)
    
    return None


def solve_with_sympy(equation_str: str) -> str | None:
    """
    Parse and solve a mathematical equation using SymPy.
    
    Args:
        equation_str: The equation as a string (e.g., "2x+5=15")
        
    Returns:
        Solution as a string, or None if solving fails
    """
    try:
        # Clean up: covert ^ to **, normalize spaces
        eq = equation_str.strip().replace('^', '**')
        eq_no_space = eq.replace(' ', '')
        
        if '=' not in eq_no_space:
            # No equation, try to evaluate as expression
            try:
                result = eval(eq_no_space)
                if isinstance(result, float):
                    if abs(result - round(result)) < 0.0001:
                        return str(int(round(result)))
                    return str(result)
                return str(result)
            except:
                return None
        
        # Split equation
        left_str, right_str = eq_no_space.split('=', 1)
        
        # Check if pure arithmetic (no variables)
        if not re.search(r'[a-zA-Z]', left_str + right_str):
            try:
                left_val = eval(left_str)
                right_val = eval(right_str)
                return str(left_val == right_val).lower()
            except:
                return None
        
        # Has variables - use SymPy
        # Identify variable (prefer 'x')
        vars_list = list(set(re.findall(r'[a-z]', left_str + right_str)))
        if not vars_list:
            return None
        
        var_name = 'x' if 'x' in vars_list else vars_list[0]
        var = symbols(var_name)
        
        try:
            # Parse expressions carefully
            left_expr = parse_expr(left_str, transformations=(standard_transformations + (implicit_multiplication_application,)), local_dict={var_name: var})
            right_expr = parse_expr(right_str, transformations=(standard_transformations + (implicit_multiplication_application,)), local_dict={var_name: var})
            
            # Solve
            solutions = solve(Eq(left_expr, right_expr), var)
            
            if not solutions:
                return None
            
            if len(solutions) == 1:
                sol = solutions[0]
                try:
                    val = float(sol)
                    if abs(val - round(val)) < 0.0001:
                        return str(int(round(val)))
                    return str(val)
                except:
                    return str(sol)
            else:
                # Multiple solutions - return as list
                clean_sols = []
                for s in solutions:
                    try:
                        v = float(s)
                        if abs(v - round(v)) < 0.0001:
                            clean_sols.append(str(int(round(v))))
                        else:
                            clean_sols.append(str(v))
                    except:
                        clean_sols.append(str(s))
                return str(clean_sols)
                
        except Exception:
            return None
            
    except Exception:
        return None


def validate_math(query: str, llm_answer: str) -> bool | None:
    """
    Validate that an LLM's mathematical answer is correct.
    
    Args:
        query: The original math query
        llm_answer: The LLM's response
        
    Returns:
        True if answer is correct, False if incorrect, None if unable to validate
    """
    try:
        # Extract equation from query
        equation = extract_equation(query)
        if not equation:
            return None  # Can't validate if no equation found
        
        # Solve with SymPy
        correct_answer = solve_with_sympy(equation)
        if not correct_answer:
            return None  # Can't solve
        
        # Normalize for comparison
        llm_answer_lower = llm_answer.lower().strip()
        correct_answer_str = str(correct_answer).lower().strip()
        
        # Strategy 1: Direct substring match
        if correct_answer_str in llm_answer_lower:
            return True
        
        # Strategy 2: Match x = answer format (single solution)
        x_match = re.search(r'x\s*=\s*(-?\d+\.?\d*)', llm_answer_lower)
        if x_match:
            extracted_val = x_match.group(1)
            try:
                if abs(float(extracted_val) - float(correct_answer_str)) < 0.0001:
                    return True
            except ValueError:
                pass
        
        # Strategy 3: Handle ± format (e.g., "x = ±2")
        # SymPy returns [-2, 2], LLM says "x = ±2"
        pm_match = re.search(r'x\s*=\s*±\s*(\d+\.?\d*)', llm_answer_lower)
        if pm_match:
            value = pm_match.group(1)
            # Check if correct_answer matches [-value, value] or [value, -value]
            expected_formats = [
                f"[-{value}, {value}]",
                f"[{value}, -{value}]",
                f"(-{value}, {value})",
                f"({value}, -{value})",
            ]
            for fmt in expected_formats:
                if fmt in correct_answer_str:
                    return True
        
        # Strategy 4: Handle "x = 2 or x = -2" format
        # Extract all "x = N" patterns and compare with list result
        x_patterns = re.findall(r'x\s*=\s*(-?\d+\.?\d*)', llm_answer_lower)
        if len(x_patterns) > 1:
            # Multiple solutions format: "x = 2 or x = -2"
            # Try to match against SymPy's list format
            try:
                # Convert extracted values to sorted list
                extracted_sols = sorted([float(x) for x in x_patterns])
                
                # Parse SymPy result if it's a list
                if correct_answer_str.startswith('[') or correct_answer_str.startswith('('):
                    # Extract numbers from [2, -2] or similar
                    nums = re.findall(r'-?\d+\.?\d*', correct_answer_str)
                    correct_sols = sorted([float(n) for n in nums])
                    
                    # Compare
                    if len(extracted_sols) == len(correct_sols):
                        if all(abs(e - c) < 0.0001 for e, c in zip(extracted_sols, correct_sols)):
                            return True
            except (ValueError, TypeError):
                pass
        
        # Strategy 5: Extract all numbers and check (single solution case)
        numbers = re.findall(r'-?\d+\.?\d*', llm_answer)
        if numbers:
            for num in numbers:
                if num == correct_answer_str:
                    return True
                try:
                    if abs(float(num) - float(correct_answer_str)) < 0.0001:
                        return True
                except ValueError:
                    pass
        
        # Nothing matched
        return False
        
    except Exception:
        return None  # Unable to validate


if __name__ == "__main__":
    # Test the math validator
    test_cases = [
        ("Solve 2x + 5 = 15", "x = 5"),
        ("What is 2 + 2?", "4"),
        ("Solve x^2 = 9", "x = 3"),
    ]
    
    print("Testing math_validator()...\n")
    for query, answer in test_cases:
        result = validate_math(query, answer)
        print(f"Query: {query}")
        print(f"Answer: {answer}")
        print(f"Valid: {result}\n")
