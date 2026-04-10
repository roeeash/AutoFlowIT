# IT Resolution Agent — Claude-Powered ITSM Automation

A production-grade agentic system that reads ServiceNow tickets, runs full diagnostics, retrieves context from your internal knowledge base, and outputs verified step-by-step resolution plans — all powered by Claude.

---

## What This System Does

1. **Reads** a ServiceNow incident in full — ticket fields, CMDB data, related CIs, change history, and similar past incidents
2. **Diagnoses** the root cause by cross-referencing live system data with historical patterns
3. **Searches** your indexed knowledge base (runbooks, SOPs, KB articles, vendor docs) using agentic RAG
4. **Ranks** candidate solutions by confidence, grounded in source documents
5. **Outputs** a complete, verified step-by-step resolution plan
6. **Writes back** the plan to the ServiceNow ticket as a structured work note

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Claude Agent                          │
│                  (Orchestration + Reasoning)                 │
└────────────┬──────────────────────────────┬─────────────────┘
             │                              │
     ┌───────▼────────┐           ┌─────────▼──────────┐
     │  Action Layer  │           │  Knowledge Layer    │
     │  (MCP Server)  │           │  (Vector DB + RAG)  │
     │                │           │                     │
     │ • Read ticket  │           │ • Runbooks          │
     │ • Query CMDB   │           │ • SOPs              │
     │ • Get history  │           │ • KB articles       │
     │ • Write notes  │           │ • Vendor docs       │
     │ • Resolve      │           │ • Past resolutions  │
     └───────┬────────┘           └─────────┬───────────┘
             │                              │
     ┌───────▼──────────────────────────────▼───────────┐
     │                  ServiceNow Instance              │
     └───────────────────────────────────────────────────┘
```

### Three Layers

| Layer | Purpose | Technology |
|---|---|---|
| **Action Layer** | Live read/write to ServiceNow | MCP Server |
| **Knowledge Layer** | Document retrieval with semantic search | Vector DB (LanceDB / Chroma / Pinecone) |
| **Intelligence Layer** | Domain expertise, reasoning logic | Claude Skills + System Prompts |

---

## Repository Structure

```
it-resolution-agent/
├── README.md                        ← This file
├── docs/
│   ├── ARCHITECTURE.md              ← Full system design
│   ├── SETUP.md                     ← Installation & configuration
│   ├── KNOWLEDGE_BASE.md            ← Document ingestion guide
│   ├── MCP_CONFIG.md                ← MCP server setup
│   └── DEPLOYMENT.md                ← Production deployment guide
├── prompts/
│   ├── SYSTEM_PROMPT.md             ← Master agent system prompt
│   ├── TRIAGE_SKILL.md              ← Ticket reading + classification
│   ├── DIAGNOSTIC_SKILL.md          ← Root cause analysis logic
│   ├── SOLUTION_SEARCH_SKILL.md     ← RAG search strategy
│   ├── RESOLUTION_WRITER_SKILL.md   ← Step-by-step output format
│   └── CONFIDENCE_SCORER_SKILL.md   ← Solution ranking logic
├── skills/
│   └── SERVICENOW_DOMAIN.md         ← ServiceNow domain expertise
└── CLAUDE.md                        ← Claude Code entry point
```

---

## Quick Start

```bash
# 1. Clone and install
git clone <repo>
cd it-resolution-agent
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your ServiceNow credentials and API keys

# 3. Index your knowledge base
python scripts/ingest_docs.py --source ./knowledge_base/

# 4. Add MCP server to Claude Code
claude mcp add servicenow -- uvx mcp-server-servicenow \
  --instance-url $SERVICENOW_URL \
  --auth-type oauth

# 5. Run on a ticket
claude "Process ticket INC0012345 using the IT Resolution Agent"
```

---

## Key Design Decisions

- **Agentic RAG over static RAG:** Claude decides dynamically which documents to retrieve based on what diagnostics reveal — not just the original ticket text. This prevents drift when root cause differs from ticket description.
- **Two-layer context strategy:** Live ServiceNow data comes through MCP; historical knowledge comes through vector DB. The two most critical reference documents are injected directly into context window.
- **Confidence-gated resolution:** Claude does not write a resolution plan unless it reaches a configurable confidence threshold. Below that threshold, it escalates with its diagnostic findings attached.
- **Human-in-the-loop checkpoints:** Configurable gates at triage, resolution approval, and ticket closure.
