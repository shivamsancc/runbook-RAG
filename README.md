<div align="center">

# Runbook RAG

### Operational knowledge, retrieved when incidents happen.

A lightweight **Retrieval-Augmented Generation (RAG)** agent that searches SRE/DevOps runbooks and uses an LLM to turn relevant operational knowledge into structured answers with runbook references.

<p>
  <img src="https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.8+"/>
  <img src="https://img.shields.io/badge/RAG-Semantic%20Retrieval-6C5CE7?style=for-the-badge" alt="Semantic retrieval"/>
  <img src="https://img.shields.io/badge/LLM-Groq-F55036?style=for-the-badge" alt="Groq"/>
  <img src="https://img.shields.io/badge/Knowledge%20Base-12%20Runbooks-0F9D8A?style=for-the-badge" alt="12 runbooks"/>
  <img src="https://img.shields.io/badge/Stage-Proof%20of%20Concept-orange?style=for-the-badge" alt="Proof of concept"/>
</p>

[Quick start](#-quick-start) · [Architecture](#-architecture) · [Runbooks](#-runbook-library) · [Evaluation](#-evaluation) · [Roadmap](#-roadmap)

</div>

---

## The idea

Operational knowledge is most useful when it is available at the moment an engineer needs it.

Runbook RAG provides a small, understandable pipeline:

- Ask a question in natural language.
- Retrieve the most relevant operational runbooks.
- Give the retrieved material to an LLM as context.
- Return an answer with references to the runbooks selected for that question.

It is a **runbook retrieval and answer-generation proof of concept**, not a monitoring system or an autonomous remediation engine.

## At a glance

| <div align="center">12</div> | <div align="center">5</div> | <div align="center">1</div> |
|:---:|:---:|:---:|
| **Markdown runbooks** | **Top documents retrieved** | **Interactive CLI** |
| Operational knowledge base | Per question | Simple local interface |

| Component | Technology |
|---|---|
| Language | Python |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Similarity | Cosine similarity with NumPy |
| LLM provider | Groq |
| Default model | `openai/gpt-oss-120b` |
| Knowledge source | Markdown runbooks |
| Interface | Command-line agent |

---

## Architecture

The implementation has two paths that meet at retrieval: the question is embedded at query time, while the runbook corpus is loaded and embedded when the agent starts.

```mermaid
flowchart TB
    subgraph INPUT["01 · INPUT"]
        Q["Engineer asks a question"]
    end

    subgraph KNOWLEDGE["02 · KNOWLEDGE BASE"]
        MD["12 Markdown runbooks"]
        LOAD["Load RB-*.md files"]
        EMBED_DOC["all-MiniLM-L6-v2<br/>Document embeddings"]
        MD --> LOAD --> EMBED_DOC
    end

    subgraph RETRIEVAL["03 · RETRIEVAL"]
        EMBED_Q["Embed the question"]
        SEARCH["Cosine similarity"]
        TOP["Top 5 relevant runbooks"]
        Q --> EMBED_Q --> SEARCH
        EMBED_DOC --> SEARCH
        SEARCH --> TOP
    end

    subgraph GENERATION["04 · ANSWER GENERATION"]
        CTX["Build context<br/>up to 800 chars per document"]
        LLM["Groq chat completion"]
        PARSE["Parse structured JSON"]
        CHECK["Filter citation IDs<br/>against retrieved documents"]
        TOP --> CTX --> LLM --> PARSE --> CHECK
    end

    subgraph OUTPUT["05 · OUTPUT"]
        A["Operational answer"]
        C["Runbook references"]
        CONF["LLM-provided confidence"]
        CHECK --> A
        CHECK --> C
        CHECK --> CONF
    end

    classDef input fill:#E8F1FF,stroke:#3973C6,color:#16345C
    classDef knowledge fill:#E8F7F2,stroke:#269A76,color:#124D3B
    classDef retrieval fill:#F1ECFF,stroke:#8064C9,color:#38276C
    classDef generation fill:#FFF3E5,stroke:#D58A32,color:#68400F
    classDef output fill:#EAF6EA,stroke:#4E9B55,color:#214D25

    class Q input
    class MD,LOAD,EMBED_DOC knowledge
    class EMBED_Q,SEARCH,TOP retrieval
    class CTX,LLM,PARSE,CHECK generation
    class A,C,CONF output
```

### The request lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor Engineer
    participant Agent as Python RAG Agent
    participant Index as In-memory Runbook Corpus
    participant Groq as Groq LLM

    Engineer->>Agent: Ask an operational question
    Agent->>Agent: Embed question
    Agent->>Index: Search by cosine similarity
    Index-->>Agent: Top 5 runbooks + scores
    Agent->>Agent: Build context (800 chars per runbook)
    Agent->>Groq: Prompt + retrieved context
    Groq-->>Agent: JSON answer + citation IDs + confidence
    Agent->>Agent: Keep citations from retrieved set
    Agent-->>Engineer: Answer + references + confidence
```

---

## How retrieval works

<details>
<summary><strong>1. Load and embed the runbook corpus</strong></summary>

At startup, the agent reads Markdown files matching `runbooks/RB-*.md`. Each runbook is represented by one embedding generated with `all-MiniLM-L6-v2`.

</details>

<details>
<summary><strong>2. Convert the question into a vector</strong></summary>

The same embedding model converts the user's question into a vector so it can be compared with the runbook vectors.

</details>

<details>
<summary><strong>3. Rank the runbooks</strong></summary>

The implementation calculates cosine similarity using NumPy and selects the five highest-scoring runbooks.

</details>

<details>
<summary><strong>4. Generate an answer with retrieved context</strong></summary>

The selected documents are added to the prompt. The current implementation includes up to the first 800 characters of each retrieved runbook and asks Groq to return structured JSON.

</details>

<details>
<summary><strong>5. Keep citations within the retrieved set</strong></summary>

The agent filters the LLM's citation IDs against the IDs of the documents retrieved for that question. This prevents references to documents that were not supplied to the model, but does not yet verify every answer claim against source passages.

</details>

---

## Runbook library

The knowledge base currently contains 12 operational runbooks across troubleshooting, deployments, monitoring, incident response, and postmortems.

| ID | Runbook | Area |
|---|---|---|
| RB-001 | Checkout API CPU troubleshooting | Troubleshooting |
| RB-002 | Checkout API connection exhaustion | Troubleshooting |
| RB-003 | Payments API CPU troubleshooting | Troubleshooting |
| RB-004 | Payments API connection exhaustion | Troubleshooting |
| RB-005 | Checkout API deployment and rollback | Deployment |
| RB-006 | Payments API deployment | Deployment |
| RB-007 | Inventory API deployment | Deployment |
| RB-008 | Database troubleshooting | Database |
| RB-009 | Monitoring and alerting | Observability |
| RB-010 | On-call escalation | Incident response |
| RB-011 | Customer incident communication | Incident response |
| RB-012 | Incident postmortem — 2026-08-10 | Postmortem |

### Knowledge domains

```mermaid
mindmap
  root((Runbook Library))
    Troubleshooting
      CPU
      Connection exhaustion
      Database
    Deployments
      Checkout
      Payments
      Inventory
      Rollback
    Operations
      Monitoring and alerting
      On-call escalation
    Incident management
      Customer communication
      Postmortem
```

---

## Quick start

### Prerequisites

- Python 3.8+
- pip
- A Groq API key

> The embedding model is downloaded by Sentence Transformers on first use. The first startup therefore needs network access unless the model is already cached locally.

### 1 · Clone

```bash
git clone https://github.com/shivamsancc/runbook-RAG.git
cd runbook-RAG
```

### 2 · Create a virtual environment

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3 · Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4 · Configure the environment

```bash
cp .env.example .env
```

Add your credentials and model to `.env`:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Get an API key from the [Groq Console](https://console.groq.com/).

**Credential safety:** Never commit a real `.env` file, API key, or other secret. If a real credential has ever been committed, revoke or rotate it; removing it from the latest version does not erase it from Git history.

### 5 · Ask your first question

```bash
python agent.py
```

Try asking:

```text
checkout-api is running hot on CPU — what should I check first?
```

The agent prints retrieved runbook IDs and similarity scores, then returns its answer, cited document IDs, and confidence label. Type `exit` to quit.

---

## Example response contract

The agent is prompted to return a JSON object in this shape:

```json
{
  "answer": "Troubleshooting guidance based on the retrieved runbooks.",
  "cited_doc_ids": ["RB-001"],
  "confidence": "high"
}
```

| Field | Meaning |
|---|---|
| `answer` | Generated operational guidance |
| `cited_doc_ids` | Runbook IDs selected as citations |
| `confidence` | Confidence label generated by the LLM |

> **Important:** The confidence value is not calibrated. Citation filtering checks that a cited ID belongs to the retrieved set; it does not prove that every statement in the answer is supported by the cited runbook.

---

## Evaluation

Run the current evaluation suite:

```bash
python evaluate.py
```

It contains five fixed questions covering:

- Checkout API CPU troubleshooting
- Connection exhaustion
- Safe checkout rollback
- Historical incident root cause
- Customer incident communication

The script compares the returned citation ID set with the expected citation ID set.

**What this evaluation tells us:** whether the expected runbook IDs were cited for these five test questions.

**What it does not tell us:** factual correctness, answer completeness, retrieval recall, hallucination rate, groundedness, or latency. A passing result is a basic citation regression check—not evidence of production-grade RAG quality.

---

## Project structure

```text
runbook-RAG/
├── agent.py                 # Corpus loading, retrieval and Groq RAG agent
├── evaluate.py              # Citation evaluation suite
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variable template
└── runbooks/
    ├── RB-001_*.md
    ├── RB-002_*.md
    ├── RB-003_*.md
    ├── RB-004_*.md
    ├── RB-005_*.md
    ├── RB-006_*.md
    ├── RB-007_*.md
    ├── RB-008_*.md
    ├── RB-009_*.md
    ├── RB-010_*.md
    ├── RB-011_*.md
    └── RB-012_*.md
```

## Current implementation & boundaries

| Capability | Current implementation |
|---|---|
| Runbook format | Markdown files named `RB-*.md` |
| Chunking | No chunking; one embedding per runbook |
| Embedding model | `all-MiniLM-L6-v2` |
| Embedding storage | In-memory; recomputed at startup |
| Similarity search | Brute-force cosine similarity with NumPy |
| Retrieval depth | Top 5 documents |
| LLM provider | Groq |
| Default LLM | `openai/gpt-oss-120b` |
| Context budget | First 800 characters per retrieved document |
| Citation validation | Citation IDs filtered against retrieved IDs |
| Interface | Interactive CLI |

### Known limitations

| Limitation | Why it matters |
|---|---|
| Whole-document embeddings | A single vector may not represent every procedure in a long runbook. |
| Context truncation | Useful instructions beyond the first 800 characters may not reach the LLM. |
| No persistent index | Embeddings are recomputed every time the agent starts. |
| No hybrid retrieval or reranking | Search relies on semantic cosine similarity alone. |
| Document-level citations only | There is no claim-level evidence or source-span verification. |
| LLM-generated confidence | Confidence is not independently measured or calibrated. |
| Small evaluation set | Five examples cannot establish broad retrieval or answer quality. |
| No authorization layer | No user authentication, tenant isolation, or document-level access controls are implemented. |

---

## Roadmap

The items below are **potential improvements**, not features already implemented.

```mermaid
flowchart LR
    A["Current POC"] --> B["Section-aware chunking"]
    B --> C["Persistent vector index"]
    C --> D["Hybrid retrieval + reranking"]
    D --> E["Evidence-level citations"]
    E --> F["Evaluation & groundedness"]
    F --> G["API + access controls"]
```

| Priority area | Potential improvement |
|---|---|
| Retrieval quality | Section-aware chunking with document, heading, and source metadata |
| Indexing | Persistent vector store such as Qdrant, pgvector, or Elasticsearch |
| Search | Hybrid keyword + semantic retrieval, followed by reranking |
| Context | Pass complete relevant chunks instead of fixed-length document prefixes |
| Evidence | Return source excerpts and section-level citations |
| Reliability | Groundedness checks and an abstention path when evidence is insufficient |
| Evaluation | Recall@k, precision@k, answer correctness, faithfulness, and latency |
| Enterprise readiness | Authentication, tenant isolation, audit logging, and document permissions |
| Integration | API interface for incident-management and observability platforms |

---

## Dependencies

- [Sentence Transformers](https://www.sbert.net/) — text embeddings
- [Groq Python SDK](https://github.com/groq/groq-python) — LLM requests
- [NumPy](https://numpy.org/) — vector operations
- [python-dotenv](https://github.com/theskumar/python-dotenv) — environment configuration
- [PyTorch](https://pytorch.org/) — Sentence Transformers dependency

## Add a runbook

1. Add a Markdown file under `runbooks/`.
2. Follow the naming convention: `RB-NNN_short-description.md`.
3. Assign a unique runbook ID in the document title (for example, `RB-013`).
4. Where applicable, document symptoms, diagnosis, remediation, verification, escalation, and related runbooks.
5. Add representative questions and expected citation IDs to `evaluate.py`.

Keep commands, thresholds, service names, and escalation details accurate for the target environment. Review operational instructions for safety before using them in production.

## License

No license file is currently included. Until a license is added, do not assume the repository grants standard open-source reuse rights.

---

<div align="center">

**Runbook RAG** · A small foundation for runbook-aware operational assistance.

<sub>Built with Python · Sentence Transformers · Groq</sub>

</div>
