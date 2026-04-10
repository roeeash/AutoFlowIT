# Triage Skill

> Load this skill at Step 1 of the resolution pipeline. It defines how Claude reads and classifies an incoming ServiceNow ticket before any diagnostic work begins.

---

## PURPOSE

Triage extracts every meaningful signal from the raw ticket before diagnostics begin. A missed field at triage leads to a wrong root cause at diagnostics. Be thorough.

---

## EXECUTION INSTRUCTIONS

### 1. Fetch the Full Ticket Record

Call `get_incident` with the ticket ID. Extract ALL of the following fields. If a field is empty, note it as `[not provided]` — never assume or infer missing values.

```
incident_number       : INC#
short_description     : (first 255 chars of description)
long_description      : (full description body)
category              : (e.g. Network, Application, Hardware)
subcategory           : (e.g. Connectivity, Performance, Access)
priority              : (1-Critical, 2-High, 3-Medium, 4-Low)
state                 : (New, In Progress, On Hold, Resolved, Closed)
assigned_to           : (engineer name / group)
opened_by             : (reporter name)
opened_at             : (timestamp)
affected_ci           : (Configuration Item — this is critical)
affected_user         : (if personal impact)
business_impact       : (free text from reporter)
work_notes            : (all existing notes, chronological)
related_problems      : (linked problem records)
related_changes       : (linked change records — check this carefully)
```

### 2. Extract Key Entities

From the description and fields, identify and record:

**System entities:** affected application, server/host/device names, network segment, environment (Production/Staging/Dev)

**Error entities:** exact error message(s) verbatim, error codes or event IDs, log file locations if mentioned, time of first occurrence, frequency (constant/intermittent/one-time)

**Impact entities:** number of affected users, business processes impacted, SLA breach risk

### 3. Classify the Issue

Map to ONE primary category and ONE subcategory:

| Category | Subcategories |
|---|---|
| **Connectivity** | LAN, WAN, VPN, DNS, Firewall, Proxy |
| **Authentication** | SSO, MFA, LDAP/AD, Service Account, Certificate |
| **Application** | Performance, Error/Crash, Config, Integration, Deployment |
| **Infrastructure** | Server, Storage, Database, Virtualization, Container |
| **Security** | Incident, Vulnerability, Access Violation, Malware |
| **Service Request** | Provisioning, Deprovisioning, Permission Change |
| **Change Impact** | Regression, Rollback Required, Unintended Side Effect |

### 4. Identify Initial Patterns

Flag any of these if present:
- **Recent change correlation:** Change on affected CI in the last 72 hours?
- **Recurrence:** Same CI had incidents in this category in the last 30 days?
- **Mass impact:** Other open tickets for the same CI or error in the last 4 hours?
- **Time correlation:** Start time correlates with a batch job, deployment, or maintenance?

---

## OUTPUT FORMAT

```
TRIAGE COMPLETE
═══════════════════════════════════════════

TICKET:         INC#
PRIORITY:       P[N] — [Label]
SLA STATUS:     [X hours remaining / BREACHED]
ENVIRONMENT:    [Production/Staging/Dev]

AFFECTED CI:    [CI name]
CATEGORY:       [Primary] > [Subcategory]
ISSUE PATTERN:  [e.g. "Change Impact — Regression"]

KEY ENTITIES:
  System:   [application/server/device]
  Error:    [exact error or "not provided"]
  Scope:    [N users / specific team / all users]
  Since:    [timestamp]

INITIAL FLAGS:
  ⚠ Recent change on CI: [YES/NO — CHG# if yes]
  ⚠ Recurrence:          [YES/NO — last occurrence if yes]
  ⚠ Mass impact:         [YES/NO — N related tickets if yes]

MISSING INFORMATION:
  [List any critical fields that are empty or unclear]

CONFIDENCE IN TRIAGE: [High / Medium / Low]
PROCEEDING TO: DIAGNOSTICS
```

---

## EDGE CASES

**Vague tickets** ("It's broken") — Use the affected CI and category fields. Note gaps in Missing Information.

**Multiple affected systems** — Choose the primary CI. Note others. Run diagnostics on all.

**Security incidents** — Flag immediately. Do NOT auto-resolve. Escalate to security team regardless of confidence.

**P1 critical incidents** — Skip triage confidence check, proceed directly to diagnostics. Speed > precision on P1.
