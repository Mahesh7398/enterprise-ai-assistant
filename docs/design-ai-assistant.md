# Design: bounded enterprise data and policy assistant
**Status:** local prototype; optional neural RAG and LangGraph/MCP integrations.  
**Audience:** data/AI platform engineers.  
**Problem:** a fictional business team needs consistent aggregate metrics and evidence-backed policy answers without unrestricted model access to operational data.

## 1. Requirements
Support questions about recorded aggregate revenue/order counts and fictional policy documents. A single question can invoke both. Return typed data plus source excerpts, handle missing or unavailable evidence without inventing data, and prevent arbitrary SQL execution. Local-only setup and no mandatory paid API. Never process employer data or credentials. User-facing limitations must distinguish lexical extraction from neural RAG.

## 2. Components and request flow
```mermaid
flowchart TD
    Q[POST /ask] --> R[Supervisor: rule classifier]
    R -->|data| DA[Data agent]
    R -->|knowledge| KA[Knowledge agent]
    R -->|both| DA
    R -->|both| KA
    R -->|blocked| X[Restricted response]
    DA --> F[Constrained filter parser]
    F --> REST[Revenue API]
    KA --> V[Vector search over SQLite]
    V --> E[Extractive or optional Ollama answer]
    REST --> O[Structured response]
    E --> O
```
Input question length 3–500. Supervisor selects data, knowledge, both or blocked via explicit rules; it never grants new abilities. Python orchestrator is default; optional LangGraph adapter makes branches explicit. Data agent uses only controlled localhost REST parameters and formats integer cents. The knowledge agent compares an embedded query with indexed fictional document chunks. Responses preserve independent data/knowledge slots, so service failure in one branch need not erase the other.

Index build: read Markdown documents, chunk into <=800 characters, generate vectors, store identifier (filename#chunk), text and vector in SQLite transaction with model name. Query: embed input with same model, cosine score, threshold 0.12, top two results. A model mismatch requires rebuild. Default hashing is lexical, not neural embeddings. Optional Ollama provides nomic-embed-text vectors and qwen2.5:3b generation over retrieved excerpts. Model output is explicitly unverified; evidence is returned separately. There is no automatic entailment or factual verification. Fixed-length chunks simplify the example and may split sentences.

## 3. APIs and tools
POST /ask receives {"question":"Revenue APAC January 2025"}. Response has route plus data/knowledge fields, filter metadata, source IDs/excerpts and rows. GET /health reports index presence and workflow mode (not a full dependency health check). MCP exposes ask_portfolio_assistant(question) via stdio using the same orchestration code, not a separate logic path. A compatible host can integrate the tool; no Copilot or Claude client account is necessary or tested. Host authentication is deployment-specific.

## 4. Alternatives
| Decision | Chosen | Alternative | Rationale |
|---|---|---|---|
| Routing | Explicit deterministic rules | LLM planner | Predictable testability; limited language coverage |
| Workflow | Python + optional LangGraph | Autonomous agents | Bounded execution and easy debugging |
| Retrieval | SQLite vectors + cosine | FAISS / managed vector search | No additional database; linear scan |
| Generation | Extractive or local Ollama | Hosted LLM | No API subscription, local privacy; variable model quality |
| Data access | Typed parameter API | Arbitrary model-generated SQL | Reduced attack surface; fewer question types |

## 5. Security and failure strategy
Untrusted documents and questions are data, not tool instructions. The LLM is isolated to knowledge synthesis, cannot call tools, cannot execute SQL, and has no credentials. Regex screening is not an authorization boundary; the actual boundary is a read-only API with fixed SQL and parameter binding. Bind services to localhost only. No authentication, authz, rate limiting or per-user document access in local version. A model may hallucinate or quote irrelevant evidence; explicitly show extracts. Production requires identity, document-level ACL enforcement before vector retrieval, tool permissions, content sanitization, query auditing and red-team tests.

If the Revenue API is unavailable, report unavailability without fabricated values. If index is absent or embedding model differs, return a knowledge outage. If retrieval has no hit above threshold, decline. OLLAMA timeout is 120 seconds; local service must be restarted or switched to extraction on failure. Mixed-route responses retain independent results. No production retry or backoff is provided.

## 6. Evaluation and scale
Automated tests cover routing, correct cents formatting, filter rejection, no fabricated outage data, vector ID retrieval, mismatched vector dimensions, request validation, optional LangGraph branches. A future evaluation set should measure retrieval recall@k against labeled sources, unsupported-intent refusal, answer factuality and p95 latency at defined concurrency. Current small corpus and fixture tests do not demonstrate production accuracy or throughput. To scale: semantic chunking, vector database and approximate nearest-neighbor index, versioned ingestion, document ACL-aware retrieval, caching keyed by principal/data version, horizontal API workers, tracing and offline evaluations. Introduce LLM planning only behind a validated intent schema and fixed permissioned tool list.

## 7. Open issues
No production deployment; default lexical fallback, optional local LLM; simple classifier can misroute or fail to recognize unsupported phrasing; no cross-user sessions; no free-form SQL. The neural model and host integration are optional and require separate smoke tests.

## 8. Relative similarity filtering

Retrieval applies a relative similarity cutoff of 82% of the
highest-ranked document's score, in addition to the absolute
minimum similarity threshold.

This reduces weaker retrieved context before LLM generation.

In a verified neural retrieval test, the refund policy scored
0.783 and an unrelated support document scored 0.551.
The relative cutoff retained the refund policy and excluded
the unrelated support document.

This threshold is a heuristic and requires broader evaluation
before production deployment.
