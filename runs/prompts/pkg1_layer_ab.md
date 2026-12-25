# Task PKG-1: Implement VoltCore Layer A & B Engineering Solvers (ITU ELKE_LS Semesters 1-4)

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
1. `services/solver-py/voltcore/layers/layer_ab.py`
   - Must export `router = APIRouter(prefix="/api/ab", tags=["Layer A & B"])`
   - Must register every module below into `voltcore.registry.registry` using `ModuleManifest` on import!
   - Every endpoint must return a valid `SimulationResult` (from `voltcore.schemas`) with populated `metrics`, `traces` (`SignalTrace`), `symbolic` (LaTeX/SymPy strings), and `physics_checks` (`PhysicsCheck`).
   - Implement these 9 endpoints (covering ITU ELKE_LS Layer A & B):
     1. `POST /api/ab/symbolic/state-space` (`MAT 103E/104E`, `EEF 281E`, `EEF 210E`):
        - Input: matrices `A`, `B`, `C`, `D` (or 2x2 default), optional `x0`, `t_end`.
        - Compute SymPy eigenvalues/eigenvectors, symbolic matrix exponential `exp(A*t)` (LaTeX), symbolic Laplace transfer function `C*(s*I - A)^-1*B + D`, and 2D phase portrait / state trajectory `traces`.
        - Physics check: verify `trace(A) == sum(eigenvalues)` and `det(A) == prod(eigenvalues)` within `1e-9`.
     2. `POST /api/ab/measurement/uncertainty` (`FIZ 101E/102E`, `FIZ 101EL/102EL`, `KIM 101E`):
        - Input: symbolic expression string (e.g. `"V / I"`), dict of `variables: {name: {value, sigma}}`, optional `x_data`, `y_data` for linear/polynomial curve fit, and optional Nernst equation parameters (`E0`, `n`, `Q`, `T_K`).
        - Compute SymPy partial-derivative Gaussian error propagation `sigma_f = sqrt(sum((df/dx_i * sigma_i)^2))`, least-squares fit (`slope`, `intercept`, `r_squared`), and Nernst potential `E = E0 - (R*T)/(n*F)*ln(Q)`.
     3. `POST /api/ab/stats/monte-carlo` (`EEF 271E`):
        - Input: nominal `R`, `C` (or circuit divider `R1`, `R2`, `Vin`), tolerance `%` (1..10), `n_runs` (default 5000, cap 20000), `seed` (default 42), Weibull `beta`, `eta` for reliability/MTBF (`eta * Gamma(1 + 1/beta)`).
        - Return mean, std, 95% CI, histogram trace, and Weibull reliability curve `R(t)`.
     4. `POST /api/ab/embedded/pid-sandbox` (`EEF 110E`, `ELK 101E`):
        - Input: discrete PID gains `kp`, `ki`, `kd`, `dt`, `setpoint`, plant `tau`, `gain`, `steps`.
        - Simulate discrete-time embedded PID loop, emit generated ANSI C code string in `symbolic["c_code"]`, and return IEEE/IEC safety/ethics checklist status in `metrics["standards_checklist"]`.
     5. `POST /api/ab/circuit/mna` (`EEF 211E`, `EEF 232E`, `EEF 221E`):
        - Input: `CircuitGraph` + `mode` (`"dc"`, `"ac"`, `"transient"`), `freq_hz`, `t_end`, `dt`, optional `thevenin_nodes` `[n_pos, n_neg]`, optional `ltspice_asc` text to parse.
        - Implement a clean Modified Nodal Analysis (MNA) solver supporting `R`, `L`, `C`, `V`, `I`, `VAC`.
        - Compute DC node voltages & branch currents; AC phasor magnitudes/phases; backward-Euler transient waveforms; automatic Thevenin (`Vth`, `Rth`) / Norton (`In`, `Rn`) equivalent; and a basic LTspice `.asc` / `.raw` parser helper function `parse_ltspice_asc(text)` exposed at `POST /api/ab/circuit/ltspice-import`.
        - Physics check: KCL sum of currents at every non-ground node < `1e-9` A (DC/AC), and for RLC transient verify power/energy balance error < `1.0%` (or exact DC steady-state `P_sources == P_resistors` within `1e-6`).
     6. `POST /api/ab/digital/fsm` (`EEF 205E`):
        - Input: `num_vars` (2..4), `minterms` list for Quine-McCluskey Boolean minimization, plus optional `fsm` definition (`states`, `transitions`, `type`: `"moore"` or `"mealy"`).
        - Return minimized SOP expression, synthesized Verilog module in `symbolic["verilog"]`, and timing waveform traces.
     7. `POST /api/ab/electronics/analog` (`EEF 262E`):
        - Input: `device` (`"diode"`, `"bjt"`, `"mosfet"`, `"opamp"`), bias parameters (`Vcc`, `Rb`, `Rc`, `Re`, `beta`, `Vbe`, or `Vdd`, `Rd`, `kn`, `Vth`, `Vgs`, or Op-Amp `gbwp_hz`, `slew_rate_v_us`, `gain`, `vin_amp`, `freq_hz`).
        - Compute DC Q-point (`Icq`, `Vceq` / `Idq`, `Vdsq`), small-signal hybrid-pi parameters (`gm`, `r_pi`, `ro`, voltage gain `Av`), and Op-Amp GBWP / slew-rate clipping waveform trace.
     8. `POST /api/ab/dsp/pole-zero` (`EEF 206E`):
        - Input: `zeros` (list of `[re, im]`), `poles` (list of `[re, im]`), `gain`, `fs_hz`, optional `signal` for FFT/STFT, optional `fir_taps` for C code generation.
        - Compute Bode magnitude (dB) & phase (deg), impulse response, FFT spectrum, Parseval energy check (`sum(|x|^2) == sum(|X|^2)/N` within `1e-9`), and C filter code in `symbolic["c_filter"]`.
     9. `POST /api/ab/em/field-2d` (`EEF 212E`):
        - Input: `geometry` (`"parallel_plate"` or `"coaxial"`), `nx`, `ny`, dimensions (`lx`, `ly` or `r_in`, `r_out`), `v_inner`/`v_top`, `v_outer`/`v_bottom`, `eps_r`.
        - Solve 2D Laplace equation via finite-difference SOR / sparse linear solve (`scipy.sparse.linalg.spsolve`) for potential `V(x,y)` and electric field `(Ex, Ey)`.
        - Compute capacitance per unit length `C_per_m` via Gauss's law flux integral and compare against analytical formula (`2*pi*eps0*eps_r / ln(r_out/r_in)` for coaxial, `eps0*eps_r*W/d` for parallel plate) as a `PhysicsCheck`.

