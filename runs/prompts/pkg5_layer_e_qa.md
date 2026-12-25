# Task PKG-5: Implement Layer E (Co-Simulation Bridge, Lab Verification, LaTeX Report, MT Electives) & Physics-First Golden QA Suite

## Context
- Repository root: `c:\Users\HP\Documents\Voltcore`
- Read these files first (do NOT modify them):
  - `services/solver-py/voltcore/schemas.py`
  - `services/solver-py/voltcore/units.py`
  - `services/solver-py/voltcore/registry.py`
  - `services/solver-py/voltcore/app.py`
  - `services/solver-py/voltcore/layers/layer_ab.py`
  - `services/solver-py/voltcore/layers/layer_c.py`
  - `services/solver-py/voltcore/layers/layer_d.py`
- Python interpreter: `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe`

## Deliverables
Create ONLY these two files:
1. `services/solver-py/voltcore/layers/layer_e.py`
   - Must export `router = APIRouter(prefix="/api/e", tags=["Layer E"])`
   - Must register every Layer E & MT elective module below into `voltcore.registry.registry` using `ModuleManifest` on import!
   - Implement these 5 endpoints:
     1. `POST /api/e/cosim/drive-to-grid` (`ELK 4901E`, `ELK 4902E`):
        - **Unified Engineering Graph Co-Simulation**: couples
          (a) `ELK 331E` 3-phase SPWM Inverter (`v_dc`, `mod_index`, `f_sw_hz`, `f_out_hz`) ->
          (b) `ELK 356E` Induction Motor (`V_ll` = inverter fundamental line voltage, `f_hz` = `f_out_hz`, `slip`, motor params) ->
          (c) `KON 313E` Speed Control Loop (`kp`, `ki`, plant inertia `J`, friction `B`) ->
          (d) `ELK 495` / `ELK 322E` Grid Harmonic & IEEE 519 THD Impact Check (`thd_limit_pct = 5.0` or `8.0`).
        - Must actually invoke the solver functions from `layer_c` (or share their exact models) so data genuinely flows across modules! Return combined metrics, multi-stage traces, `links` graph, and end-to-end physics checks (power continuity from DC bus -> Inverter -> Motor shaft).
     2. `POST /api/e/lab/verify-and-report` (`ELK 4901E`, `ELK 4902E`):
        - Input: `experiment_title`, `course_code`, `sim_trace` (`x`, `y`), `measured_csv` (CSV string with `time,value` rows) or `measured_trace`, optional `bom` list.
        - Align/interpolate measured data onto simulation timebase, compute RMS error, MAE, NRMSE `%`, correlation `R^2`, phase lag estimate, and generate a complete ITU-formatted **LaTeX report** string in `symbolic["latex_report"]` (including title, abstract, equation, error table, BOM table, and conclusion).
     3. `POST /api/e/electives/digital-protection` (`ELK 415E`):
        - Mho distance relay impedance trajectory (`R-X` diagram) with Zone 1 (80% line), Zone 2 (120%), Zone 3 (220%) circles + differential protection (`I_diff` vs `I_bias` slope characteristic).
     4. `POST /api/e/electives/ev-drive-cycle` (`ELK 428E`, `ELK 488E`):
        - Electric vehicle longitudinal dynamics & battery consumption over a drive cycle (`time_s`, `speed_kmh`), computing traction power, regenerative braking energy recovery, FOC torque/id-iq reference, battery SOC `%` trace, and energy consumption (`Wh/km`).
     5. `POST /api/e/electives/power-quality` (`ELK 495`):
        - Harmonic spectrum & IEEE 519-2014 compliance checker (THD-V, TDD-I, individual harmonic order limits, K-factor for transformer derating).

2. `services/solver-py/tests/test_physics_qa.py`
   - **Physics-First Golden Reference QA Suite** (Subagent #6 role) testing cross-layer physical invariants across the entire VoltCore Workbench:
     - `GET /api/health` confirms all 4 layer routers (`layer_ab`, `layer_c`, `layer_d`, `layer_e`) are mounted and `module_count >= 20`.
     - **Golden Test 1 (MNA RLC Energy & KCL)**: KCL residual < `1e-9` A, DC power conservation < `1e-6`.
     - **Golden Test 2 (DSP Parseval Theorem)**: `|E_time - E_freq| < 1e-9`.
     - **Golden Test 3 (EM Coaxial Capacitance)**: numerical 2D Laplace FEM/FDM within 5% of exact `2*pi*eps0*eps_r / ln(r_out/r_in)`.
     - **Golden Test 4 (Power Electronics & Machine Power Flow)**: Buck `P_in == P_out + P_loss` < `1e-6`, IM `P_in == P_cu1 + P_core + P_cu2 + P_mech` < `1e-6`.
     - **Golden Test 5 (Grid IEEE 14-bus Load Flow & ABCD)**: NR mismatch < `1e-7` pu, global power balance < `1e-5` pu, `|AD - BC - 1| < 1e-9`.
     - **Golden Test 6 (End-to-End Co-Simulation)**: `POST /api/e/cosim/drive-to-grid` succeeds with all `physics_checks` passing and coherent power flow across Inverter -> Motor -> Control -> Grid.
     - **Golden Test 7 (Lab Verification & LaTeX Report)**: CSV vs sim trace with zero noise yields `RMSE < 1e-9` and valid `\documentclass` LaTeX output.
     - **Golden Test 8 (MT Electives)**: Mho distance relay Zone 1 trip inside 80% impedance, EV drive cycle SOC decreases monotonically on positive speed, IEEE 519 harmonic check flags THD > 8%.

## Acceptance Criteria (fixed upfront; do not alter)
- `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe -m pytest services/solver-py/tests/test_physics_qa.py -v` exits 0 with 100% tests passing.
- Zero modifications to files outside `services/solver-py/voltcore/layers/layer_e.py` and `services/solver-py/tests/test_physics_qa.py`.
- If a criterion fails, do not alter the criterion — measure why it failed.

## Environment & Rules
- Use `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe` for all commands. Do NOT install packages.
- Do NOT run `git commit` or `git push`.
- WAIT FOR EVERY COMMAND IN THE FOREGROUND; never end a turn while a command is still running.
- Any root-cause claim must be backed by measurement; otherwise label it HYPOTHESIS and propose a verification experiment.
- Out of scope: modifying `layer_ab.py`, `layer_c.py`, `layer_d.py`, `app.py`, `schemas.py`, `units.py`, `registry.py`.
- Final message: at most 15 lines: summary table + pytest results + any gaps.
