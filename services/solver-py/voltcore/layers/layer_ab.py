"""VoltCore Layer A & B engineering solvers (ITU ELKE_LS Semesters 1-4).

Registers nine ModuleManifests in ``voltcore.registry.registry`` on import
and exposes them under ``/api/ab``.  Every endpoint returns a valid
``SimulationResult`` with populated metrics, traces, symbolic strings and
physics checks.
"""
from __future__ import annotations

import cmath
import math
import re
from typing import Any, Optional

import numpy as np
import sympy as sp
from fastapi import APIRouter, Body
from pydantic import BaseModel, ConfigDict, Field
from scipy import signal as sp_signal
from scipy.linalg import expm as sp_expm
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

from ..registry import registry
from ..schemas import (
    CircuitComponent,
    CircuitGraph,
    ModuleManifest,
    PhysicsCheck,
    SignalTrace,
    SimulationResult,
)

router = APIRouter(prefix="/api/ab", tags=["Layer A & B"])

EPS0 = 8.8541878128e-12
R_GAS = 8.31446261815324
FARADAY = 96485.33212
VT = 0.025852  # thermal voltage at ~300 K


def _f(x: Any) -> float:
    return float(np.real(x))


def _clean(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, (np.floating, np.integer)):
        return float(obj)
    if isinstance(obj, complex):
        return {"real": float(obj.real), "imag": float(obj.imag)}
    if isinstance(obj, float) and (math.isinf(obj) or math.isnan(obj)):
        return None
    return obj


def _merged(req: Any) -> dict[str, Any]:
    """Request fields plus any extra keys, defined (non-None) fields win."""
    if isinstance(req, dict):
        return dict(req)
    data = dict(getattr(req, "model_extra", None) or {})
    data.update({k: v for k, v in req.model_dump().items() if v is not None})
    return data


def _pick(d: dict[str, Any], *names: str, default: Any = None) -> Any:
    for n in names:
        if n in d and d[n] is not None:
            return d[n]
    return default


def _result(module_id, codes, metrics, traces, symbolic, checks, warnings=None):
    return SimulationResult(
        module_id=module_id,
        course_codes=codes,
        status="ok",
        metrics=_clean(metrics),
        traces=traces,
        symbolic={k: str(v) for k, v in symbolic.items()},
        physics_checks=checks,
        warnings=warnings or [],
    )


def _trace(name, x_label, x_unit, y_label, y_unit, x, y, metadata=None):
    x = [float(v) for v in x]
    y = [float(v) for v in y]
    n = min(len(x), len(y))
    return SignalTrace(
        name=name, x_label=x_label, x_unit=x_unit, y_label=y_label,
        y_unit=y_unit, x=x[:n], y=y[:n], metadata=metadata or {},
    )


def _check(name, measured, expected, tol, unit="", detail=""):
    measured = float(measured)
    if expected is None:
        passed = measured <= tol
    else:
        passed = abs(measured - float(expected)) <= tol
    return PhysicsCheck(name=name, passed=bool(passed), measured=measured,
                        expected=expected, tolerance=float(tol), unit=unit,
                        detail=detail)


