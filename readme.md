# TruthGuard-Lite

A lightweight hallucination detection and mitigation framework for Large Language Models (LLMs).  
TruthGuard-Lite wraps a local LLM (Ollama / Llama 3.1) with a multi-stage verification pipeline that scores answer reliability and automatically attempts to correct low-confidence responses.

---

## Overview

Large Language Models frequently generate plausible but factually incorrect information — commonly called **hallucinations**. These errors quietly undermine the reliability of LLM-powered systems.

TruthGuard-Lite is a **middleware reliability layer** that sits between the user and the LLM. It does not modify the model; instead it builds a verification pipeline *around* it to:

- Detect inconsistent or ungrounded responses
- Validate mathematical answers independently
- Produce a numeric confidence score for every answer
- Automatically regenerate responses that fall below the confidence threshold

The final output includes both the **answer** and a **reliability score** with supporting signals.

---

## Architecture

```
User Query
    │
    ▼
Query Classifier          ← determines query type: math / factual / general
    │
    ▼
RAG Retrieval             ← converts query to embedding, searches FAISS, retrieves context
    │
    ▼
LLM Generation            ← Ollama (llama3.1:8b) prompted with query + retrieved context
    │
    ▼
Self-Consistency Detector ← runs LLM 3×, embeds responses, measures cosine similarity
    │
    ▼
Math Validator            ← SymPy solves the expression and compares with LLM answer
    │
    ▼
Confidence Scoring        ← aggregates all signals into a 0–100 score
    │
    ▼
Mitigation                ← if score < 60, regenerates with a verification prompt
    │
    ▼
CLI Output
```

---

## Modules

### 1. Query Classifier — `modules/classifier.py`

Determines the query type using keyword rules so downstream modules know which validators to apply.

| Type | Trigger keywords | Validators applied |
|------|------------------|--------------------|
| `math` | solve, calculate, compute, equation, derivative … | Math Validator |
| `factual` | who, when, where, which, what year … | RAG + Self-Consistency |
| `general` | (everything else) | Self-Consistency |

```python
if any(k in query for k in ["solve", "calculate", "compute"]):
    query_type = "math"
elif any(k in query for k in ["who", "when", "where", "which"]):
    query_type = "factual"
else:
    query_type = "general"
```

---

### 2. RAG Retrieval — `modules/rag.py`

Reduces hallucinations by grounding the LLM prompt in retrieved documents.

**Pipeline:**
1. Convert the user query to an embedding with **SentenceTransformers**
2. Search the **FAISS** vector index for the top-k most relevant documents
3. Inject retrieved text into the LLM prompt as context

If no relevant documents are found the confidence score is penalised (−20).

---

### 3. LLM Generation — `modules/llm.py`

Calls a local **Ollama** instance (`http://localhost:11434`) and generates an answer.

**Prompt structure:**
```
Use the following context to answer the question.

Context:
{retrieved_documents}

Question:
{user_query}
```

---

### 4. Self-Consistency Detector — `modules/self_consistency.py`

Detects hallucinations by checking whether the model is consistent with itself.

1. Generate **3 responses** to the same query
2. Embed each response with SentenceTransformers
3. Calculate **cosine similarity** between all pairs
4. Average similarity → confidence signal

| Avg. Similarity | Interpretation | Score impact |
|-----------------|----------------|-------------|
| ≥ 0.85 | Confident — consistent responses | 0 |
| 0.70 – 0.85 | Uncertain — some variation | −15 |
| < 0.70 | Inconsistent — likely hallucination | −30 |

---

### 5. Math Validator — `modules/math_validator.py`

Independently verifies answers to mathematical queries using **SymPy**.

1. Classifier flags query as `math`
2. Extract the symbolic expression from the query
3. Solve with SymPy
4. Compare SymPy result against the LLM answer
5. Mismatch → flag as incorrect, −40 confidence penalty

**Example:**
```
Query:       Solve 2x + 5 = 15
LLM answer:  x = 4
SymPy:       x = 5   ← MISMATCH → confidence −40
```

---

### 6. Confidence Scoring — `modules/confidence.py`

Aggregates all verification signals into a single **0–100 score**.

