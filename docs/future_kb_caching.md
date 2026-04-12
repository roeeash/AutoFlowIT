# Future: Add Caching for OpenRouter KB Enhancement

## Why

Currently, each knowledge search call re-processes all candidates through OpenRouter, even when the same KB article has been processed before. Caching would:
- Reduce API costs
- Speed up repeated lookups
- Improve consistency

## When to Implement

After the current knowledge base improvement is stable and tested.

## Implementation Plan

### 1. Create Cache Storage

```python
# File: scripts/kb_enhancement_cache.py

import hashlib
import json
from pathlib import Path

CACHE_DIR = Path("data/llm_cache")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

def get_cache_key(kb_content: str, incident_context: str) -> str:
    combined = f"{kb_content[:500]}|{incident_context[:200]}"
    return hashlib.sha256(combined.encode()).hexdigest()[:16]

def get_cached(kb_content: str, incident_context: str) -> dict | None:
    key = get_cache_key(kb_content, incident_context)
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text())
    return None

def set_cached(kb_content: str, incident_context: str, result: dict):
    key = get_cache_key(kb_content, incident_context)
    cache_file = CACHE_DIR / f"{key}.json"
    cache_file.write_text(json.dumps(result))
```

### 2. Update `openrouter_api_call.py`

```python
from kb_enhancement_cache import get_cached, set_cached

def enhance_solution(kb_content: str, incident_context: str) -> dict:
    cached = get_cached(kb_content, incident_context)
    if cached:
        return cached
    
    result = call_openrouter(...)
    set_cached(kb_content, incident_context, result)
    return result
```

## Estimated Impact

- First run: same time as now
- Subsequent runs: ~100ms vs ~2-5s per candidate
- Storage: ~1KB per cached entry