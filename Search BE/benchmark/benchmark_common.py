from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict


BENCHMARK_DIR = Path(__file__).resolve().parent
SEARCH_BE_DIR = BENCHMARK_DIR.parent
REPO_ROOT = SEARCH_BE_DIR.parent


def resolve_repo_path(path_value: str) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return (REPO_ROOT / path).resolve()


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def load_google_api_key() -> str:
    env_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if env_key:
        return env_key

    dotenv_path = SEARCH_BE_DIR / ".env"
    if not dotenv_path.exists():
        return ""

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("GOOGLE_API_KEY="):
            return line.split("=", 1)[1].strip()

    return ""


def load_search_be_env() -> Dict[str, str]:
    dotenv_path = SEARCH_BE_DIR / ".env"
    if not dotenv_path.exists():
        return {}

    values: Dict[str, str] = {}
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_config(config_path: str) -> Dict[str, Any]:
    cfg_path = resolve_repo_path(config_path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"Config file not found: {cfg_path}")
    return json.loads(cfg_path.read_text(encoding="utf-8"))
