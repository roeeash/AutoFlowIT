# Solution Search Skill

> Load this skill at Step 2 of the resolution pipeline, immediately after extraction. It defines how Claude constructs knowledge base queries from the raw ticket data, retrieves documents, and assembles candidate solutions grounded in source material. Results feed into Step 3 (Diagnostics) to inform root cause analysis.

---

## PURPOSE

Every candidate solution must be traceable to a source document. Claude does not generate resolution steps from general knowledge — it retrieves them from your internal knowledge base built from your actual runbooks, SOPs, and resolved incident history.

**The golden rule: If you can't cite a source, you can't recommend the step.**

---

## WHY SEARCH BEFORE DIAGNOSTICS

Running knowledge search before diagnostics solves a critical problem: CMDB/change/keyword pattern matching often yields "Insufficient evidence" when the incident doesn't fit a known structural pattern. By searching the knowledge base first using the actual ticket data (description, CI name, category), we find relevant documentation that diagnostics can then use to form an informed root cause hypothesis.

**Always search based on the raw ticket data — description, CI, category, error messages — not diagnostic hypotheses.**

---

## EXECUTION INSTRUCTIONS

### 1. Construct Search Queries from Extraction Data

Build at minimum **3 queries** using the extraction data from Step 1.

Query construction rules:
- Include the CI name and short description (most specific query)
- Include the full incident description (captures the actual symptom)
- Include category + description for broader matches
- Include the exact error message or code if available
- Include the environment if relevant
- Keep queries under 15 words where practical

Template: `[CI Name/System] + [Symptom/Description] + [Action Type]`

Good: `"Windows XP Hotfix SP2 remove hotfix rollback applications stopped working"`
Bad: `"server not responding"`

### 2. Execute Tiered Search

**Tier 1** — CI name + short description (most specific)
**Tier 2** — Full incident description (symptom-focused)
**Tier 3** — Category + short description (broader match)
**Tier 4** — CI + category + troubleshooting
**Tier 5** — Subcategory-aware query
**Tier 6** — CI class + symptom
**Tier 7** — Historical resolution search: `"[system] [category] resolved"`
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

PROCEEDING TO: DIAGNOSTICS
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
