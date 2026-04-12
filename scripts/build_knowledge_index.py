"""
Stage 3a: Pull published ServiceNow KB articles via Table API and index
chunks into LanceDB with sentence-transformers embeddings.

Usage:
    python scripts/build_knowledge_index.py
    python scripts/build_knowledge_index.py --page-size 100 --max-articles 500
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_ticket import INSTANCE_URL, table_api_get  # noqa: E402
from knowledge_common import (  # noqa: E402
    LANCEDB_TABLE,
    chunk_text,
    embed_texts,
    knowledge_lancedb_path,
    strip_html,
)

KB_FIELDS = (
    "number,short_description,text,article_body,sys_updated_on,sys_id,workflow_state"
)


def fetch_kb_page(offset: int, page_size: int, query: str) -> list | None:
    """Fetch one page of kb_knowledge rows."""
    return table_api_get(
        "kb_knowledge",
        query,
        KB_FIELDS,
        display_value="true",
        limit=page_size,
        offset=offset,
    )


def fetch_published_kb_page(offset: int, page_size: int) -> list | None:
    return fetch_kb_page(offset, page_size, "workflow_state=published")


def article_body_text(rec: dict) -> str:
    raw = rec.get("text") or rec.get("article_body") or ""
    if isinstance(raw, dict):
        raw = raw.get("display_value", "") or raw.get("value", "")
    return strip_html(str(raw))


def short_desc(rec: dict) -> str:
    v = rec.get("short_description", "")
    if isinstance(v, dict):
        return str(v.get("display_value", "") or "")
    return str(v or "")


def updated_on_str(rec: dict) -> str:
    v = rec.get("sys_updated_on", "")
    if isinstance(v, dict):
        return str(v.get("display_value", "") or "")
    return str(v or "")


def _collect_with_query(
    query: str, max_articles: int | None, page_size: int
) -> list[dict]:
    all_rows: list[dict] = []
    offset = 0
    while True:
        page = fetch_kb_page(offset, page_size, query)
        if page is None:
            print("  WARNING: KB list request failed; stopping pagination.")
            break
        if not page:
            break
        all_rows.extend(page)
        offset += len(page)
        print(f"  Fetched {len(all_rows)} KB article(s) ...")
        if max_articles is not None and len(all_rows) >= max_articles:
            all_rows = all_rows[:max_articles]
            break
        if len(page) < page_size:
            break
    return all_rows


def collect_all_kb(max_articles: int | None, page_size: int) -> list[dict]:
    rows = _collect_with_query("workflow_state=published", max_articles, page_size)
    if not rows:
        print("  No rows with workflow_state=published; trying active=true ...")
        rows = _collect_with_query("active=true", max_articles, page_size)
    return rows


def build_rows(records: list[dict]) -> list[dict]:
    """Flatten articles into chunk rows with metadata (no vectors yet)."""
    rows: list[dict] = []
    for rec in records:
        num = rec.get("number", "")
        if isinstance(num, dict):
            num = num.get("display_value", "") or ""
        sys_id = rec.get("sys_id", "")
        if isinstance(sys_id, dict):
            sys_id = sys_id.get("value", "") or sys_id.get("display_value", "")
        desc = short_desc(rec)
        body = article_body_text(rec)
        full = f"{desc}\n\n{body}".strip()
        if not full:
            continue
        chunks = chunk_text(full)
        updated = updated_on_str(rec)
        for i, chunk in enumerate(chunks):
            chunk_id = f"{sys_id or num or 'doc'}_{i}_{uuid.uuid4().hex[:8]}"
            rows.append({
                "chunk_id": chunk_id,
                "doc_sys_id": str(sys_id or ""),
                "kb_number": str(num or ""),
                "short_description": desc[:500],
                "text": chunk,
                "source_type": "kb_article",
                "updated_at": updated,
            })
    return rows


def main():
    parser = argparse.ArgumentParser(
        description="Index ServiceNow KB articles into LanceDB.")
    parser.add_argument("--page-size", type=int, default=100)
    parser.add_argument("--max-articles", type=int, default=None,
                        help="Cap articles fetched (for testing)")
    parser.add_argument("--embed-batch", type=int, default=64,
                        help="Batch size for embedding encode")
    args = parser.parse_args()

    if args.page_size <= 0:
        print("ERROR: --page-size must be positive")
        sys.exit(2)

    print(f"Instance: {INSTANCE_URL}")
    print("Fetching published kb_knowledge records ...")
    records = collect_all_kb(args.max_articles, args.page_size)
    if not records:
        print("No published KB articles returned. Check workflow_state=published "
              "or permissions (kb_knowledge read).")
        sys.exit(1)

    print(f"Building text chunks from {len(records)} article(s) ...")
    rows = build_rows(records)
    if not rows:
        print("No indexable text after chunking (empty bodies).")
        sys.exit(1)

    print(f"Embedding {len(rows)} chunk(s) with sentence-transformers ...")
    vectors: list[list[float]] = []
    batch = max(1, args.embed_batch)
    for i in range(0, len(rows), batch):
        batch_rows = rows[i : i + batch]
        texts = [r["text"] for r in batch_rows]
        vectors.extend(embed_texts(texts))

    for r, vec in zip(rows, vectors):
        r["vector"] = vec

    out_dir = Path(knowledge_lancedb_path())
    out_dir.mkdir(parents=True, exist_ok=True)
    import lancedb

    db = lancedb.connect(str(out_dir))
    tbl = db.create_table(LANCEDB_TABLE, rows, mode="overwrite")

    manifest = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "instance_url": INSTANCE_URL,
        "articles_indexed": len(records),
        "chunks_indexed": len(rows),
        "lancedb_path": str(out_dir),
        "table": LANCEDB_TABLE,
        "embed_model": os.getenv("KNOWLEDGE_EMBED_MODEL", "all-MiniLM-L6-v2"),
    }
    man_path = out_dir / "index_manifest.json"
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    row_count = getattr(tbl, "count_rows", lambda: len(tbl))()
    print(f"OK — LanceDB table '{LANCEDB_TABLE}' rows: {row_count}")
    print(f"Manifest: {man_path}")


if __name__ == "__main__":
    main()
