# Task PKG-2: Implement VoltCore Layer C Engineering Solvers (ITU ELKE_LS Semesters 5-6)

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
1. `services/solver-py/voltcore/layers/layer_c.py`
   - Must export `router = APIRouter(prefix="/api/c", tags=["Layer C"])`
   - Must register every module below into `voltcore.registry.registry` using `ModuleManifest` on import!
   - Every endpoint must return a valid `SimulationResult` (from `voltcore.schemas`) with `metrics`, `traces` (`SignalTrace`), `symbolic`, and `physics_checks` (`PhysicsCheck`).
   - Implement these 4 endpoints (covering ITU ELKE_LS Layer C):
     1. `POST /api/c/power-electronics/converter` (`ELK 331E`, `ELK 342E`):
        - Input: `topology` (`"buck"`, `"boost"`, `"flyback"`, `"full_bridge"`, `"inverter_3ph_spwm"`), `v_in`, `duty` (or `mod_index` for inverter), `f_sw_hz`, `l_h`, `c_f`, `r_load`, `r_ds_on`, `t_rise_s`, `t_fall_s`, `t_amb_c`, `r_th_jc`, `r_th_cs`, `r_th_sa`.
        - Compute steady-state output voltage, CCM/DCM boundary inductance `L_crit` and mode flag, inductor current ripple `delta_iL`, capacitor voltage ripple `delta_vC`, switching + conduction losses (`P_cond`, `P_sw`, `P_total`), efficiency `%`, junction temperature `T_j = T_amb + P_total*(R_th_jc + R_th_cs + R_th_sa)`.
        - Generate time-domain switching waveforms (`i_L(t)`, `v_out(t)` or 3-phase SPWM `v_ab(t)`, `v_a(t)`) and FFT harmonic spectrum + THD `%`.
        - Physics check: Buck `V_out == D * V_in` (ideal CCM) within 2% (including conduction drop) and power balance `P_in == P_out + P_loss` within `1e-6`.
     2. `POST /api/c/control/studio` (`KON 313E`):
        - Input: plant `TransferFunc` (`num`, `den`), controller type (`"pid"`, `"lead_lag"`, `"lqr"`), `kp`, `ki`, `kd` (or `z_c`, `p_c`, `k_c` or `A, B, Q, R` for LQR), optional discrete sampling time `ts`.
        - Use `python-control` (`control` package) to compute closed-loop poles/zeros, step response (`rise_time`, `settling_time`, `overshoot_pct`, `steady_state_error`), Bode magnitude/phase, Gain Margin (dB) & Phase Margin (deg), Nyquist trace, Root Locus branches, and discrete `c2d` transfer function if `ts` is provided.
        - Physics check: verify closed-loop stability (all real parts of poles < 0 for continuous, |z| < 1 for discrete) matches positive GM/PM consistency.
     3. `POST /api/c/machines/lab` (`ELK 343E`, `ELK 356E`, `ELK 431E`):
        - Input: `machine_type` (`"transformer_tests"`, `"induction_motor"`, `"synchronous_machine"`, `"dc_motor"`, `"magnetic_circuit"`), plus machine parameters.
        - `transformer_tests`: extract equivalent circuit `Rc`, `Xm`, `Req`, `Xeq` from open-circuit (`Voc`, `Ioc`, `Poc`) and short-circuit (`Vsc`, `Isc`, `Psc`) test data + efficiency & voltage regulation curves.
        - `induction_motor`: IEEE/Steinmetz T-equivalent circuit (`R1`, `X1`, `R2`, `X2`, `Xm`, `V_ll`, `f_hz`, `poles`, `slip`), compute torque-speed curve `T(s)`, starting torque, breakdown torque `T_max`, slip at breakdown `s_max`, stator current, power factor, efficiency, and V/f constant-flux speed control curve.
        - `synchronous_machine`: V-curves (`Ia` vs `If` at constant `P`), power-angle curve `P(delta) = (3*Vt*Ef/Xs)*sin(delta)`, phasor components.
        - `dc_motor`: armature/field torque-speed characteristic & efficiency.
        - `magnetic_circuit`: B-H saturation curve (`B = Bsat * (2/pi) * arctan(H/H0)`) & reluctance/flux solver.
        - Physics check: Induction motor power flow `P_in == P_cu1 + P_core + P_ag` and `P_ag == P_cu2 + P_mech` within `1e-6`.
     4. `POST /api/c/illumination/photometric` (`ELK 307E`):
        - Input: room dimensions (`length_m`, `width_m`, `height_m`, `workplane_m`), reflectances (`rho_c`, `rho_w`, `rho_f`), luminaire layout (`nx_lum`, `ny_lum`, `lumens_per_lum`, `beam_angle_deg`, optional `.ies` candela table), `maintenance_factor`, `grid_nx`, `grid_ny`.
        - Compute Lumen Method average illuminance `E_avg` AND point-by-point inverse-square cosine-cubed illuminance grid `E(x,y)` (lux heatmap), uniformity ratio `E_min / E_avg`, and simplified UGR glare estimate.
        - Physics check: total luminous flux / area consistency and positive irradiance everywhere (`E_min >= 0`, `E_avg > 0`).

2. `services/solver-py/tests/test_layer_c.py`
   - Comprehensive pytest suite testing all 4 endpoints (via FastAPI `TestClient`) and physics invariants:
     - Buck converter CCM `V_out`, ripple `delta_iL = V_out*(1-D)/(L*f_sw)` within 1%, power balance < `1e-6`
     - 3-phase SPWM inverter THD calculation & fundamental frequency verification
     - Control Studio PID on `1/(s*(s+2))` stability, GM/PM, step response, and discrete `c2d`
     - Induction motor T-equivalent power balance (`P_in == P_loss + P_mech`) < `1e-6` and positive breakdown torque
     - Transformer OC/SC parameter extraction exact round-trip check
     - Photometric inverse-square law exact center-point check (`E = I * cos^3(theta) / h^2`) within `1e-6`
     - All 4 modules registered in `voltcore.registry.registry`

## Acceptance Criteria (fixed upfront; do not alter)
- `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe -m pytest services/solver-py/tests/test_layer_c.py -v` exits 0 with 100% tests passing.
- Zero modifications to files outside `services/solver-py/voltcore/layers/layer_c.py` and `services/solver-py/tests/test_layer_c.py`.
- If a criterion fails, do not alter the criterion — measure why it failed.

## Environment & Rules
- Use `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe` for all commands. Do NOT install any packages.
- Do NOT run `git commit` or `git push`.
- WAIT FOR EVERY COMMAND IN THE FOREGROUND; never end a turn while a command is still running.
- Any root-cause claim must be backed by measurement; otherwise label it HYPOTHESIS and propose a verification experiment.
- Out of scope: Layer A, B, D, E, frontend UI, `app.py`, `schemas.py`, `units.py`, `registry.py`.
- Final message: at most 15 lines: summary table + pytest results + any gaps.
