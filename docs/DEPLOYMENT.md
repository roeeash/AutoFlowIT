# Deployment Guide

## Production Architecture

```
ServiceNow          ┌─────────────────────┐
Business Rule ─────►│  Webhook / Poller   │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │   Claude Code /     │
                    │   Anthropic API     │
                    └──┬──────────────┬───┘
                       │              │
              ┌────────▼──┐    ┌──────▼──────┐
              │ ServiceNow │    │  Vector DB  │
              │ MCP Server │    │  (LanceDB)  │
              └────────────┘    └─────────────┘
```

---

## Trigger Options

### Option A: Webhook (Recommended)

Create a ServiceNow Business Rule on the `incident` table:
- **When:** after insert
- **Condition:** `current.state == 1` AND `current.priority <= 3`

```javascript
(function executeRule(current, previous) {
    var request = new sn_ws.RESTMessageV2();
    request.setEndpoint('https://your-agent-host/webhook/new-incident');
    request.setHttpMethod('POST');
    request.setRequestHeader('Content-Type', 'application/json');
    request.setRequestHeader('X-Webhook-Secret', gs.getProperty('it_agent.webhook_secret'));
    request.setRequestBody(JSON.stringify({
        incident_number: current.number.toString(),
        priority: current.priority.toString()
    }));
    request.executeAsync();
})(current, previous);
```

Run `scripts/webhook_server.py` on your server to receive these calls.

### Option B: Polling (No outbound webhook required)

```bash
# Every 5 minutes via cron
*/5 * * * * /path/to/.venv/bin/python scripts/poll_incidents.py
```

---

## Rollout Phases

**Phase 1 — Shadow Mode (Week 1–2)**
Run on all new incidents. Do NOT post to ServiceNow. Review outputs in logs. Tune thresholds. Fix knowledge gaps.

**Phase 2 — Assisted Mode (Week 3–4)**
Post resolution plans as work notes. Require human approval before execution. Measure acceptance rate.

**Phase 3 — Semi-Autonomous (Month 2)**
Auto-post plans for P3/P4. Human approval still required for P1/P2. Enable auto-resolve for P4 only.

**Phase 4 — Full Production (Month 3+)**
Expand auto-resolve to P3 if reopen rate is below 10%. Maintain human gates for P1/P2 indefinitely.

---

## Security

**ServiceNow service account minimum roles:**
- `itil` — read/write incidents
- `cmdb_read` — read CMDB
- `change_reader` — read change requests
- `kb_reader` — read KB articles
- `itil_admin` — only if auto-resolve is enabled

**Never grant `admin` or `security_admin`.**

Credentials go in environment variables or a secret manager (AWS Secrets Manager, Azure Key Vault, HashiCorp Vault). Never in code.

---

## Monitoring

Log all runs to ServiceNow custom table `u_agent_run_log`:

| Field | Type |
|---|---|
| Incident | Reference |
| Run timestamp | DateTime |
| Processing time (ms) | Integer |
| Confidence score | Decimal |
| Decision | String (PLAN_POSTED / ESCALATED / AUTO_RESOLVED) |
| Sources used | String (JSON) |
| Root cause identified | String |
| Error | String |

**Alert on:**
- Any run where `error` is populated
- Confidence below 0.40 on 3 consecutive runs for same CI
- Ticket reopen rate exceeding 10% in 7 days
