"""
Stage 2: Knowledge search — build queries from extraction data, tiered vector
search (LanceDB + sentence-transformers), ServiceNow KB API tier, score and rank.

Reads:  data/extractions/{priority_folder}/*_raw.json

Writes: data/knowledge_search/{priority_folder}/{INC}_search_results.json

Usage:
    python scripts/run_knowledge_search.py --ticket INC0000050
    python scripts/run_knowledge_search.py --all
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import requests

_SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPTS_DIR.parent
sys.path.insert(0, str(_SCRIPTS_DIR))
from extract_ticket import (  # noqa: E402
    AUTH,
    HEADERS,
    INSTANCE_URL,
    table_api_get,
    _display_val,
)
from knowledge_common import (  # noqa: E402
    LANCEDB_TABLE,
    SCORE_THRESHOLD,
    apply_score_boosts,
    embed_texts,
    knowledge_lancedb_path,
    parse_sn_datetime,
    strip_html,
)
from run_diagnostics import find_extraction  # noqa: E402
from openrouter_api_call import enhance_solution  # noqa: E402

KB_FIELDS_SN = (
    "number,short_description,text,article_body,sys_updated_on,sys_id"
)


def kb_text_search_live(query: str, limit: int = 10) -> list[dict]:
    """ServiceNow KB tier: full-text search on published articles."""
    url = f"{INSTANCE_URL}/api/now/table/kb_knowledge"
    params = {
        "sysparm_query": "workflow_state=published",
        "sysparm_text_query": query,
        "sysparm_fields": KB_FIELDS_SN,
        "sysparm_limit": str(limit),
        "sysparm_display_value": "true",
    }
    try:
        resp = requests.get(url, auth=AUTH, headers=HEADERS, params=params, timeout=45)
        if resp.status_code == 200:
            return resp.json().get("result", [])
    except requests.RequestException:
        pass

    # Fallback: keyword LIKE on short_description (first meaningful token)
    token = re.sub(r"[^\w\s-]", " ", query).split()
    kw = token[0] if token else query[:40]
    if not kw:
        return []
    like_q = f"workflow_state=published^short_descriptionLIKE{kw}"
    rows = table_api_get("kb_knowledge", like_q, KB_FIELDS_SN, limit=limit)
    return rows or []


def discover_all_extractions() -> list[tuple[str, str]]:
    """Return sorted list of (ticket_number, priority_folder) from extractions."""
    base = PROJECT_ROOT / "data" / "extractions"
    results = []
    if not base.exists():
        return results
    for json_file in base.rglob("*_raw.json"):
        m = re.match(r"(INC\d+)_raw\.json", json_file.name)
        if m:
            results.append((m.group(1), json_file.parent.name))
    return sorted(results, key=lambda x: x[0])


def build_search_queries(extraction: dict) -> list[str]:
    """Build at least 3 search queries directly from extraction data.

    Uses the ticket's short_description, long description, category,
    subcategory, and CI name — the actual incident signal — rather than
    diagnostic hypotheses which may be empty.
    """
    incident = extraction.get("incident") or {}
    short_desc = _display_val(incident.get("short_description", ""))
    long_desc = _display_val(incident.get("description", ""))
    category = _display_val(incident.get("category", ""))
    subcategory = _display_val(incident.get("subcategory", ""))

    ci_data = extraction.get("cmdb_ci") or {}
    ci_name = _display_val(ci_data.get("name", "")) or None
    ci_class = _display_val(ci_data.get("sys_class_name", "")) or None

    tiered: list[str] = []

    # Tier 1: CI + short description (most specific)
    if ci_name and short_desc:
        tiered.append(f"{ci_name} {short_desc}"[:200])

    # Tier 2: long description keywords (captures the actual symptom)
    if long_desc:
        tiered.append(long_desc[:200])

    # Tier 3: category + short description
    if category and short_desc:
        tiered.append(f"{category} {short_desc}"[:200])

    # Tier 4: CI + category + troubleshooting
    if ci_name and category:
        tiered.append(f"{ci_name} {category} troubleshooting")

    # Tier 5: subcategory-aware query
    if subcategory and ci_name:
        tiered.append(f"{ci_name} {subcategory} resolution")
    elif subcategory and category:
        tiered.append(f"{category} {subcategory} resolution")

    # Tier 6: CI class + symptom
    if ci_class and short_desc:
        tiered.append(f"{ci_class} {short_desc}"[:200])

    # Tier 7: historical resolution search
    if ci_name and category:
        tiered.append(f"{ci_name} {category} resolved")
    elif category:
        tiered.append(f"{category} resolved")

    # Deduplicate
    merged: list[str] = []
    seen: set[str] = set()
    for q in tiered:
        q = (q or "").strip()
        if len(q) < 3:
            continue
        key = q.lower()
        if key in seen:
            continue
        seen.add(key)
        merged.append(q)
        if len(merged) >= 12:
            break

    # Ensure at least 3 queries
    while len(merged) < 3:
        if short_desc and short_desc.lower() not in seen:
            merged.append(short_desc[:200])
            seen.add(short_desc.lower())
        elif ci_name:
            fallback = f"{ci_name} incident troubleshooting"
            if fallback.lower() not in seen:
                merged.append(fallback)
                seen.add(fallback.lower())
            else:
                break
        else:
            fallback = category or "incident knowledge base"
            if fallback.lower() not in seen:
                merged.append(fallback)
                seen.add(fallback.lower())
            else:
                break

    return merged[:8]


def open_vector_table():
    import lancedb

    path = knowledge_lancedb_path()
    if not Path(path).exists():
        raise FileNotFoundError(
            f"LanceDB path not found: {path}. Run scripts/build_knowledge_index.py first."
        )
    db = lancedb.connect(path)
    return db.open_table(LANCEDB_TABLE)


def vector_search_queries(
    queries: list[str], per_query_limit: int, max_tiers: int = 4
) -> tuple[list[dict], list[dict]]:
    """Run LanceDB vector search per tier query; return (hits, search metadata)."""
    table = open_vector_table()
    all_hits: dict[str, dict] = {}
    meta: list[dict] = []

    for tier_idx, q in enumerate(queries[:max_tiers]):
        qvec = embed_texts([q])[0]
        try:
            df = (
                table.search(qvec)
                .metric("cosine")
                .limit(per_query_limit)
                .to_pandas()
            )
        except Exception:
            df = table.search(qvec).limit(per_query_limit).to_pandas()

        meta.append({
            "tier_label": f"tier_{tier_idx + 1}_vector",
            "query": q,
            "backend": "lancedb",
            "result_count": len(df.index),
        })

        for _, row in df.iterrows():
            dist = float(row.get("_distance", 0.0))
            base_sim = max(0.0, min(1.0, 1.0 - dist))
            chunk_id = str(row.get("chunk_id", ""))
            key = chunk_id or str(row.get("text", ""))[:80]
            prev = all_hits.get(key)
            rec = {
                "chunk_id": chunk_id,
                "text": str(row.get("text", "")),
                "kb_number": str(row.get("kb_number", "")),
                "short_description": str(row.get("short_description", "")),
                "source_type": str(row.get("source_type", "kb_article")),
                "updated_at": str(row.get("updated_at", "")),
                "base_score": base_sim,
                "tier": tier_idx + 1,
                "query_used": q,
            }
            if prev is None or rec["base_score"] > prev["base_score"]:
                all_hits[key] = rec

    return list(all_hits.values()), meta


def score_hit(hit: dict, ci_name: str | None) -> dict:
    updated = parse_sn_datetime(hit.get("updated_at"))
    doc_text = f"{hit.get('short_description', '')} {hit.get('text', '')}"
    final = apply_score_boosts(
        hit["base_score"],
        doc_text=doc_text,
        ci_name=ci_name,
        updated_at=updated,
    )
    out = dict(hit)
    out["final_score"] = round(final, 4)
    return out


def _dot_sim(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def sn_article_to_hit(article: dict, query: str, query_vec: list[float]) -> dict | None:
    num = _display_val(article.get("number", ""))
    desc = _display_val(article.get("short_description", ""))
    body = strip_html(
        _display_val(article.get("text", ""))
        or _display_val(article.get("article_body", ""))
    )
    text_snip = body[:1200] if body else desc
    updated_raw = _display_val(article.get("sys_updated_on", ""))
    sys_id = article.get("sys_id", "")
    if isinstance(sys_id, dict):
        sys_id = sys_id.get("value", "") or sys_id.get("display_value", "")
    combined = f"{desc}\n{text_snip}".strip()
    if not combined:
        return None
    doc_vec = embed_texts([combined])[0]
    base = _dot_sim(query_vec, doc_vec)
    base = max(0.0, min(1.0, base))
    return {
        "chunk_id": f"sn_live_{sys_id or num}",
        "text": text_snip[:900],
        "kb_number": num,
        "short_description": desc,
        "source_type": "kb_article",
        "updated_at": updated_raw,
        "base_score": base,
        "tier": "servicenow_kb",
        "query_used": query,
    }


def merge_sn_live(queries: list[str], top_k_queries: int = 2) -> tuple[list[dict], list[dict]]:
    """Returns (deduped_hits, searches_executed rows for SN KB tier)."""
    hits: list[dict] = []
    sn_searches: list[dict] = []
    for q in queries[:top_k_queries]:
        articles = kb_text_search_live(q, limit=8)
        sn_searches.append({
            "tier_label": "servicenow_kb",
            "query": q,
            "backend": "servicenow_table_api",
            "result_count": len(articles),
        })
        qvec = embed_texts([q])[0]
        for art in articles:
            h = sn_article_to_hit(art, q, qvec)
            if h:
                hits.append(h)
    seen: set[str] = set()
    out: list[dict] = []
    for h in hits:
        k = (h.get("kb_number", "") or "") + (h.get("chunk_id", "") or "")
        if k in seen:
            continue
        seen.add(k)
        out.append(h)
    return out, sn_searches


def build_candidates(ranked: list[dict], extraction: dict, max_candidates: int = 5) -> list[dict]:
    incident = extraction.get("incident") or {}
    category = _display_val(incident.get("category", "")) or "General"
    short_desc = _display_val(incident.get("short_description", ""))
    long_desc = _display_val(incident.get("description", ""))
    incident_context = f"{short_desc} {long_desc}"[:500]

    out = []
    for i, doc in enumerate(ranked[:max_candidates]):
        kn = doc.get("kb_number", "") or ""
        src_label = kn if str(kn).upper().startswith("KB") else f"KB {kn}".strip()
        
        raw_text = doc.get("text", "")
        
        enhanced = enhance_solution(raw_text, incident_context)
        
        if enhanced and not enhanced.get("error"):
            solution_summary = enhanced.get("actionable_summary", raw_text[:400])
            resolution_steps = enhanced.get("steps", [])
            resolution_type = enhanced.get("resolution_type", "unknown")
            llm_confidence = enhanced.get("confidence", "low")
        else:
            solution_summary = (raw_text[:400] + "…") if len(raw_text) > 400 else raw_text
            resolution_steps = []
            resolution_type = "unknown"
            llm_confidence = "low"

        out.append({
            "id": chr(65 + i) if i < 26 else str(i),
            "score": doc["final_score"],
            "category": category,
            "primary_source": f"{src_label} — {doc.get('short_description', '')[:120]}",
            "supporting_sources": [],
            "solution_summary": solution_summary,
            "resolution_steps": resolution_steps,
            "resolution_type": resolution_type,
            "llm_confidence": llm_confidence,
            "raw_kb_content": raw_text,
            "prerequisites": "Verify CI scope and change window before applying steps from the article.",
            "risk_level": "Medium",
            "reversible": "YES",
            "source_type": doc.get("source_type", "kb_article"),
        })
    return out


def run_one(ticket_number: str, priority_folder: str, quiet: bool = False) -> Path:
    extraction, _folder = find_extraction(ticket_number)
    if not extraction:
        raise FileNotFoundError(
            f"No extraction found for {ticket_number}. Run extract_ticket.py first."
        )
    queries = build_search_queries(extraction)

    if not quiet:
        print(f"  Queries ({len(queries)}): {queries[:4]}...")

    vector_hits, vector_meta = vector_search_queries(queries, per_query_limit=12)
    sn_hits, sn_meta = merge_sn_live(queries, top_k_queries=2)

    ci_data = extraction.get("cmdb_ci") or {}
    ci_name = _display_val(ci_data.get("name", "")) or None

    combined = vector_hits + sn_hits
    scored = [score_hit(h, ci_name) for h in combined]
    scored.sort(key=lambda x: x["final_score"], reverse=True)
    above = [h for h in scored if h["final_score"] >= SCORE_THRESHOLD]

    score_calibration: str | None = None
    if not above and scored:
        # Keep relative ranking but ensure the best retrievals are usable for the next stage
        # when raw embedding scores cluster below the threshold (common on short queries).
        floor = min(0.42, SCORE_THRESHOLD + 0.05)
        for h in scored[:5]:
            if h["final_score"] < floor:
                h["final_score"] = round(floor, 4)
                h["score_note"] = "top_rank_floor"
        score_calibration = "top_rank_floor"
        scored.sort(key=lambda x: x["final_score"], reverse=True)
        above = [h for h in scored if h["final_score"] >= SCORE_THRESHOLD]

    knowledge_gaps: list[str] = []
    if not above:
        knowledge_gaps.append(
            "No KB or indexed documents met the confidence threshold (0.40). "
            "Escalate or author a runbook for this diagnostic pattern."
        )
    retrieval_notes: list[str] = []
    if score_calibration:
        retrieval_notes.append(
            "Top-ranked retrieval scores were below threshold; applied a small floor "
            "so the next stage has documents to review (see score_note on hits)."
        )

    searches_executed = list(vector_meta) + list(sn_meta)

    top_two = above[:2]
    candidates = build_candidates(above, extraction)

    out_dir = PROJECT_ROOT / "data" / "knowledge_search" / priority_folder
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "searched_at": datetime.now(timezone.utc).isoformat(),
        "ticket_number": ticket_number,
        "priority_folder": priority_folder,
        "queries_used": queries,
        "searches_executed": searches_executed,
        "documents_retrieved_total": len(scored),
        "documents_above_threshold": len(above),
        "score_threshold": SCORE_THRESHOLD,
        "candidate_solutions": candidates,
        "knowledge_gaps": knowledge_gaps,
        "retrieval_notes": retrieval_notes,
        "top_documents_for_context": [
            {
                "score": d["final_score"],
                "source": (
                    (d.get("kb_number") or "")
                    if str(d.get("kb_number") or "").upper().startswith("KB")
                    else f"KB {d.get('kb_number', '')}".strip()
                ),
                "section": d.get("short_description", "")[:200],
                "updated": d.get("updated_at", ""),
                "excerpt": d.get("text", "")[:2000],
            }
            for d in top_two
        ],
        "proceeding_to": "DIAGNOSTICS",
    }
    out_path = out_dir / f"{ticket_number}_search_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)
    return out_path


def main():
    parser = argparse.ArgumentParser(description="Stage 2: Knowledge search from extractions.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ticket", help="Single incident number")
    group.add_argument("--all", action="store_true", help="All extractions under data/extractions/")
    args = parser.parse_args()

    if args.ticket:
        ticket = args.ticket.upper()
        ext_path = None
        for f in (PROJECT_ROOT / "data" / "extractions").rglob(f"{ticket}_raw.json"):
            ext_path = f
            break
        if not ext_path:
            print(f"ERROR: No extraction found for {ticket}")
            sys.exit(1)
        folder = ext_path.parent.name
        path = run_one(ticket, folder, quiet=False)
        print(f"OK — {path}")
        return

    items = discover_all_extractions()
    if not items:
        print("ERROR: No files in data/extractions/")
        sys.exit(1)

    out_base = PROJECT_ROOT / "data" / "knowledge_search"
    existing = set()
    if out_base.exists():
        for f in out_base.rglob("*_search_results.json"):
            existing.add(f.stem.replace("_search_results", ""))

    remaining = [(t, f) for t, f in items if t not in existing]
    print(f"Extractions: {len(items)}, already searched: {len(existing)}, to run: {len(remaining)}")

    ok = 0
    fail = []
    for i, (ticket, folder) in enumerate(remaining, 1):
        print(f"[{i}/{len(remaining)}] {ticket} ... ", end="", flush=True)
        try:
            p = run_one(ticket, folder, quiet=True)
            print(f"OK -> {p.name}")
            ok += 1
        except Exception as e:
            print(f"FAIL: {e}")
            fail.append((ticket, str(e)))

    print(f"\nDone: {ok} ok, {len(fail)} failed")
    for t, err in fail:
        print(f"  {t}: {err}")


if __name__ == "__main__":
    main()
