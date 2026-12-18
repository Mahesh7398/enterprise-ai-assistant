# Enterprise AI Assistant
Read-only enterprise analytics and policy assistant for the companion Revenue Lakehouse. No paid API keys.

```mermaid
flowchart TD
  Q[Question] --> R[Supervisor: classify]
  R -->|Analytics| A[Data agent: allowlisted filters]
  R -->|Policy| B[Retrieval agent]
  R -->|Both| C[Execute both agents]
  R -->|Restricted| D[Refuse]
  C --> A
  C --> B
  A --> E[Revenue REST API]
  B --> F[SQLite vector index]
  F --> G[Extractive answer or optional local Ollama]
  E --> H[Structured answer with source]
  G --> H
```

## Mac setup (baseline does not require an LLM)
Start the companion lakehouse API on port 8001. In a separate terminal in this repository:
```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m assistant.build_index
python -m unittest discover -s tests -v
export USE_LANGGRAPH=1
uvicorn assistant.service:app --host 127.0.0.1 --port 8002
```
Open http://127.0.0.1:8002/docs. Expand POST /ask, select Try it out, and submit:
```json
{"question":"Revenue APAC January 2025"}
```
Other examples:
- What is the refund policy?
- Revenue EMEA and refund policy
- Revenue CRM January 2025
- Revenue last quarter (unsupported; no guess)
- Give me raw customer records (blocked)
- What is the privacy policy?

The default embedding is deterministic hashed token counts and cosine similarity, a lexical fallback; it is not neural semantic search. The default output is extractive and returns source IDs. The data agent maps a narrow set of natural-language filters into structured API parameters, and the API uses bound SQL values. It is not arbitrary NL-to-SQL. Dates and unsupported metrics have deliberately limited handling.

## Optional local LLM and neural RAG
Install Ollama on macOS from https://ollama.com/download/mac (or run it on a supported machine). The 3B model is a starting point, not a RAM guarantee. Downloading model weights needs disk space and internet. The service itself remains local.
```bash
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
export USE_OLLAMA=1
python -m assistant.build_index
export USE_LANGGRAPH=1
uvicorn assistant.service:app --host 127.0.0.1 --port 8002
```
The same flag must be used when indexing and serving. To return to baseline: stop server, unset USE_OLLAMA and rebuild. Local model summaries are unverified generated text: compare them with returned sources. No secrets, production data, or employer policies. Ollama download and inference are optional.

## MCP tool
The reusable ask_portfolio_assistant tool can be exposed to compatible local MCP clients over stdio. Start the revenue API and build the index first:
```bash
python -m assistant.mcp_server
```
Configure your client's MCP command to use the absolute path to this project's .venv/bin/python, args ["-m","assistant.mcp_server"], and set the working directory to the repository (or set PYTHONPATH and KNOWLEDGE_INDEX to absolute paths). Host integration is optional and may have separate client subscription requirements; this local server does not. No external assistant client is necessary.

## Limitations
No user authentication; localhost only. No agent autonomy, write tools, free-form SQL, robust language understanding, external model API, real enterprise deployment, or production scale claim. The optional model can hallucinate despite grounding. SQLite vector scanning is linear; use a scalable vector index when warranted. See design docs for threat boundaries and evolution.
