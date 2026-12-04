# Runbook RAG Agent

A lightweight Python Retrieval-Augmented Generation (RAG) agent that answers operational questions using a Markdown-based SRE/DevOps runbook knowledge base. It retrieves relevant runbooks with semantic similarity and uses a Groq-hosted LLM to generate a grounded, structured response with document citations.

> **Project status:** Proof of concept. The current implementation is intentionally simple and uses in-memory embeddings rather than a persistent vector database.

## How it works

1. Load Markdown files matching `runbooks/RB-*.md`.
2. Generate document embeddings with `sentence-transformers/all-MiniLM-L6-v2`.
3. Embed the user's question.
4. Rank all runbooks using cosine similarity and select the top five.
5. Include up to 800 characters from each retrieved document in the LLM context.
6. Ask the configured Groq model to return a JSON response.
7. Filter returned citation IDs so they can only refer to documents included in the retrieved context.

```mermaid
flowchart TD
    A[User question] --> B[all-MiniLM-L6-v2]
    B --> C[Query embedding]
    D[Markdown runbooks] --> E[Document loading]
    E --> F[Document embeddings]
    C --> G[Cosine similarity search]
    F --> G
    G --> H[Top 5 runbooks]
    H --> I[Build context]
    I --> J[Groq chat completion]
    J --> K[Parse JSON response]
    K --> L[Validate citation IDs]
    L --> M[Answer, citations, confidence]
```

## Features

- **Semantic retrieval:** Finds runbooks based on meaning rather than exact keyword matches.
- **Runbook-grounded answers:** Supplies retrieved operational documentation as context to the LLM.
- **Citations:** Returns runbook IDs used by the response and filters out IDs that were not retrieved.
- **Configurable LLM:** Select the Groq model through an environment variable.
- **Interactive CLI:** Ask operational questions from the terminal.
- **Evaluation script:** Runs a small set of expected-citation checks.

## Repository structure

```text
.
├── agent.py                 # Corpus loading, retrieval and Groq RAG agent
├── evaluate.py              # Small citation evaluation suite
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variable template
└── runbooks/
    ├── RB-001_checkout-api-cpu-troubleshooting.md
    ├── RB-002_checkout-api-connection-exhaustion.md
    ├── RB-003_payments-api-cpu-troubleshooting.md
    ├── RB-004_payments-api-connection-exhaustion.md
    ├── RB-005_checkout-api-deployment.md
    ├── RB-006_payments-api-deployment.md
    ├── RB-007_inventory-api-deployment.md
    ├── RB-008_database-troubleshooting.md
    ├── RB-009_monitoring-alerting.md
    ├── RB-010_oncall-escalation.md
    ├── RB-011_customer-communication.md
    └── RB-012_incident-postmortem-2026-08-10.md
```

## Requirements

- Python 3.8+
- A Groq API key
- pip

