# ServiceNow Domain Expertise

> This file provides Claude with the architectural knowledge needed to navigate ServiceNow correctly. It is loaded automatically via `.claude/settings.json` for every run.

---

## THE TASK HIERARCHY

All work items extend the `task` table:

```
task
├── incident              — Unplanned interruptions to service
├── problem               — Root cause investigations
├── change_request        — Planned changes to infrastructure
│   └── change_task       — Individual tasks within a change
├── sc_request            — Service catalog requests
│   ├── sc_req_item       — Line items within a request
│   └── sc_task           — Tasks within a request item
```

When investigating "what changed," always check `change_request` — not just `incident`.

---

## THE CMDB HIERARCHY

```
cmdb_ci
├── cmdb_ci_computer
│   ├── cmdb_ci_server
│   ├── cmdb_ci_win_server
│   └── cmdb_ci_linux_server
├── cmdb_ci_appl             — Applications
├── cmdb_ci_db_instance      — Database instances
├── cmdb_ci_net_gear         — Network devices
│   ├── cmdb_ci_ip_router
│   └── cmdb_ci_ip_switch
└── cmdb_ci_service          — Business services
```

Always query the most specific class available.

---

## CI RELATIONSHIP TYPES

| Relationship | Direction | Use Case |
|---|---|---|
| `Runs on::Runs` | Application → Server | Find what server an app runs on |
| `Depends on::Used by` | Child → Parent | Find upstream dependencies |
| `Hosted on::Hosts` | VM → Hypervisor | Find physical host of a VM |
| `Members of::Contains` | CI → Cluster | Find cluster membership |

When a CI is affected, always query its `Depends on` relationships to find upstream root causes.

---

## INCIDENT STATE VALUES

```
1 = New
2 = In Progress
3 = On Hold
6 = Resolved
7 = Closed
```

Never set state to 7 directly. Set to 6 (Resolved) and let the SLA process close it. Resolution requires: `resolved_by`, `resolved_at`, `close_code`, `close_notes`.

---

## CHANGE REQUEST TYPES

| Type | Risk | Approval |
|---|---|---|
| **Standard** | Low | Pre-approved |
| **Normal** | Medium | CAB approval |
| **Emergency** | High | Emergency CAB |

Emergency changes are highest-risk for causing regressions. Always check these first.

---

## KEY TABLE NAMES

| Data | Table |
|---|---|
| Incidents | `incident` |
| Changes | `change_request` |
| Problems | `problem` |
| CIs | `cmdb_ci` |
| CI Relationships | `cmdb_rel_ci` |
| KB Articles | `kb_knowledge` |
| Work Notes | `sys_journal_field` |
| Users | `sys_user` |
| Groups | `sys_user_group` |
| SLA records | `task_sla` |

---

## CRITICAL FIELD NAMES

| What You Want | Correct Field |
|---|---|
| Ticket description | `description` |
| Short description | `short_description` |
| Affected CI | `cmdb_ci` |
| Assignment group | `assignment_group` |
| Assigned engineer | `assigned_to` |
| Work notes (internal) | `work_notes` |
| Customer comments | `comments` |
| Resolution notes | `close_notes` |
| State | `state` |
| Priority | `priority` |
| Opened at | `opened_at` |
| Resolved at | `resolved_at` |

---

## PRIORITY MATRIX

| Impact \ Urgency | 1-High | 2-Medium | 3-Low |
|---|---|---|---|
| **1-High** | P1 | P2 | P3 |
| **2-Medium** | P2 | P3 | P4 |
| **3-Low** | P3 | P4 | P5 |

---

## CHANGE FREEZE CHECK

Before recommending any production change:
1. Query `change_blackout` table for active blackout windows
2. If active: note in plan, recommend next maintenance window
3. P1/P2 incidents override change freezes — note this explicitly

---

## WORK NOTE FORMATTING

ServiceNow work notes support basic HTML. Never use markdown — it renders as literal characters.

```html
<b>Root Cause:</b> [cause]<br>
<b>Resolution Plan:</b><br>
<ol>
  <li>Step 1</li>
  <li>Step 2</li>
</ol>
<b>Verification:</b> [how to verify]<br>
<b>Source:</b> [document reference]
```
