# Task PKG-3: Implement VoltCore Layer D Engineering Solvers (ITU ELKE_LS Semesters 6-8)

## Context
- Repository root: `c:\Users\HP\Documents\Voltcore`
- Read these frozen contract files first (do NOT modify them):
  - `services/solver-py/voltcore/schemas.py`
  - `services/solver-py/voltcore/units.py`
  - `services/solver-py/voltcore/registry.py`
  - `services/solver-py/voltcore/app.py`
- Python interpreter: `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe`

## Deliverables
Create ONLY these two files:
1. `services/solver-py/voltcore/layers/layer_d.py`
   - Must export `router = APIRouter(prefix="/api/d", tags=["Layer D"])`
   - Must register every module below into `voltcore.registry.registry` using `ModuleManifest` on import!
   - Every endpoint must return a valid `SimulationResult` (from `voltcore.schemas`) with `metrics`, `traces` (`SignalTrace`), `symbolic`, and `physics_checks` (`PhysicsCheck`).
   - Implement these 4 endpoints (covering ITU ELKE_LS Layer D):
     1. `POST /api/d/hv/dielectric-impulse` (`ELK 312E`, `ELK 405E`):
        - Input: `mode` (`"schwaiger"`, `"paschen"`, `"marx_impulse"`, `"bewley_lattice"`), plus parameters:
          - `schwaiger`: electrode geometry (`"coaxial"`, `"sphere_sphere"`), `r_m`, `d_m`, `v_kv` -> compute Schwaiger utilization factor `eta = E_avg / E_max` and maximum field `E_max`.
          - `paschen`: gas (`"air"`, `"sf6"`, `"n2"`), pressure `p_bar`, gap `d_cm` -> Paschen breakdown voltage `V_b = B*p*d / (ln(A*p*d) - ln(ln(1 + 1/gamma)))` + full Paschen curve trace vs `p*d`.
          - `marx_impulse`: standard `1.2/50 us` lightning or `250/2500 us` switching double-exponential impulse `v(t) = V0 * k * (exp(-alpha*t) - exp(-beta*t))`, compute peak, front time `T1`, tail time `T2`, and waveform trace.
          - `bewley_lattice`: line surge impedance `Z1`, termination `Z2`, source `V_surge`, travel time `tau_us`, `n_reflections` -> reflection/refraction coefficients `Gamma = (Z2-Z1)/(Z2+Z1)`, `T = 2*Z2/(Z2+Z1)`, and staircase voltage trace at load.
        - Physics check: `0 < eta <= 1.0` for Schwaiger; `1 + Gamma == T` within `1e-12` for Bewley.
     2. `POST /api/d/grid/transmission-loadflow` (`ELK 322E`):
        - Input: `mode` (`"line_params"`, `"abcd_ferranti"`, `"load_flow"`, `"fault_analysis"`), plus parameters:
          - `line_params`: conductor bundle geometry (`phase_coords`, `subconductors`, `bundle_spacing_m`, `gmr_m`, `r_dc_ohm_km`, `freq_hz`) -> GMD, GMR, `L` (mH/km), `C` (uF/km), `Z_c` (surge impedance).
          - `abcd_ferranti`: line length `km`, `r_ohm_km`, `x_ohm_km`, `b_s_km`, `v_send_kv`, `p_load_mw`, `pf` -> exact long-line hyperbolic `A=D=cosh(gamma*l)`, `B=Zc*sinh(gamma*l)`, `C=(1/Zc)*sinh(gamma*l)`, no-load receiving voltage (Ferranti rise `%`), voltage regulation `%`. Verify `A*D - B*C == 1.0` within `1e-10`!
          - `load_flow`: full **Newton-Raphson AC Power Flow** solver in pure NumPy/SciPy (with built-in presets `"ieee_3bus"`, `"ieee_9bus"`, `"ieee_14bus"` or custom `GridModel`). Must converge to power mismatch `< 1e-8` pu! Return bus voltages `|V|` (pu), angles (deg), branch flows, total losses, and convergence trace.
          - `fault_analysis`: symmetrical components (`Z0`, `Z1`, `Z2`, `V_prefault_pu`) for `"3ph"`, `"slg"`, `"ll"`, `"dlg"` faults -> fault currents `Ia, Ib, Ic` (pu & kA) and sequence voltages.
        - Physics check: `|A*D - B*C - 1| < 1e-9` for ABCD; max NR power mismatch `< 1e-7` pu and global power balance `sum(P_gen) == sum(P_load) + P_loss` within `1e-5` pu for Load Flow.
     3. `POST /api/d/generation/economic-dispatch` (`ELK 421E`):
        - Input: list of thermal generators (`a, b, c` quadratic cost `$ / h = a + b*P + c*P^2`, `p_min`, `p_max`), total `p_demand_mw`, optional B-loss coefficients `B_diag`, optional renewable profile (`pv_mw`, `wind_mw`), optional `load_curve_24h` for Load Duration Curve (LDC) and reserve margin `%`.
        - Solve Lagrange multiplier Economic Dispatch with generator min/max clamping (iterative lambda search), compute incremental cost `lambda` ($/MWh), total cost ($/h), transmission loss `P_loss = sum(B_i * P_i^2)`, and LDC trace.
        - Physics check: `sum(P_i) - P_loss == P_demand` within `1e-4` MW and every `p_min <= P_i <= p_max`.
     4. `POST /api/d/distribution/protection-plc` (`ELK 406E`, `ELK 420E`):
        - Input: `mode` (`"cable_voltage_drop"`, `"tcc_coordination"`, `"plc_ladder"`), plus parameters:
          - `cable_voltage_drop`: IEC 60364 radial feeder current, length `m`, voltage `V`, `pf`, `max_drop_pct` (default 3%) -> select standard copper cable cross-section (1.5..240 mm2), compute voltage drop `%`, and standard MCB/MCCB breaker rating.
          - `tcc_coordination`: IEC 60255 inverse-time overcurrent relay curves (`"standard_inverse"`, `"very_inverse"`, `"extremely_inverse"`): `t(I) = TMS * k / ((I/I_pickup)^alpha - 1)` for primary & backup relays -> compute operating times at fault current `I_fault`, coordination time interval `CTI = t_backup - t_primary` (check `CTI >= 0.3 s`), and log-log TCC traces.
          - `plc_ladder`: evaluate a boolean IEC 61131-3 Ladder / Structured Text rung set (contacts `NO`/`NC`, coils, TON timer) over a sequence of scan-cycle input states and produce output waveform trace + Modbus register map snapshot.

