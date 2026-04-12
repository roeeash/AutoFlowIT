# Architecture

## Three Layers

| Layer | Purpose | Technology |
|---|---|---|
| **Action Layer** | Live read/write to ServiceNow | MCP Server |
| **Knowledge Layer** | Document retrieval with semantic search | Vector DB (LanceDB / Chroma / Pinecone) |
| **Intelligence Layer** | Domain expertise, reasoning logic | Claude Skills + System Prompt |

---

## Data Flow

```
TRIGGER (webhook / poll / manual)
    │
    ▼
[TRIAGE / EXTRACTION]
    • Read full incident via MCP
    • Extract entities, classify, identify patterns
    • Enrich with CMDB CI data, relationships, recent changes
    │
    ▼
[KNOWLEDGE SEARCH]
    • Build queries from raw extraction data (CI, description, category)
    • Execute tiered vector DB searches
    • Query ServiceNow KB articles
    • Score and rank candidate solutions
    │
    ▼
[DIAGNOSTICS]
    • Query CMDB for affected CI + dependency chain
    • Pull change requests from last 72 hours
    • Search similar resolved incidents (90 days)
    • Integrate KB search results as first-class evidence
    • Rank root cause candidates with resolution paths
    │
    ▼
[CONFIDENCE SCORING]
    • Score each candidate solution (0.0–1.0)
    • Apply threshold: ≥0.65 → plan, <0.65 → escalate
    • Assess blast radius and reversibility
    │
    ▼
[RESOLUTION PLAN]
    • Generate step-by-step plan from source documents
    • Every step cites a source
    • Includes prerequisites, verification, rollback
    │
    ▼
[WRITE BACK]
    • Post plan as internal work note (never customer-visible)
    • Update ticket state and assignment
    • Auto-resolve only if enabled AND confidence ≥ 0.85 AND priority ≤ P3
```

---

## Confidence Thresholds

| Score | Action |
|---|---|
| 0.85–1.0 | Generate plan. Auto-resolve if configured. |
| 0.65–0.84 | Generate plan. Assign for human review before execution. |
| 0.40–0.64 | Post diagnostic findings only. Escalate to Tier 2. |
| 0.00–0.39 | Escalate immediately. Flag knowledge gap. |

Thresholds are configurable per category in `config/thresholds.yaml`.

---

## MCP Server Options

| Option | Best For |
|---|---|
| `github.com/echelon-ai-labs/servicenow-mcp` | Any ServiceNow version, full customization |
| ServiceNow Native MCP (Zurich Patch 4+) | Governed enterprise, full audit trail |
| Composio | Fastest setup, handles OAuth automatically |

---

## Vector DB Options

| Option | Best For |
|---|---|
| LanceDB | Self-hosted, no infrastructure needed |
| Chroma | Small-medium teams, simple Python API |
| Pinecone | Enterprise scale, managed service |

---

## Security Model

- All credentials stored in environment variables only
- MCP OAuth tokens in encrypted secret store (Vault / AWS Secrets Manager)
- Vector DB is read-only for the agent; writes only via admin ingestion pipeline
- All agent actions logged to `u_agent_run_log` in ServiceNow
- Agent service account has minimum required permissions (itil + cmdb_read + change_reader + kb_reader)
