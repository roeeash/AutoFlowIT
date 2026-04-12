# Pipeline Status

Last updated: 2026-04-11

---

## Stage Overview

| Stage | Status | Script | Output |
|---|---|---|---|
| **Stage 1: Extraction** | Complete | `scripts/extract_ticket.py` | `data/extractions/{priority_folder}/{INC}_raw.json` |
| **Stage 2: Knowledge Search** | Implemented | `scripts/run_knowledge_search.py` | `data/knowledge_search/{priority_folder}/{INC}_search_results.json` |
| **Stage 3: Diagnostics** | Complete | `scripts/run_diagnostics.py` | `data/diagnostics/{priority_folder}/{INC}_diagnostic.json` |
| **Stage 4: Confidence Scoring** | Complete | `scripts/run_confidence_scoring.py` | `data/confidence/{priority_folder}/{INC}_confidence.json` |
| **Stage 5: Resolution Plan** | Complete | `scripts/run_resolution_plan.py` | `data/resolution_plans/{priority_folder}/{INC}_resolution.json` |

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
## Stage 2: Knowledge Search

Builds search queries directly from Stage 1 extraction data (ticket description, CI name, category) and runs tiered semantic search over a local LanceDB index of ServiceNow KB articles, plus a live ServiceNow KB Table API tier (`sysparm_text_query` with fallback). Results feed into Stage 3 (Diagnostics) to inform root cause hypotheses.

### Prerequisite: index KB from ServiceNow

```bash
pip install -r requirements.txt
python scripts/build_knowledge_index.py
```

This pulls `kb_knowledge` records (published, or `active=true` fallback), chunks text, embeds with **sentence-transformers** (default `all-MiniLM-L6-v2`), and writes LanceDB under `data/lancedb_kb/` (override with `KNOWLEDGE_LANCEDB_PATH`).

### Modes

- `--ticket INC...` — one incident
- `--all` — every `*_raw.json` under `data/extractions/`, skipping tickets that already have `*_search_results.json`

### Output structure

```
data/knowledge_search/
  priority_1_critical/
    INC..._search_results.json
  ...
```

Each file includes: `queries_used`, `searches_executed` (vector tiers + SN KB), `candidate_solutions`, `knowledge_gaps`, `retrieval_notes` (when score calibration applies), `top_documents_for_context`, and `proceeding_to`. Default numeric cutoff is `KNOWLEDGE_SCORE_THRESHOLD` (0.35); Stage 4 applies the skill’s 0.40 discard rule as needed.

### Configuration

Optional `.env` keys: `KNOWLEDGE_LANCEDB_PATH`, `KNOWLEDGE_EMBED_MODEL`.

---


## Stage 3: Diagnostics

Performs the diagnostic investigation defined in `prompts/DIAGNOSTIC_SKILL.md` against each extracted incident, incorporating Stage 2 knowledge search results to inform root cause hypotheses when CMDB/change/keyword patterns alone are insufficient.

### Modes

- `--ticket INC...` — run diagnostics on a single ticket
- `--all` — run diagnostics on all extracted incidents (skips already-diagnosed)

### Diagnostic steps

1. **CI Profile** — extracts CI name, class, environment, status, owner, location from extraction data
2. **Dependency Chain Mapping** — classifies CI relationships (upstream/downstream), checks upstream CIs for open incidents (4h) and changes (72h) via live API
3. **Change Investigation** — assesses timing correlation (incident opened within 4h of change end) and scope correlation (keyword overlap between change and incident descriptions)
4. **Similar Incident Analysis** — uses extraction data + live cross-CI category query (30 days), detects resolution patterns
5. **Root Cause Synthesis** — matches against 7 root cause patterns (including KB-Matched from Stage 2 results), ranks candidates by confidence

### Root cause patterns

| Pattern | Trigger |
|---|---|
| Post-Change Regression | Flagged change with timing + scope correlation |
| Dependency Failure | Upstream CI has open incidents |
| Certificate / Credential Expiry | Keywords: certificate, expired, SSL, 401, 403 |
| Resource Exhaustion | Keywords: slow, timeout, memory, disk, CPU |
| Configuration Drift | Recurring incidents + no recent changes |
| Network / Firewall Change | Keywords: connection, firewall, DNS, port |
| KB-Matched Resolution | No structural pattern detected, but Stage 2 KB search found relevant articles |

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
- `root_cause_synthesis` — ranked candidates (including KB-matched), KB search summary, overall confidence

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