```python
confidence = 100

if self_consistency_similarity < 0.70:
    confidence -= 30
elif self_consistency_similarity < 0.85:
    confidence -= 15

if not rag_context_found:
    confidence -= 20

if math_validation_failed:
    confidence -= 40
```

---

### 7. Mitigation — `modules/mitigation.py`

If `confidence < 60`, the system attempts a second generation using a correction prompt:

```
Verify your previous answer carefully and correct any mistakes using the provided context.
```

The corrected answer replaces the original before output.

---

## Expected Folder Structure

```
truthguard/
├── main.py                    # CLI entry point
├── requirements.txt
│
├── modules/
│   ├── classifier.py          # Query type detection
│   ├── rag.py                 # FAISS retrieval + embedding
│   ├── llm.py                 # Ollama API wrapper
│   ├── self_consistency.py    # Multi-sample similarity check
│   ├── math_validator.py      # SymPy-based math verification
│   ├── confidence.py          # Score aggregation
│   └── mitigation.py          # Low-confidence regeneration
│
├── data/
│   └── documents/             # Source documents for RAG index
│
├── docs/
│   └── research.md            # Research notes and references
│
├── experiments/
│   └── notes.md               # Experiment logs
│
├── tracker.md                 # Step-by-step implementation tracker
├── README.md
└── project_structure.md
```

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/truthguard-lite.git
cd truthguard-lite
```

### 2. Create and activate virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install and configure Ollama

Download from <https://ollama.com>, then pull the model:

```bash
ollama pull llama3.1:8b
```

---

## Usage

```bash
python main.py
```

### Example — factual query

```
Enter your question:
> When was the Eiffel Tower built?

Answer:
The Eiffel Tower was completed in 1889.

Confidence Score: 86%

Signals:
  Self-Consistency : High  (similarity 0.91)
  RAG Evidence     : Found
  Math Validation  : N/A
```

### Example — hallucination detected

```
Enter your question:
> What is the capital of Australia?

Answer:
Sydney

Confidence Score: 42%
⚠ Warning: Possible hallucination detected

Signals:
  Self-Consistency : Low   (similarity 0.61)
  RAG Evidence     : Not found
  Math Validation  : N/A
```

### Example — math validation

```
Enter your question:
> Solve 2x + 5 = 15

Answer:
x = 5

Confidence Score: 95%

Signals:
  Self-Consistency : High  (similarity 0.94)
  RAG Evidence     : N/A
  Math Validation  : Passed (SymPy: x = 5)
```

---

## Tech Stack

| Library | Role |
|---------|------|
| Python | Core language |
| Ollama | Local LLM runtime (`llama3.1:8b`) |
| SentenceTransformers | Query and response embeddings |
| FAISS | Vector similarity search |
| SymPy | Symbolic math solver |
| NumPy | Numerical operations |
| Scikit-learn | Cosine similarity utilities |
| FastAPI / Uvicorn | Dev API server (used during testing) |

---

## Future Improvements

- Semantic entropy-based hallucination detection
- Embedding geometry analysis
- Web / API interface instead of CLI only
- Expanded evaluation dataset with ground-truth answers
- Automatic citation and source verification

---

# Research Inspiration

This project was inspired by several research papers studying hallucination
detection and mitigation in Large Language Models.

While TruthGuard‑Lite implements a simplified prototype due to time constraints,
the architecture is influenced by ideas proposed in the following works.

## Papers

1. **Self‑Consistency based hallucination detection**
   - Introduces methods for detecting hallucinations by generating multiple
     responses and measuring semantic agreement.

2. **Embedding Geometry Analysis of LLM Hallucinations**
   - Explores how hallucinations can be identified through embedding space
     structure and cluster behavior.

3. **Hallucination Taxonomy in Code Generation**
   - Studies hallucination types in code generation and proposes
     retrieval‑augmented generation (RAG) as a mitigation strategy.

These works inspired the design of the following components in this project:

- Self‑consistency hallucination detection
- Retrieval‑Augmented Generation (RAG)
- Verification‑based reliability scoring

---

## Project Status

Active development — see [tracker.md](tracker.md) for the step-by-step implementation progress.