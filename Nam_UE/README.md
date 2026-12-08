# VFX Search — Unreal Engine 5 (Niagara)

AI-Powered Dual Semantic-Kinematic ($S + K$) Retrieval System for **Unreal Engine 5.5 Niagara** (`UNiagaraSystem`).

## Architecture Overview

1. **Unified Black-Box Niagara Extraction (`VFXSearchHost/Plugins/VFXSearch`)**
   - Replaces Unity's 5 separate component extractors with **one unified emitter pipeline** via `UNiagaraSimCache` (`CPUSim` + `GPUSim` readback).
   - Computes cylindrical velocities `[v_radial, v_axial, v_angular]` (in m/s, Z-axial) and `meanSpeed` so symmetric 360° explosions and swirling portals never cancel out to zero.
   - Captures 8 orbit views (`USceneCaptureComponent2D`, JPG q85) in an isolated `FPreviewScene` and builds 4×4 hover flipbook strips.
   - Integrates directly into Unreal Editor (`Tools -> VFX Search (Niagara)`) with full K-Menu filtering, `S/K` fusion slider, **Spawn** (Ctrl+Z undoable), **Locate**, and **Drag & Drop** into Level Viewport.
   - Automatically starts and manages the background Python `SearchBE` server.

2. **Python Search Backend (`SearchBE`)**
   - Upgraded for `2.0-niagara` (`NiagaraK v2`) telemetry, `meanSpeed` speed-tag priority, Scale/AABB radial growth fallback for single-particle mesh shockwaves, and hot-reload `/reload-db` + `/infer-k` endpoints.

## Setup & Build (UE 5.5 + Visual Studio 2022)

1. Install **Unreal Engine 5.5** via Epic Games Launcher and **Visual Studio 2022** (*Game development with C++* workload).
2. Right-click `VFXSearchHost/VFXSearchHost.uproject` → **Generate Visual Studio project files**.
3. Open `VFXSearchHost.sln`, set configuration to **Development Editor / Win64**, and build.
4. Put or import `UNiagaraSystem` assets under `/Game/VFX` (convert any legacy Cascade `UParticleSystem` assets to Niagara first).
5. Open `Tools -> VFX Search (Niagara)` in Unreal Editor and click **Capture & Update Index**.

## Running Automated Backend Tests

```powershell
& "F:\Docs\Unity projects\VFX_Search\.venv\Scripts\python.exe" -m unittest discover -s "F:\Docs\VFX_Search_UE5\SearchBE\tests" -v
```
