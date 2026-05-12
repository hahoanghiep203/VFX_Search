import os
import sys
from typing import List, Optional

import numpy as np

REPO_DIR = os.path.join(os.path.dirname(__file__), "qwen3_vl_repo")
EMBED_MODEL_ID = "Qwen/Qwen3-VL-Embedding-2B"
EMBED_DIM = 2048
INSTRUCTION = "Retrieve VFX particle effects relevant to the user query."

_embedder = None
_available = None


def is_available() -> bool:
    global _available
    if _available is not None:
        return _available
    try:
        import torch
        _available = torch.cuda.is_available() and os.path.isdir(REPO_DIR)
    except ImportError:
        _available = False
    return _available


def _get_embedder():
    global _embedder
    if _embedder is not None:
        return _embedder
    if not is_available():
        raise RuntimeError("Qwen3-VL not available (no CUDA or repo not found)")

    import torch
    if REPO_DIR not in sys.path:
        sys.path.insert(0, REPO_DIR)

    from src.models.qwen3_vl_embedding import Qwen3VLEmbedder

    print(f"Loading {EMBED_MODEL_ID} ...")
    _embedder = Qwen3VLEmbedder(
        model_name_or_path=EMBED_MODEL_ID,
        torch_dtype=torch.bfloat16,
    )
    print(f"Embedder ready (VRAM: {torch.cuda.memory_allocated()/1e9:.2f} GB)")
    return _embedder


def embed_query(text: str) -> List[float]:
    emb = _get_embedder()
    inputs = [{"text": text, "instruction": INSTRUCTION}]
    vecs = emb.process(inputs)
    return vecs[0].cpu().float().numpy().tolist()


def embed_effect(description: str, frame_path: Optional[str] = None) -> List[float]:
    emb = _get_embedder()
    if frame_path and os.path.isfile(frame_path):
        inp = {"text": description, "image": frame_path}
    else:
        inp = {"text": description}
    vecs = emb.process([inp])
    return vecs[0].cpu().float().numpy().tolist()


def get_dim() -> int:
    return EMBED_DIM
