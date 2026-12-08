# VFX Search Backend (UE5 Niagara Edition)

Search engine for Unreal Engine 5 Niagara VFX assets (`UNiagaraSystem`). Loads `NiagaraK v2` (`2.0-niagara`) capture telemetry, generates semantic descriptions via Gemma 4 Vision, embeds via Qwen3-Embedding, and ranks results with weighted Semantic + Kinematic fusion.

## Quick Start

```powershell
# 1. Convert NiagaraK + JPG frames into Stage 2 database
python "SearchBE/main.py" convert --multik-dir "VFXData/NiagaraK" --frames-dir "VFXData/Frames" --output "VFXData/Database/database.niagara.json"

# 2. Start HTTP server (auto-managed by UE5 VFXSearch Plugin, or run manually)
python "SearchBE/main.py" serve --host 127.0.0.1 --port 8008
```

## Endpoints

- `GET /health` — Backend status, loaded record count, database path, active LLM settings.
- `GET /k-menu-options` — Faceted filter options derived from the indexed Niagara database.
- `POST /search` — Hybrid S+K search returning `id`, `asset_path` (`/Game/...`), `preview_strip_path`, `distance`, `d_sem`, `d_kin`, `summary`, and `tags`.
- `POST /infer-k` — Heuristic or LLM conversion from natural-language query into K-Menu filter presets.
- `POST /reload-db` — Hot-reload `database.niagara.json` after batch capture + conversion without restarting the server.
