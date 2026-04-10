# Setup Guide

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.11+ |
| Claude Code | Latest (`npm install -g @anthropic-ai/claude-code`) |
| ServiceNow instance | Any (Zurich Patch 4+ recommended) |
| Anthropic API key | Required |

---

## Step 1: Configure Environment

```bash
cp .env.example .env
# Edit .env with your values
```

---

## Step 2: Connect the MCP Server

### Option A — Open source (any ServiceNow version)
```bash
pip install servicenow-mcp

claude mcp add servicenow -- python -m servicenow_mcp.cli \
  --instance-url $SERVICENOW_INSTANCE_URL \
  --username $SERVICENOW_USERNAME \
  --password $SERVICENOW_PASSWORD \
  --auth-type basic
```

### Option B — Native ServiceNow MCP (Zurich Patch 4+)
1. Open MCP Server Console in ServiceNow
2. Create server, set OAuth authentication
3. Add Now Assist Skills as tools
```bash
claude mcp add servicenow --transport http https://your-instance.service-now.com/api/mcp
```

### Option C — Composio
```bash
npx @composio/cli add claude --app servicenow
```

### Verify
```bash
claude "Using ServiceNow MCP, list the 5 most recent open incidents"
```

---

## Step 3: Install Python Dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Step 4: Index Your Knowledge Base

Add your documents to `knowledge_base/` subdirectories, then:

```bash
# Export resolved incidents from ServiceNow
python scripts/export_resolved_incidents.py --days 180

# Export KB articles
python scripts/export_kb_articles.py

# Index everything
python scripts/ingest_docs.py --source ./knowledge_base/
```

### Verify
```bash
python scripts/test_search.py --query "nginx upstream timeout resolution"
```

---

## Step 5: Test the Full Pipeline

```bash
# Dry run — no writes to ServiceNow
claude "Process ticket INC0012345 in dry-run mode"

# Live run
claude "Process ticket INC0012345 using the IT Resolution Agent"
```

---

## Troubleshooting

**MCP connection fails**
- Verify `SERVICENOW_INSTANCE_URL` has no trailing slash
- Service account requires `itil` role at minimum
- For OAuth: verify client ID/secret and token URL

**Low confidence scores**
- Verify resolved incidents were exported and indexed
- Check that runbooks reference your specific CI names and commands
- Review diagnostic output — wrong root cause leads to wrong search queries

**Knowledge base returns irrelevant results**
- Reduce chunk size in `ingest_docs.py` (try 256 instead of 512)
- Verify document headings are descriptive, not generic step numbers
- Run `test_search.py` to debug specific queries
