from __future__ import annotations

import os
from typing import List, Optional

import requests


EMBED_MODEL_ID = os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:4b")
EMBED_DIM = int(os.getenv("OLLAMA_EMBED_DIM", "2560"))
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
INSTRUCTION = os.getenv(
    "OLLAMA_QUERY_INSTRUCTION",
    "Retrieve Unity VFX particle effects relevant to the user query.",
)

_available: bool | None = None


def is_available() -> bool:
    global _available
    if _available is not None:
        return _available
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        _available = response.status_code < 400
    except requests.RequestException:
        _available = False
    return _available


def _embed(texts: List[str], *, timeout_seconds: int | None = None) -> List[List[float]]:
    if not texts:
        return []

    response = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={
            "model": EMBED_MODEL_ID,
            "input": texts,
            "options": {"num_ctx": int(os.getenv("OLLAMA_EMBED_NUM_CTX", "2048"))},
        },
        timeout=timeout_seconds or int(os.getenv("OLLAMA_EMBED_TIMEOUT_SECONDS", "900")),
    )
    if response.status_code >= 400:
        detail = response.text.strip()
        raise RuntimeError(f"Ollama embed failed for {EMBED_MODEL_ID}: HTTP {response.status_code}: {detail}")

    payload = response.json()
    embeddings = payload.get("embeddings")
    if not isinstance(embeddings, list) or len(embeddings) != len(texts):
        raise ValueError(f"Unexpected Ollama embedding response: {payload}")
    return [[float(x) for x in embedding] for embedding in embeddings]


def _format_query(text: str) -> str:
    clean = str(text or "vfx effect").strip() or "vfx effect"
    if not INSTRUCTION.strip():
        return clean
    return f"Instruct: {INSTRUCTION.strip()}\nQuery: {clean}"


def embed_query(text: str) -> List[float]:
    return _embed([_format_query(text)])[0]


def embed_effect(description: str, frame_path: Optional[str] = None) -> List[float]:
    # The current benchmark embeds the generated S.description text. The frame
    # parameter is kept for the older converter call signature.
    del frame_path
    text = str(description or "vfx effect").strip() or "vfx effect"
    return _embed([text])[0]


def get_dim() -> int:
    return EMBED_DIM
