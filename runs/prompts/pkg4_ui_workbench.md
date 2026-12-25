# Task PKG-4: Build VoltCore Interactive Web Workbench UI (Served by FastAPI + Next.js Component Mirror)

## Context
- Repository root: `c:\Users\HP\Documents\Voltcore`
- Read these files first:
  - `services/solver-py/voltcore/app.py`
  - `services/solver-py/voltcore/schemas.py`
  - `services/solver-py/voltcore/layers/layer_ab.py`
  - `services/solver-py/voltcore/layers/layer_c.py`
  - `services/solver-py/voltcore/layers/layer_d.py`
  - `services/solver-py/voltcore/layers/layer_e.py` (if present; otherwise inspect API contracts)
- Python interpreter: `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe`

## Deliverables
Create ONLY these files:
1. `services/solver-py/voltcore/web/index.html`
2. `services/solver-py/voltcore/web/styles.css`
3. `services/solver-py/voltcore/web/app.js`
   - A sleek, dark-mode engineering workbench UI (inspired by MATLAB/LTspice/PowerWorld/VS Code) that runs directly in any modern browser at `http://localhost:8000/` with ZERO external CDN dependencies required (pure vanilla ES2022 + HTML5 Canvas + SVG so it works 100% offline!).
   - Must include:
     - **Left Curriculum Sidebar (Layers A, B, C, D, E)**: dynamically loads `/api/modules` and groups modules by ITU `ELKE_LS` Layer (A through E) with course codes badges (e.g., `EEF 211E`, `ELK 331E`, `KON 313E`, `ELK 322E`, `ELK 4901E`).
     - **Top Toolbar**: Active module title, course tags, "Run Simulation" button, "Co-Simulation Demo" button, "Export .vcore JSON", and live API health status pill.
     - **Interactive Unified Graph / Schematic Canvas (SVG)**:
       - Displays draggable engineering nodes & port wires for the active mode (Circuit Schematic for MNA, Control Block Diagram for KON 313E, Single-Line Diagram for ELK 322E, Co-Simulation Graph for Inverter -> Motor -> Control -> Grid).
     - **Parameter Inspector Panel**:
       - Pre-populated realistic engineering defaults for EVERY module endpoint across Layers A, B, C, D, and E (using valid JSON request payloads matching the FastAPI endpoints!), with editable form/JSON controls.
     - **Multi-Tab Visualization Pane**:
       - **Oscilloscope / Plotter (HTML5 Canvas)**: high-DPI multi-trace waveform plotter with gridlines, axis labels/units, legend, and cursor readout for `SimulationResult.traces`.
       - **2D Field / Lux Heatmap (HTML5 Canvas)**: renders 2D potential/lux matrix data when present in `metrics`.
       - **Symbolic & Equations**: renders `SimulationResult.symbolic` (LaTeX formulas, Verilog, ANSI C code, LaTeX report) cleanly.
       - **Physics Verification Gate**: displays every `PhysicsCheck` item with green PASS / red FAIL badges, measured vs expected values, and tolerance!
     - **Live WebSocket Scope** button connecting to `/ws/telemetry` to stream real-time 3-phase waveforms onto the oscilloscope canvas.

## Acceptance Criteria (fixed upfront; do not alter)
- All 3 files exist under `services/solver-py/voltcore/web/` and are valid HTML/CSS/JS (no syntax errors).
- `GET /` on FastAPI `TestClient` returns HTTP 200 containing `"VoltCore Workbench"`.
- `GET /static/app.js` and `GET /static/styles.css` return HTTP 200.
- Every default request payload in `app.js` matches the exact Pydantic request schema of the implemented backend endpoints in `layer_ab.py`, `layer_c.py`, `layer_d.py`, and `layer_e.py` (verify by writing a small check or testing against `TestClient`).
- Zero modifications to backend `.py` files.

## Environment & Rules
- Use `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe` for any Python verification commands. Do NOT install packages.
- Do NOT run `git commit` or `git push`.
- WAIT FOR EVERY COMMAND IN THE FOREGROUND; never end a turn while a command is still running.
- Out of scope: modifying `layer_ab.py`, `layer_c.py`, `layer_d.py`, `layer_e.py`, `app.py`, `schemas.py`.
- Final message: at most 15 lines: summary + verification results + gaps.
