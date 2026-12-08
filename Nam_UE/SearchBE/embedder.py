import os
import sys
from typing import List, Optional

import requests

REPO_DIR = os.path.join(os.path.dirname(__file__), "qwen3_vl_repo")
EMBED_MODEL_ID = "Qwen/Qwen3-VL-Embedding-2B"
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:4b")
EMBED_PROVIDER = os.getenv("EMBED_PROVIDER", "auto").strip().lower()
INSTRUCTION = "Retrieve Unreal Engine 5 Niagara VFX particle effects relevant to the user query."

_embedder = None
_active_backend: Optional[str] = None
_cached_dim: int = 4096


def _probe_ollama_model() -> bool:
    if EMBED_PROVIDER in {"hash", "none", "disabled"}:
        return False
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=1.5)
        if resp.status_code != 200:
            return False
        models = resp.json().get("models", [])
        target_base = OLLAMA_EMBED_MODEL.split(":")[0].lower()
        for m in models:
            name = str(m.get("name", "")).lower()
            if name == OLLAMA_EMBED_MODEL.lower() or name.startswith(target_base):
                return True
    except Exception:
        return False
    return False


def is_available() -> bool:
    global _active_backend
    if _active_backend is not None:
        return _active_backend != "none"

    if EMBED_PROVIDER in {"hash", "none", "disabled"}:
        _active_backend = "none"
        return False

    if EMBED_PROVIDER in {"auto", "ollama"} and _probe_ollama_model():
        _active_backend = "ollama"
        return True

    if EMBED_PROVIDER in {"auto", "qwen_vl"}:
        try:
            import torch
            if torch.cuda.is_available() and os.path.isdir(REPO_DIR):
                _active_backend = "qwen_vl"
                return True
        except ImportError:
            pass

    _active_backend = "none"
    return False


def _ollama_embed(text: str, is_query: bool = False) -> List[float]:
    global _cached_dim
    formatted = f"Instruct: {INSTRUCTION}\nQuery: {text}" if is_query else text
    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/embed",
        json={"model": OLLAMA_EMBED_MODEL, "input": [formatted]},
        timeout=60,
    )
    resp.raise_for_status()
    embeddings = resp.json().get("embeddings", [])
    if not embeddings or not isinstance(embeddings[0], list):
        raise RuntimeError(f"Unexpected Ollama embed payload for {OLLAMA_EMBED_MODEL}")
    vec = [float(x) for x in embeddings[0]]
    _cached_dim = len(vec)
    return vec


def _get_qwen_vl_embedder():
    global _embedder, _cached_dim
    if _embedder is not None:
        return _embedder
    import torch
    if REPO_DIR not in sys.path:
        sys.path.insert(0, REPO_DIR)
    from src.models.qwen3_vl_embedding import Qwen3VLEmbedder

    _embedder = Qwen3VLEmbedder(
        model_name_or_path=EMBED_MODEL_ID,
        torch_dtype=torch.bfloat16,
    )
    _cached_dim = 2048
    return _embedder


def embed_query(text: str) -> List[float]:
    if not is_available():
        raise RuntimeError("No dense embedding backend available.")
    if _active_backend == "ollama":
        return _ollama_embed(text, is_query=True)
    emb = _get_qwen_vl_embedder()
    vecs = emb.process([{"text": text, "instruction": INSTRUCTION}])
    return vecs[0].cpu().float().numpy().tolist()


def embed_effect(description: str, frame_path: Optional[str] = None) -> List[float]:
    if not is_available():
        raise RuntimeError("No dense embedding backend available.")
    if _active_backend == "ollama":
        return _ollama_embed(description, is_query=False)
    emb = _get_qwen_vl_embedder()
    inp = {"text": description, "image": frame_path} if (frame_path and os.path.isfile(frame_path)) else {"text": description}
    vecs = emb.process([inp])
    return vecs[0].cpu().float().numpy().tolist()


def get_dim() -> int:
    return _cached_dim