The embedding model is downloaded by Sentence Transformers on first use, so the first startup requires network access to retrieve the model unless it is already cached.

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/shivamsancc/runbook-RAG.git
cd runbook-RAG
```

### 2. Create and activate a virtual environment

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -m venv .venv
.venv\\Scripts\\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Set your Groq API key and desired model in `.env`:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Get an API key from the [Groq Console](https://console.groq.com/).

**Security:** Never commit your real `.env` file, API keys, or other credentials. If a real credential has ever been committed to the repository, revoke or rotate it; deleting it from the latest file does not remove it from Git history.

## Usage

### Start the interactive agent

Run from the repository root:

```bash
python agent.py
```

Example question:

```text
You: checkout-api is running hot on CPU - what should I check first?
```

The agent prints the retrieved runbook IDs and similarity scores, then returns an answer, cited document IDs, and a confidence label.

Type `exit` to quit.

### Run the evaluation

```bash
python evaluate.py
```

The current evaluation suite contains five questions covering CPU troubleshooting, connection exhaustion, rollback procedures, historical incident lookup, and customer communication policy.

The evaluation compares the returned citation ID set with the expected citation ID set. It does **not** currently measure factual correctness, answer completeness, retrieval recall, hallucination rate, or latency. A passing score should therefore be treated as a basic regression check, not proof of production-grade RAG quality.

## Response format

The agent is prompted to return JSON in this shape:

```json
{
  "answer": "Troubleshooting guidance based on the retrieved runbooks.",
  "cited_doc_ids": ["RB-001"],
  "confidence": "high"
}
```

The confidence value is requested from the LLM and is not independently calibrated. Citation filtering verifies that a cited ID is among the retrieved documents; it does not verify that every claim in the answer is supported by that document.

## Current implementation details and limitations

| Area | Current behavior |
|---|---|
| Document format | Markdown files named `RB-*.md` |
| Chunking | No chunking; each runbook is embedded as one document |
| Embedding model | `all-MiniLM-L6-v2` |
| Embedding persistence | In-memory; embeddings are recomputed on startup |
| Vector search | Brute-force cosine similarity using NumPy |
| Retrieval count | Top 5 documents |
| LLM provider | Groq |
| Default LLM | `openai/gpt-oss-120b` |
| Context length per document | First 800 characters |
| Citation validation | Cited IDs must be in the retrieved set |
| Interface | Interactive command-line application |

### Known limitations

- **Whole-document embeddings:** Long runbooks may contain multiple topics that are not represented well by one embedding.
- **Truncated context:** Only the first 800 characters of each retrieved document are sent to the LLM. Relevant instructions later in a runbook may be missed.
- **No persistent index:** All document embeddings are generated again at startup.
- **No reranking or hybrid search:** Retrieval uses cosine similarity only; there is no keyword/BM25 retrieval or second-stage reranker.
- **Limited citation verification:** The code validates document IDs, not claim-level evidence or quoted source passages.
- **Uncalibrated confidence:** Confidence is generated by the LLM rather than calculated from retrieval quality or a validation process.
- **Small evaluation set:** Five fixed examples are not sufficient to establish general retrieval or answer quality.
- **No authorization layer:** The current CLI does not implement user authentication, tenant isolation, or document-level access controls.

## Potential next steps

The following are possible improvements; they are not implemented in the current repository:

1. Split runbooks into section-aware chunks and retain document ID, heading, and source metadata.
2. Persist embeddings in a vector store such as Qdrant, pgvector, or Elasticsearch.
3. Add hybrid keyword and semantic retrieval, followed by reranking.
4. Pass complete relevant chunks instead of truncating every document to a fixed character count.
5. Return source excerpts and section-level citations for each important recommendation.
6. Add a groundedness check and a clear abstention path when evidence is insufficient.
7. Expand evaluation with retrieval recall@k, precision@k, answer correctness, faithfulness, and latency measurements.
8. Add authentication, tenant isolation, audit logging, and document-level permissions before exposing it as a shared service.
9. Expose the agent through an API for integration with incident-management and observability platforms.

## Dependencies

The project currently uses:

- [Sentence Transformers](https://www.sbert.net/) for text embeddings.
- [Groq Python SDK](https://github.com/groq/groq-python) for LLM requests.
- [NumPy](https://numpy.org/) for vector operations.
- [python-dotenv](https://github.com/theskumar/python-dotenv) for local environment configuration.
- [PyTorch](https://pytorch.org/) as a Sentence Transformers dependency.

## Contributing

When adding a runbook:

1. Create a Markdown file in `runbooks/`.
2. Name it using the existing convention: `RB-NNN_short-description.md`.
3. Give it a unique runbook ID in its title (for example, `RB-013`).
4. Include symptoms, diagnosis, remediation, verification, escalation, and related runbooks where applicable.
5. Add representative questions and expected citations to `evaluate.py`.

Keep operational commands, thresholds, service names, and escalation details accurate for the environment where the runbook will be used. Review instructions for safety before treating them as executable production guidance.

## License

No license file is currently included in this repository. Unless a license is added, the project should not be assumed to grant standard open-source reuse rights.
