"""
LLM wrapper module for querying Ollama locally.
"""

import requests
import json

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.1:8b"


def query_llm(prompt: str, temperature: float = 0.55) -> str:
    """
    Query the Ollama LLM with a given prompt.
    
    Args:
        prompt: The input prompt to send to the LLM
        temperature: Controls randomness of the output (0.0 - 1.0), default 0.55 for optimal consistency
    
    Returns:
        The LLM's response as a string, or an error message if connection fails
    """
    try:
        payload = {
            "model": MODEL,
            "prompt": prompt,
            "temperature": temperature,
            "stream": False
        }
        
        response = requests.post(OLLAMA_URL, json=payload, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        return result.get("response", "").strip()
    
    except requests.exceptions.ConnectionError:
        return f"Error: Could not connect to Ollama at {OLLAMA_URL}. Is Ollama running?"
    except requests.exceptions.Timeout:
        return "Error: Request to Ollama timed out after 60 seconds."
    except requests.exceptions.HTTPError as e:
        return f"Error: HTTP error from Ollama: {e.response.status_code}"
    except (json.JSONDecodeError, KeyError):
        return "Error: Invalid response format from Ollama."
    except Exception as e:
        return f"Error: Unexpected error querying Ollama: {str(e)}"


if __name__ == "__main__":
    # Test the LLM
    print("Testing query_llm()...")
    test_prompt = "What is 2+2?"
    result = query_llm(test_prompt)
    print(f"Prompt: {test_prompt}")
    print(f"Response: {result}")
