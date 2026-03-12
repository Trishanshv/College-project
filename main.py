from fastapi import FastAPI
import requests

app = FastAPI()

OLLAMA_URL = "http://localhost:11434/api/generate"

def query_llm(prompt, temperature=0.7):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": "llama3.1:8b",
            "prompt": prompt,
            "temperature": temperature,
            "stream": False
        }
    )
    return response.json()["response"]

@app.get("/ask")
def ask(question: str):
    answer = query_llm(question)
    return {"question": question, "answer": answer}