2. `services/solver-py/tests/test_layer_d.py`
   - Comprehensive pytest suite testing all 4 endpoints (via FastAPI `TestClient`) and physics invariants:
     - Long-line ABCD reciprocity `|A*D - B*C - 1| < 1e-10` and Ferranti effect (`V_rec > V_send` at no-load)
     - Newton-Raphson Load Flow on `ieee_9bus` and `ieee_14bus` presets converging with mismatch `< 1e-7` pu and global power balance `< 1e-5` pu
     - Symmetrical components SLG fault `I_a = 3 * V / (Z0 + Z1 + Z2)` exact check within `1e-9`
     - Economic Dispatch Lagrange optimality (`dC_i/dP_i == lambda` for unclamped units) and demand balance `< 1e-4` MW
     - Schwaiger `0 < eta <= 1`, Bewley `1 + Gamma == T`, IEC 60255 TCC coordination CTI check, and PLC Ladder scan evaluation
     - All 4 modules registered in `voltcore.registry.registry`

## Acceptance Criteria (fixed upfront; do not alter)
- `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe -m pytest services/solver-py/tests/test_layer_d.py -v` exits 0 with 100% tests passing.
- Zero modifications to files outside `services/solver-py/voltcore/layers/layer_d.py` and `services/solver-py/tests/test_layer_d.py`.
- If a criterion fails, do not alter the criterion — measure why it failed.

## Environment & Rules
- Use `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe` for all commands. Do NOT install any packages.
- Do NOT run `git commit` or `git push`.
- WAIT FOR EVERY COMMAND IN THE FOREGROUND; never end a turn while a command is still running.
- Any root-cause claim must be backed by measurement; otherwise label it HYPOTHESIS and propose a verification experiment.
- Out of scope: Layer A, B, C, E, frontend UI, `app.py`, `schemas.py`, `units.py`, `registry.py`.
- Final message: at most 15 lines: summary table + pytest results + any gaps.