## Stage 4: Confidence Scoring

Applies a 4-component scoring rubric to each diagnostic candidate, loads category/priority-specific thresholds from `config/thresholds.yaml`, assesses risk, and decides whether to generate a resolution plan or escalate.

### Scoring components

| Component | Weight | What it measures |
|---|---|---|
| Diagnostic-Solution Alignment | 0.00–0.40 | How well the candidate addresses the root cause |
| Source Quality | 0.00–0.30 | Source type: change record > KB article > keyword pattern > description |
| Historical Validation | 0.00–0.20 | Past incidents on same CI, pattern detection |
| Completeness | 0.00–0.10 | Resolution path specificity and actionability |

### Threshold application

- Category-specific thresholds loaded from `config/thresholds.yaml`
- Priority adjustments: P1 (−0.10), P2 (−0.05)
- Security category: always requires human approval
- Recurring incidents (3+): requires problem record creation

### Decision outcomes

| Composite Score | Decision |
|---|---|
| ≥ effective_high | `GENERATE_PLAN` — auto-resolve eligible |
| ≥ effective_medium | `GENERATE_PLAN_REVIEW` — human review required |
| ≥ 0.40 | `ESCALATE_TIER2` — post diagnostic findings only |
| < 0.40 | `ESCALATE_IMMEDIATE` — flag knowledge gap |

### Modes

- `--ticket INC...` — score a single ticket
- `--all` — score all diagnosed incidents (skips already-scored)

### Output structure

```
data/confidence/
  priority_1_critical/
    INC..._confidence.json
  ...
```

Each JSON contains: `candidates_scored` (4-component breakdown + composite), `selected_candidate`, `thresholds_applied` (with priority adjustments), `risk_assessment` (blast radius, reversibility, change window), `decision`, and escalation details if applicable.

### Current state

- 67/67 incidents scored (0 failures)
- 8 GENERATE_PLAN_REVIEW, 15 ESCALATE_TIER2, 44 ESCALATE_IMMEDIATE
- 0 GENERATE_PLAN (auto-resolve) — expected, as KB-only sources cannot reach 0.85+

---

## Stage 5: Resolution Plan

Generates step-by-step resolution plans for plan-eligible tickets (decision = `GENERATE_PLAN` or `GENERATE_PLAN_REVIEW`), or escalation documents for low-confidence tickets.

### Plan structure (for eligible tickets)

- **Summary**: root cause, resolution approach, risk level, reversibility
- **Prerequisites**: access requirements, backup, notifications, change window, blast radius
- **Resolution Steps**: numbered steps parsed from diagnostic `resolution_path`, each with action, expected result, and source citation
- **Verification**: end-to-end validation + hypothesis-specific checks
- **Closure**: problem record, knowledge gap flag, user notification
- **Rollback**: hypothesis-specific rollback procedure
- **Source References**: cited KB articles with relevance scores
- **Plan Text**: full formatted text ready for ServiceNow work note posting

### Escalation structure (for low-confidence tickets)

- Escalation tier (Tier 2 or Immediate)
- Reason (score vs threshold)
- Diagnostic summary (top hypothesis + evidence)
- What would increase confidence
- Recommended next action

### Modes

- `--ticket INC...` — generate plan for a single ticket
- `--all` — generate for all scored incidents (skips already-processed)

### Output structure

```
data/resolution_plans/
  priority_1_critical/
    INC..._resolution.json
  ...
```

### Current state

- 67/67 incidents processed (0 failures)
- 8 resolution plans generated, 59 escalation documents
- All plans include structured sections + formatted `plan_text`

---

## Configuration

All credentials and settings in `.env`. Key variables:

- `SERVICENOW_INSTANCE_URL` — ServiceNow instance base URL
- `SERVICENOW_USERNAME` / `SERVICENOW_PASSWORD` — API credentials
- `AUTO_RESOLVE_ENABLED`, `CONFIDENCE_THRESHOLD_HIGH`, `CONFIDENCE_THRESHOLD_MEDIUM` — resolution gating

Category-specific thresholds in `config/thresholds.yaml`.
