# Pipeline Status

Last updated: 2026-04-10

---

## Stage Overview

| Stage | Status | Script | Output |
|---|---|---|---|
| **Stage 1: Extraction** | Complete | `scripts/extract_ticket.py` | `data/extractions/{priority_folder}/{INC}_raw.json` |
| **Stage 2: Diagnostics** | Complete | `scripts/run_diagnostics.py` | `data/diagnostics/{priority_folder}/{INC}_diagnostic.json` |
| **Stage 3: Knowledge Search** | Not started | — | — |
| **Stage 4: Confidence Scoring** | Not started | — | — |
| **Stage 5: Resolution Plan** | Not started | — | — |

---

## Stage 1: Extraction

Extracts incident records from ServiceNow via Table API, enriches them with CMDB CI data, relationships, recent changes, and similar incidents.

### Modes

- `--all` — extract all incidents from the instance
- `--recent-day` — extract incidents created in the last 24 hours

### Output structure

```
data/extractions/
  run_manifest.json
  priority_1_critical/
    INC..._raw.json
  priority_2_high/
    INC..._raw.json
  priority_3_moderate/
    INC..._raw.json
  priority_4_low/
    INC..._raw.json
  priority_5_planning/
    INC..._raw.json
```

### Each raw JSON contains

- `incident` — full incident record (description, priority, category, caller, assignee, dates, close notes)
- `cmdb_ci` — linked CI details (name, class, status, location, `_relationships` array)
- `recent_changes` — change requests on the CI in the last 72 hours
- `similar_incidents` — resolved incidents on the same CI in the last 90 days

### Validation

- `scripts/test_extraction.py` validates manifest integrity, required fields, ticket consistency, and priority-folder routing

### Current state

- 67 incidents extracted across 5 priority folders
- Run manifest tracks discovered, selected, processed, succeeded, and failed counts

---

## Stage 2: Diagnostics

Performs the 5-step diagnostic investigation defined in `prompts/DIAGNOSTIC_SKILL.md` against each extracted incident.

### Modes

- `--ticket INC...` — run diagnostics on a single ticket
- `--all` — run diagnostics on all extracted incidents (skips already-diagnosed)

### 5 diagnostic steps

1. **CI Profile** — extracts CI name, class, environment, status, owner, location from extraction data
2. **Dependency Chain Mapping** — classifies CI relationships (upstream/downstream), checks upstream CIs for open incidents (4h) and changes (72h) via live API
3. **Change Investigation** — assesses timing correlation (incident opened within 4h of change end) and scope correlation (keyword overlap between change and incident descriptions)
4. **Similar Incident Analysis** — uses extraction data + live cross-CI category query (30 days), detects resolution patterns
5. **Root Cause Synthesis** — matches against 6 root cause patterns, ranks candidates by confidence

### Root cause patterns

| Pattern | Trigger |
|---|---|
| Post-Change Regression | Flagged change with timing + scope correlation |
| Dependency Failure | Upstream CI has open incidents |
| Certificate / Credential Expiry | Keywords: certificate, expired, SSL, 401, 403 |
| Resource Exhaustion | Keywords: slow, timeout, memory, disk, CPU |
| Configuration Drift | Recurring incidents + no recent changes |
| Network / Firewall Change | Keywords: connection, firewall, DNS, port |

### Output structure

```
data/diagnostics/
  priority_1_critical/
    INC..._diagnostic.json
  priority_2_high/
    INC..._diagnostic.json
  priority_3_moderate/
    INC..._diagnostic.json
  priority_4_low/
    INC..._diagnostic.json
  priority_5_planning/
    INC..._diagnostic.json
```

### Each diagnostic JSON contains

- `diagnosed_at` — UTC timestamp
- `ticket_number`
- `priority_folder`
- `ci_profile` — CI details or `_gap: true` if no CI linked
- `dependency_map` — upstream/downstream CIs with health check results
- `change_investigation` — assessed changes with timing/scope flags
- `similar_incident_analysis` — similar incidents with resolution patterns
- `root_cause_synthesis` — ranked candidates, search queries, overall confidence

### Current state

- 67/67 incidents diagnosed (0 failures)
- Diagnostics organized into priority folders matching extraction layout

### Confidence distribution

Diagnostic confidence reflects evidence strength, not resolution certainty:

- **High** — strong pattern match (flagged changes or upstream failures)
- **Medium** — keyword matches or partial evidence
- **Low** — no strong pattern detected, manual investigation needed

---

## Configuration

All credentials and settings in `.env`. Key variables:

- `SERVICENOW_INSTANCE_URL` — ServiceNow instance base URL
- `SERVICENOW_USERNAME` / `SERVICENOW_PASSWORD` — API credentials
- `AUTO_RESOLVE_ENABLED`, `CONFIDENCE_THRESHOLD_HIGH`, `CONFIDENCE_THRESHOLD_MEDIUM` — resolution gating

---

## Next stages

Per `prompts/SOLUTION_SEARCH_SKILL.md`, `prompts/CONFIDENCE_SCORER_SKILL.md`, and `prompts/RESOLUTION_WRITER_SKILL.md`:

- **Stage 3 (Knowledge Search)** — build search queries from diagnostic findings, execute tiered vector DB searches, inject top documents
- **Stage 4 (Confidence Scoring)** — score each candidate solution (0.0-1.0), apply thresholds
- **Stage 5 (Resolution Plan)** — generate step-by-step plan with citations, prerequisites, verification, rollback
