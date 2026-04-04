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
    # Pattern for simple equations: "2x+5=15", "x^2=9", etc.
    patterns = [
        r'(\d*[a-zA-Z][\w\+\-\*\/\^\d\(\)]*=[\w\+\-\*\/\^\d\(\)]*)',  # algebraic
        r'(\d+[\+\-\*\/]\d+)',  # arithmetic
    ]
    
    for pattern in patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if match:
            return match.group(1)
    
    return None


def solve_with_sympy(equation_str: str) -> str | None:
    """
    Parse and solve a mathematical equation using SymPy.
    
    Args:
        equation_str: The equation as a string (e.g., "2x + 5 = 15")
        
    Returns:
        Solution as a string, or None if solving fails
    """
    try:
        # Clean up the equation
        equation_str = equation_str.strip().replace('^', '**')
        
        # Split by equals sign
        if '=' in equation_str:
            left, right = equation_str.split('=')
            left = left.strip()
            right = right.strip()
            
            # Try to identify the variable
            var_match = re.search(r'[a-zA-Z]+', left)
            if not var_match:
                return None
            
            var_name = var_match.group(0)
            var = symbols(var_name)
            
            # Parse expressions
            try:
                left_expr = parse_expr(left, transformations=(standard_transformations + (implicit_multiplication_application,)))
                right_expr = parse_expr(right, transformations=(standard_transformations + (implicit_multiplication_application,)))
                
                # Create equation and solve
                equation = Eq(left_expr, right_expr)
                solutions = solve(equation, var)
                
                if solutions:
                    # Format the solution
                    if len(solutions) == 1:
                        return str(solutions[0])
                    else:
                        return str(solutions)
                else:
                    return None
                    
            except Exception:
                # If parsing fails, try simpler approach
                return None
        
        # If no equals sign, try to evaluate the expression
        else:
            expr = parse_expr(equation_str, transformations=(standard_transformations + (implicit_multiplication_application,)))
            result = simplify(expr)
            return str(result)
            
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
        
        # Check if LLM answer contains the correct solution
        llm_answer_lower = llm_answer.lower().strip()
        correct_answer_str = str(correct_answer).lower().strip()
        
        # Simple substring matching
        if correct_answer_str in llm_answer_lower:
            return True
        
        # Try to extract number from LLM answer
        numbers = re.findall(r'-?\d+\.?\d*', llm_answer)
        if numbers:
            for num in numbers:
                if num == correct_answer_str or float(num) == float(correct_answer_str):
                    return True
        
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
