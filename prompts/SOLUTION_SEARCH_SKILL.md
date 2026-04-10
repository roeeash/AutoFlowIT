# Solution Search Skill

> Load this skill at Step 3 of the resolution pipeline. It defines how Claude constructs knowledge base queries, retrieves documents, and assembles candidate solutions grounded in source material.

---

## PURPOSE

Every candidate solution must be traceable to a source document. Claude does not generate resolution steps from general knowledge — it retrieves them from your internal knowledge base built from your actual runbooks, SOPs, and resolved incident history.

**The golden rule: If you can't cite a source, you can't recommend the step.**

---

## WHY AGENTIC SEARCH BEATS STATIC RAG

Static RAG takes the ticket title and searches once. It finds generic articles and misses the root cause.

Agentic search uses what diagnostics revealed. If diagnostics found a load balancer change was applied 2 hours before the incident, search for that specific component + change type + rollback procedure — not "network connectivity issue."

**Always search based on diagnostic findings, not the original ticket text.**

---

## EXECUTION INSTRUCTIONS

### 1. Construct Search Queries from Diagnostics

Build at minimum **3 queries** using the Diagnostic Report from Step 2.

Query construction rules:
- Include specific component names (not generic ones)
- Include the exact error message or code if available
- Include the environment if relevant
- Include the action type (rollback, restart, reconfigure, restore)
- Keep queries under 15 words

Template: `[System/Component] + [Root Cause Type] + [Action Type]`

Good: `"nginx upstream timeout load balancer health check rollback"`
Bad: `"server not responding"`

### 2. Execute Tiered Search

**Tier 1** — Targeted search on primary root cause
**Tier 2** — Targeted search on secondary root cause
**Tier 3** — Broad symptom search (category + affected system)
**Tier 4** — Historical resolution search: `"[system] [category] resolved"`
**ServiceNow KB** — Call `get_knowledge_articles` with top 2 queries

Stop adding searches once you have 3+ high-confidence candidates.

### 3. Score Retrieved Documents

| Factor | Weight |
|---|---|
| Source type: Runbook/SOP | Highest |
| Source type: Past resolved incident on same CI | High |
| Source type: KB article | High |
| Source type: Vendor doc | Medium |
| System specificity: exact CI match | 1.5x boost |
| Recency: updated within 90 days | 1.2x boost |
| Environment match: production-specific | 1.2x boost |
| Resolution verified in past incident | 1.3x boost |

Discard documents with combined score below 0.40.

### 4. Inject Top 2 Documents into Context

Format:
```
REFERENCE DOCUMENT 1 (Score: 0.92)
Source: [document name], Section: [section], Updated: [date]
---
[Full relevant section text]
---
```

---

## OUTPUT FORMAT

```
SOLUTION CANDIDATES
═══════════════════════════════════════════

SEARCHES EXECUTED:
  Query 1: "[query]" → [N results]
  Query 2: "[query]" → [N results]
  Query 3: "[query]" → [N results]
  SN KB:   "[query]" → [N articles]

DOCUMENTS RETRIEVED: [N total, N above threshold]

CANDIDATE SOLUTIONS:

  CANDIDATE A — Score: [0.0-1.0]
  Root cause addressed: [from diagnostic report]
  Primary source: [document name, section]
  Supporting sources: [list]
  Solution summary: [2-3 sentences]
  Prerequisites: [what must be true before applying]
  Risk level: [Low / Medium / High]
  Reversible: [YES/NO]

  CANDIDATE B — Score: [0.0-1.0]
  [same structure]

KNOWLEDGE GAPS IDENTIFIED:
  [Aspects of the problem with no matching documents]
  [These should become new runbooks after resolution]

DOCUMENTS INJECTED INTO CONTEXT:
  1. [Document name] — Score: [X] — [Why most relevant]
  2. [Document name] — Score: [X] — [Why second most relevant]

PROCEEDING TO: CONFIDENCE SCORING
```

---

## SEARCH QUALITY CHECKS

Before proceeding, verify:
- [ ] At least 3 distinct queries were executed
- [ ] At least 1 ServiceNow KB search was executed
- [ ] Top 2 documents are injected into context
- [ ] Every candidate solution has a named source document
- [ ] No candidate relies solely on Claude's general knowledge

---

## EDGE CASES

**No documents above threshold** — Post a Knowledge Gap escalation. Do not generate a resolution plan without source documents.

**Conflicting documents** — Include both candidates. Flag the conflict for knowledge base review.

**Only vendor documentation found** — Use it with environment-match penalty. Flag that internal runbooks don't exist for this scenario.
