# CLAUDE.md — IT Resolution Agent Entry Point

> This file is read automatically by Claude Code when you open this project. It defines the agent's capabilities, available tools, and how to invoke the pipeline.

---

## What This Project Does

This is an IT Resolution Agent. Given a ServiceNow ticket ID, it:

1. Reads the full incident from ServiceNow (via MCP)
2. Searches the internal knowledge base using the raw ticket data
3. Runs a structured diagnostic combining CMDB/change evidence with KB matches
4. Scores solution candidates by confidence
5. Writes a complete step-by-step resolution plan back to the ticket

---

## Available Tools

| Tool | Source | Purpose |
|---|---|---|
| `mcp__servicenow__get_incident` | MCP | Read full incident record |
| `mcp__servicenow__get_cmdb_item` | MCP | Query CI and relationships |
| `mcp__servicenow__get_change_requests` | MCP | Pull change history |
| `mcp__servicenow__get_related_incidents` | MCP | Find similar past incidents |
| `mcp__servicenow__get_knowledge_articles` | MCP | Search ServiceNow KB |
| `mcp__servicenow__add_work_note` | MCP | Post resolution plan to ticket |
| `mcp__servicenow__update_incident` | MCP | Update ticket fields |
| `mcp__servicenow__resolve_incident` | MCP | Close ticket as resolved |
| `search_knowledge_base` | Local | Vector DB semantic search |

---

## Skill Files — Load Order

When processing a ticket, load and execute these skills in sequence:

1. `prompts/TRIAGE_SKILL.md` — Classify the ticket
2. `prompts/SOLUTION_SEARCH_SKILL.md` — Search knowledge base from raw ticket data
3. `prompts/DIAGNOSTIC_SKILL.md` — Investigate root cause using CMDB + KB results
4. `prompts/CONFIDENCE_SCORER_SKILL.md` — Score and gate
5. `prompts/RESOLUTION_WRITER_SKILL.md` — Write the plan

Domain reference (load alongside any skill that uses MCP):
- `skills/SERVICENOW_DOMAIN.md` — ServiceNow data model and field names

---

## How to Invoke

### Process a specific ticket
```
Process ticket INC0012345 using the IT Resolution Agent
```

### Process with dry run (no writes to ServiceNow)
```
Process ticket INC0012345 in dry-run mode — show the resolution plan but do not post to ServiceNow
```

### Process only through diagnostics (no resolution)
```
Run triage and diagnostics on INC0012345 and report findings — do not proceed to solution search
```

### Test the knowledge base
```
Search the knowledge base for "nginx upstream timeout production" and show the top 5 results with scores
```

### Reprocess a ticket with a specific candidate solution
```
Process ticket INC0012345 — diagnostics point to a certificate expiry issue. Focus solution search on certificate renewal procedures.
```

---

## Configuration Reference

All configuration is in `.env`. Key settings:

| Setting | Default | Description |
|---|---|---|
| `AUTO_RESOLVE_ENABLED` | `false` | Allow agent to resolve tickets autonomously |
| `AUTO_RESOLVE_MAX_PRIORITY` | `3` | Only auto-resolve P3 and below |
| `CONFIDENCE_THRESHOLD_HIGH` | `0.85` | Threshold for high-confidence resolution |
| `CONFIDENCE_THRESHOLD_MEDIUM` | `0.65` | Threshold for medium-confidence resolution |
| `HUMAN_GATE_RESOLUTION` | `true` | Require human approval before posting plan |

---

## Output Locations

- **Resolution plan:** Posted as work note on the ServiceNow ticket
- **Run logs:** ServiceNow table `u_agent_run_log`
- **Knowledge gaps:** ServiceNow table `u_knowledge_gaps`
- **Local debug logs:** `./logs/agent_YYYY-MM-DD.log`

---

## Important Constraints

- **Never auto-resolve P1 or P2 incidents** regardless of confidence score
- **Never auto-resolve Security category incidents** — always require human approval
- **Never post resolution plans as customer-visible comments** — use work notes only
- **Never include credentials or API keys in work notes or resolution plans**
- **Always check for change freeze windows** before recommending production changes
- **Always cite source documents** — every resolution step must have a named source
- **Never hardcode or assume incident numbers** — always discover them by reading from `data/extractions/` (scan priority folders and manifests). Instance data, ticket numbers, and CI names change; never pass them as literal arguments in scripts or commands