2. `services/solver-py/tests/test_layer_ab.py`
   - Comprehensive pytest suite testing all 9 endpoints (via FastAPI `TestClient`) and physics invariants:
     - State-space trace/det eigenvalue identity < `1e-9`
     - MNA DC voltage divider & bridge KCL residual < `1e-9` A and power conservation `P_gen == P_diss` < `1e-6`
     - MNA AC RLC resonance (`f = 1/(2*pi*sqrt(LC))`) impedance equals `R` within `1e-6`
     - DSP Parseval theorem energy identity < `1e-9`
     - EM 2D parallel-plate & coaxial capacitance within 5% of analytical formula
     - LTspice `.asc` parser unit test
     - All 9 modules registered in `voltcore.registry.registry`

## Acceptance Criteria (fixed upfront; do not alter)
- `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe -m pytest services/solver-py/tests/test_layer_ab.py -v` exits 0 with 100% tests passing.
- Zero modifications to files outside `services/solver-py/voltcore/layers/layer_ab.py` and `services/solver-py/tests/test_layer_ab.py`.
- If a criterion fails, do not alter the criterion — measure why it failed.

## Environment & Rules
- Use `c:\Users\HP\Documents\Voltcore\.venv\Scripts\python.exe` for all commands. Do NOT install any packages.
- Do NOT run `git commit` or `git push` (the orchestrator commits after verifying all parallel packages).
- WAIT FOR EVERY COMMAND IN THE FOREGROUND; never end a turn while a command is still running.
- Any root-cause claim must be backed by measurement; otherwise label it HYPOTHESIS and propose a verification experiment.
- Out of scope: Layer C, Layer D, Layer E, frontend UI, `app.py`, `schemas.py`, `units.py`, `registry.py`.
- Final message: at most 15 lines: summary table + pytest results + any gaps.
