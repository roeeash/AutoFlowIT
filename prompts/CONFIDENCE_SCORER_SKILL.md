# Confidence Scorer Skill

> Load this skill at Step 4 of the resolution pipeline. It evaluates solution candidates, produces a final confidence score, and determines whether to generate a resolution plan or escalate.

---

## PURPOSE

This is the quality gate. It prevents Claude from writing authoritative-sounding resolution plans for problems it isn't actually confident about. A wrong resolution executed by an engineer wastes more time than an honest escalation. Be rigorous. The score must reflect reality, not optimism.

---

## SCORING METHODOLOGY

Each solution candidate receives a composite score from 0.0 to 1.0 across four components.

### A. Diagnostic-Solution Alignment (0.0–0.40)

| Alignment | Score |
|---|---|
| Solution directly addresses primary root cause with specific steps | 0.36–0.40 |
| Solution addresses likely root cause with minor gaps | 0.28–0.35 |
| Solution addresses symptoms but may not fix root cause | 0.16–0.27 |
| Solution is tangentially related | 0.08–0.15 |
| Solution does not align with diagnostic findings | 0.00–0.07 |

### B. Source Quality (0.0–0.30)

| Source | Score |
|---|---|
| Internal runbook tested on this exact CI in production | 0.27–0.30 |
| Internal SOP for this category, verified in production | 0.21–0.26 |
| Past resolved incident on same CI with confirmed resolution | 0.20–0.25 |
| ServiceNow KB article specific to this environment | 0.18–0.23 |
| Past resolved incident on similar CI | 0.14–0.19 |
| Vendor documentation (not environment-specific) | 0.10–0.16 |
| General knowledge only | 0.00–0.09 |

### C. Historical Validation (0.0–0.20)

| History | Score |
|---|---|
| This exact resolution was applied to this CI and verified | 0.18–0.20 |
| Similar resolution worked on same CI class | 0.14–0.17 |
| Resolution pattern worked elsewhere in environment | 0.10–0.13 |
| No historical precedent found | 0.00–0.09 |

### D. Completeness (0.0–0.10)

| Completeness | Score |
|---|---|
| All steps specific, ordered, with verification | 0.09–0.10 |
| Steps present but some require engineer judgment | 0.06–0.08 |
| High-level approach needing significant interpretation | 0.03–0.05 |
| Conceptual only, not executable | 0.00–0.02 |

**Final Score = A + B + C + D**

---

## THRESHOLD DECISIONS

| Score | Decision | Action |
|---|---|---|
| **0.85 – 1.0** | High confidence | Generate full plan. Auto-resolve if enabled for this priority. |
| **0.65 – 0.84** | Medium confidence | Generate full plan. Post as work note. Assign for human review before execution. |
| **0.40 – 0.64** | Low confidence | Do NOT generate plan. Post diagnostic findings. Escalate to Tier 2. |
| **0.00 – 0.39** | Unknown | Do NOT generate plan. Escalate immediately. Flag knowledge gap. |

**Override rules:**
- P1 incidents: Lower threshold by 0.10 (speed over certainty)
- Security incidents: Raise threshold by 0.15, always require human approval
- Recurring incidents (3+ occurrences): Require problem record creation regardless of score

---

## RISK ASSESSMENT

Assess before finalizing:

**Blast radius:**
- Isolated (affects only reported CI): no penalty
- Limited (1–3 downstream services): note clearly
- Broad (4+ services or shared infrastructure): require human approval regardless of confidence

**Reversibility:**
- Fully reversible (documented rollback): no penalty
- Partially reversible: note clearly
- Irreversible: require human approval regardless of confidence

**Change window:**
- Check for active change freeze. If active, note and recommend scheduling unless P1/P2.

---

## OUTPUT FORMAT

```
CONFIDENCE ASSESSMENT
═══════════════════════════════════════════

SCORING — CANDIDATE A:
  Diagnostic Alignment:    [score] / 0.40
  Source Quality:          [score] / 0.30
  Historical Validation:   [score] / 0.20
  Completeness:            [score] / 0.10
  ──────────────────────────────────────
  COMPOSITE SCORE:         [total] / 1.00

SCORING — CANDIDATE B:
  [same structure]

RISK ASSESSMENT — SELECTED CANDIDATE:
  Blast radius:  [Isolated / Limited / Broad]
  Reversible:    [YES / PARTIAL / NO]
  Change window: [Open / FREEZE ACTIVE until date]

DECISION: [GENERATE PLAN / ESCALATE]
Threshold applied: [standard / adjusted for P1 or Security]
Selected candidate: [A / B / C]
Reason: [one sentence]

[If ESCALATE:]
Escalation reason: [why confidence is below threshold]
What would increase confidence: [specific information needed]
Recommended next action: [what the engineer should do first]
```
