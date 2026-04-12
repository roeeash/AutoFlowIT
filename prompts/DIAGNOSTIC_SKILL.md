# Diagnostic Skill

> Load this skill at Step 3 of the resolution pipeline, after knowledge search. It defines how Claude investigates the root cause using live CMDB data, change history, incident patterns, and knowledge base results from Step 2.

---

## PURPOSE

Diagnostics finds the cause, not just the symptom. It combines structural evidence (CMDB, change history, dependency chains) with knowledge base matches from Step 2 as first-class evidence to produce decisive root cause hypotheses. KB article matches are evaluated alongside structural patterns — not as a fallback — so that every incident gets actionable candidates with resolution paths and cited sources.

---

## EXECUTION INSTRUCTIONS

### 1. Query the Affected CI in CMDB

Call `get_cmdb_item` with the CI name from triage. Extract:

```
ci_name           : (canonical name)
ci_class          : (Server / Application / Network Device / etc.)
ci_environment    : (Production / Staging / Dev)
ci_status         : (Operational / Maintenance / Retired)
ci_owner          : (team responsible)
ci_location       : (data center / region / cloud account)
hosted_on         : (parent CI)
depends_on        : (upstream dependencies)
used_by           : (downstream services)
recent_changes    : (change records linked to this CI)
open_incidents    : (currently open incidents on this CI)
```

If the CI is not found: search by application name or hostname. If still not found, flag a CMDB gap and proceed with what you have.

### 2. Map the Dependency Chain

Build a brief map:
```
[Affected CI] → depends on → [Upstream CI 1], [Upstream CI 2]
[Affected CI] ← used by ←   [Downstream Service 1], [Downstream Service 2]
```

Check each upstream CI for open incidents in the last 4 hours and changes in the last 72 hours. This step often reveals the real broken component is one level up from what was reported.

### 3. Pull Change History

Call `get_change_requests` for changes on the affected CI and direct upstream dependencies from the last **72 hours**.

For each change, assess:
- **Timing** — Did the incident start after this change was applied?
- **Scope** — Did this change touch configuration, network rules, or permissions relevant to the symptom?
- **Verification** — Was the change successfully verified post-implementation?
- **Rollback plan** — Does the change record include a rollback procedure?

Flag any change where timing AND scope correlate with the incident.

### 4. Search Similar Historical Incidents

Call `get_related_incidents` to find:
- Resolved incidents on the same CI in the last **90 days**
- Resolved incidents with the same category/subcategory on any CI in the last **30 days**

For each: extract root cause, resolution, time-to-resolve, and whether resolution was verified.

### 5. Synthesize Root Cause Candidates

Produce a ranked list. Each candidate must have:
- A hypothesis statement
- Evidence supporting it (specific data points)
- A confidence level
- What would confirm or rule it out

---

## ROOT CAUSE PATTERNS

**Post-Change Regression** — Incident starts within 4 hours of a change on affected CI or upstream dependency. Resolution: rollback the change.

**Dependency Failure** — Affected CI is healthy but upstream CI has open incident or recent change. Resolution: fix upstream CI.

**Certificate / Credential Expiry** — Authentication or integration errors, often at a specific date/time. Resolution: renew certificate or rotate credentials.

**Resource Exhaustion** — Performance degradation that worsens progressively. Resolution: restart service or clear cache immediately; capacity planning long-term.

**Configuration Drift** — Intermittent failures with no recent change, recurring over weeks. Resolution: restore config to baseline.

**Network / Firewall Change** — Connectivity loss to specific endpoint, others working. Resolution: revert firewall rule or open required port.

**KB-Matched Resolution** — Step 2 knowledge search found relevant KB articles or runbooks. KB matches are evaluated alongside all other patterns (not as a fallback). The matched documentation provides a resolution path with cited sources. Confidence scales with the KB match score.

---

## OUTPUT FORMAT

```
DIAGNOSTIC REPORT
═══════════════════════════════════════════

CI PROFILE:
  Name:         [CI name]
  Class:        [CI class]
  Environment:  [Production/Staging/Dev]
  Status:       [Operational/Maintenance]
  Owner:        [team]

DEPENDENCY MAP:
  Upstream:     [CI1] [status], [CI2] [status]
  Downstream:   [Service1], [Service2]

CHANGE INVESTIGATION:
  Changes found in last 72h: [N]
  [CHG#] Applied [timestamp] by [team]
    Scope: [what changed]
    Timing correlation: [YES/NO]
    ⚠ FLAGGED: [YES/NO — reason if yes]

INCIDENT HISTORY:
  Similar incidents on this CI (90 days): [N]
  [INC#] [date] — Root cause: [X] — Resolution: [Y]
  Pattern detected: [YES/NO]

ROOT CAUSE CANDIDATES:
  #1 [Hypothesis] — Confidence: HIGH (score: 0.75)
     Evidence: [specific data points]
     Resolution: [actionable steps from KB/close notes]
     Sources: [KB0000002, CHG0000045]
     Confirm by: [what to check]

  #2 [Hypothesis] — Confidence: MEDIUM (score: 0.45)
     Evidence: [specific data points]
     Resolution: [actionable steps]
     Sources: [source documents]
     Confirm by: [what to check]

KB SEARCH INPUT (from Step 2):
  Documents retrieved: [N]
  Documents above threshold: [N]
  Query 1: "[query used]"
  Query 2: "[query used]"

DIAGNOSTIC CONFIDENCE: [High / Medium / Low]
PROCEEDING TO: CONFIDENCE SCORING
```

---

## EDGE CASES

**No changes in 72 hours** — Proceed to incident history. Check for certificate expiry, resource exhaustion, or configuration drift patterns.

**Massive dependency chain** — Go only 2 levels deep upstream.

**Conflicting evidence** — Include both root cause candidates. Never force a single root cause when evidence is ambiguous.
