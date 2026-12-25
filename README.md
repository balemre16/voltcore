# VoltCore Workbench — ITU `ELKE_LS` Unified Engineering OS

**VoltCore Workbench** is a contract-first, local engineering simulation, lab verification, and capstone co-simulation workbench covering all 5 curriculum layers (A–E) of ITU Electrical Engineering (`ELKE_LS`, 2021–2022+ curriculum).

## Monorepo Architecture

- `packages/schemas/` — Frozen Unified Engineering Graph JSON Schema & TypeScript contracts (`ProjectWorkspace`, `SignalTrace`, `SimulationResult`, `CircuitGraph`, `GridModel`, `TransferFunc`, `FieldMesh`, `ModuleManifest`, `CoSimLink`).
- `services/solver-py/` — FastAPI + WebSocket scientific computing engine (22 registered modules across Layers A–E) + built-in offline interactive Web Workbench UI (`voltcore/web/`).
- `crates/mna-core/` — Pure-Rust Modified Nodal Analysis (MNA) LU solver & switched Buck converter kernel (`Cargo.toml` + `src/lib.rs`).
- `apps/desktop/` — Tauri v2 + Next.js desktop shell configuration (`package.json`, `src-tauri/tauri.conf.json`).
- `muse-reports/` — Mandatory per-package Muse thinking, token, and execution reports.

## Quick Start (Windows PowerShell)

```powershell
# 1. Start the VoltCore Workbench server (API + Interactive Web UI)
.\.venv\Scripts\python.exe -m uvicorn voltcore.app:app --app-dir services/solver-py --host 127.0.0.1 --port 8000

# 2. Open in browser:
#    http://127.0.0.1:8000/         (Interactive VoltCore Workbench UI)
#    http://127.0.0.1:8000/docs     (OpenAPI / Swagger Interactive Docs)

# 3. Run the full Physics-First CI test suite (85 tests)
.\.venv\Scripts\python.exe -m pytest services/solver-py/tests -v
```
