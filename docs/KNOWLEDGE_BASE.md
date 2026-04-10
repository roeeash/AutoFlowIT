# Knowledge Base Guide

The accuracy of the entire system depends on what you put here. Claude retrieves from this — it does not generate from general knowledge.

---

## What Goes Where

```
knowledge_base/
├── runbooks/        ← Your most valuable source. Operational procedures for your exact environment.
├── sops/            ← Standard operating procedures your team has agreed on.
├── kb_articles/     ← Exported ServiceNow KB articles.
├── vendor_docs/     ← Only index sections relevant to your tech stack.
└── past_incidents/  ← Resolved incidents with resolution notes. Auto-populated by export script.
```

---

## Priority Order

**Start with these — highest signal:**
1. Internal runbooks (your environment, your commands, what actually works)
2. Resolved incidents with detailed resolution notes (last 180 days)
3. Published ServiceNow KB articles

**Add next:**
4. SOPs
5. Post-incident review / RCA documents
6. Architecture documentation

**Add last:**
7. Vendor documentation (only relevant sections)

---

## Document Quality Rules

**Use specific names, not generic ones.**
Don't write "restart the server." Write "Run `sudo systemctl restart payment-svc` on prod-pay-01."

**Include exact error messages.**
If a document addresses a specific error, put the exact error text in the document. It will be retrieved precisely.

**Use descriptive headings.**
"Restarting the Payment Service on Production" gets retrieved for the right queries.
"Step 4" gets retrieved for nothing.

**Include the environment.**
Tag documents as Production, Staging, or both. Production-specific guidance gets a retrieval boost.

---

## Metadata Frontmatter (Markdown documents)

Add this to the top of every markdown runbook:

```yaml
---
title: "NGINX Upstream Timeout — Production Web Tier"
system: nginx
ci_names: ["srv-web-prod-01", "srv-web-prod-02"]
category: connectivity
environment: production
last_tested: 2025-12-01
---
```

---

## Keeping It Current

- After every resolved incident: if resolution notes are detailed, run `export_resolved_incidents.py` to pull the latest
- After new KB articles are published: run `export_kb_articles.py`
- After major system changes: update the relevant runbook and re-index
- Weekly: run full re-index (the script skips unchanged files via document hashing)

```bash
# Weekly cron
0 2 * * 0 /path/to/.venv/bin/python scripts/ingest_docs.py --source ./knowledge_base/ --incremental
```

---

## Knowledge Gap Tracking

The Resolution Writer logs every gap — scenarios where no source document was found for part of a resolution. These are written to ServiceNow table `u_knowledge_gaps`. Review weekly and assign runbook creation tasks to the team. This table is your runbook backlog.

---

## Minimum to Start

You don't need everything before running the agent. The minimum to get meaningful output:
- 10 runbooks covering your most common incident types
- Resolved incident export from last 90 days
- ServiceNow KB article export

Run in dry-run mode while you build out the knowledge base.