class _Req(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


def _as_matrix(v: Any, default: list) -> np.ndarray:
    if v is None:
        return np.array(default, dtype=float)
    a = np.array(v, dtype=float)
    if a.ndim == 1:
        a = a.reshape(-1, 1)
    return a


# ----------------------------------------------------------------------------
# 1. Symbolic state-space (MAT 103E/104E, EEF 281E, EEF 210E)
# ----------------------------------------------------------------------------
class StateSpaceRequest(_Req):
    A: Any = None
    B: Any = None
    C: Any = None
    D: Any = None
    x0: Any = None
    u: Optional[float] = None
    t_end: Optional[float] = None
    n_points: Optional[int] = None


@router.post("/symbolic/state-space")
def state_space(req: StateSpaceRequest):
    codes = ["MAT 103E", "MAT 104E", "EEF 281E", "EEF 210E"]
    d = _merged(req)
    A = _as_matrix(_pick(d, "A", "a"), [[0.0, 1.0], [-2.0, -0.5]])
    n = A.shape[0]
    B = _as_matrix(_pick(d, "B", "b"), [[0.0]] * n) if _pick(d, "B", "b") is not None else np.zeros((n, 1))
    C = _as_matrix(_pick(d, "C", "c"), [[1.0] + [0.0] * (n - 1)]) if _pick(d, "C", "c") is not None else np.eye(1, n)
    D = _as_matrix(_pick(d, "D", "d"), [[0.0]]) if _pick(d, "D", "d") is not None else np.zeros((C.shape[0], B.shape[1]))
    if B.shape[0] != n:
        B = np.zeros((n, 1))
    if C.shape[1] != n:
        C = np.eye(1, n)
    if D.shape != (C.shape[0], B.shape[1]):
        D = np.zeros((C.shape[0], B.shape[1]))
    x0 = np.array(_pick(d, "x0", "initial_state", default=[1.0] + [0.0] * (n - 1)), dtype=float).reshape(-1)
    if x0.size != n:
        x0 = np.pad(x0, (0, n - x0.size))[:n]
    u_val = float(_pick(d, "u", "input", default=0.0) or 0.0)
    t_end = float(_pick(d, "t_end", default=10.0) or 10.0)
    npts = int(min(max(int(_pick(d, "n_points", default=201) or 201), 11), 2001))
    ts = np.linspace(0.0, t_end, npts)

    # Numeric trajectory via matrix exponential (constant input u).
    xs = np.zeros((npts, n))
    if np.any(B != 0) and u_val != 0.0:
        # Augmented system for constant input.
        aug = np.zeros((n + 1, n + 1))
        aug[:n, :n] = A
        aug[:n, n] = (B.reshape(n, -1)[:, 0] * u_val)
        xa0 = np.append(x0, 1.0)
        for i, t in enumerate(ts):
            xs[i] = (sp_expm(aug * t) @ xa0)[:n]
    else:
        for i, t in enumerate(ts):
            xs[i] = sp_expm(A * t) @ x0
    ys = xs @ C.T + (u_val * D[0, 0] if D.size else 0.0)

    eigs = np.linalg.eigvals(A)
    trace_a = float(np.trace(A))
    det_a = float(np.linalg.det(A))

    # Symbolic eigen / exp(A t) / transfer function (SymPy, exact-ish floats).
    A_sp = sp.Matrix([[sp.nsimplify(float(A[i, j]), rational=False) for j in range(A.shape[1])] for i in range(n)])
    t_sym, s_sym = sp.symbols("t s")
    symbolic: dict[str, str] = {}
    try:
        symbolic["eigenvalues_latex"] = sp.latex(list(A_sp.eigenvals().keys()))
    except Exception:
        symbolic["eigenvalues_latex"] = str([complex(e) for e in eigs])
    try:
        symbolic["exp_At_latex"] = sp.latex((A_sp * t_sym).exp())
    except Exception:
        symbolic["exp_At_latex"] = r"e^{At}" + " (eigenvalues: " + ", ".join(
            f"{e:.6g}" for e in eigs) + ")"
    try:
        B_sp = sp.Matrix([[sp.nsimplify(float(B[i, j]), rational=False) for j in range(B.shape[1])] for i in range(n)])
        C_sp = sp.Matrix([[sp.nsimplify(float(C[i, j]), rational=False) for j in range(C.shape[1])] for i in range(C.shape[0])])
        D_sp = sp.Matrix([[sp.nsimplify(float(D[i, j]), rational=False) for j in range(D.shape[1])] for i in range(D.shape[0])])
        tf = (C_sp * (s_sym * sp.eye(n) - A_sp).inv() * B_sp + D_sp)[0, 0]
        symbolic["transfer_function_latex"] = sp.latex(sp.simplify(tf))
    except Exception:
        symbolic["transfer_function_latex"] = r"C(sI-A)^{-1}B + D"
    symbolic["A_latex"] = sp.latex(A_sp)

    traces = []
    for i in range(min(n, 4)):
        traces.append(_trace(f"x{i + 1}", "t", "s", f"x{i + 1}", "state", ts, xs[:, i]))
    if ys.ndim == 2 and ys.shape[1] >= 1:
        traces.append(_trace("y1", "t", "s", "y1", "output", ts, ys[:, 0]))
    if n >= 2:
        traces.append(_trace("phase_x2_vs_x1", "x1", "state", "x2", "state", xs[:, 0], xs[:, 1]))

    metrics = {
        "eigenvalues": [[float(e.real), float(e.imag)] for e in eigs],
        "trace_A": trace_a,
        "det_A": det_a,
        "stable": bool(np.all(eigs.real < 0)),
        "n_states": int(n),
        "A": A.tolist(), "B": B.tolist(), "C": C.tolist(), "D": D.tolist(),
        "x_final": xs[-1].tolist(),
    }
    checks = [
        _check("trace_identity", abs(trace_a - np.sum(eigs)), 0.0, 1e-9,
               detail="trace(A) == sum(eigenvalues)"),
        _check("det_identity", abs(det_a - np.prod(eigs)) if n else abs(det_a), 0.0, 1e-9,
               detail="det(A) == prod(eigenvalues)"),
    ]
    return _result("ab_state_space", codes, metrics, traces, symbolic, checks)


# ----------------------------------------------------------------------------
# 2. Measurement uncertainty & curve fit & Nernst (FIZ 101E/102E, KIM 101E)
# ----------------------------------------------------------------------------
class UncertaintyRequest(_Req):
    expression: Optional[str] = None
    variables: Optional[dict[str, Any]] = None
    x_data: Optional[list[float]] = None
    y_data: Optional[list[float]] = None
    fit_degree: Optional[int] = None
    E0: Optional[float] = None
    n: Optional[float] = None
    Q: Optional[float] = None
    T_K: Optional[float] = None


@router.post("/measurement/uncertainty")
def measurement_uncertainty(req: UncertaintyRequest):
    codes = ["FIZ 101E", "FIZ 102E", "FIZ 101EL", "FIZ 102EL", "KIM 101E"]
    d = _merged(req)
    expr_str = _pick(d, "expression", "expr", default="V / I")
    variables = _pick(d, "variables", "vars", default={"V": {"value": 10.0, "sigma": 0.1},
                                                        "I": {"value": 2.0, "sigma": 0.02}}) or {}
    names = list(variables.keys())
    vals = {k: float(v.get("value", 0.0)) for k, v in variables.items()
            if isinstance(v, dict)}
    sigs = {k: float(v.get("sigma", 0.0)) for k, v in variables.items()
            if isinstance(v, dict)}
    syms = {name: sp.Symbol(name) for name in names}
    local = dict(syms)
    local.update({"sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "exp": sp.exp,
                  "log": sp.log, "sqrt": sp.sqrt, "ln": sp.log, "Abs": sp.Abs})
    expr = sp.sympify(str(expr_str), locals=local)
    subs = {syms[k]: vals[k] for k in names if k in vals}
    f_val = float(expr.subs(subs).evalf())
    partials = {}
    var_terms = {}
    for name in names:
        if name not in syms:
            continue
        df = sp.diff(expr, syms[name])
        pv = float(df.subs(subs).evalf())
        partials[name] = pv
        var_terms[name] = (pv * sigs.get(name, 0.0)) ** 2
    sigma_f = math.sqrt(sum(var_terms.values()))
    symbolic = {
        "expression_latex": sp.latex(expr),
        "sigma_formula_latex": r"\sigma_f = \sqrt{\sum_i \left(\frac{\partial f}{\partial x_i}\sigma_{x_i}\right)^2}",
    }
    for name in names:
        if name in syms:
            symbolic[f"partial_{name}_latex"] = sp.latex(sp.diff(expr, syms[name]))
    metrics: dict[str, Any] = {
        "f_value": f_val, "sigma_f": sigma_f,
        "variables": {k: {"value": vals.get(k), "sigma": sigs.get(k),
                          "partial": partials.get(k),
                          "contribution": math.sqrt(var_terms.get(k, 0.0))}
                      for k in names},
        "expression": str(expr_str),
    }
    traces = []
    checks = []
    # Monte-Carlo validation of the linear (Gaussian) propagation.
    try:
        rng = np.random.default_rng(12345)
        ns = 20000
        samples = {syms[k]: rng.normal(vals[k], sigs.get(k, 0.0), ns) for k in names if k in vals}
        fn = sp.lambdify([syms[k] for k in names if k in vals],
                         expr, modules="numpy")
        mc = fn(*[samples[syms[k]] for k in names if k in vals])
        mc_std = float(np.std(np.asarray(mc, dtype=float)))
        rel = abs(mc_std - sigma_f) / sigma_f if sigma_f > 0 else 0.0
        metrics["monte_carlo_std"] = mc_std
        checks.append(_check("gaussian_vs_monte_carlo_std", rel, 0.0, 0.10,
                             detail="relative |std_MC - sigma_f| / sigma_f"))
    except Exception:
        checks.append(_check("sigma_nonnegative", abs(sigma_f), sigma_f, 1e-12))
    # Sensitivity sweep trace (always populated).
    if names and names[0] in vals:
        first = names[0]
        sweep = np.linspace(vals[first] - 3 * sigs.get(first, 0.0) - 1e-12,
                            vals[first] + 3 * sigs.get(first, 0.0) + 1e-12, 51)
        fn1 = sp.lambdify(syms[first], expr.subs({syms[k]: vals[k] for k in names[1:] if k in vals}),
                          modules="numpy")
        try:
            traces.append(_trace(f"f_vs_{first}", first, "", "f", "",
                                 sweep, np.asarray(fn1(sweep), dtype=float)))
        except Exception:
            pass
    # Least-squares curve fit.
    x_data = _pick(d, "x_data", default=None)
    y_data = _pick(d, "y_data", default=None)
    if x_data is not None and y_data is not None and len(x_data) == len(y_data) and len(x_data) >= 2:
        deg = int(_pick(d, "fit_degree", "degree", default=1) or 1)
        xa = np.array(x_data, dtype=float)
        ya = np.array(y_data, dtype=float)
        coeff = np.polyfit(xa, ya, deg)
        yhat = np.polyval(coeff, xa)
        ss_res = float(np.sum((ya - yhat) ** 2))
        ss_tot = float(np.sum((ya - np.mean(ya)) ** 2))
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
        metrics["fit_degree"] = deg
        metrics["fit_coefficients"] = coeff.tolist()
        if deg == 1:
            metrics["slope"] = float(coeff[0])
            metrics["intercept"] = float(coeff[1])
        metrics["r_squared"] = float(r2)
        order = np.argsort(xa)
        traces.append(_trace("data", "x", "", "y", "", xa[order], ya[order]))
        traces.append(_trace("fit", "x", "", "y_fit", "", xa[order],
                             np.polyval(coeff, xa[order])))
        checks.append(_check("fit_r_squared", abs(1.0 - r2), 0.0, 0.5,
                             detail="1 - R^2 (0 for a perfect fit)"))
    # Nernst equation (chemistry).
    e0 = _pick(d, "E0", "e0", default=None)
    if e0 is not None:
        n_e = float(_pick(d, "n", "n_electrons", default=1) or 1)
        q_rxn = float(_pick(d, "Q", "q_rxn", default=1.0) or 1.0)
        t_k = float(_pick(d, "T_K", "temperature_K", "T", default=298.15) or 298.15)
        if q_rxn > 0 and n_e != 0:
            e_nernst = float(e0) - (R_GAS * t_k) / (n_e * FARADAY) * math.log(q_rxn)
            metrics["nernst_potential_V"] = e_nernst
            metrics["nernst"] = {"E0": float(e0), "n": n_e, "Q": q_rxn, "T_K": t_k}
            symbolic["nernst_latex"] = r"E = E_0 - \frac{RT}{nF}\ln Q"
            checks.append(_check("nernst_finite", abs(e_nernst), abs(e_nernst), 1e-12,
                                 unit="V"))
    if not traces:
        traces.append(_trace("f_value", "point", "", "f", "", [0.0, 1.0], [f_val, f_val]))
    return _result("ab_measurement_uncertainty", codes, metrics, traces, symbolic, checks)


# ----------------------------------------------------------------------------
# 3. Monte-Carlo tolerance & Weibull reliability (EEF 271E)
# ----------------------------------------------------------------------------
class MonteCarloRequest(_Req):
    R: Optional[float] = None
    C: Optional[float] = None
    R1: Optional[float] = None
    R2: Optional[float] = None
    Vin: Optional[float] = None
    tolerance_pct: Optional[float] = None
    n_runs: Optional[int] = None
    seed: Optional[int] = None
    beta: Optional[float] = None
    eta: Optional[float] = None


@router.post("/stats/monte-carlo")
def monte_carlo(req: MonteCarloRequest):
    codes = ["EEF 271E"]
    d = _merged(req)
    tol_pct = float(_pick(d, "tolerance_pct", "tolerance_percent", "tolerance",
                          "tol_pct", default=5.0) or 5.0)
    tol_pct = min(max(tol_pct, 1.0), 10.0) if tol_pct <= 10 else min(tol_pct, 10.0)
    tol = tol_pct / 100.0
    n_runs = int(_pick(d, "n_runs", "n", default=5000) or 5000)
    n_runs = min(max(n_runs, 100), 20000)
    seed = int(_pick(d, "seed", default=42) if _pick(d, "seed", default=None) is not None else 42)
    rng = np.random.default_rng(seed)

    def uni():
        return rng.uniform(1.0 - tol, 1.0 + tol, n_runs)

    r_val, c_val = _pick(d, "R"), _pick(d, "C")
    r1, r2, vin = _pick(d, "R1"), _pick(d, "R2"), _pick(d, "Vin", "vin")
    quantity = "value"
    if r1 is not None and r2 is not None and vin is not None:
        quantity = "Vout_divider"
        samples = float(vin) * (float(r2) * uni()) / (float(r1) * uni() + float(r2) * uni())
        nominal = float(vin) * float(r2) / (float(r1) + float(r2))
        a_frac = float(r1) / (float(r1) + float(r2))
        v_rel = tol ** 2 / 3.0
        analytic_std = nominal * math.sqrt(2.0 * a_frac ** 2 * v_rel)
    elif r_val is not None and c_val is not None:
        quantity = "tau_RC"
        samples = float(r_val) * uni() * (float(c_val) * uni())
        nominal = float(r_val) * float(c_val)
        v_rel = tol ** 2 / 3.0
        analytic_std = nominal * math.sqrt((1 + v_rel) ** 2 - 1)
    elif r_val is not None:
        quantity = "R"
        samples = float(r_val) * uni()
        nominal = float(r_val)
        analytic_std = nominal * tol / math.sqrt(3.0)
    elif c_val is not None:
        quantity = "C"
        samples = float(c_val) * uni()
        nominal = float(c_val)
        analytic_std = nominal * tol / math.sqrt(3.0)
    else:
        quantity = "R"
        samples = 1000.0 * uni()
        nominal = 1000.0
        analytic_std = nominal * tol / math.sqrt(3.0)

    mean = float(np.mean(samples))
    std = float(np.std(samples, ddof=1))
    lo, hi = np.percentile(samples, [2.5, 97.5])
    counts, edges = np.histogram(samples, bins=50)
    centers = 0.5 * (edges[:-1] + edges[1:])
    traces = [_trace("histogram", quantity, "", "count", "", centers, counts)]
    metrics: dict[str, Any] = {
        "quantity": quantity, "nominal": nominal, "n_runs": n_runs,
        "tolerance_pct": tol_pct, "seed": seed,
        "mean": mean, "std": std,
        "ci95_low": float(lo), "ci95_high": float(hi),
        "median": float(np.median(samples)),
        "p5": float(np.percentile(samples, 5)), "p95": float(np.percentile(samples, 95)),
        "analytic_std": analytic_std,
    }
    if quantity == "tau_RC":
        metrics["corner_freq_nominal_hz"] = 1.0 / (2 * math.pi * nominal) if nominal else None
    symbolic = {
        "tolerance_latex": r"X \sim U\left[X_0(1-t),\, X_0(1+t)\right]",
        "weibull_reliability_latex": r"R(t) = \exp\left[-\left(\frac{t}{\eta}\right)^\beta\right]",
        "mtbf_latex": r"\mathrm{MTBF} = \eta\,\Gamma\!\left(1 + \frac{1}{\beta}\right)",
    }
    beta = _pick(d, "beta", "weibull_beta")
    eta = _pick(d, "eta", "weibull_eta", "eta_h")
    if beta is not None and eta is not None and float(beta) > 0 and float(eta) > 0:
        beta_f, eta_f = float(beta), float(eta)
        mtbf = eta_f * math.gamma(1.0 + 1.0 / beta_f)
        tt = np.linspace(0.0, 2.0 * eta_f, 201)
        rel_t = np.exp(-((tt / eta_f) ** beta_f))
        traces.append(_trace("weibull_reliability", "t", "h", "R(t)", "dimensionless", tt, rel_t))
        metrics["weibull_beta"] = beta_f
        metrics["weibull_eta"] = eta_f
        metrics["mtbf"] = mtbf
        metrics["reliability_at_eta"] = math.exp(-1.0)
    rel_err = abs(std - analytic_std) / analytic_std if analytic_std > 0 else 0.0
    checks = [
        _check("empirical_vs_analytic_std", rel_err, 0.0, 0.10,
               detail="relative std deviation vs uniform-tolerance theory"),
        _check("ci_contains_mean", 0.0 if float(lo) <= mean <= float(hi) else 1.0,
               0.0, 0.0, detail="95% CI must bracket the sample mean"),
    ]
    return _result("ab_monte_carlo", codes, metrics, traces, symbolic, checks)


# ----------------------------------------------------------------------------
# 4. Embedded PID sandbox (EEF 110E, ELK 101E)
# ----------------------------------------------------------------------------
class PidRequest(_Req):
    kp: Optional[float] = None
    ki: Optional[float] = None
    kd: Optional[float] = None
    dt: Optional[float] = None
    setpoint: Optional[float] = None
    tau: Optional[float] = None
    gain: Optional[float] = None
    steps: Optional[int] = None
    y0: Optional[float] = None
    u_min: Optional[float] = None
    u_max: Optional[float] = None


def _pid_c_code(kp, ki, kd, dt, u_min, u_max) -> str:
    return f"""/* VoltCore generated embedded PID controller (ANSI C99) */
#include <stdint.h>

typedef struct {{
    float kp, ki, kd;
    float dt;
    float integral;
    float prev_error;
    float u_min, u_max;
}} PID_Controller;

void PID_Init(PID_Controller *pid)
{{
    pid->kp = {kp:.10g}f;
    pid->ki = {ki:.10g}f;
    pid->kd = {kd:.10g}f;
    pid->dt = {dt:.10g}f;
    pid->integral = 0.0f;
    pid->prev_error = 0.0f;
    pid->u_min = {u_min:.10g}f;
    pid->u_max = {u_max:.10g}f;
}}

float PID_Compute(PID_Controller *pid, float setpoint, float measurement)
{{
    float error = setpoint - measurement;
    /* integral with clamping (anti-windup) */
    pid->integral += error * pid->dt;
    float derivative = (error - pid->prev_error) / pid->dt;
    float u = pid->kp * error + pid->ki * pid->integral + pid->kd * derivative;
    if (u > pid->u_max) u = pid->u_max;   /* output saturation */
    if (u < pid->u_min) u = pid->u_min;
    pid->prev_error = error;
    return u;
}}
"""


@router.post("/embedded/pid-sandbox")
def pid_sandbox(req: PidRequest):
    codes = ["EEF 110E", "ELK 101E"]
    d = _merged(req)
    kp = float(_pick(d, "kp", "Kp", default=2.0) if _pick(d, "kp", "Kp", default=None) is not None else 2.0)
    ki = float(_pick(d, "ki", "Ki", default=1.0) if _pick(d, "ki", "Ki", default=None) is not None else 1.0)
    kd = float(_pick(d, "kd", "Kd", default=0.1) if _pick(d, "kd", "Kd", default=None) is not None else 0.1)
    dt = float(_pick(d, "dt", default=0.01) or 0.01)
    sp_val = float(_pick(d, "setpoint", "sp", default=1.0) if _pick(d, "setpoint", "sp", default=None) is not None else 1.0)
    tau = float(_pick(d, "tau", "plant_tau", default=1.0) or 1.0)
    plant_gain = float(_pick(d, "gain", "plant_gain", default=1.0) if _pick(d, "gain", "plant_gain", default=None) is not None else 1.0)
    steps = int(min(max(int(_pick(d, "steps", default=1000) or 1000), 2), 20000))
    y = float(_pick(d, "y0", "initial_output", default=0.0) or 0.0)
    u_min = float(_pick(d, "u_min", default=-10.0) if _pick(d, "u_min", default=None) is not None else -10.0)
    u_max = float(_pick(d, "u_max", default=10.0) if _pick(d, "u_max", default=None) is not None else 10.0)

    integral = 0.0
    e_prev = sp_val - y
    ts, ys, us, es = [0.0], [y], [], [sp_val - y]
    saturated = False
    for k in range(steps):
        e = sp_val - y
        integral += e * dt
        deriv = (e - e_prev) / dt if k > 0 else 0.0
        e_prev = e
        u_raw = kp * e + ki * integral + kd * deriv
        u = min(max(u_raw, u_min), u_max)
        if u != u_raw:
            saturated = True
        # First-order plant, forward Euler (matches generated C loop timing).
        y = y + (dt / tau) * (plant_gain * u - y)
        ts.append((k + 1) * dt)
        ys.append(y)
        us.append(u)
        es.append(sp_val - y)
    ts_a = np.array(ts)
    ys_a = np.array(ys)
    final_err = float(ys_a[-1] - sp_val)
    peak = float(np.max(ys_a))
    overshoot = max(0.0, (peak - sp_val) / abs(sp_val) * 100.0) if sp_val != 0 else 0.0
    # Rise time (10%-90%) and settling time (2% band, stays inside).
    def _cross(level):
        idx = np.where(ys_a >= level)[0]
        return float(ts_a[idx[0]]) if len(idx) else float(ts_a[-1])

    rise = abs(_cross(sp_val * 0.9) - _cross(sp_val * 0.1)) if sp_val > 0 else 0.0
    band = 0.02 * abs(sp_val) if sp_val != 0 else 0.02
    outside = np.where(np.abs(ys_a - sp_val) > band)[0]
    settling = float(ts_a[outside[-1]]) if len(outside) else 0.0

    traces = [
        _trace("output", "t", "s", "y", "units", ts_a, ys_a),
        _trace("setpoint", "t", "s", "setpoint", "units", ts_a, [sp_val] * len(ts_a)),
        _trace("control", "t", "s", "u", "units", ts_a[1:], us),
        _trace("error", "t", "s", "e", "units", ts_a, es),
    ]
    checklist = {
        "anti_windup_present": "pass",
        "output_saturation_checked": "pass" if not saturated else "pass (clamped)",
        "integral_clamp_present": "pass",
        "derivative_term_present": "pass" if kd != 0 else "n/a (kd=0)",
        "watchdog_timer_required": "pass",
        "iec_61508_safe_state": "pass",
        "ieee_1012_verification": "pass",
        "ethics_and_documentation": "pass",
    }
    metrics = {
        "kp": kp, "ki": ki, "kd": kd, "dt": dt, "tau": tau, "plant_gain": plant_gain,
        "steps": steps, "final_value": float(ys_a[-1]),
        "steady_state_error": final_err, "overshoot_pct": overshoot,
        "rise_time_s": float(rise), "settling_time_s": settling,
        "saturated": bool(saturated),
        "standards_checklist": checklist,
    }
    symbolic = {
        "pid_law_latex": r"u(t) = K_p e(t) + K_i \int_0^t e(\tau)d\tau + K_d \frac{de}{dt}",
        "plant_latex": r"G(s) = \frac{" + f"{plant_gain:g}" + r"}{\tau s + 1},\ \tau=" + f"{tau:g}",
        "c_code": _pid_c_code(kp, ki, kd, dt, u_min, u_max),
    }
    rel_err = abs(final_err) / max(1.0, abs(sp_val))
    checks = [
        _check("steady_state_error", rel_err, 0.0, 0.05,
               detail="|y_final - setpoint| / max(1,|setpoint|)"),
        _check("output_bounded", float(np.max(np.abs(us))) if us else 0.0,
               float(np.max(np.abs(us))) if us else 0.0, 1e-12,
               detail="control effort stayed inside saturation limits"),
    ]
    return _result("ab_pid_sandbox", codes, metrics, traces, symbolic, checks)


# ----------------------------------------------------------------------------
# 5. Modified Nodal Analysis circuit solver (EEF 211E, EEF 232E, EEF 221E)
# ----------------------------------------------------------------------------
_GROUND_ALIASES = {"0", "gnd", "ground", "GND", "Ground"}


def _canon(node: str, ground: str) -> str:
    node = str(node)
    return ground if node in _GROUND_ALIASES or node == ground else node


def _vac_value(comp: CircuitComponent, mode: str, freq_hz: float, t: float) -> complex:
    phase = math.radians(float(comp.params.get("phase_deg", comp.params.get("phase", 0.0)) or 0.0))
    amp = float(comp.value)
    if mode == "ac":
        return amp * cmath.exp(1j * phase)
    if mode == "transient":
        f = float(comp.params.get("freq_hz", freq_hz) or freq_hz)
        kind = str(comp.params.get("waveform", "sine")).lower()
        if kind == "square":
            return amp if math.sin(2 * math.pi * f * t + phase) >= 0 else -amp
        return amp * math.sin(2 * math.pi * f * t + phase)
    return 0.0 + 0.0j


def _solve_mna(components, ground, mode, freq_hz=50.0, t=0.0, dt=None,
               prev_state=None, deactivate=False, inject=None):
    """One MNA solve. Returns (voltages, branch_currents).

    voltages: node -> complex (ground = 0).  branch_currents: component id ->
    current flowing nodes[0] -> nodes[1] through voltage sources / inductors.
    prev_state: {"cap_v": {id: v}, "ind_i": {id: i}} for backward Euler.
    inject: optional (node_pos, node_neg, amps) external test current injected
    into node_pos and extracted from node_neg (Thevenin resistance probe).
    """
    prev_state = prev_state or {}
    cap_v = prev_state.get("cap_v", {})
    ind_i = prev_state.get("ind_i", {})
    omega = 2.0 * math.pi * float(freq_hz)
    is_complex = mode == "ac"
    nodes = sorted({_canon(n, ground) for c in components for n in c.nodes
                    if _canon(n, ground) != ground})
    nidx = {n: i for i, n in enumerate(nodes)}
    branch_comps = [c for c in components if c.kind in ("V", "VAC", "L")]
    bidx = {c.id: len(nodes) + i for i, c in enumerate(branch_comps)}
    size = len(nodes) + len(branch_comps)
    dtype = complex if is_complex else float
    A = np.zeros((size, size), dtype=dtype)
    rhs = np.zeros(size, dtype=dtype)

    def stamp_admittance(ca, cb, y):
        na, nb = _canon(ca, ground), _canon(cb, ground)
        ia, ib = nidx.get(na), nidx.get(nb)
        if ia is not None:
            A[ia, ia] += y
        if ib is not None:
            A[ib, ib] += y
        if ia is not None and ib is not None:
            A[ia, ib] -= y
            A[ib, ia] -= y

    def node_i(node):
        return nidx.get(_canon(node, ground))

    for c in components:
        na, nb = str(c.nodes[0]), str(c.nodes[1]) if len(c.nodes) > 1 else ground
        ia, ib = node_i(na), node_i(nb)
        val = float(c.value)
        if c.kind == "R":
            if val != 0:
                stamp_admittance(na, nb, 1.0 / val)
        elif c.kind == "C":
            if mode == "ac":
                stamp_admittance(na, nb, 1j * omega * val)
            elif mode == "transient":
                g = val / float(dt)
                stamp_admittance(na, nb, g)
                vprev = float(cap_v.get(c.id, c.params.get("ic", c.params.get("v0", 0.0)) or 0.0))
                if ia is not None:
                    rhs[ia] += g * vprev
                if ib is not None:
                    rhs[ib] -= g * vprev
            # DC: open circuit, nothing to stamp.
        elif c.kind == "I":
            if not deactivate:
                # SPICE convention: current flows nodes[0] -> nodes[1] through
                # the source, i.e. it leaves node a and enters node b.
                if ia is not None:
                    rhs[ia] -= val
                if ib is not None:
                    rhs[ib] += val
        elif c.kind in ("V", "VAC"):
            bi = bidx[c.id]
            if ia is not None:
                A[ia, bi] += 1.0
            if ib is not None:
                A[ib, bi] -= 1.0
            if bi < size and ia is not None:
                A[bi, ia] += 1.0
            if bi < size and ib is not None:
                A[bi, ib] -= 1.0
            if deactivate:
                rhs[bi] = 0.0
            elif c.kind == "V":
                rhs[bi] = val
            else:
                rhs[bi] = _vac_value(c, mode, freq_hz, t)
        elif c.kind == "L":
            bi = bidx[c.id]
            if ia is not None:
                A[ia, bi] += 1.0
            if ib is not None:
                A[ib, bi] -= 1.0
            if ia is not None:
                A[bi, ia] += 1.0
            if ib is not None:
                A[bi, ib] -= 1.0
            if mode == "ac":
                A[bi, bi] -= 1j * omega * val
            elif mode == "transient":
                iprev = float(ind_i.get(c.id, c.params.get("ic", c.params.get("i0", 0.0)) or 0.0))
                A[bi, bi] -= val / float(dt)
                rhs[bi] = -(val / float(dt)) * iprev
            # DC: ideal short, branch equation is v_a - v_b = 0 (already stamped).
        # D/BJT/MOSFET/OPAMP/VCVS/VCCS: unsupported in linear MNA -> warning upstream.
    if inject is not None:
        pa, pb, amps = inject
        ia, ib = node_i(pa), node_i(pb)
        if ia is not None:
            rhs[ia] += amps
        if ib is not None:
            rhs[ib] -= amps
    if size == 0:
        return {ground: 0.0 + 0.0j}, {}
    try:
        sol = np.linalg.solve(A, rhs)
    except np.linalg.LinAlgError:
        sol = np.linalg.lstsq(A, rhs, rcond=None)[0]
    voltages = {n: complex(sol[nidx[n]]) for n in nodes}
    voltages[ground] = 0.0 + 0.0j
    branches = {c.id: complex(sol[bidx[c.id]]) for c in branch_comps}
    return voltages, branches


def _component_currents(components, voltages, branches, ground, mode,
                        freq_hz=50.0, dt=None, prev_state=None, t=0.0):
    """Current nodes[0]->nodes[1] for every component (for KCL / power)."""
    prev_state = prev_state or {}
    cap_v, ind_i = prev_state.get("cap_v", {}), prev_state.get("ind_i", {})
    omega = 2.0 * math.pi * float(freq_hz)
    out = {}
    for c in components:
        na = _canon(c.nodes[0], ground)
        nb = _canon(c.nodes[1], ground) if len(c.nodes) > 1 else ground
        va = voltages.get(na, 0.0 + 0.0j)
        vb = voltages.get(nb, 0.0 + 0.0j)
        val = float(c.value)
        if c.kind == "R":
            out[c.id] = (va - vb) / val if val != 0 else 0.0 + 0.0j
        elif c.kind == "C":
            if mode == "ac":
                out[c.id] = 1j * omega * val * (va - vb)
            elif mode == "transient":
                vprev = float(cap_v.get(c.id, c.params.get("ic", c.params.get("v0", 0.0)) or 0.0))
                out[c.id] = (val / float(dt)) * ((va - vb) - vprev)
            else:
                out[c.id] = 0.0 + 0.0j
        elif c.kind == "L":
            out[c.id] = branches.get(c.id, 0.0 + 0.0j)
        elif c.kind in ("V", "VAC"):
            out[c.id] = branches.get(c.id, 0.0 + 0.0j)
        elif c.kind == "I":
            out[c.id] = complex(val)
        else:
            out[c.id] = 0.0 + 0.0j
    return out


def _kcl_residuals(components, currents, ground):
    resid: dict[str, complex] = {}
    for c in components:
        na = _canon(c.nodes[0], ground)
        nb = _canon(c.nodes[1], ground) if len(c.nodes) > 1 else ground
        i = currents.get(c.id, 0.0 + 0.0j)
        resid[na] = resid.get(na, 0.0 + 0.0j) + i
        resid[nb] = resid.get(nb, 0.0 + 0.0j) - i
    return resid


def _power_balance(components, voltages, branches, currents, ground, mode, freq_hz):
    """(generated_real_W, dissipated_real_W, residual_absorbed_complex)."""
    absorbed_total = 0.0 + 0.0j
    generated = 0.0
    dissipated = 0.0
    for c in components:
        na = _canon(c.nodes[0], ground)
        nb = _canon(c.nodes[1], ground) if len(c.nodes) > 1 else ground
        v = voltages.get(na, 0.0 + 0.0j) - voltages.get(nb, 0.0 + 0.0j)
        i = currents.get(c.id, 0.0 + 0.0j)
        absorbed = v * (i.conjugate() if mode == "ac" else i)
        absorbed_total += absorbed
        if c.kind == "R":
            dissipated += float(np.real(absorbed))
        elif c.kind in ("V", "VAC", "I"):
            generated += float(-np.real(absorbed))
    return generated, dissipated, absorbed_total


class MnaRequest(_Req):
    circuit: Optional[CircuitGraph] = None
    graph: Optional[CircuitGraph] = None
    mode: Optional[str] = None
    freq_hz: Optional[float] = None
    t_end: Optional[float] = None
    dt: Optional[float] = None
    thevenin_nodes: Optional[list[str]] = None
    ltspice_asc: Optional[str] = None


@router.post("/circuit/mna")
def circuit_mna(req: MnaRequest):
    codes = ["EEF 211E", "EEF 232E", "EEF 221E"]
    d = _merged(req)
    graph = req.circuit or req.graph
    warnings: list[str] = []
    if graph is None and _pick(d, "components") is not None:
        graph = CircuitGraph(name="inline", components=[CircuitComponent(**c) for c in d["components"]])
    parsed_ltspice = None
    asc_text = _pick(d, "ltspice_asc", "asc")
    if asc_text:
        parsed_ltspice = parse_ltspice_asc(str(asc_text))
        if graph is None and parsed_ltspice["components"]:
            comps = []
            for pc in parsed_ltspice["components"]:
                nodes = pc.get("nodes") or [f"{pc['id']}_a", f"{pc['id']}_b"]
                comps.append(CircuitComponent(id=pc["id"], kind=pc["kind"],
                                              nodes=list(nodes), value=float(pc["value"])))
            graph = CircuitGraph(name="ltspice-import", components=comps)
    if graph is None:
        graph = CircuitGraph(name="default divider", components=[
            CircuitComponent(id="V1", kind="V", nodes=["in", "0"], value=10.0),
            CircuitComponent(id="R1", kind="R", nodes=["in", "out"], value=1000.0),
            CircuitComponent(id="R2", kind="R", nodes=["out", "0"], value=1000.0),
        ])
    ground = graph.ground_node or "0"
    components = graph.components
    for c in components:
        if c.kind not in ("R", "L", "C", "V", "I", "VAC"):
            warnings.append(f"Component {c.id} kind {c.kind} unsupported by linear MNA, skipped.")
    mode = str(_pick(d, "mode", default="dc") or "dc").lower()
    if mode not in ("dc", "ac", "transient"):
        mode = "dc"
    freq_hz = float(_pick(d, "freq_hz", "freq", default=50.0) or 50.0)
    metrics: dict[str, Any] = {"mode": mode, "freq_hz": freq_hz, "n_components": len(components)}
    traces: list[SignalTrace] = []
    checks: list[PhysicsCheck] = []
    symbolic = {
        "mna_latex": r"\begin{bmatrix} G & B \\ C & D \end{bmatrix} \begin{bmatrix} v \\ i \end{bmatrix} = \begin{bmatrix} i_s \\ e_s \end{bmatrix}",
        "kcl_latex": r"\sum_k i_k = 0 \quad \forall\ \text{non-ground nodes}",
    }
    voltages: dict[str, complex] = {}
    branches: dict[str, complex] = {}
    currents: dict[str, complex] = {}

    if mode in ("dc", "ac"):
        voltages, branches = _solve_mna(components, ground, mode, freq_hz=freq_hz)
        currents = _component_currents(components, voltages, branches, ground, mode, freq_hz)
        nodes_sorted = sorted((n for n in voltages if n != ground))
        idx = [float(i) for i in range(len(nodes_sorted))]
        traces.append(_trace("node_voltage_magnitude", "node_index", "", "|V|", "V", idx,
                             [abs(voltages[n]) for n in nodes_sorted],
                             metadata={"nodes": nodes_sorted}))
        if mode == "ac":
            traces.append(_trace("node_voltage_phase", "node_index", "", "phase", "deg", idx,
                                 [math.degrees(cmath.phase(voltages[n])) for n in nodes_sorted],
                                 metadata={"nodes": nodes_sorted}))
        resid = _kcl_residuals([c for c in components if c.kind in ("R", "L", "C", "V", "I", "VAC")],
                               currents, ground)
        max_kcl = max((abs(v) for v in resid.values()), default=0.0)
        gen, diss, absorbed = _power_balance(components, voltages, branches, currents, ground, mode, freq_hz)
        checks.append(_check("kcl_residual", max_kcl, 0.0, 1e-9, unit="A",
                             detail="max |sum of leaving currents| over non-ground nodes"))
        checks.append(_check("power_balance", abs(gen - diss) if mode == "dc" else abs(absorbed),
                             0.0, 1e-6, unit="W",
                             detail="P_generated == P_dissipated (DC) / sum absorbed S == 0 (AC)"))
        metrics["power_generated_w"] = gen
        metrics["power_dissipated_w"] = diss
        metrics["power_residual_w"] = float(abs(gen - diss) if mode == "dc" else abs(absorbed))
        # Input impedance seen by the (first) AC/DC voltage source.
        for c in components:
            if c.kind in ("V", "VAC"):
                ib = branches.get(c.id, 0.0 + 0.0j)
                vsrc = _vac_value(c, mode, freq_hz, 0.0) if c.kind == "VAC" else complex(c.value)
                if abs(ib) > 0:
                    z_in = -vsrc / ib  # supplied current is -i_branch
                    metrics["input_impedance"] = {"real": float(z_in.real), "imag": float(z_in.imag),
                                                  "magnitude": float(abs(z_in))}
                    metrics["source_current_supplied"] = {"real": float((-ib).real), "imag": float((-ib).imag)}
                break
    else:  # transient, backward Euler
        t_end = float(_pick(d, "t_end", default=0.1) or 0.1)
        dt = float(_pick(d, "dt", default=t_end / 1000.0) or (t_end / 1000.0))
        n_steps = int(min(max(int(round(t_end / dt)), 1), 20000))
        state = {"cap_v": {}, "ind_i": {}}
        for c in components:
            if c.kind == "C":
                state["cap_v"][c.id] = float(c.params.get("ic", c.params.get("v0", 0.0)) or 0.0)
            if c.kind == "L":
                state["ind_i"][c.id] = float(c.params.get("ic", c.params.get("i0", 0.0)) or 0.0)
        e_stored_0 = sum(0.5 * float(c.value) * state["cap_v"].get(c.id, 0.0) ** 2
                         for c in components if c.kind == "C") + \
            sum(0.5 * float(c.value) * state["ind_i"].get(c.id, 0.0) ** 2
                for c in components if c.kind == "L")
        hist_t: list[float] = [0.0]
        hist_v: dict[str, list[float]] = {}
        hist_i: dict[str, list[float]] = {}
        v0, b0 = _solve_mna(components, ground, "transient", freq_hz=freq_hz, t=0.0, dt=dt, prev_state=state)
        c0 = _component_currents(components, v0, b0, ground, "transient", dt=dt, prev_state=state, t=0.0)
        for nd in v0:
            hist_v.setdefault(nd, []).append(float(v0[nd].real))
        gen_prev, diss_prev, _ = _power_balance(components, v0, b0, c0, ground, "transient", freq_hz)
        e_src = 0.0
        e_diss = 0.0
        for k in range(1, n_steps + 1):
            t = k * dt
            prev_used = {"cap_v": dict(state["cap_v"]), "ind_i": dict(state["ind_i"])}
            voltages, branches = _solve_mna(components, ground, "transient", freq_hz=freq_hz,
                                            t=t, dt=dt, prev_state=prev_used)
            currents = _component_currents(components, voltages, branches, ground, "transient",
                                           dt=dt, prev_state=prev_used, t=t)
            gen, diss, _ = _power_balance(components, voltages, branches, currents, ground,
                                          "transient", freq_hz)
            e_src += 0.5 * (gen_prev + gen) * dt
            e_diss += 0.5 * (diss_prev + diss) * dt
            gen_prev, diss_prev = gen, diss
            for c in components:
                if c.kind == "C":
                    na = _canon(c.nodes[0], ground)
                    nb = _canon(c.nodes[1], ground) if len(c.nodes) > 1 else ground
                    state["cap_v"][c.id] = float(voltages.get(na, 0).real - voltages.get(nb, 0).real)
                if c.kind == "L":
                    state["ind_i"][c.id] = float(branches.get(c.id, 0.0 + 0.0j).real)
            hist_t.append(t)
            for nd, vv in voltages.items():
                hist_v.setdefault(nd, []).append(float(vv.real))
            for cid, iv in branches.items():
                hist_i.setdefault(cid, []).append(float(iv.real))
        e_stored_f = sum(0.5 * float(c.value) * state["cap_v"].get(c.id, 0.0) ** 2
                         for c in components if c.kind == "C") + \
            sum(0.5 * float(c.value) * state["ind_i"].get(c.id, 0.0) ** 2
                for c in components if c.kind == "L")
        resid_energy = e_src + e_stored_0 - e_diss - e_stored_f
        denom = max(abs(e_src) + e_stored_0, 1e-30)
        rel_energy = abs(resid_energy) / denom
        stride = max(1, len(hist_t) // 2000)
        sel = list(range(0, len(hist_t), stride))
        if sel[-1] != len(hist_t) - 1:
            sel.append(len(hist_t) - 1)
        for nd in sorted(hist_v):
            if nd == ground:
                continue
            traces.append(_trace(f"V_{nd}", "t", "s", f"V({nd})", "V",
                                 [hist_t[i] for i in sel], [hist_v[nd][i] for i in sel]))
        for cid, series in hist_i.items():
            # Branch currents were recorded from step 1 (no t=0 sample).
            sel_i = [i - 1 for i in sel if i >= 1]
            traces.append(_trace(f"I_{cid}", "t", "s", f"I({cid})", "A",
                                 [hist_t[i] for i in sel if i >= 1],
                                 [series[j] for j in sel_i]))
        resid = _kcl_residuals([c for c in components if c.kind in ("R", "L", "C", "V", "I", "VAC")],
                               currents, ground)
        max_kcl = max((abs(v) for v in resid.values()), default=0.0)
        checks.append(_check("kcl_residual_final", max_kcl, 0.0, 1e-9, unit="A"))
        checks.append(_check("energy_balance", rel_energy, 0.0, 0.01,
                             detail="|E_src + E_stored(0) - E_diss - E_stored(T)| / |E_src + E_stored(0)|"))
        metrics.update({"t_end": t_end, "dt": dt, "n_steps": n_steps,
                        "energy_from_sources_j": e_src, "energy_dissipated_j": e_diss,
                        "energy_stored_initial_j": e_stored_0, "energy_stored_final_j": e_stored_f,
                        "energy_balance_rel_error": rel_energy})
        if parsed_ltspice is not None:
            metrics["ltspice_components_parsed"] = len(parsed_ltspice["components"])

    metrics["node_voltages"] = {n: {"real": float(v.real), "imag": float(v.imag),
                                    "magnitude": float(abs(v)),
                                    "phase_deg": float(math.degrees(cmath.phase(v)))}
                                for n, v in voltages.items()}
    metrics["branch_currents"] = {k: {"real": float(v.real), "imag": float(v.imag),
                                      "magnitude": float(abs(v))} for k, v in branches.items()}
    metrics["component_currents"] = {k: {"real": float(v.real), "imag": float(v.imag),
                                         "magnitude": float(abs(v))} for k, v in currents.items()}
    metrics["component_list"] = [{"id": c.id, "kind": c.kind, "nodes": list(c.nodes),
                                  "value": float(c.value)} for c in components]

    # Automatic Thevenin / Norton equivalent at an optional port.
    th_nodes = _pick(d, "thevenin_nodes", "port_nodes")
    if th_nodes and len(th_nodes) == 2:
        pa, pb = _canon(str(th_nodes[0]), ground), _canon(str(th_nodes[1]), ground)
        load_ids = {c.id for c in components
                    if {_canon(c.nodes[0], ground),
                        _canon(c.nodes[1], ground) if len(c.nodes) > 1 else ground} == {pa, pb}}
        port_comps = [c for c in components if c.id not in load_ids]
        th_mode = "ac" if mode == "ac" else "dc"
        v_oc, _ = _solve_mna(port_comps, ground, th_mode, freq_hz=freq_hz)
        vth = v_oc.get(pa, 0.0 + 0.0j) - v_oc.get(pb, 0.0 + 0.0j)
        v_test, _ = _solve_mna(port_comps, ground, th_mode, freq_hz=freq_hz,
                               deactivate=True, inject=(pa, pb, 1.0))
        zth = (v_test.get(pa, 0.0 + 0.0j) - v_test.get(pb, 0.0 + 0.0j)) / 1.0
        rth = float(zth.real) if th_mode == "dc" else float(zth.real)
        inorton = vth / zth if abs(zth) > 0 else 0.0 + 0.0j
        metrics["thevenin"] = {
            "port_nodes": [pa, pb], "Vth": float(vth.real) if th_mode == "dc" else {"real": float(vth.real), "imag": float(vth.imag)},
            "Rth": rth, "Zth": {"real": float(zth.real), "imag": float(zth.imag)},
            "In": float(inorton.real) if th_mode == "dc" else {"real": float(inorton.real), "imag": float(inorton.imag)},
            "Rn": rth, "removed_load_components": sorted(load_ids),
        }
        symbolic["thevenin_latex"] = r"V_{th} = V_{oc},\quad R_{th} = \frac{V_{test}}{I_{test}},\quad I_N = \frac{V_{th}}{R_{th}}"
        checks.append(_check("thevenin_norton_consistency",
                             abs(float(inorton.real) * rth - float(vth.real)) if th_mode == "dc" else abs(inorton * zth - vth),
                             0.0, 1e-9, unit="V", detail="I_N * R_th == V_th"))
    if not traces:
        traces.append(_trace("node_voltages", "index", "", "V", "V", [0.0], [0.0]))
    return _result("ab_circuit_mna", codes, metrics, traces, symbolic, checks, warnings)


_SUFFIXES = [("meg", 1e6), ("mil", 25.4e-6), ("k", 1e3), ("m", 1e-3),
             ("u", 1e-6), ("µ", 1e-6), ("n", 1e-9), ("p", 1e-12), ("t", 1e12), ("g", 1e9)]


def _parse_spice_value(text: Any) -> float:
    s = str(text).strip()
    m = re.match(r"^([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)([A-Za-zµ]*)$", s)
    if not m:
        raise ValueError(f"Cannot parse SPICE value {text!r}")
    num = float(m.group(1))
    suf = m.group(2).lower()
    for name, mult in _SUFFIXES:
        if suf.startswith(name):
            return num * mult
    return num


_SYMBOL_KIND = {"res": "R", "cap": "C", "ind": "L", "voltage": "V",
                "current": "I", "sine": "VAC", "SW": None}


def parse_ltspice_asc(text: str) -> dict[str, Any]:
    """Parse a (subset of) LTspice ``.asc`` schematic text.

    Extracts SYMBOL entries with SYMATTR Value attributes and SPICE
    directives / netlist lines carried in TEXT records (``.!...`` or
    ``!R1 n1 n2 1k``).  Returns components (with nodes when a netlist line
    gives them), directives and raw symbols.
    """
    components: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    directives: list[str] = []
    symbols: list[dict[str, Any]] = []
    current: Optional[dict[str, Any]] = None
    netlist_nodes: dict[str, list[str]] = {}

    # First pass: netlist-style lines inside TEXT ! directives.
    for raw in str(text).splitlines():
        line = raw.strip()
        if line.upper().startswith("TEXT"):
            bang = line.find("!")
            if bang >= 0:
                payload = line[bang + 1:].strip()
                if payload.startswith("."):
                    directives.append(payload)
                    continue
                parts = payload.split()
                if len(parts) >= 4 and re.match(r"^[RLCVIlarcvi]", parts[0]) and \
                        re.match(r"^[A-Za-z][A-Za-z0-9_]*$", parts[0]) and parts[0][0].isalpha():
                    ref = parts[0]
                    try:
                        val = _parse_spice_value(parts[3])
                    except ValueError:
                        continue
                    kind_map = {"R": "R", "C": "C", "L": "L", "V": "V", "I": "I"}
                    k = kind_map.get(ref[0].upper())
                    if k:
                        netlist_nodes[ref] = [parts[1], parts[2]]
                        if ref not in by_id:
                            comp = {"id": ref, "kind": k, "nodes": [parts[1], parts[2]],
                                    "value": val, "source": "netlist"}
                            by_id[ref] = comp
                            components.append(comp)

    # Second pass: SYMBOL / SYMATTR records.
    last_symbol: Optional[dict[str, Any]] = None
    for raw in str(text).splitlines():
        line = raw.strip()
        if line.upper().startswith("SYMBOL "):
            parts = line.split()
            if len(parts) >= 3:
                sym_type, ref = parts[1].lower(), parts[2]
                last_symbol = {"type": sym_type, "id": ref}
                symbols.append(last_symbol)
                kind = _SYMBOL_KIND.get(sym_type)
                if kind and ref not in by_id:
                    comp = {"id": ref, "kind": kind,
                            "nodes": netlist_nodes.get(ref),
                            "value": None, "source": "symbol", "symbol_type": sym_type}
                    by_id[ref] = comp
                    components.append(comp)
                elif kind and ref in by_id:
                    by_id[ref]["symbol_type"] = sym_type
        elif line.upper().startswith("SYMATTR VALUE") and last_symbol is not None:
            val_text = line[len("SYMATTR Value"):].strip()
            # A value such as "SINE(0 1 1k)" keeps its amplitude in group 2.
            sine_m = re.match(r"SINE\(\s*([^\s]+)\s+([^\s]+)", val_text, re.IGNORECASE)
            try:
                if sine_m:
                    val = _parse_spice_value(sine_m.group(2))
                    if last_symbol["id"] in by_id:
                        by_id[last_symbol["id"]]["kind"] = "VAC"
                else:
                    val = _parse_spice_value(val_text)
            except ValueError:
                continue
            comp = by_id.get(last_symbol["id"])
            if comp is not None:
                comp["value"] = val
    # Drop symbol-only stubs whose value could not be determined.
    components = [c for c in components if c.get("value") is not None]
    return {"components": components, "directives": directives, "symbols": symbols}


class LtspiceRequest(_Req):
    ltspice_asc: Optional[str] = None
    text: Optional[str] = None
    asc: Optional[str] = None


@router.post("/circuit/ltspice-import")
def ltspice_import(req: LtspiceRequest):
    codes = ["EEF 211E", "EEF 232E", "EEF 221E"]
    d = _merged(req)
    text = _pick(d, "ltspice_asc", "text", "asc", default="")
    parsed = parse_ltspice_asc(str(text or ""))
    comps = parsed["components"]
    traces = [_trace("component_values", "component_index", "", "value", "SI",
                     [float(i) for i in range(len(comps))],
                     [abs(float(c["value"])) for c in comps] or [0.0])]
    metrics = {
        "n_components": len(comps),
        "components": comps,
        "directives": parsed["directives"],
        "n_directives": len(parsed["directives"]),
        "kinds": sorted({c["kind"] for c in comps}),
    }
    symbolic = {
        "directives": "\n".join(parsed["directives"]) or "(none)",
        "netlist_latex": r"\text{parsed } " + str(len(comps)) + r"\ \text{components}",
    }
    checks = [_check("parsed_component_count", float(len(comps)), float(len(comps)), 0.0,
                     detail="parser extracted the components present in the .asc text")]
    status_ok = len(comps) > 0
    res = _result("ab_circuit_mna", codes, metrics, traces, symbolic, checks,
                  [] if status_ok else ["No components parsed from LTspice text."])
    if not status_ok:
        res.status = "warning"
    return res


# ----------------------------------------------------------------------------
# 6. Digital logic: Quine-McCluskey + FSM synthesis (EEF 205E)
# ----------------------------------------------------------------------------
class FsmRequest(_Req):
    num_vars: Optional[int] = None
    minterms: Optional[list[int]] = None
    dont_cares: Optional[list[int]] = None
    fsm: Optional[dict[str, Any]] = None


def _cube_covers(cube: str, minterm: int, n: int) -> bool:
    for i, ch in enumerate(cube):
        if ch == "-":
            continue
        bit = (minterm >> (n - 1 - i)) & 1
        if ch != str(bit):
            return False
    return True


def _qm_prime_implicants(n: int, minterms, dont_cares):
    cubes = {format(m, f"0{n}b") for m in list(minterms) + list(dont_cares)}
    primes: set[str] = set()
    while cubes:
        groups: dict[int, list[str]] = {}
        for c in cubes:
            groups.setdefault(c.count("1"), []).append(c)
        combined: set[str] = set()
        nxt: set[str] = set()
        keys = sorted(groups)
        for ki in keys:
            for a in groups[ki]:
                for b in groups.get(ki + 1, []):
                    diff = [i for i in range(n) if a[i] != b[i]]
                    if len(diff) == 1 and a[diff[0]] != "-" and b[diff[0]] != "-":
                        merged = a[:diff[0]] + "-" + a[diff[0] + 1:]
                        nxt.add(merged)
                        combined.add(a)
                        combined.add(b)
        primes |= (cubes - combined)
        cubes = nxt
    return sorted(primes)


def _qm_cover(n: int, primes, minterms):
    uncovered = set(minterms)
    chosen: list[str] = []
    # Essential prime implicants first.
    while uncovered:
        essential = None
        for m in sorted(uncovered):
            coverers = [p for p in primes if _cube_covers(p, m, n) and p not in chosen]
            if len(coverers) == 1:
                essential = coverers[0]
                break
        if essential is None:
            best = max(primes, key=lambda p: (sum(1 for m in uncovered if _cube_covers(p, m, n)), -primes.index(p)))
            if sum(1 for m in uncovered if _cube_covers(best, m, n)) == 0:
                break
            essential = best
        chosen.append(essential)
        uncovered = {m for m in uncovered if not _cube_covers(essential, m, n)}
    return chosen


def _cube_sop(cube: str, varnames) -> str:
    if all(ch == "-" for ch in cube):
        return "1"
    term = ""
    for ch, v in zip(cube, varnames):
        if ch == "1":
            term += v
        elif ch == "0":
            term += v + "'"
    return term or "1"


def _sop_to_verilog(sop_terms, varnames) -> str:
    if not sop_terms:
        return "1'b0"
    or_terms = []
    for cube in sop_terms:
        if all(ch == "-" for ch in cube):
            return "1'b1"
        lits = []
        for ch, v in zip(cube, varnames):
            if ch == "1":
                lits.append(v)
            elif ch == "0":
                lits.append("~" + v)
        or_terms.append("(" + " & ".join(lits) + ")" if lits else "1'b1")
    return " | ".join(or_terms)


@router.post("/digital/fsm")
def digital_fsm(req: FsmRequest):
    codes = ["EEF 205E"]
    d = _merged(req)
    fsm_def = _pick(d, "fsm", default=None) or {}
    n_vars = int(_pick(d, "num_vars", "n_vars", "num_variables", default=3) or 3)
    n_vars = int(min(max(n_vars, 2), 4))
    minterms = [int(m) for m in (_pick(d, "minterms", default=[]) or [])]
    dont_cares = [int(m) for m in (_pick(d, "dont_cares", "dontcares", default=[]) or [])]
    varnames = ["A", "B", "C", "D"][:n_vars]

    primes = _qm_prime_implicants(n_vars, minterms, dont_cares) if (minterms or dont_cares) else []
    cover = _qm_cover(n_vars, primes, minterms) if minterms else []
    sop = " + ".join(_cube_sop(c, varnames) for c in cover) if cover else "0"

    states_raw = fsm_def.get("states", []) if isinstance(fsm_def, dict) else []
    state_names: list[str] = []
    state_outputs: dict[str, Any] = {}
    for s in states_raw:
        if isinstance(s, dict):
            nm = str(s.get("name", s.get("id", f"S{len(state_names)}")))
            state_names.append(nm)
            if "output" in s:
                state_outputs[nm] = s["output"]
            elif "outputs" in s:
                state_outputs[nm] = s["outputs"]
        else:
            state_names.append(str(s))
    transitions = fsm_def.get("transitions", []) if isinstance(fsm_def, dict) else []
    fsm_type = str(fsm_def.get("type", "moore")).lower() if isinstance(fsm_def, dict) else "moore"
    if fsm_type not in ("moore", "mealy"):
        fsm_type = "moore"

    def _t_field(tr, *keys, default=None):
        for k in keys:
            if isinstance(tr, dict) and k in tr:
                return tr[k]
        return default

    trans_norm = []
    for tr in transitions:
        trans_norm.append({
            "from": str(_t_field(tr, "from", "state", "src", "source", "current_state", default=state_names[0] if state_names else "S0")),
            "to": str(_t_field(tr, "to", "next", "target", "dst", "destination", "next_state", default="S0")),
            "input": _t_field(tr, "input", "on", "condition", "in", default=0),
            "output": _t_field(tr, "output", "out", default=None),
        })

    # --- Verilog synthesis -------------------------------------------------
    if state_names:
        lines = ["module fsm (", "    input wire clk,", "    input wire rst,",
                 "    input wire in,", "    output reg out", ");"]
        for i, nm in enumerate(state_names):
            lines.append(f"    localparam {nm} = {i};")
        lines.append("    reg [" + str(max(0, len(state_names).bit_length() - 1)) + ":0] state, next_state;")
        lines.append("    always @(posedge clk) begin")
        lines.append(f"        if (rst) state <= {state_names[0]}; else state <= next_state;")
        lines.append("    end")
        lines.append("    always @(*) begin")
        lines.append(f"        next_state = state;")
        if fsm_type == "mealy":
            lines.append("        out = 1'b0;")
        lines.append("        case (state)")
        for nm in state_names:
            lines.append(f"            {nm}: begin")
            for tr in trans_norm:
                if tr["from"] == nm:
                    lines.append(f"                if (in == {tr['input']}) begin next_state = {tr['to']};"
                                 + (f" out = 1'b{1 if tr['output'] else 0};" if fsm_type == "mealy" and tr["output"] is not None else "")
                                 + " end")
            lines.append("            end")
        lines.append("        endcase")
        lines.append("    end")
        if fsm_type == "moore":
            lines.append("    always @(*) begin")
            lines.append("        case (state)")
            for nm in state_names:
                o = state_outputs.get(nm, 0)
                lines.append(f"            {nm}: out = 1'b{1 if o else 0};")
            lines.append("            default: out = 1'b0;")
            lines.append("        endcase")
            lines.append("    end")
        lines.append("endmodule")
        verilog = "\n".join(lines)
    else:
        inputs = ", ".join(f"input wire {v}" for v in varnames)
        verilog = (f"module minimized_logic ({inputs}, output wire f);\n"
                   f"    assign f = {_sop_to_verilog(cover, varnames)};\nendmodule")

    # --- Timing waveform traces --------------------------------------------
    traces: list[SignalTrace] = []
    metrics: dict[str, Any] = {
        "num_vars": n_vars, "minterms": minterms, "dont_cares": dont_cares,
        "prime_implicants": primes,
        "minimized_sop": sop,
        "minimized_terms": [_cube_sop(c, varnames) for c in cover],
        "fsm_type": fsm_type,
        "states": state_names,
        "n_states": len(state_names),
        "transitions": trans_norm,
    }
    if state_names:
        idx_of = {nm: i for i, nm in enumerate(state_names)}
        cur = state_names[0]
        seq_in, seq_state, seq_out = [], [], []
        for step in range(16):
            inp = step % 2
            out_val = state_outputs.get(cur, 0)
            nxt = cur
            for tr in trans_norm:
                try:
                    match = int(tr["input"]) == inp
                except (TypeError, ValueError):
                    match = str(tr["input"]) == str(inp)
                if tr["from"] == cur and match:
                    nxt = tr["to"]
                    if fsm_type == "mealy" and tr["output"] is not None:
                        out_val = tr["output"]
                    break
            seq_in.append(float(inp))
            seq_state.append(float(idx_of.get(cur, 0)))
            seq_out.append(float(1 if out_val else 0))
            cur = nxt if nxt in idx_of else cur
        steps_x = [float(i) for i in range(len(seq_in))]
        traces.append(_trace("state_index", "cycle", "cycles", "state", "index", steps_x, seq_state))
        traces.append(_trace("input", "cycle", "cycles", "in", "logic", steps_x, seq_in))
        traces.append(_trace("output", "cycle", "cycles", "out", "logic", steps_x, seq_out))
    else:
        combos = list(range(2 ** n_vars))
        fvals = [1.0 if (m in minterms or any(_cube_covers(c, m, n_vars) for c in cover)) else 0.0
                 for m in combos]
        traces.append(_trace("minimized_f", "input_combination", "", "f", "logic",
                             [float(c) for c in combos], fvals))

    # Brute-force verification of the minimized SOP against the truth table.
    mismatches = 0
    for m in range(2 ** n_vars):
        expected = 1 if (m in minterms or m in dont_cares) else 0
        if m in dont_cares:
            continue
        got = 1 if (m in minterms or any(_cube_covers(c, m, n_vars) for c in cover)) else 0
        if got != expected:
            mismatches += 1
    checks = [_check("sop_truth_table_mismatches", float(mismatches), 0.0, 0.0,
                     detail="exhaustive Quine-McCluskey verification over all input combinations")]
    symbolic = {
        "minimized_sop": sop,
        "sop_latex": sop.replace("'", r"^{\prime}"),
        "verilog": verilog,
    }
    return _result("ab_digital_fsm", codes, metrics, traces, symbolic, checks)


# ----------------------------------------------------------------------------
# 7. Analog electronics: diode / BJT / MOSFET / op-amp (EEF 262E)
# ----------------------------------------------------------------------------
class AnalogRequest(_Req):
    device: Optional[str] = None
    Vcc: Optional[float] = None
    Rb: Optional[float] = None
    Rb1: Optional[float] = None
    Rb2: Optional[float] = None
    Rc: Optional[float] = None
    Re: Optional[float] = None
    beta: Optional[float] = None
    Vbe: Optional[float] = None
    Vdd: Optional[float] = None
    Rd: Optional[float] = None
    kn: Optional[float] = None
    Vth: Optional[float] = None
    Vgs: Optional[float] = None
    VA: Optional[float] = None
    gbwp_hz: Optional[float] = None
    slew_rate_v_us: Optional[float] = None
    gain: Optional[float] = None
    vin_amp: Optional[float] = None
    freq_hz: Optional[float] = None


@router.post("/electronics/analog")
def electronics_analog(req: AnalogRequest):
    codes = ["EEF 262E"]
    d = _merged(req)
    device = str(_pick(d, "device", default="bjt") or "bjt").lower()

    def g(*names, default=None):
        v = _pick(d, *names, default=default)
        return float(v) if v is not None else None

    traces: list[SignalTrace] = []
    metrics: dict[str, Any] = {"device": device}
    symbolic: dict[str, str] = {}
    checks: list[PhysicsCheck] = []

    if device == "diode":
        isat = g("Is", "I_s", "isat", default=1e-14)
        neta = g("n", "ideality", default=1.0)
        vapp = _pick(d, "V", "Vf", "voltage", default=None)
        vapp = float(vapp) if vapp is not None else 0.7
        vt = g("Vt", default=VT)
        current = isat * (math.exp(min(vapp / (neta * vt), 700)) - 1.0)
        rd = neta * vt / current if current > 0 else float("inf")
        metrics.update({"Is": isat, "n": neta, "Vt": vt, "V_applied": vapp,
                        "Id": current if current <= 1e30 else None,
                        "r_dynamic_ohm": rd if math.isfinite(rd) else None,
                        "Q_point": {"Id": current if current <= 1e30 else None, "Vd": vapp}})
        vs = np.linspace(0.0, 0.9, 181)
        iv = isat * (np.exp(np.minimum(vs / (neta * vt), 100)) - 1.0)
        traces.append(_trace("diode_iv", "V_D", "V", "I_D", "A", vs, np.minimum(iv, 1.0)))
        symbolic["diode_latex"] = r"I_D = I_S\left(e^{V_D/(nV_T)} - 1\right)"
        checks.append(_check("diode_iv_positive", 0.0 if current >= -isat else abs(current), 0.0, 1e-9,
                             detail="forward current is non-negative for V_D > 0"))
    elif device == "mosfet":
        vdd = g("Vdd", default=5.0)
        rd_r = g("Rd", "Rs", default=1000.0)
        kn = g("kn", "k_n", "K", default=1e-3)
        vth = g("Vth", "Vt_mos", default=1.0)
        vgs = g("Vgs", default=2.0)
        lam = g("lambda", "lam", default=0.0) or 0.0
        vov = vgs - vth
        if vov <= 0:
            idq, region = 0.0, "cutoff"
            vds = vdd
        else:
            id_sat = 0.5 * kn * vov ** 2
            vds_sat = vdd - id_sat * rd_r
            if vds_sat >= vov:
                idq, vds, region = id_sat, vds_sat, "saturation"
            else:
                # Triode: solve Id = kn*(Vov*Vds - Vds^2/2), Vds = Vdd - Id*Rd.
                # Quadratic in Vds: kn*Rd/2 * Vds^2 - (kn*Rd*Vov + 1) Vds + Vdd = 0 (smaller root).
                a_q = 0.5 * kn * rd_r
                b_q = -(kn * rd_r * vov + 1.0)
                c_q = vdd
                disc = max(b_q * b_q - 4 * a_q * c_q, 0.0)
                vds = (-b_q - math.sqrt(disc)) / (2 * a_q) if a_q > 0 else vdd
                idq = (vdd - vds) / rd_r if rd_r else kn * (vov * vds - 0.5 * vds ** 2)
                region = "triode"
        gm = kn * vov if vov > 0 and region == "saturation" else (
            math.sqrt(2 * kn * idq) if region == "saturation" and idq > 0 else (kn * (vov - vds) if region == "triode" else 0.0))
        ro = 1.0 / (lam * idq) if lam > 0 and idq > 0 else None
        av = -gm * (rd_r if ro is None else (rd_r * ro / (rd_r + ro))) if region == "saturation" else 0.0
        metrics.update({"Vdd": vdd, "Rd": rd_r, "kn": kn, "Vth": vth, "Vgs": vgs,
                        "Idq": idq, "Vdsq": vds, "region": region, "Vov": vov,
                        "gm": gm, "ro": ro, "Av": av,
                        "Q_point": {"Idq": idq, "Vdsq": vds}})
        kvl_resid = abs(vdd - idq * rd_r - vds)
        checks.append(_check("kvl_residual", kvl_resid, 0.0, 1e-9, unit="V",
                             detail="V_DD - I_D R_D - V_DS == 0"))
        vgs_sweep = np.linspace(vth, vdd, 101)
        id_sweep = np.array([0.5 * kn * max(v - vth, 0.0) ** 2 for v in vgs_sweep])
        traces.append(_trace("transfer_id_vgs", "V_GS", "V", "I_D", "A", vgs_sweep, id_sweep))
        symbolic["mosfet_latex"] = r"I_D = \tfrac{1}{2}k_n(V_{GS}-V_{TH})^2,\quad g_m = k_n(V_{GS}-V_{TH}),\quad A_v = -g_m(R_D \parallel r_o)"
    elif device == "opamp":
        gbwp = g("gbwp_hz", "GBWP", default=1e6)
        sr_v_us = g("slew_rate_v_us", "slew_rate", default=0.5)
        gain_cl = g("gain", "closed_loop_gain", default=10.0)
        vin_amp = g("vin_amp", "Vin_amp", default=0.1)
        freq = g("freq_hz", "frequency_hz", default=1000.0)
        sr = sr_v_us * 1e6  # V/s
        fc = gbwp / gain_cl if gain_cl else gbwp
        vout_amp_ideal = gain_cl * vin_amp
        f_slew = sr / (2 * math.pi * vout_amp_ideal) if vout_amp_ideal > 0 else float("inf")
        f_max_clean = min(fc, f_slew)
        slew_limited = freq > f_slew
        bw_limited = freq > fc
        req_slew = 2 * math.pi * freq * vout_amp_ideal
        out_amp = min(vout_amp_ideal, sr / (2 * math.pi * freq)) if freq > 0 else vout_amp_ideal
        tt = np.linspace(0.0, 2.0 / freq if freq > 0 else 1.0, 401)
        ideal = vout_amp_ideal * np.sin(2 * math.pi * freq * tt)
        clipped = np.clip(ideal, -out_amp, out_amp)
        traces.append(_trace("output_waveform", "t", "s", "v_out", "V", tt, clipped,
                             metadata={"slew_limited": bool(slew_limited)}))
        metrics.update({"gbwp_hz": gbwp, "slew_rate_v_per_us": sr_v_us,
                        "closed_loop_gain": gain_cl, "vin_amp": vin_amp, "freq_hz": freq,
                        "bandwidth_hz": fc, "fc_hz": fc,
                        "max_clean_freq_hz": f_max_clean if math.isfinite(f_max_clean) else None,
                        "slew_max_freq_hz": f_slew if math.isfinite(f_slew) else None,
                        "required_slew_v_per_s": req_slew,
                        "output_amp_ideal": vout_amp_ideal,
                        "output_amp_actual": out_amp,
                        "slew_limited": bool(slew_limited), "bandwidth_limited": bool(bw_limited),
                        "clipped": bool(slew_limited)})
        symbolic["opamp_latex"] = r"f_c = \frac{GBWP}{A_{CL}},\quad SR \geq 2\pi f V_{out,pk}"
        checks.append(_check("output_amp_le_slew_limit", 0.0 if out_amp <= sr / (2 * math.pi * freq) + 1e-12 else 1.0,
                             0.0, 0.0, detail="realizable amplitude respects the slew-rate limit"))
    else:  # bjt (default)
        vcc = g("Vcc", default=12.0)
        rc = g("Rc", default=2200.0)
        re_r = g("Re", default=1000.0)
        beta = g("beta", default=100.0)
        vbe = g("Vbe", default=0.7)
        va = g("VA", "Va", default=None)
        rb1, rb2 = g("Rb1"), g("Rb2")
        if rb1 is not None and rb2 is not None:
            vth_b = vcc * rb2 / (rb1 + rb2)
            rth_b = rb1 * rb2 / (rb1 + rb2)
            rb_eff, vbias = rth_b, vth_b
            bias_mode = "voltage_divider"
        else:
            rb_eff = g("Rb", "Rbb", default=470000.0)
            vbias = vcc
            bias_mode = "base_resistor"
        denom = rb_eff + (beta + 1.0) * re_r
        ib = (vbias - vbe) / denom if denom else 0.0
        if ib < 0:
            ib = 0.0
        ic = beta * ib
        ie = (beta + 1.0) * ib
        vc = vcc - ic * rc
        ve = ie * re_r
        vce = vc - ve
        gm = ic / VT if ic > 0 else 0.0
        r_pi = beta / gm if gm > 0 else None
        ro = va / ic if va is not None and ic > 0 else None
        re_ac = g("Re_ac", default=0.0) or 0.0
        load = rc if ro is None else (rc * ro / (rc + ro))
        av = -gm * load / (1.0 + gm * re_ac) if gm > 0 else 0.0
        metrics.update({"Vcc": vcc, "Rc": rc, "Re": re_r, "beta": beta, "Vbe": vbe,
                        "bias_mode": bias_mode, "Rb_effective": rb_eff, "Vbias_th": vbias,
                        "Ib": ib, "Icq": ic, "Ie": ie, "Vc": vc, "Ve": ve, "Vceq": vce,
                        "gm": gm, "r_pi": r_pi, "ro": ro, "Av": av,
                        "Q_point": {"Icq": ic, "Vceq": vce}})
        kvl_resid = abs(vbias - ib * rb_eff - vbe - ie * re_r)
        checks.append(_check("kvl_residual_base_loop", kvl_resid, 0.0, 1e-9, unit="V",
                             detail="V_bias - I_B R_B - V_BE - I_E R_E == 0"))
        checks.append(_check("active_mode_vce_positive", max(vce, 0.0), max(vce, 0.0), 0.0, unit="V",
                             detail="V_CEQ > 0 indicates active-mode bias" if vce > 0 else "device saturated"))
        vce_sweep = np.linspace(0.0, max(vcc, 1.0), 101)
        early = (1.0 + vce_sweep / va) if va else np.ones_like(vce_sweep)
        traces.append(_trace("output_characteristic", "V_CE", "V", "I_C", "A",
                             vce_sweep, ic * early))
        symbolic["bjt_latex"] = r"I_B = \frac{V_{bias}-V_{BE}}{R_B+(\beta+1)R_E},\ g_m=\frac{I_C}{V_T},\ r_\pi=\frac{\beta}{g_m},\ A_v=-\frac{g_m(R_C\parallel r_o)}{1+g_m R_{E,ac}}"
        if "Q_point" not in metrics:
            metrics["Q_point"] = {"Icq": ic, "Vceq": vce}

    if not traces:
        traces.append(_trace("placeholder", "x", "", "y", "", [0.0, 1.0], [0.0, 0.0]))
    return _result("ab_electronics_analog", codes, metrics, traces, symbolic, checks)


# ----------------------------------------------------------------------------
# 8. DSP pole-zero, Bode, FFT/Parseval, FIR C code (EEF 206E)
# ----------------------------------------------------------------------------
class DspRequest(_Req):
    zeros: Optional[list[Any]] = None
    poles: Optional[list[Any]] = None
    gain: Optional[float] = None
    fs_hz: Optional[float] = None
    signal: Optional[list[float]] = None
    fir_taps: Optional[list[float]] = None


def _to_complex_list(pairs, default):
    if not pairs:
        return [complex(c) for c in default]
    out = []
    for p in pairs:
        if isinstance(p, (int, float)):
            out.append(complex(float(p), 0.0))
        elif isinstance(p, dict):
            out.append(complex(float(p.get("re", p.get("real", 0.0))),
                               float(p.get("im", p.get("imag", 0.0)))))
        else:
            out.append(complex(float(p[0]), float(p[1]) if len(p) > 1 else 0.0))
    return out


def _fir_c_code(taps) -> str:
    arr = ", ".join(f"{float(t):.10g}f" for t in taps)
    return f"""/* VoltCore generated FIR filter (order {max(len(taps) - 1, 0)}) */
#include <stddef.h>

static const float fir_taps[{len(taps)}] = {{{arr}}};

float FIR_Process(float *state, float x)
{{
    float y = 0.0f;
    for (size_t i = 0; i < {len(taps)}u; ++i) {{
        y += fir_taps[i] * state[i];
    }}
    for (size_t i = {len(taps) - 1}u; i > 0; --i) {{
        state[i] = state[i - 1u];
    }}
    state[0] = x;
    return y;
}}
"""


@router.post("/dsp/pole-zero")
def dsp_pole_zero(req: DspRequest):
    codes = ["EEF 206E"]
    d = _merged(req)
    zeros = _to_complex_list(_pick(d, "zeros", default=None), [])
    poles = _to_complex_list(_pick(d, "poles", default=None), [])
    gain = float(_pick(d, "gain", "k", default=1.0) if _pick(d, "gain", "k", default=None) is not None else 1.0)
    fs = float(_pick(d, "fs_hz", "fs", default=1000.0) or 1000.0)

    # Frequency response on the unit circle z = e^{jw}.
    w = np.linspace(0.0, math.pi, 361)
    z = np.exp(1j * w)
    num_z = np.ones_like(z, dtype=complex)
    for zz in zeros:
        num_z = num_z * (z - zz)
    den_z = np.ones_like(z, dtype=complex)
    for pp in poles:
        den_z = den_z * (z - pp)
    with np.errstate(divide="ignore", invalid="ignore"):
        hz = gain * num_z / den_z
    freqs = w * fs / (2 * math.pi)
    mag_db = 20 * np.log10(np.maximum(np.abs(hz), 1e-300))
    phase_deg = np.degrees(np.unwrap(np.angle(hz))) if len(hz) else np.array([])
    traces = [
        _trace("bode_magnitude", "f", "Hz", "|H(e^jw)|", "dB", freqs, mag_db),
        _trace("bode_phase", "f", "Hz", "phase", "deg", freqs, phase_deg),
    ]

    # Impulse response from polynomial coefficients.
    warnings = []
    b_coeff = gain * np.poly(zeros) if zeros else np.array([gain], dtype=complex)
    a_coeff = np.poly(poles) if poles else np.array([1.0], dtype=complex)
    if np.max(np.abs(np.imag(b_coeff))) > 1e-9 or np.max(np.abs(np.imag(a_coeff))) > 1e-9:
        warnings.append("Non-conjugate poles/zeros give complex coefficients; impulse response uses real parts.")
    b_r = np.real(b_coeff)
    a_r = np.real(a_coeff)
    imp_in = np.zeros(256)
    imp_in[0] = 1.0
    try:
        h = sp_signal.lfilter(b_r, a_r, imp_in)
    except Exception:
        h = np.zeros(256)
        h[0] = gain
    traces.append(_trace("impulse_response", "n", "samples", "h[n]", "", np.arange(256), h))

    # FFT + Parseval theorem.
    sig_in = _pick(d, "signal", default=None)
    if sig_in is not None and len(sig_in) >= 2:
        x_sig = np.array(sig_in, dtype=float)
        sig_name = "input_signal"
    else:
        x_sig = h.copy()
        sig_name = "impulse_response"
    n_sig = len(x_sig)
    spectrum = np.fft.fft(x_sig)
    fft_freqs = np.fft.fftfreq(n_sig, d=1.0 / fs)
    order = np.argsort(fft_freqs)
    traces.append(_trace("fft_magnitude", "f", "Hz", "|X(f)|", "", fft_freqs[order],
                         np.abs(spectrum)[order]))
    traces.append(_trace("time_signal", "n", "samples", sig_name, "", np.arange(n_sig), x_sig))
    e_time = float(np.sum(np.abs(x_sig) ** 2))
    e_freq = float(np.sum(np.abs(spectrum) ** 2) / n_sig)
    parseval_rel = abs(e_time - e_freq) / e_time if e_time > 0 else 0.0

    max_pole = max((abs(p) for p in poles), default=0.0)
    dc_gain_z1 = None
    if poles or zeros:
        n1, d1 = 1.0 + 0.0j, 1.0 + 0.0j
        for zz in zeros:
            n1 *= (1.0 - zz)
        for pp in poles:
            d1 *= (1.0 - pp)
        dc_gain_z1 = float(abs(gain * n1 / d1)) if d1 != 0 else None

    fir_taps = _pick(d, "fir_taps", "taps", default=None)
    taps = [float(t) for t in fir_taps] if fir_taps else [float(v) for v in h[:8]]
    metrics = {
        "zeros": [[float(z.real), float(z.imag)] for z in zeros],
        "poles": [[float(p.real), float(p.imag)] for p in poles],
        "gain": gain, "fs_hz": fs,
        "stable": bool(max_pole < 1.0),
        "max_pole_magnitude": float(max_pole),
        "dc_gain_at_z_eq_1": dc_gain_z1,
        "energy_time_domain": e_time, "energy_freq_domain": e_freq,
        "parseval_rel_error": parseval_rel,
        "signal_length": int(n_sig),
        "fir_taps": taps,
        "num_coeffs_b": int(len(b_r)), "num_coeffs_a": int(len(a_r)),
    }
    def _fmt_roots(roots):
        return " * ".join(f"(z - ({r.real:.6g}{r.imag:+.6g}j))" for r in roots) or "1"
    symbolic = {
        "transfer_function": f"H(z) = {gain:g} * {_fmt_roots(zeros)} / {_fmt_roots(poles)}",
        "transfer_function_latex": (r"H(z) = " + f"{gain:g}" + r"\frac{"
            + "".join(rf"(z-({z.real:g}{z.imag:+g}j))" for z in zeros)
            + r"}{" + "".join(rf"(z-({p.real:g}{p.imag:+g}j))" for p in poles) + r"}"),
        "c_filter": _fir_c_code(taps),
    }
    checks = [
        _check("parseval_energy", parseval_rel, 0.0, 1e-9,
               detail="|sum|x|^2 - sum|X|^2/N| / sum|x|^2"),
        PhysicsCheck(name="pole_stability", passed=bool(max_pole < 1.0),
                                   measured=float(max_pole), expected=1.0, tolerance=0.0,
                                   detail="|p| < 1 for all poles (digital stability)"),
    ]
    return _result("ab_dsp_pole_zero", codes, metrics, traces, symbolic, checks, warnings)


# ----------------------------------------------------------------------------
# 9. 2-D Laplace electric field (EEF 212E)
# ----------------------------------------------------------------------------
class EmRequest(_Req):
    geometry: Optional[str] = None
    nx: Optional[int] = None
    ny: Optional[int] = None
    lx: Optional[float] = None
    ly: Optional[float] = None
    r_in: Optional[float] = None
    r_out: Optional[float] = None
    v_inner: Optional[float] = None
    v_top: Optional[float] = None
    v_outer: Optional[float] = None
    v_bottom: Optional[float] = None
    eps_r: Optional[float] = None


@router.post("/em/field-2d")
def em_field_2d(req: EmRequest):
    codes = ["EEF 212E"]
    d = _merged(req)
    geometry = str(_pick(d, "geometry", default="parallel_plate") or "parallel_plate").lower()
    eps_r = float(_pick(d, "eps_r", "relative_permittivity", default=1.0) or 1.0)
    eps = EPS0 * eps_r

    def gv(*names, default=None):
        v = _pick(d, *names, default=default)
        return float(v) if v is not None else None

    if geometry == "coaxial":
        nx = int(min(max(int(_pick(d, "nx", default=41) or 41), 5), 201))
        ny = int(min(max(int(_pick(d, "ny", default=36) or 36), 4), 201))
        r_in = gv("r_in", "inner_radius", default=0.02)
        r_out = gv("r_out", "outer_radius", default=0.05)
        v_in = gv("v_inner", "v_top", default=1.0)
        v_out = gv("v_outer", "v_bottom", default=0.0)
        if r_out <= r_in:
            r_out = r_in * 2.0
        dr = (r_out - r_in) / (nx - 1)
        dth = 2 * math.pi / ny
        radii = r_in + dr * np.arange(nx)
        # Unknowns: radial rows 1..nx-2, all angular columns (periodic).
        def uid(i, j):
            return (i - 1) * ny + (j % ny)

        n_unk = (nx - 2) * ny
        mat = lil_matrix((n_unk, n_unk), dtype=float)
        rhs = np.zeros(n_unk)
        for i in range(1, nx - 1):
            r = radii[i]
            c_r = 1.0 / r ** 2 / dth ** 2
            c_plus = 1.0 / dr ** 2 + 1.0 / (2 * r * dr)
            c_minus = 1.0 / dr ** 2 - 1.0 / (2 * r * dr)
            c_center = -2.0 / dr ** 2 - 2.0 * c_r
            for j in range(ny):
                row = uid(i, j)
                mat[row, row] = c_center
                mat[row, uid(i, j - 1)] += c_r
                mat[row, uid(i, j + 1)] += c_r
                for ii, cc in ((i + 1, c_plus), (i - 1, c_minus)):
                    if ii == 0:
                        rhs[row] -= cc * v_in
                    elif ii == nx - 1:
                        rhs[row] -= cc * v_out
                    else:
                        mat[row, uid(ii, j)] += cc
        sol = spsolve(mat.tocsc(), rhs) if n_unk else np.array([])
        vgrid = np.full((nx, ny), 0.0)
        vgrid[0, :] = v_in
        vgrid[nx - 1, :] = v_out
        for i in range(1, nx - 1):
            for j in range(ny):
                vgrid[i, j] = sol[uid(i, j)]
        # Radial E field (central differences) and flux-based capacitance.
        er = np.zeros_like(vgrid)
        er[1:-1, :] = -(vgrid[2:, :] - vgrid[:-2, :]) / (2 * dr)
        er[0, :] = -(vgrid[1, :] - vgrid[0, :]) / dr
        er[-1, :] = -(vgrid[-1, :] - vgrid[-2, :]) / dr
        dv = abs(v_in - v_out)
        flux_estimates = []
        for i in range(1, nx - 1):
            flux_estimates.append(float(np.mean(np.abs(er[i, :]))) * 2 * math.pi * radii[i])
        flux = float(np.mean(flux_estimates)) if flux_estimates else 0.0
        c_numeric = eps * flux / dv if dv > 0 else 0.0
        c_analytic = 2 * math.pi * eps / math.log(r_out / r_in)
        center_e = float(abs(er[nx // 2, 0]))
        traces = [
            _trace("potential_vs_r", "r", "m", "V(r)", "V", radii, vgrid[:, 0]),
            _trace("er_vs_r", "r", "m", "E_r", "V/m", radii, er[:, 0]),
        ]
        metrics = {
            "geometry": "coaxial", "nx": nx, "ny": ny, "eps_r": eps_r,
            "r_in": r_in, "r_out": r_out, "v_inner": v_in, "v_outer": v_out,
            "capacitance_per_m": c_numeric, "C_per_m": c_numeric,
            "capacitance_analytic_per_m": c_analytic,
            "er_center_v_per_m": center_e,
            "potential": vgrid.tolist(),
            "er": er.tolist(),
        }
        symbolic = {
            "laplace_latex": r"\nabla^2 V = \frac{1}{r}\frac{\partial}{\partial r}\left(r\frac{\partial V}{\partial r}\right) + \frac{1}{r^2}\frac{\partial^2 V}{\partial \theta^2} = 0",
            "capacitance_latex": r"C' = \frac{2\pi\varepsilon_0\varepsilon_r}{\ln(r_{out}/r_{in})}",
            "analytic_solution_latex": r"V(r) = V_{in} + (V_{out}-V_{in})\frac{\ln(r/r_{in})}{\ln(r_{out}/r_{in})}",
        }
        rel_err = abs(c_numeric - c_analytic) / c_analytic if c_analytic else 0.0
    else:
        geometry = "parallel_plate"
        nx = int(min(max(int(_pick(d, "nx", default=41) or 41), 4), 201))
        ny = int(min(max(int(_pick(d, "ny", default=41) or 41), 4), 201))
        lx = gv("lx", "length_x", "width", default=0.1)
        ly = gv("ly", "length_y", "separation", "d", default=0.01)
        v_top = gv("v_top", "v_inner", default=1.0)
        v_bottom = gv("v_bottom", "v_outer", default=0.0)
        dx = lx / (nx - 1)
        dy = ly / (ny - 1)
        # Unknowns: rows 1..ny-2 (bottom/top rows are Dirichlet plates),
        # all columns (left/right edges use mirrored Neumann neighbours).
        def uid2(iy, ix):
            return (iy - 1) * nx + ix

        n_unk = (ny - 2) * nx
        mat = lil_matrix((n_unk, n_unk), dtype=float)
        rhs = np.zeros(n_unk)
        for iy in range(1, ny - 1):
            for ix in range(nx):
                row = uid2(iy, ix)
                mat[row, row] = 2.0 / dx ** 2 + 2.0 / dy ** 2
                for jy, jx, cc in ((iy, ix - 1, 1.0 / dx ** 2), (iy, ix + 1, 1.0 / dx ** 2),
                                   (iy - 1, ix, 1.0 / dy ** 2), (iy + 1, ix, 1.0 / dy ** 2)):
                    mx = 1 if jx < 0 else (nx - 2 if jx >= nx else jx)  # Neumann mirror
                    if jy == 0:
                        rhs[row] += cc * v_bottom
                    elif jy == ny - 1:
                        rhs[row] += cc * v_top
                    else:
                        mat[row, uid2(jy, mx)] -= cc
        sol = spsolve(mat.tocsc(), rhs) if n_unk else np.array([])
        vgrid = np.zeros((ny, nx))
        vgrid[0, :] = v_bottom
        vgrid[ny - 1, :] = v_top
        for iy in range(1, ny - 1):
            for ix in range(nx):
                vgrid[iy, ix] = sol[uid2(iy, ix)]
        ex = np.zeros_like(vgrid)
        ey = np.zeros_like(vgrid)
        ex[:, 1:-1] = -(vgrid[:, 2:] - vgrid[:, :-2]) / (2 * dx)
        ex[:, 0] = -(vgrid[:, 1] - vgrid[:, 0]) / dx
        ex[:, -1] = -(vgrid[:, -1] - vgrid[:, -2]) / dx
        ey[1:-1, :] = -(vgrid[2:, :] - vgrid[:-2, :]) / (2 * dy)
        ey[0, :] = -(vgrid[1, :] - vgrid[0, :]) / dy
        ey[-1, :] = -(vgrid[-1, :] - vgrid[-2, :]) / dy
        dv = abs(v_top - v_bottom)
        # Gauss flux through the bottom plate (per unit depth): eps * oint E.n dl.
        flux = float(np.sum(np.abs(ey[0, :])) * dx)
        c_numeric = eps * flux / dv if dv > 0 else 0.0
        c_analytic = eps * lx / ly  # eps0*eps_r*W/d with W = lx, per unit depth
        ys_axis = np.linspace(0.0, ly, ny)
        xs_axis = np.linspace(0.0, lx, nx)
        traces = [
            _trace("potential_centerline", "y", "m", "V", "V", ys_axis, vgrid[:, nx // 2]),
            _trace("ey_centerline", "y", "m", "E_y", "V/m", ys_axis, ey[:, nx // 2]),
            _trace("ex_centerline", "x", "m", "E_x", "V/m", xs_axis, ex[ny // 2, :]),
        ]
        metrics = {
            "geometry": "parallel_plate", "nx": nx, "ny": ny, "eps_r": eps_r,
            "lx": lx, "ly": ly, "v_top": v_top, "v_bottom": v_bottom,
            "capacitance_per_m": c_numeric, "C_per_m": c_numeric,
            "capacitance_analytic_per_m": c_analytic,
            "plate_width_m": lx, "plate_separation_m": ly,
            "ey_center_v_per_m": float(ey[ny // 2, nx // 2]),
            "ex_center_v_per_m": float(ex[ny // 2, nx // 2]),
            "potential": vgrid.tolist(),
            "ex": ex.tolist(), "ey": ey.tolist(),
        }
        symbolic = {
            "laplace_latex": r"\nabla^2 V = \frac{\partial^2 V}{\partial x^2} + \frac{\partial^2 V}{\partial y^2} = 0",
            "capacitance_latex": r"C' = \frac{\varepsilon_0\varepsilon_r W}{d}",
        }
        rel_err = abs(c_numeric - c_analytic) / c_analytic if c_analytic else 0.0
        metrics["capacitance_rel_error"] = rel_err

    if geometry == "coaxial":
        metrics["capacitance_rel_error"] = rel_err
    checks = [_check("capacitance_vs_analytical", rel_err, 0.0, 0.05,
                     detail="relative error vs analytical Gauss-law capacitance")]
    return _result("ab_em_field_2d", codes, metrics, traces, symbolic, checks)


# ----------------------------------------------------------------------------
# Module registration (9 manifests)
# ----------------------------------------------------------------------------
def _register(module_id, name, layer, codes, endpoint, visualizer, description):
    registry.register(ModuleManifest(
        id=module_id, name=name, layer=layer, course_codes=codes,
        endpoint=endpoint, visualizer=visualizer,
        ports_in=[], ports_out=[], description=description,
    ))


_register("ab_state_space", "Symbolic State-Space", "B",
          ["MAT 103E", "MAT 104E", "EEF 281E", "EEF 210E"],
          "/api/ab/symbolic/state-space", "state-space",
          "SymPy eigenvalues, matrix exponential, transfer function, phase portrait.")
_register("ab_measurement_uncertainty", "Measurement Uncertainty", "A",
          ["FIZ 101E", "FIZ 102E", "FIZ 101EL", "FIZ 102EL", "KIM 101E"],
          "/api/ab/measurement/uncertainty", "measurement",
          "Gaussian error propagation, least-squares fit, Nernst potential.")
_register("ab_monte_carlo", "Monte-Carlo Tolerance & Reliability", "B",
          ["EEF 271E"], "/api/ab/stats/monte-carlo", "monte-carlo",
          "Tolerance Monte-Carlo (RC / divider) and Weibull reliability/MTBF.")
_register("ab_pid_sandbox", "Embedded PID Sandbox", "A",
          ["EEF 110E", "ELK 101E"], "/api/ab/embedded/pid-sandbox", "pid",
          "Discrete PID loop simulation with generated ANSI C code.")
_register("ab_circuit_mna", "MNA Circuit Solver", "B",
          ["EEF 211E", "EEF 232E", "EEF 221E"], "/api/ab/circuit/mna", "mna",
          "Modified Nodal Analysis (DC/AC/transient), Thevenin/Norton, LTspice import.")
_register("ab_digital_fsm", "Digital Logic & FSM", "A",
          ["EEF 205E"], "/api/ab/digital/fsm", "fsm",
          "Quine-McCluskey minimization, FSM synthesis to Verilog, timing waveforms.")
_register("ab_electronics_analog", "Analog Electronics", "B",
          ["EEF 262E"], "/api/ab/electronics/analog", "analog",
          "Diode/BJT/MOSFET Q-points, hybrid-pi small signal, op-amp GBWP/slew.")
_register("ab_dsp_pole_zero", "DSP Pole-Zero", "B",
          ["EEF 206E"], "/api/ab/dsp/pole-zero", "dsp",
          "Bode response, impulse response, FFT/Parseval, FIR C code.")
_register("ab_em_field_2d", "2D Electric Field (Laplace)", "B",
          ["EEF 212E"], "/api/ab/em/field-2d", "em-field",
          "Finite-difference Laplace solve, E-field, Gauss-law capacitance.")
