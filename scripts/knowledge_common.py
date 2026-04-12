"""
Shared helpers for Stage 3: KB indexing and semantic search (LanceDB + embeddings).
"""

from __future__ import annotations

import html
import os
import re
from datetime import datetime, timezone
from pathlib import Path

# Default local model (lightweight, good quality for runbook/KB text)
DEFAULT_EMBED_MODEL = "all-MiniLM-L6-v2"
_SCRIPTS_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _SCRIPTS_DIR.parent
DEFAULT_LANCEDB_DIR = str(_PROJECT_ROOT / "data" / "lancedb_kb")
LANCEDB_TABLE = "knowledge_chunks"

_embedder = None


def knowledge_lancedb_path() -> str:
    return os.getenv("KNOWLEDGE_LANCEDB_PATH", DEFAULT_LANCEDB_DIR)


def embedding_model_name() -> str:
    return os.getenv("KNOWLEDGE_EMBED_MODEL", DEFAULT_EMBED_MODEL)


def get_embedder():
    global _embedder
    if _embedder is None:
        from sentence_transformers import SentenceTransformer

        _embedder = SentenceTransformer(embedding_model_name())
    return _embedder


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = get_embedder()
    vectors = model.encode(
        texts,
        convert_to_numpy=True,
        show_progress_bar=len(texts) > 32,
        normalize_embeddings=True,
    )
    return [v.tolist() for v in vectors]


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def chunk_text(text: str, max_chars: int = 900, overlap: int = 120) -> list[str]:
    """Split long text into overlapping chunks for embedding."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return chunks


def parse_sn_datetime(val: str | None) -> datetime | None:
    if not val or not isinstance(val, str):
        return None
    val = val.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(val[:19] if len(val) >= 19 else val, fmt).replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            continue
    return None


def days_since(dt: datetime | None) -> float | None:
    if dt is None:
        return None
    now = datetime.now(timezone.utc)
    return (now - dt).total_seconds() / 86400.0


def apply_score_boosts(
    base: float,
    *,
    doc_text: str,
    ci_name: str | None,
    updated_at: datetime | None,
) -> float:
    """Apply SOLUTION_SEARCH_SKILL-style multipliers (capped)."""
    score = float(base)
    if ci_name and ci_name not in ("", "[not provided]"):
        if ci_name.lower() in doc_text.lower():
            score *= 1.5
    if updated_at is not None:
        days = days_since(updated_at)
        if days is not None and days <= 90:
            score *= 1.2
    return min(score, 1.0)


# Raw embedding scores often cluster below 0.40; Stage 4 can apply the skill's 0.40 gate.
SCORE_THRESHOLD = float(os.getenv("KNOWLEDGE_SCORE_THRESHOLD", "0.35"))
