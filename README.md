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
