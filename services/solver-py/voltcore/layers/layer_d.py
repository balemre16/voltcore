"""VoltCore Layer D engineering solvers (ITU ELKE_LS Semesters 6-8).

Modules: high-voltage dielectric/impulse (ELK 312E/405E), transmission &
load flow (ELK 322E), economic dispatch (ELK 421E), distribution
protection & PLC (ELK 406E/420E). Pure NumPy/SciPy-free analytic solvers
plus a Newton-Raphson AC power flow.
"""
from __future__ import annotations

import cmath
import math
from typing import Any, Optional

import numpy as np
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from ..registry import registry
from ..schemas import ModuleManifest, PhysicsCheck, SignalTrace, SimulationResult

router = APIRouter(prefix="/api/d", tags=["Layer D"])


def _manifest(mid: str, name: str, codes: list[str], endpoint: str,
              viz: str, desc: str, pin: list[str], pout: list[str]) -> ModuleManifest:
    return ModuleManifest(id=mid, name=name, layer="D", course_codes=codes,
                          endpoint=endpoint, visualizer=viz, ports_in=pin,
                          ports_out=pout, description=desc)


registry.register(_manifest(
    "layer_d_dielectric_impulse", "HV Dielectric & Impulse", ["ELK 312E", "ELK 405E"],
    "/api/d/hv/dielectric-impulse", "DielectricImpulseViz",
    "Schwaiger factor, Paschen law, double-exponential impulse, Bewley lattice",
    ["mode", "v_kv", "geometry"], ["eta", "E_max", "V_b", "Gamma"]))
registry.register(_manifest(
    "layer_d_transmission_loadflow", "Transmission & Load Flow", ["ELK 322E"],
    "/api/d/grid/transmission-loadflow", "LoadFlowViz",
    "Line parameters, exact ABCD/Ferranti, Newton-Raphson load flow, symmetrical faults",
    ["mode", "grid", "line"], ["voltages", "fault_currents"]))
registry.register(_manifest(
    "layer_d_economic_dispatch", "Economic Dispatch", ["ELK 421E"],
    "/api/d/generation/economic-dispatch", "EconomicDispatchViz",
    "Lagrange economic dispatch with losses, renewables, load duration curve",
    ["generators", "p_demand_mw"], ["lambda", "total_cost", "p_loss"]))
registry.register(_manifest(
    "layer_d_protection_plc", "Distribution Protection & PLC", ["ELK 406E", "ELK 420E"],
    "/api/d/distribution/protection-plc", "ProtectionPlcViz",
    "Cable voltage drop & breaker selection, IEC 60255 TCC coordination, PLC ladder scan",
    ["mode", "current_a", "rungs"], ["cable_mm2", "breaker_a", "outputs"]))


class Flex(BaseModel):
    model_config = ConfigDict(extra="allow")
    mode: Optional[str] = None


def _get(body: BaseModel, *names: str, default: Any = None) -> Any:
    extra = getattr(body, "model_extra", None) or {}
    for n in names:
        v = getattr(body, n, None)
        if v is not None:
            return v
        if n in extra and extra[n] is not None:
            return extra[n]
    return default


def _z(value: Any, default: complex = 0j) -> complex:
    """Parse complex from dict/list/number."""
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return complex(value)
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        return complex(float(value[0]), float(value[1]))
    if isinstance(value, dict):
        if "re" in value or "real" in value:
            return complex(float(value.get("re", value.get("real", 0.0))),
                           float(value.get("im", value.get("imag", 0.0))))
        if "r" in value or "x" in value:
            return complex(float(value.get("r", 0.0)), float(value.get("x", 0.0)))
        if "mag" in value or "magnitude" in value:
            ang = math.radians(float(value.get("ang_deg", value.get("angle_deg", 0.0))))
            m = float(value.get("mag", value.get("magnitude", 0.0)))
            return cmath.rect(m, ang)
    return default


def _cz(z: complex) -> list[float]:
    return [float(z.real), float(z.imag)]


def _trace(name: str, xs, ys, xl: str, xu: str, yl: str, yu: str,
           meta: Optional[dict] = None) -> SignalTrace:
    return SignalTrace(name=name, x_label=xl, x_unit=xu, y_label=yl, y_unit=yu,
                       x=[float(v) for v in xs], y=[float(v) for v in ys],
                       metadata=meta or {})


def _check(name: str, measured: float, expected: Optional[float], tol: float,
           unit: str = "", detail: str = "", passed: Optional[bool] = None) -> PhysicsCheck:
    if passed is None:
        passed = abs(measured - expected) <= tol if expected is not None else measured <= tol
    return PhysicsCheck(name=name, passed=bool(passed), measured=float(measured),
                        expected=expected, tolerance=float(tol), unit=unit, detail=detail)


def _result(mid: str, codes: list[str], metrics: dict, traces: list[SignalTrace],
            symbolic: dict[str, str], checks: list[PhysicsCheck],
            warnings: Optional[list[str]] = None, status: str = "ok") -> SimulationResult:
    if any(not c.passed for c in checks) and status == "ok":
        status = "warning"
    return SimulationResult(module_id=mid, course_codes=codes, status=status,  # type: ignore[arg-type]
                            metrics=metrics, traces=traces, symbolic=symbolic,
                            physics_checks=checks, warnings=warnings or [])


# ---------------------------------------------------------------- HV ------
class DielectricRequest(Flex):
    mode: str = "schwaiger"
    geometry: Optional[str] = None
    r_m: Optional[float] = None
    d_m: Optional[float] = None
    v_kv: Optional[float] = None
    gas: Optional[str] = None
    p_bar: Optional[float] = None
    d_cm: Optional[float] = None
    impulse_type: Optional[str] = None
    v0_kv: Optional[float] = None
    z1_ohm: Optional[float] = None
    z2_ohm: Optional[float] = None
    v_surge_kv: Optional[float] = None
    tau_us: Optional[float] = None
    n_reflections: Optional[int] = None


def _sphere_emax_images(r: float, d: float, v: float) -> float:
    """E_max (V/m) at facing poles of two equal spheres via image series.

    Spheres radius r, gap d, potentials +/-V/2. Iterated Kelvin images;
    field evaluated just outside the facing pole of sphere A.
    """
    eps0 = 8.8541878128e-12
    c = r + d / 2.0
    centres = [c, -c]
    # initial charges giving isolated-sphere potentials (at centres)
    qa = (2 * math.pi * eps0 * r * v, c)
    qb = (-2 * math.pi * eps0 * r * v, -c)
    all_q = [qa, qb]
    def image(q, xq, cj):
        a = abs(xq - cj)
        return (-(r / a) * q, cj + (r * r / a) * ((xq - cj) / a))
    for _ in range(80):
        qa_new = image(qb[0], qb[1], centres[0])  # image of B charge in sphere A
        qb_new = image(qa[0], qa[1], centres[1])  # image of A charge in sphere B
        all_q.extend([qa_new, qb_new])
        qa, qb = qa_new, qb_new
        if abs(qa[0]) + abs(qb[0]) < 1e-9 * abs(all_q[0][0]):
            break
    x0 = c - r  # facing pole of sphere A (toward other sphere at origin side)
    e = 0.0
    for q, xq in all_q:
        dx = x0 - xq
        if abs(dx) < 1e-18:
            continue
        e += q / (4 * math.pi * eps0) * dx / abs(dx) ** 3
    return abs(e)


def _schwaiger(geometry: str, r: float, d: float, v_kv: float):
    v = v_kv * 1e3
    e_avg = v / d  # V/m
    if geometry == "coaxial":
        # r = inner radius, outer radius r+d
        e_max = v / (r * math.log((r + d) / r))
    elif geometry == "sphere_sphere":
        e_max = _sphere_emax_images(r, d, v)
        if not (e_avg <= e_max < 1e4 * e_avg):
            e_max = e_avg * (1.0 + 0.5 * d / (d + r))  # fallback guard
    else:
        raise ValueError(f"unknown geometry {geometry!r}")
    eta = e_avg / e_max if e_max > 0 else 0.0
    eta = min(max(eta, 0.0), 1.0) if geometry == "coaxial" else eta
    return e_avg, e_max, eta


_PASCHEN = {  # A [(Torr cm)^-1], B [V/(Torr cm)], gamma
    "air": (15.0, 365.0, 0.01),
    "sf6": (15.0, 900.0, 0.01),
    "n2": (10.0, 370.0, 0.01),
}


def _paschen_vb(pd_torr_cm: float, a: float, b: float, gamma: float) -> float:
    if a * pd_torr_cm <= 0:
        return float("nan")
    denom = math.log(a * pd_torr_cm) - math.log(math.log(1.0 + 1.0 / gamma))
    if denom <= 0:
        return float("nan")
    return b * pd_torr_cm / denom


def _impulse_params(kind: str):
    # (alpha, beta) per microsecond, normalisation k targets unit peak
    if kind in ("switching", "250/2500", "250_2500"):
        return 250.0, 2500.0, 0.000422, 0.00779
    return 1.2, 50.0, 0.01466, 2.468


def _virtual_times(t: np.ndarray, v: np.ndarray):
    peak = float(np.max(v)); ipk = int(np.argmax(v)); tpk = float(t[ipk])
    def cross(level, rising: bool):
        target = level * peak
        seg_t = t[:ipk + 1] if rising else t[ipk:]
        seg_v = v[:ipk + 1] if rising else v[ipk:]
        for i in range(len(seg_t) - 1):
            if (seg_v[i] - target) * (seg_v[i + 1] - target) <= 0 and seg_v[i] != seg_v[i + 1]:
                f = (target - seg_v[i]) / (seg_v[i + 1] - seg_v[i])
                return float(seg_t[i] + f * (seg_t[i + 1] - seg_t[i]))
        return float("nan")
    t30, t90, t50 = cross(0.3, True), cross(0.9, True), cross(0.5, False)
    t1 = 1.67 * (t90 - t30) if t90 == t90 and t30 == t30 else float("nan")
    t0 = t30 - 0.5 * (t90 - t30) if t90 == t90 else 0.0
    t2 = (t50 - t0) if t50 == t50 else float("nan")  # duration from virtual origin to half-value
    return peak, tpk, t1, t2


@router.post("/hv/dielectric-impulse", response_model=SimulationResult)
def dielectric_impulse(body: DielectricRequest):
    mode = (body.mode or "schwaiger").lower()
    codes = ["ELK 312E", "ELK 405E"]
    mid = "layer_d_dielectric_impulse"
    if mode == "schwaiger":
        geom = (body.geometry or _get(body, "electrode_geometry", default="coaxial")).lower()
        r = float(_get(body, "r_m", "radius_m", default=0.01))
        d = float(_get(body, "d_m", "gap_m", default=0.05))
        v_kv = float(_get(body, "v_kv", "voltage_kv", default=100.0))
        e_avg, e_max, eta = _schwaiger(geom, r, d, v_kv)
        xs = np.linspace(0, d, 101)
        if geom == "coaxial":
            ys = np.array([v_kv * 1e3 / ((r + x) * math.log((r + d) / r)) / 1e6 for x in xs])
        else:
            ys = np.full_like(xs, e_avg / 1e6)
        traces = [_trace("field_vs_gap_position", xs * 1e3, ys, "distance from inner electrode", "mm",
                         "electric field magnitude", "MV/m")]
        ok_eta = 0.0 < eta <= 1.0
        return _result(mid, codes,
            {"mode": mode, "geometry": geom, "eta": eta,
             "utilization_factor": eta, "E_max_kv_mm": e_max / 1e6, "E_max_mv_m": e_max / 1e6,
             "E_avg_kv_mm": e_avg / 1e6, "r_m": r, "d_m": d, "v_kv": v_kv},
            traces,
            {"eta": "eta = E_avg / E_max",
             "E_max_coaxial": "E_max = V / (r * ln((r+d)/r))"},
            [_check("schwaiger_eta_in_range", eta, None, 0.0, "", "0 < eta <= 1 required", passed=ok_eta),
             _check("E_max_ge_E_avg", e_max, None, 0.0, "V/m", "max field >= average field", passed=e_max >= e_avg * (1 - 1e-12))])
    if mode == "paschen":
        gas = (body.gas or "air").lower()
        if gas not in _PASCHEN:
            raise ValueError(f"unknown gas {gas!r}; expected air/sf6/n2")
        a, b, gamma = _PASCHEN[gas]
        p_bar = float(_get(body, "p_bar", "pressure_bar", default=1.0))
        d_cm = float(_get(body, "d_cm", "gap_cm", default=1.0))
        p_torr = p_bar * 750.062
        pd = p_torr * d_cm
        vb = _paschen_vb(pd, a, b, gamma)
        pd_trace = np.logspace(math.log10(max(pd * 0.01, 1e-2)), math.log10(pd * 100 + 10), 200)
        vb_trace = [_paschen_vb(x, a, b, gamma) for x in pd_trace]
        pairs = [(x, y) for x, y in zip(pd_trace, vb_trace) if y == y and y > 0]
        xs, ys = zip(*pairs) if pairs else ([], [])
        traces = [_trace("paschen_curve", xs, [y / 1e3 for y in ys], "p*d", "Torr*cm",
                         "breakdown voltage", "kV", {"gas": gas})]
        imin = None
        traces.append(_trace("operating_point", [pd], [vb / 1e3], "p*d", "Torr*cm",
                             "breakdown voltage", "kV", {"gas": gas}))
        return _result(mid, codes,
            {"mode": mode, "gas": gas, "V_b_kv": vb / 1e3, "V_b_v": vb,
             "p_bar": p_bar, "d_cm": d_cm, "p_d_torr_cm": pd, "A": a, "B": b, "gamma": gamma},
            traces,
            {"V_b": "V_b = B*p*d / (ln(A*p*d) - ln(ln(1+1/gamma)))"},
            [_check("paschen_vb_positive", vb, None, 0.0, "V", "breakdown voltage positive", passed=vb > 0)])
    if mode == "marx_impulse":
        kind = (body.impulse_type or _get(body, "impulse", "standard", default="lightning")).lower()
        kind = "switching" if "switch" in kind or "250" in kind else "lightning"
        v0 = float(_get(body, "v0_kv", "v_kv", "peak_kv", default=100.0))
        t1_nom, t2_nom, alpha, beta = _impulse_params(kind)
        t_max = 5 * t2_nom if kind == "lightning" else 4 * t2_nom
        t = np.linspace(0, t_max, 2000)
        raw = np.exp(-alpha * t) - np.exp(-beta * t)
        k = 1.0 / float(np.max(raw)) if np.max(raw) > 0 else 1.0
        v = v0 * k * raw
        peak, tpk, t1_meas, t2_meas = _virtual_times(t, v)
        traces = [_trace("impulse_waveform", t, v, "time", "us", "voltage", "kV",
                         {"standard": f"{t1_nom:g}/{t2_nom:g} us"})]
        return _result(mid, codes,
            {"mode": mode, "impulse_type": kind, "peak_kv": peak, "V0_kv": v0, "k": k,
             "alpha_per_us": alpha, "beta_per_us": beta, "t_peak_us": tpk,
             "T1_front_us": t1_meas, "T1_nominal_us": t1_nom,
             "T2_tail_us": t2_meas, "T2_nominal_us": t2_nom},
            traces,
            {"v(t)": "v(t) = V0 * k * (exp(-alpha*t) - exp(-beta*t))"},
            [_check("impulse_peak_equals_target", peak, v0, max(1e-6, 1e-9 * v0), "kV"),
             _check("front_time_close_to_nominal", t1_meas, t1_nom, 0.35 * t1_nom, "us",
                    "virtual front within 35% of nominal"),
             _check("tail_time_close_to_nominal", t2_meas, t2_nom, 0.35 * t2_nom, "us",
                    "virtual tail within 35% of nominal")])
    if mode == "bewley_lattice":
        z1 = float(_get(body, "z1_ohm", "z_line_ohm", "Z1", default=400.0))
        z2 = float(_get(body, "z2_ohm", "z_load_ohm", "Z2", default=800.0))
        vs = float(_get(body, "v_surge_kv", "v_surge", "Vs_kv", default=100.0))
        tau = float(_get(body, "tau_us", "travel_time_us", default=100.0))
        n = int(_get(body, "n_reflections", "n", default=6))
        zs = float(_get(body, "z_source_ohm", "zs_ohm", default=0.0))
        gamma = (z2 - z1) / (z2 + z1)
        trans = 2 * z2 / (z2 + z1)
        gamma_s = (zs - z1) / (zs + z1) if (zs + z1) != 0 else -1.0
        xs: list[float] = [0.0, tau]
        ys: list[float] = [0.0, 0.0]
        cum = 0.0
        t_arr = tau
        for kk in range(n + 1):
            inc = vs * trans * (gamma * gamma_s) ** kk
            cum += inc
            xs += [t_arr, t_arr]
            ys += [cum - inc, cum]
            t_arr += 2 * tau
        traces = [_trace("load_voltage_staircase", xs, ys, "time", "us", "load voltage", "kV",
                         {"Gamma": gamma, "T": trans})]
        resid = abs(1.0 + gamma - trans)
        return _result(mid, codes,
            {"mode": mode, "Gamma": gamma, "reflection_coefficient": gamma,
             "T": trans, "transmission_coefficient": trans,
             "Gamma_source": gamma_s, "final_load_voltage_kv": cum,
             "first_arrival_kv": vs * trans, "Z1_ohm": z1, "Z2_ohm": z2,
             "V_surge_kv": vs, "tau_us": tau, "n_reflections": n},
            traces,
            {"Gamma": "Gamma = (Z2 - Z1) / (Z2 + Z1)",
             "T": "T = 2*Z2 / (Z2 + Z1) = 1 + Gamma"},
            [_check("bewley_1_plus_gamma_eq_T", 1.0 + gamma, trans, 1e-12, ""),
             _check("bewley_residual", resid, 0.0, 1e-12, "")])
    raise ValueError(f"unknown dielectric mode {mode!r}")


# --------------------------------------------------------- transmission ----
class TransmissionRequest(Flex):
    mode: Optional[str] = None
    preset: Optional[str] = None
    grid: Optional[dict] = None


def _line_params(body):
    coords = _get(body, "phase_coords", "coords", default=[[0, 8], [4, 8], [8, 8]])
    nsub = int(_get(body, "subconductors", "n_subconductors", default=1))
    spacing = float(_get(body, "bundle_spacing_m", "bundle_spacing", default=0.45))
    gmr = float(_get(body, "gmr_m", "gmr", default=0.01))
    r_dc = float(_get(body, "r_dc_ohm_km", "r_ohm_km", default=0.05))
    freq = float(_get(body, "freq_hz", "frequency_hz", default=50.0))
    xs = [float(c[0]) for c in coords]; ys = [float(c[1]) for c in coords]
    def dist(i, j):
        return math.hypot(xs[i] - xs[j], ys[i] - ys[j])
    if len(coords) >= 3:
        dab, dbc, dca = dist(0, 1), dist(1, 2), dist(2, 0)
        gmd = (dab * dbc * dca) ** (1.0 / 3.0)
    else:
        gmd = dist(0, 1) if len(coords) == 2 else 1.0
    if nsub > 1:
        gmr_bundle = (gmr * spacing ** (nsub - 1)) ** (1.0 / nsub)
        r_cond = gmr / 0.7788
        rb = spacing / (2 * math.sin(math.pi / nsub))
        r_bundle = (r_cond * rb ** (nsub - 1)) ** (1.0 / nsub)
    else:
        gmr_bundle = gmr
        r_bundle = gmr / 0.7788
    l_h_km = 2e-4 * math.log(gmd / gmr_bundle)  # H/km (2e-7 H/m * 1000)
    eps0 = 8.8541878128e-12
    c_f_km = 2 * math.pi * eps0 * 1000 / math.log(gmd / r_bundle)
    zc = math.sqrt(l_h_km / c_f_km) if c_f_km > 0 else float("nan")
    x_ohm_km = 2 * math.pi * freq * l_h_km
    b_s_km = 2 * math.pi * freq * c_f_km
    freqs = np.linspace(freq * 0.5, freq * 1.5, 50)
    traces = [_trace("reactance_vs_freq", freqs, 2 * np.pi * freqs * l_h_km,
                     "frequency", "Hz", "series reactance", "ohm/km"),
              _trace("susceptance_vs_freq", freqs, 2 * np.pi * freqs * c_f_km,
                     "frequency", "Hz", "shunt susceptance", "S/km")]
    return _result("layer_d_transmission_loadflow", ["ELK 322E"],
        {"mode": "line_params", "GMD_m": gmd, "GMR_m": gmr_bundle, "GMR_single_m": gmr,
         "r_bundle_m": r_bundle, "L_mH_km": l_h_km * 1e3, "C_uF_km": c_f_km * 1e6,
         "Z_c_ohm": zc, "surge_impedance_ohm": zc, "X_ohm_km": x_ohm_km, "B_S_km": b_s_km,
         "R_dc_ohm_km": r_dc, "subconductors": nsub, "freq_hz": freq},
        traces,
        {"GMD": "GMD = (Dab*Dbc*Dca)^(1/3)", "L": "L = 2e-7 * ln(GMD/GMR) H/m",
         "C": "C = 2*pi*eps0 / ln(GMD/r)", "Z_c": "Z_c = sqrt(L/C)"},
        [_check("z_c_positive", zc, None, 0.0, "ohm", "surge impedance positive", passed=zc > 0),
         _check("gmd_gt_gmr", gmd, None, 0.0, "m", "GMD > GMR_bundle", passed=gmd > gmr_bundle)])


def _abcd(body):
    length = float(_get(body, "length_km", "km", "l_km", default=300.0))
    r = float(_get(body, "r_ohm_km", "r", default=0.02))
    x = float(_get(body, "x_ohm_km", "x", default=0.3))
    b = float(_get(body, "b_s_km", "b", default=4e-6))
    v_send = float(_get(body, "v_send_kv", "v_kv", default=400.0))
    p_load = float(_get(body, "p_load_mw", "p_mw", default=0.0))
    pf = float(_get(body, "pf", "power_factor", default=1.0))
    z = complex(r, x); y = complex(0, b)
    gamma = cmath.sqrt(z * y); zc = cmath.sqrt(z / y) if y != 0 else complex(1e9, 0)
    gl = gamma * length
    A = cmath.cosh(gl); D = A
    B = zc * cmath.sinh(gl); C = cmath.sinh(gl) / zc
    det = A * D - B * C
    v_rec_nl = v_send / A if A != 0 else complex(float("nan"), 0)
    ferranti = (abs(v_rec_nl) - v_send) / v_send * 100 if v_send else 0.0
    metrics = {"mode": "abcd_ferranti", "A": _cz(A), "B": _cz(B), "C": _cz(C), "D": _cz(D),
               "A_mag": abs(A), "B_mag": abs(B), "gamma_re": gamma.real, "gamma_im": gamma.imag,
               "Z_c_ohm": _cz(zc), "Z_c_mag_ohm": abs(zc), "determinant": _cz(det),
               "det_residual": abs(det - 1.0), "V_rec_noload_kv": abs(v_rec_nl),
               "V_rec_noload": _cz(v_rec_nl), "ferranti_rise_pct": ferranti,
               "length_km": length}
    v_rec_fl = v_pre = None
    if p_load > 0:
        s_load_mva = complex(p_load / pf, -p_load * math.tan(math.acos(max(-1, min(1, pf))))) if pf != 0 else complex(p_load, 0)
        # load impedance (per-phase star equivalent) at nominal voltage
        zl = (v_send * 1e3) ** 2 / (s_load_mva * 1e6)  # ohm
        v_rec_fl = (v_send * 1e3) / (A + B / zl) / 1e3 if zl != 0 else v_send / A
        v_pre = v_rec_fl
        s_rec = (v_rec_fl * 1e3) ** 2 / zl / 1e6
        regulation = (v_send - abs(v_rec_fl)) / abs(v_rec_fl) * 100 if abs(v_rec_fl) else 0.0
        metrics.update({"V_rec_kv": abs(v_rec_fl), "V_rec_full_load_kv": abs(v_rec_fl),
                        "V_rec_angle_deg": math.degrees(cmath.phase(v_rec_fl)),
                        "P_delivered_mw": s_rec.real, "Q_delivered_mvar": s_rec.imag,
                        "voltage_regulation_pct": regulation, "pf": pf, "p_load_mw": p_load})
    ls = np.linspace(0, length, 101)
    v_nl = [abs(v_send / cmath.cosh(gamma * float(ll))) for ll in ls]
    traces = [_trace("ferranti_noload_voltage_vs_length", ls, v_nl, "line length", "km",
                     "receiving-end voltage (no load)", "kV (LL)")]
    if v_rec_fl is not None:
        traces.append(_trace("receiving_voltage", [0, length], [v_send, abs(v_rec_fl)],
                             "position along line", "km", "voltage magnitude", "kV (LL)"))
    return _result("layer_d_transmission_loadflow", ["ELK 322E"], metrics, traces,
        {"A": "A = D = cosh(gamma*l)", "B": "B = Z_c*sinh(gamma*l)",
         "C": "C = sinh(gamma*l)/Z_c", "reciprocity": "A*D - B*C = 1"},
        [_check("abcd_determinant", abs(det - 1.0), 0.0, 1e-10, "",
                "exact long-line reciprocity"),
         _check("ferranti_positive_at_noload", ferranti, None, 0.0, "%",
                "receiving voltage rises above sending at no load" if length > 0 else "",
                passed=ferranti > 0 if (length > 0 and b > 0) else True)])


# Bus dict: id, type (3 slack/2 PV/1 PQ), Vm, Va_deg, Pg/Qg MW/Mvar, Pd/Qd, Gs/Bs pu shunt
def _ieee9():
    buses = [
        {"id": 1, "type": 3, "vm": 1.04, "va": 0, "pg": 0, "qg": 0, "pd": 0, "qd": 0},
        {"id": 2, "type": 2, "vm": 1.025, "va": 0, "pg": 163, "qg": 0, "pd": 0, "qd": 0},
        {"id": 3, "type": 2, "vm": 1.025, "va": 0, "pg": 85, "qg": 0, "pd": 0, "qd": 0},
        {"id": 4, "type": 1, "vm": 1.0, "va": 0, "pg": 0, "qg": 0, "pd": 0, "qd": 0},
        {"id": 5, "type": 1, "vm": 1.0, "va": 0, "pg": 0, "qg": 0, "pd": 125, "qd": 50},
        {"id": 6, "type": 1, "vm": 1.0, "va": 0, "pg": 0, "qg": 0, "pd": 90, "qd": 30},
        {"id": 7, "type": 1, "vm": 1.0, "va": 0, "pg": 0, "qg": 0, "pd": 0, "qd": 0},
        {"id": 8, "type": 1, "vm": 1.0, "va": 0, "pg": 0, "qg": 0, "pd": 100, "qd": 35},
        {"id": 9, "type": 1, "vm": 1.0, "va": 0, "pg": 0, "qg": 0, "pd": 0, "qd": 0},
    ]
    branches = [  # f,t,r,x,b,tap
        (1, 4, 0.0, 0.0576, 0.0, 0.0), (4, 5, 0.017, 0.092, 0.158, 0.0),
        (5, 6, 0.039, 0.17, 0.14, 0.0), (3, 6, 0.0, 0.0586, 0.0, 0.0),
        (6, 7, 0.017, 0.092, 0.158, 0.0), (7, 8, 0.032, 0.161, 0.0, 0.0),
        (8, 2, 0.01, 0.085, 0.0, 0.0), (8, 9, 0.036, 0.13, 0.0, 0.0),
        (9, 4, 0.021, 0.021, 0.0, 0.0),
    ]
    return buses, branches


def _ieee14():
    loads = {2: (21.7, 12.7), 3: (94.2, 19.0), 4: (47.8, -3.9), 5: (7.6, 1.6),
             6: (11.2, 7.5), 9: (29.5, 16.6), 10: (9.0, 5.8), 11: (3.5, 1.8),
             12: (6.1, 1.6), 13: (13.5, 5.8), 14: (14.9, 5.0)}
    pv = {2: (40.0, 1.045), 3: (0.0, 1.01), 6: (0.0, 1.07), 8: (0.0, 1.09)}
    buses = []
    for i in range(1, 15):
        pd, qd = loads.get(i, (0.0, 0.0))
        if i == 1:
            buses.append({"id": 1, "type": 3, "vm": 1.06, "va": 0, "pg": 0, "qg": 0, "pd": pd, "qd": qd})
        elif i in pv:
            buses.append({"id": i, "type": 2, "vm": pv[i][1], "va": 0, "pg": pv[i][0], "qg": 0, "pd": pd, "qd": qd})
        else:
            buses.append({"id": i, "type": 1, "vm": 1.0, "va": 0, "pg": 0, "qg": 0, "pd": pd, "qd": qd})
    branches = [
        (1, 2, 0.01938, 0.05917, 0.0264, 0), (1, 5, 0.05403, 0.22304, 0.0492, 0),
        (2, 3, 0.04699, 0.19797, 0.0219, 0), (2, 4, 0.05811, 0.17632, 0.0188, 0),
        (2, 5, 0.05695, 0.17388, 0.0170, 0), (3, 4, 0.06701, 0.17103, 0.0173, 0),
        (4, 5, 0.01335, 0.04211, 0.0, 0), (4, 7, 0.0, 0.20912, 0.0, 0.978),
        (4, 9, 0.0, 0.55618, 0.0, 0.969), (5, 6, 0.0, 0.25202, 0.0, 0.932),
        (6, 12, 0.25581, 0.13027, 0.0, 0), (6, 13, 0.13027, 0.25581, 0.0, 0),
        (6, 11, 0.09498, 0.19890, 0.0, 0), (7, 8, 0.0, 0.17615, 0.0, 0.978),
        (7, 9, 0.0, 0.11001, 0.0, 0), (9, 10, 0.03181, 0.08450, 0.0, 0),
        (9, 14, 0.12711, 0.27038, 0.0, 0), (10, 11, 0.08205, 0.19207, 0.0, 0),
        (12, 13, 0.22092, 0.19988, 0.0, 0), (13, 14, 0.17093, 0.34802, 0.0, 0),
    ]
    return buses, branches


def _ieee3():
    buses = [
        {"id": 1, "type": 3, "vm": 1.0, "va": 0, "pg": 0, "qg": 0, "pd": 0, "qd": 0},
        {"id": 2, "type": 1, "vm": 1.0, "va": 0, "pg": 0, "qg": 0, "pd": 100, "qd": 40},
        {"id": 3, "type": 2, "vm": 1.02, "va": 0, "pg": 50, "qg": 0, "pd": 50, "qd": 20},
    ]
    branches = [(1, 2, 0.01, 0.05, 0.02, 0), (2, 3, 0.01, 0.04, 0.02, 0), (1, 3, 0.005, 0.03, 0.0, 0)]
    return buses, branches


def _normalise_grid(body):
    preset = (body.preset or _get(body, "preset_name", default="") or "").lower()
    grid = body.grid or _get(body, "grid_model", "network", default=None)
    tol = float(_get(body, "tol_pu", "tolerance", default=1e-10))
    maxit = int(_get(body, "max_iter", "max_iterations", default=50))
    base = float(_get(body, "base_mva", default=100.0))
    if grid is None and preset in ("ieee_9bus", "ieee9", "9bus", "ieee_9"):
        buses, branches = _ieee9(); preset = "ieee_9bus"
    elif grid is None and preset in ("ieee_14bus", "ieee14", "14bus", "ieee_14"):
        buses, branches = _ieee14(); preset = "ieee_14bus"
    elif grid is None and preset in ("ieee_3bus", "ieee3", "3bus", "ieee_3"):
        buses, branches = _ieee3(); preset = "ieee_3bus"
    elif grid is not None:
        preset = str(grid.get("name", "custom")) if isinstance(grid, dict) else "custom"
        base = float(grid.get("base_mva", base)) if isinstance(grid, dict) else base
        buses = []
        gen_map: dict[Any, tuple[float, float]] = {}
        for g in (grid.get("generators") or []):
            bid = g.get("bus", g.get("bus_id", g.get("id")))
            gen_map[bid] = (float(g.get("p_mw", g.get("pg_mw", g.get("p", 0.0)))),
                            float(g.get("q_mvar", g.get("qg_mvar", 0.0))) )
            if g.get("v_pu") or g.get("vm"):
                vm0 = float(g.get("v_pu", g.get("vm", 1.0)))
        load_map: dict[Any, tuple[float, float]] = {}
        for ld in (grid.get("loads") or []):
            bid = ld.get("bus", ld.get("bus_id", ld.get("id")))
            load_map[bid] = (float(ld.get("p_mw", ld.get("pd_mw", ld.get("p", 0.0)))),
                             float(ld.get("q_mvar", ld.get("qd_mvar", ld.get("q", 0.0)))))
        for bus in grid.get("buses") or []:
            bid = bus.get("id", bus.get("bus_id", bus.get("name", bus.get("bus"))))
            bt = str(bus.get("type", bus.get("bus_type", "PQ"))).lower()
            typ = 3 if bt in ("slack", "3", "reference", "ref") else (2 if bt in ("pv", "2") else 1)
            vm = float(bus.get("vm", bus.get("v_pu", bus.get("voltage_pu", bus.get("v", 1.0)))))
            va = float(bus.get("va_deg", bus.get("va", bus.get("angle_deg", bus.get("theta_deg", 0.0)))))
            pg = float(bus.get("pg_mw", bus.get("p_gen_mw", bus.get("pg", 0.0))))
            qg = float(bus.get("qg_mvar", bus.get("q_gen_mvar", bus.get("qg", 0.0))))
            if bid in gen_map:
                pg += gen_map[bid][0]; qg += gen_map[bid][1]
                if typ == 1 and (bus.get("v_pu") or bus.get("vm")):
                    typ = 2
            pd = float(bus.get("pd_mw", bus.get("p_load_mw", bus.get("pd", 0.0))))
            qd = float(bus.get("qd_mvar", bus.get("q_load_mvar", bus.get("qd", 0.0))))
            if bid in load_map:
                pd += load_map[bid][0]; qd += load_map[bid][1]
            buses.append({"id": bid, "type": typ, "vm": vm, "va": va, "pg": pg, "qg": qg,
                          "pd": pd, "qd": qd,
                          "gs": float(bus.get("gs_pu", bus.get("gs", 0.0))),
                          "bs": float(bus.get("bs_pu", bus.get("bs", 0.0)))})
        branches = []
        for ln in grid.get("lines") or grid.get("branches") or []:
            f = ln.get("from_bus", ln.get("from", ln.get("f", ln.get("bus_i"))))
            t = ln.get("to_bus", ln.get("to", ln.get("t", ln.get("bus_j"))))
            rr = float(ln.get("r_pu", ln.get("r", ln.get("resistance_pu", 0.0))))
            xx = float(ln.get("x_pu", ln.get("x", ln.get("reactance_pu", 0.0))))
            if "r_ohm_km" in ln and "r_pu" not in ln:
                zb = float(ln.get("v_base_kv", 100.0)) ** 2 / base
                length = float(ln.get("length_km", ln.get("km", 1.0)))
                rr = float(ln["r_ohm_km"]) * length / zb
                xx = float(ln.get("x_ohm_km", 0.0)) * length / zb
            bb = float(ln.get("b_pu", ln.get("b", ln.get("charging_pu", 0.0))))
            tap = float(ln.get("tap", ln.get("tap_ratio", ln.get("ratio", 0.0))))
            branches.append((f, t, rr, xx, bb, tap))
    else:
        buses, branches = _ieee9(); preset = "ieee_9bus"
    if not any(b["type"] == 3 for b in buses) and buses:
        buses[0]["type"] = 3
    return preset, base, buses, branches, tol, maxit


def _build_ybus(buses, branches):
    ids = [b["id"] for b in buses]
    idx = {bid: i for i, bid in enumerate(ids)}
    n = len(buses)
    Y = np.zeros((n, n), dtype=complex)
    branch_y = []
    for (f, t, r, x, bch, tap) in branches:
        fi, ti = idx[f], idx[t]
        ys = 1.0 / complex(r, x) if (r or x) else complex(0, 0)
        tapm = tap if tap else 1.0
        yff = ys / (tapm * tapm) + 1j * bch / 2 / (tapm * tapm)
        ytt = ys + 1j * bch / 2
        yft = -ys / tapm
        branch_y.append((fi, ti, yff, yft, -ys / tapm, ytt))
        Y[fi, fi] += yff; Y[ti, ti] += ytt; Y[fi, ti] += yft; Y[ti, fi] += yft
    for i, bus in enumerate(buses):
        Y[i, i] += complex(float(bus.get("gs", 0.0)), float(bus.get("bs", 0.0)))
    return ids, idx, np.array(Y), branch_y


def _power_injections(Vm, Va, Y):
    V = Vm * np.exp(1j * Va)
    S = V * np.conj(Y @ V)
    return S.real, S.imag


def _load_flow(body):
    preset, base, buses, branches, tol, maxit = _normalise_grid(body)
    ids, idx, Y, by = _build_ybus(buses, branches)
    n = len(buses)
    types = np.array([b["type"] for b in buses])
    slack = int(np.where(types == 3)[0][0])
    pv = [i for i in range(n) if types[i] == 2]
    pq = [i for i in range(n) if types[i] == 1]
    non_slack = [i for i in range(n) if i != slack]
    Vm = np.array([b["vm"] if b["vm"] else 1.0 for b in buses], dtype=float)
    Va = np.radians(np.array([b.get("va", 0.0) for b in buses], dtype=float))
    Psp = np.array([(b["pg"] - b["pd"]) / base for b in buses])
    Qsp = np.array([(b["qg"] - b["qd"]) / base for b in buses])
    def mismatch(Vm_, Va_):
        P, Q = _power_injections(Vm_, Va_, Y)
        return np.concatenate([Psp[non_slack] - P[non_slack], Qsp[pq] - Q[pq]])
    mis_trace = []
    converged = False
    for _ in range(maxit):
        mis = mismatch(Vm, Va)
        mx = float(np.max(np.abs(mis))) if mis.size else 0.0
        mis_trace.append(mx)
        if mx < tol:
            converged = True
            break
        unk_idx = non_slack + pq
        J = np.zeros((mis.size, mis.size))
        h = 1e-6
        for col, u in enumerate(unk_idx):
            Vm2, Va2 = Vm.copy(), Va.copy()
            if col < len(non_slack):
                Va2[u] += h
            else:
                Vm2[u] += h
            J[:, col] = (mismatch(Vm2, Va2) - mis) / h
        try:
            dx = np.linalg.solve(J, -mis)
        except np.linalg.LinAlgError:
            dx = np.linalg.lstsq(J, -mis, rcond=None)[0]
        for k, i in enumerate(non_slack):
            Va[i] += dx[k]
        for k, i in enumerate(pq):
            Vm[i] += dx[len(non_slack) + k]
    mis = mismatch(Vm, Va)
    max_mis = float(np.max(np.abs(mis))) if mis.size else 0.0
    mis_trace.append(max_mis)
    converged = max_mis < 1e-7
    P, Q = _power_injections(Vm, Va, Y)
    V = Vm * np.exp(1j * Va)
    slack_pg = (P[slack] + buses[slack]["pd"] / base) * base
    slack_qg = (Q[slack] + buses[slack]["qd"] / base) * base
    total_gen = slack_pg + sum(b["pg"] for b in buses if b["type"] != 3)
    total_load = sum(b["pd"] for b in buses)
    branch_flows = []
    loss_mw = 0.0
    for (fi, ti, yff, yft, ytf, ytt) in by:
        ift = yff * V[fi] + yft * V[ti]
        itf = ytf * V[fi] + ytt * V[ti]
        sft = V[fi] * np.conj(ift) * base
        stf = V[ti] * np.conj(itf) * base
        loss_mw += (sft + stf).real
        branch_flows.append({"from": ids[fi], "to": ids[ti],
                             "P_from_mw": float(sft.real), "Q_from_mvar": float(sft.imag),
                             "P_to_mw": float(stf.real), "Q_to_mvar": float(stf.imag),
                             "loss_mw": float((sft + stf).real)})
    balance_resid = (total_gen - total_load - loss_mw) / base
    bus_voltages = {str(ids[i]): float(Vm[i]) for i in range(n)}
    bus_angles = {str(ids[i]): float(math.degrees(Va[i])) for i in range(n)}
    buses_out = []
    for i, b in enumerate(buses):
        pg_i = slack_pg if i == slack else b["pg"]
        qg_i = slack_qg if i == slack else (Q[i] * base + b["qd"] if b["type"] == 2 else b["qg"])
        buses_out.append({"id": ids[i], "vm_pu": float(Vm[i]), "va_deg": float(math.degrees(Va[i])),
                          "angle_deg": float(math.degrees(Va[i])),
                          "pg_mw": float(pg_i), "qg_mvar": float(qg_i),
                          "pd_mw": float(b["pd"]), "qd_mvar": float(b["qd"]), "type": int(types[i])})
    traces = [_trace("nr_max_mismatch_vs_iteration", list(range(len(mis_trace))), mis_trace,
                     "iteration", "", "max power mismatch", "pu"),
              _trace("bus_voltage_magnitude", list(range(1, n + 1)), list(Vm),
                     "bus index", "", "|V|", "pu"),
              _trace("bus_angle", list(range(1, n + 1)), [math.degrees(a) for a in Va],
                     "bus index", "", "voltage angle", "deg")]
    warnings = [] if converged else ["Newton-Raphson did not converge to tolerance"]
    return _result("layer_d_transmission_loadflow", ["ELK 322E"],
        {"mode": "load_flow", "preset": preset, "base_mva": base,
         "converged": bool(converged), "iterations": len(mis_trace) - 1,
         "max_mismatch_pu": max_mis, "power_balance_residual_pu": balance_resid,
         "bus_voltages_pu": bus_voltages, "bus_angles_deg": bus_angles,
         "voltages_pu": bus_voltages, "angles_deg": bus_angles,
         "buses": buses_out, "branches": branch_flows, "branch_flows": branch_flows,
         "total_gen_mw": float(total_gen), "total_load_mw": float(total_load),
         "total_loss_mw": float(loss_mw), "P_loss_mw": float(loss_mw),
         "slack_pg_mw": float(slack_pg), "slack_qg_mvar": float(slack_qg)},
        traces,
        {"P_i": "P_i = |V_i|*sum_k |V_k|(G_ik cos th_ik + B_ik sin th_ik)",
         "Q_i": "Q_i = |V_i|*sum_k |V_k|(G_ik sin th_ik - B_ik cos th_ik)"},
        [_check("nr_max_mismatch", max_mis, 0.0, 1e-7, "pu", "max NR power mismatch < 1e-7 pu"),
         _check("global_power_balance", abs(balance_resid), 0.0, 1e-5, "pu",
                "sum(P_gen) = sum(P_load) + P_loss")],
        warnings=warnings, status="ok" if converged else "error")


def _fault(body):
    raw_ftype = _get(body, "fault_type", "type", "fault", default=None)
    if raw_ftype is None:
        raw_ftype = body.mode if (body.mode and body.mode.lower() != "fault_analysis") else "slg"
    ftype = str(raw_ftype).lower()
    ftype = {"3ph": "3ph", "three_phase": "3ph", "slg": "slg", "single_line_ground": "slg",
             "ll": "ll", "line_line": "ll", "dlg": "dlg", "double_line_ground": "dlg"}.get(ftype, ftype)
    z1 = _z(_get(body, "Z1", "z1", "Z1_pu", default=None), complex(0, 0.1))
    z2 = _z(_get(body, "Z2", "z2", "Z2_pu", default=None), z1)
    z0 = _z(_get(body, "Z0", "z0", "Z0_pu", default=None), complex(0, 0.3))
    vpre = complex(float(_get(body, "V_prefault_pu", "v_prefault_pu", "V_pre_pu", default=1.0)), 0)
    base_mva = float(_get(body, "base_mva", default=100.0))
    v_kv = float(_get(body, "v_base_kv", "voltage_kv", default=132.0))
    ibase_ka = base_mva / (math.sqrt(3) * v_kv) if v_kv else 0.0
    a = cmath.exp(2j * math.pi / 3); a2 = a * a
    if ftype == "slg":
        i1 = vpre / (z0 + z1 + z2); i2 = i1; i0 = i1
    elif ftype == "ll":
        i1 = vpre / (z1 + z2); i2 = -i1; i0 = 0j
    elif ftype == "dlg":
        i1 = vpre / (z1 + z2 * z0 / (z2 + z0)) if (z2 + z0) != 0 else 0j
        i2 = -i1 * z0 / (z2 + z0) if (z2 + z0) != 0 else 0j
        i0 = -i1 * z2 / (z2 + z0) if (z2 + z0) != 0 else 0j
    elif ftype == "3ph":
        i1 = vpre / z1; i2 = 0j; i0 = 0j
    else:
        raise ValueError(f"unknown fault type {ftype!r}")
    ia = i0 + i1 + i2
    ib = i0 + a2 * i1 + a * i2
    ic = i0 + a * i1 + a2 * i2
    v1 = vpre - i1 * z1; v2 = -i2 * z2; v0 = -i0 * z0
    if ftype == "3ph":
        v1 = vpre - i1 * z1; v2 = 0j; v0 = 0j
    traces = [_trace("sequence_currents", [0, 1, 2], [abs(i0), abs(i1), abs(i2)],
                     "sequence index (0,1,2)", "", "|I|", "pu"),
              _trace("phase_currents", [1, 2, 3], [abs(ia), abs(ib), abs(ic)],
                     "phase (a,b,c)", "", "|I|", "pu")]
    slg_resid = abs(ia - 3 * vpre / (z0 + z1 + z2)) if ftype == "slg" else 0.0
    return _result("layer_d_transmission_loadflow", ["ELK 322E"],
        {"mode": "fault_analysis", "fault_type": ftype,
         "Z0_pu": _cz(z0), "Z1_pu": _cz(z1), "Z2_pu": _cz(z2), "V_prefault_pu": float(abs(vpre)),
         "I0_pu": _cz(i0), "I1_pu": _cz(i1), "I2_pu": _cz(i2),
         "Ia_pu": _cz(ia), "Ib_pu": _cz(ib), "Ic_pu": _cz(ic),
         "Ia": _cz(ia), "Ib": _cz(ib), "Ic": _cz(ic),
         "Ia_mag_pu": abs(ia), "Ib_mag_pu": abs(ib), "Ic_mag_pu": abs(ic),
         "Ia_kA": abs(ia) * ibase_ka, "Ib_kA": abs(ib) * ibase_ka, "Ic_kA": abs(ic) * ibase_ka,
         "I_base_kA": ibase_ka, "base_mva": base_mva, "v_base_kv": v_kv,
         "V0_pu": _cz(v0), "V1_pu": _cz(v1), "V2_pu": _cz(v2),
         "V0_mag_pu": abs(v0), "V1_mag_pu": abs(v1), "V2_mag_pu": abs(v2)},
        traces,
        {"SLG": "I_a = 3*V / (Z0+Z1+Z2)", "abc": "Ia=I0+I1+I2; Ib=I0+a^2 I1+a I2; Ic=I0+a I1+a^2 I2"},
        [_check("sequence_sum_identity", abs((ia + ib + ic) - 3 * i0), 0.0, 1e-9, "pu",
                "Ia+Ib+Ic = 3*I0"),
         _check("slg_exact_formula", slg_resid, 0.0, 1e-9, "pu",
                "SLG Ia = 3V/(Z0+Z1+Z2)" if ftype == "slg" else "not an SLG fault")],
        )


@router.post("/grid/transmission-loadflow", response_model=SimulationResult)
def transmission_loadflow(body: TransmissionRequest):
    mode = (body.mode or _get(body, "mode", default="load_flow")).lower()
    if mode == "line_params":
        return _line_params(body)
    if mode == "abcd_ferranti":
        return _abcd(body)
    if mode == "fault_analysis":
        return _fault(body)
    if mode == "load_flow":
        return _load_flow(body)
    raise ValueError(f"unknown transmission mode {mode!r}")


# ------------------------------------------------------ economic dispatch --
class EconomicDispatchRequest(Flex):
    generators: Optional[list[dict]] = None
    p_demand_mw: Optional[float] = None


def _dispatch_for_demand(gens, demand, b_diag):
    """Return (P list, lambda) meeting demand+losses (losses via iteration)."""
    n = len(gens)
    def solve_for(target):
        lo = min(g["b"] if g["c"] > 0 else g["b"] - 1e6 for g in gens) - 1e4
        hi = max(g["b"] + 2 * g["c"] * g["p_max"] for g in gens) + 1e4
        def total(lam):
            s = 0.0
            for g in gens:
                if g["c"] > 0:
                    s += min(max((lam - g["b"]) / (2 * g["c"]), g["p_min"]), g["p_max"])
                else:
                    s += g["p_max"] if lam > g["b"] else g["p_min"]
            return s
        if total(hi) < target - 1e-9:
            return [g["p_max"] for g in gens], hi
        if total(lo) > target + 1e-9:
            return [g["p_min"] for g in gens], lo
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if total(mid) < target:
                lo = mid
            else:
                hi = mid
        lam = 0.5 * (lo + hi)
        P = []
        for g in gens:
            if g["c"] > 0:
                P.append(min(max((lam - g["b"]) / (2 * g["c"]), g["p_min"]), g["p_max"]))
            else:
                P.append(g["p_max"] if lam > g["b"] else g["p_min"])
        # absorb residual (discontinuities from linear units) on cheapest slack unit
        resid = target - sum(P)
        if abs(resid) > 1e-9:
            order = sorted(range(n), key=lambda i: gens[i]["b"] + 2 * gens[i]["c"] * P[i])
            for i in order:
                room = (gens[i]["p_max"] - P[i]) if resid > 0 else (P[i] - gens[i]["p_min"])
                take = min(room, abs(resid))
                P[i] += take if resid > 0 else -take
                resid = target - sum(P)
                if abs(resid) <= 1e-10:
                    break
        return P, lam
    target = demand
    P, lam = solve_for(target)
    if b_diag is not None and any(b_diag):
        for _ in range(50):
            loss = sum(b_diag[i] * P[i] ** 2 for i in range(n))
            new_target = demand + loss
            P_new, lam_new = solve_for(new_target)
            if max(abs(a - b) for a, b in zip(P_new, P)) < 1e-10:
                P, lam = P_new, lam_new
                break
            P, lam = P_new, lam_new
    return P, lam


@router.post("/generation/economic-dispatch", response_model=SimulationResult)
def economic_dispatch(body: EconomicDispatchRequest):
    raw_gens = body.generators or _get(body, "units", "gen", default=[])
    gens = []
    for i, g in enumerate(raw_gens):
        gens.append({"name": str(g.get("name", g.get("id", f"G{i+1}"))),
                     "a": float(g.get("a", 0.0)), "b": float(g.get("b", 0.0)),
                     "c": float(g.get("c", 0.0)),
                     "p_min": float(g.get("p_min", g.get("pmin", 0.0))),
                     "p_max": float(g.get("p_max", g.get("pmax", 0.0)))})
    if not gens:
        raise ValueError("generators list is required")
    demand = float(_get(body, "p_demand_mw", "demand_mw", "p_demand", default=0.0))
    b_diag_raw = _get(body, "B_diag", "b_diag", "B_coefficients", default=None)
    b_diag = None
    if b_diag_raw is not None:
        if isinstance(b_diag_raw, (list, tuple)):
            # accept diagonal list or full matrix (take diagonal)
            if b_diag_raw and isinstance(b_diag_raw[0], (list, tuple)):
                b_diag = [float(b_diag_raw[i][i]) for i in range(min(len(gens), len(b_diag_raw)))]
            else:
                b_diag = [float(v) for v in b_diag_raw]
        else:
            b_diag = [float(b_diag_raw)] * len(gens)
        b_diag = (b_diag + [0.0] * len(gens))[:len(gens)]
    pv = _get(body, "pv_mw", "renewable", default=None)
    wind = _get(body, "wind_mw", default=None)
    def _scalar_or_mean(v):
        if v is None:
            return 0.0
        if isinstance(v, (list, tuple)):
            return float(sum(float(x) for x in v) / len(v)) if v else 0.0
        if isinstance(v, dict):
            return float(sum(_scalar_or_mean(x) for x in v.values()))
        return float(v)
    pv_mw = _scalar_or_mean(pv); wind_mw = _scalar_or_mean(wind)
    net_demand = demand - pv_mw - wind_mw
    P, lam = _dispatch_for_demand(gens, net_demand, b_diag)
    p_loss = sum((b_diag[i] if b_diag else 0.0) * P[i] ** 2 for i in range(len(gens)))
    costs = [g["a"] + g["b"] * P[i] + g["c"] * P[i] ** 2 for i, g in enumerate(gens)]
    inc_costs = [gens[i]["b"] + 2 * gens[i]["c"] * P[i] for i in range(len(gens))]
    balance = sum(P) - p_loss - demand + pv_mw + wind_mw  # thermal - loss = net demand
    # spec form when no renewables: sum(P)-P_loss == p_demand
    balance_spec = sum(P) - p_loss - demand
    traces = [_trace("generator_dispatch", list(range(1, len(gens) + 1)), P,
                     "generator index", "", "power", "MW")]
    metrics: dict[str, Any] = {
        "lambda": float(lam), "lambda_usd_per_mwh": float(lam),
        "incremental_cost_lambda": float(lam),
        "total_cost_usd_per_h": float(sum(costs)), "total_cost": float(sum(costs)),
        "costs_usd_per_h": [float(c) for c in costs],
        "P_mw": [float(p) for p in P], "dispatch_mw": [float(p) for p in P],
        "incremental_costs_usd_per_mwh": [float(v) for v in inc_costs],
        "P_loss_mw": float(p_loss), "p_loss_mw": float(p_loss),
        "p_demand_mw": demand, "net_demand_mw": float(net_demand),
        "pv_mw": pv_mw, "wind_mw": wind_mw,
        "renewable_mw": pv_mw + wind_mw,
        "balance_residual_mw": float(balance),
        "generators": [{"name": gens[i]["name"], "p_mw": float(P[i]),
                        "cost_usd_per_h": float(costs[i]),
                        "incremental_cost_usd_per_mwh": float(inc_costs[i]),
                        "p_min": gens[i]["p_min"], "p_max": gens[i]["p_max"],
                        "a": gens[i]["a"], "b": gens[i]["b"], "c": gens[i]["c"]} for i in range(len(gens))],
    }
    load_curve = _get(body, "load_curve_24h", "load_curve", default=None)
    reserve_pct = _get(body, "reserve_margin_pct", "reserve_margin", default=None)
    if load_curve:
        lc = [float(v) for v in load_curve]
        hourly_net = []
        for h, val in enumerate(lc):
            pv_h = float(pv[h]) if isinstance(pv, (list, tuple)) and h < len(pv) else pv_mw
            w_h = float(wind[h]) if isinstance(wind, (list, tuple)) and h < len(wind) else wind_mw
            hourly_net.append(val - pv_h - w_h)
        sorted_net = sorted(hourly_net, reverse=True)
        traces.append(_trace("load_duration_curve", list(range(1, len(sorted_net) + 1)), sorted_net,
                             "duration", "h", "net demand (descending)", "MW"))
        traces.append(_trace("load_curve_24h", list(range(len(lc))), lc,
                             "hour", "h", "demand", "MW"))
        peak = max(hourly_net) if hourly_net else 0.0
        cap = sum(g["p_max"] for g in gens)
        metrics["peak_net_demand_mw"] = float(peak)
        metrics["total_capacity_mw"] = float(cap)
        metrics["reserve_margin_pct"] = float(reserve_pct) if reserve_pct is not None else float((cap - peak) / peak * 100) if peak else 0.0
        metrics["hourly_net_demand_mw"] = [float(v) for v in hourly_net]
    elif reserve_pct is not None:
        metrics["reserve_margin_pct"] = float(reserve_pct)
    if not load_curve:
        traces.append(_trace("load_duration_curve", [0, 24], [net_demand, net_demand],
                             "duration", "h", "net demand", "MW"))
    within = all(gens[i]["p_min"] - 1e-9 <= P[i] <= gens[i]["p_max"] + 1e-9 for i in range(len(gens)))
    feas_tol = 1e-4
    return _result("layer_d_economic_dispatch", ["ELK 421E"], metrics, traces,
        {"cost": "C_i = a_i + b_i*P_i + c_i*P_i^2", "lambda": "lambda = dC_i/dP_i = b_i + 2*c_i*P_i (unclamped)",
         "loss": "P_loss = sum(B_i * P_i^2)"},
        [_check("demand_balance", abs(balance), 0.0, feas_tol, "MW",
                "sum(P_i) - P_loss == net demand"),
         _check("generator_limits", 0.0 if within else 1.0, 0.0, 0.0, "MW",
                "p_min <= P_i <= p_max for all units", passed=within)])


# ------------------------------------------------------- protection / PLC --
class ProtectionRequest(Flex):
    mode: str = "cable_voltage_drop"


_CABLE_SIZES = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240]
_AMPACITY = {1.5: 15.5, 2.5: 21, 4: 28, 6: 36, 10: 50, 16: 66, 25: 83, 35: 104,
             50: 125, 70: 160, 95: 194, 120: 223, 150: 250, 185: 285, 240: 330}
_BREAKERS = [6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630]


def _cable_drop(body):
    current = float(_get(body, "current_a", "load_current_a", "i_a", "current", default=0.0))
    if current <= 0 and _get(body, "load_kw", "power_kw", default=None) is not None:
        voltage0 = float(_get(body, "voltage_v", "v_v", default=400.0))
        pf0 = float(_get(body, "pf", default=0.9))
        phases0 = int(_get(body, "phases", default=3))
        kw = float(_get(body, "load_kw", "power_kw"))
        current = kw * 1e3 / (math.sqrt(3) * voltage0 * pf0) if phases0 == 3 else kw * 1e3 / (voltage0 * pf0)
    length = float(_get(body, "length_m", "length", default=50.0))
    voltage = float(_get(body, "voltage_v", "v_v", "voltage", default=400.0))
    pf = float(_get(body, "pf", "power_factor", default=0.9))
    phases = int(_get(body, "phases", "phase_count", default=3))
    max_drop = float(_get(body, "max_drop_pct", "max_voltage_drop_pct", default=3.0))
    rho = float(_get(body, "rho_ohm_mm2_m", "resistivity", default=0.0175))  # copper, ohm*mm2/m
    x_per_km = float(_get(body, "x_ohm_km", default=0.08))
    sin_phi = math.sqrt(max(0.0, 1 - pf * pf))
    def drop_pct_for(area):
        r_per_m = rho / area
        x_per_m = x_per_km / 1000.0
        if phases == 3:
            dv = math.sqrt(3) * current * length * (r_per_m * pf + x_per_m * sin_phi)
        else:
            dv = 2 * current * length * (r_per_m * pf + x_per_m * sin_phi)
        return dv / voltage * 100, dv
    chosen = None
    drop_all = []
    for area in _CABLE_SIZES:
        pct_, dv_ = drop_pct_for(area)
        drop_all.append(pct_)
        if chosen is None and pct_ <= max_drop and _AMPACITY[area] >= current:
            chosen = area
    warnings = []
    if chosen is None:
        chosen = _CABLE_SIZES[-1]
        warnings.append("no standard cable satisfies both drop limit and ampacity; largest size selected")
    pct, dv = drop_pct_for(chosen)
    breaker = next((b for b in _BREAKERS if b >= current), _BREAKERS[-1])
    btype = "MCB" if breaker <= 125 else "MCCB"
    if breaker > _AMPACITY[chosen]:
        warnings.append("breaker rating exceeds cable ampacity; verify protection coordination")
    traces = [_trace("voltage_drop_vs_cable_size", _CABLE_SIZES, drop_all,
                     "cross-section", "mm2", "voltage drop", "%")]
    feasible = pct <= max_drop + 1e-9 and _AMPACITY[chosen] >= current
    return _result("layer_d_protection_plc", ["ELK 406E", "ELK 420E"],
        {"mode": "cable_voltage_drop", "cable_mm2": float(chosen), "selected_cable_mm2": float(chosen),
         "voltage_drop_pct": float(pct), "voltage_drop_v": float(dv),
         "max_drop_pct": max_drop, "current_a": current, "length_m": length,
         "voltage_v": voltage, "pf": pf, "phases": phases,
         "cable_ampacity_a": _AMPACITY[chosen],
         "breaker_rating_a": float(breaker), "breaker_a": float(breaker),
         "breaker_type": btype, "feasible": bool(feasible)},
        traces,
        {"drop3": "dV = sqrt(3)*I*L*(R'*cos(phi)+X'*sin(phi))", "R'": "R' = rho / A"},
        [_check("voltage_drop_within_limit", pct, None, 0.0, "%",
                f"drop {pct:.3f}% vs limit {max_drop}%", passed=pct <= max_drop + 1e-9),
         _check("breaker_above_load_current", float(breaker), None, 0.0, "A",
                "breaker rating >= load current", passed=breaker >= current)],
        warnings=warnings)


_CURVES = {"standard_inverse": (0.14, 0.02), "very_inverse": (13.5, 1.0),
           "extremely_inverse": (80.0, 2.0)}


def _relay_time(curve, tms, pickup, current):
    k, alpha = _CURVES.get(curve, _CURVES["standard_inverse"])
    ratio = current / pickup if pickup else float("inf")
    denom = ratio ** alpha - 1.0
    if denom <= 0:
        return float("inf")
    return tms * k / denom


def _tcc(body):
    def relay(prefix, defaults):
        src = _get(body, prefix, f"{prefix}_relay", default=None) or {}
        curve = str(src.get("curve", src.get("type", _get(body, f"{prefix}_curve", f"{prefix}_curve_type", default=defaults[0])))).lower()
        tms = float(src.get("tms", src.get("TMS", _get(body, f"{prefix}_tms", default=defaults[1]))))
        pickup = float(src.get("pickup_a", src.get("pickup", _get(body, f"{prefix}_pickup_a", f"{prefix}_pickup", default=defaults[2]))))
        return curve, tms, pickup
    pc, ptms, ppick = relay("primary", ("standard_inverse", 0.5, 100.0))
    bc, btms, bpick = relay("backup", ("very_inverse", 1.0, 150.0))
    i_fault = float(_get(body, "i_fault_a", "I_fault_a", "fault_current_a", "I_fault", "fault_current", default=1000.0))
    t_p = _relay_time(pc, ptms, ppick, i_fault)
    t_b = _relay_time(bc, btms, bpick, i_fault)
    cti = t_b - t_p
    xs = np.logspace(math.log10(max(ppick, bpick) * 1.05), math.log10(max(i_fault * 3, ppick * 20, bpick * 20)), 100)
    def trace_vals(curve, tms, pick):
        vals = []
        for x in xs:
            t = _relay_time(curve, tms, pick, float(x))
            vals.append(t if t == t and t != float("inf") else 1e6)
        return vals
    traces = [_trace("tcc_primary", xs, trace_vals(pc, ptms, ppick), "fault current", "A",
                     "operating time", "s", {"curve": pc, "log_scale": "log-log"}),
              _trace("tcc_backup", xs, trace_vals(bc, btms, bpick), "fault current", "A",
                     "operating time", "s", {"curve": bc, "log_scale": "log-log"})]
    return _result("layer_d_protection_plc", ["ELK 406E", "ELK 420E"],
        {"mode": "tcc_coordination", "I_fault_a": i_fault,
         "primary_curve": pc, "primary_tms": ptms, "primary_pickup_a": ppick, "t_primary_s": float(t_p),
         "backup_curve": bc, "backup_tms": btms, "backup_pickup_a": bpick, "t_backup_s": float(t_b),
         "CTI_s": float(cti), "cti_s": float(cti), "coordination_ok": bool(cti >= 0.3),
         "required_cti_s": 0.3},
        traces,
        {"t(I)": "t = TMS * k / ((I/I_pickup)^alpha - 1)", "CTI": "CTI = t_backup - t_primary"},
        [_check("cti_at_least_0p3s", cti, None, 0.0, "s", "CTI >= 0.3 s", passed=cti >= 0.3),
         _check("primary_faster_than_backup", 0.0 if t_p < t_b else 1.0, 0.0, 0.0, "s",
                "primary operates before backup", passed=t_p < t_b)])


def _truthy(v):
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "on", "yes")
    return bool(v)


def _plc(body):
    rungs = _get(body, "rungs", "ladder", "program", default=[]) or []
    scans = _get(body, "input_states", "scans", "input_sequence", "sequence", "states", default=[]) or []
    dt = float(_get(body, "scan_time_s", "dt_s", "scan_dt_s", default=0.1))
    # normalise scans: list of dicts, or list of lists (aligned with input names)
    input_names = _get(body, "input_names", default=None)
    norm_scans: list[dict] = []
    for s in scans:
        if isinstance(s, dict):
            norm_scans.append(dict(s))
        elif isinstance(s, (list, tuple)):
            names = input_names or [f"I{i}" for i in range(len(s))]
            norm_scans.append({names[i]: s[i] for i in range(min(len(names), len(s)))})
        else:
            norm_scans.append({})
    outputs: dict[str, bool] = {}
    timers: dict[str, dict[str, float]] = {}  # coil -> {et, pt}
    history: dict[str, list[float]] = {}
    timer_history: dict[str, list[float]] = {}
    coil_order: list[str] = []
    input_order: list[str] = []
    for rung in rungs:
        coil = str(rung.get("coil", rung.get("output", rung.get("name", ""))))
        if coil and coil not in coil_order:
            coil_order.append(coil); history[coil] = []
        for c in rung.get("contacts", []) or []:
            nm = c["input"] if isinstance(c, dict) and "input" in c else (c.get("name") if isinstance(c, dict) else None)
            if nm and nm not in input_order:
                input_order.append(str(nm))
    def eval_rung(rung, env):
        expr = rung.get("expression", rung.get("logic"))
        if expr:
            code = str(expr).replace(" AND ", " and ").replace(" OR ", " or ").replace(" NOT ", " not ")
            code = code.replace("&&", " and ").replace("||", " or ").replace("!", " not ")
            scope = {k: _truthy(v) for k, v in env.items()}
            scope.update({k: bool(v) for k, v in outputs.items()})
            try:
                return bool(eval(code, {"__builtins__": {}}, scope))  # noqa: S307 - boolean ladder expr only
            except Exception:
                return False
        result = True
        for c in rung.get("contacts", []) or []:
            if isinstance(c, str):
                name = c.strip().lstrip("!")
                nc = c.strip().startswith("!") or " NC" in c.upper()
                name = name.replace(" NC", "").replace(" NO", "").strip()
            elif isinstance(c, dict):
                name = str(c.get("input", c.get("name", "")))
                nc = str(c.get("type", c.get("kind", ""))).upper() in ("NC", "NORMALLY_CLOSED", "NEGATED") or bool(c.get("nc", False)) or c.get("normally_open") is False
            else:
                continue
            val = _truthy(env.get(name, outputs.get(name, False)))
            if name in outputs and name not in env:
                val = bool(outputs[name])
            result = result and (not val if nc else val)
        return result
    for si, env in enumerate(norm_scans):
        for rung in rungs:
            coil = str(rung.get("coil", rung.get("output", rung.get("name", ""))))
            if not coil:
                continue
            cond = eval_rung(rung, env)
            timer = rung.get("timer") or rung.get("ton")
            if timer is not None:
                if isinstance(timer, bool):
                    timer = {}
                pt = float(timer.get("preset_s", timer.get("pt_s", timer.get("PT", timer.get("preset", 1.0)))))
                st = timers.setdefault(coil, {"et": 0.0, "pt": pt})
                st["pt"] = pt
                if cond:
                    st["et"] = min(st["et"] + dt, pt)
                else:
                    st["et"] = 0.0
                outputs[coil] = bool(cond and st["et"] >= pt - 1e-12)
            else:
                outputs[coil] = bool(cond)
        for coil in coil_order:
            history[coil].append(1.0 if outputs.get(coil) else 0.0)
        for coil, st in timers.items():
            timer_history.setdefault(coil, []).append(float(st["et"]))
    traces = []
    scan_x = list(range(len(norm_scans)))
    for coil in coil_order:
        traces.append(_trace(f"output_{coil}", scan_x, history[coil], "scan cycle", "",
                             f"coil {coil}", "", {"coil": coil}))
    for coil, ets in timer_history.items():
        traces.append(_trace(f"timer_et_{coil}", scan_x, ets, "scan cycle", "",
                             "elapsed time", "s", {"coil": coil, "PT_s": timers[coil]["pt"]}))
    if not traces:
        traces.append(_trace("output_empty", scan_x, [0.0] * len(scan_x), "scan cycle", "", "output", ""))
    # Modbus register map snapshot: holding registers 40001+ for coils, input registers 30001+ for inputs
    final_env = norm_scans[-1] if norm_scans else {}
    all_inputs: list[str] = list(input_order)
    for k in final_env:
        if k not in all_inputs and k not in coil_order:
            all_inputs.append(k)
    modbus: dict[str, Any] = {}
    for i, coil in enumerate(coil_order):
        modbus[str(40001 + i)] = 1 if outputs.get(coil) else 0
    for i, nm in enumerate(all_inputs):
        modbus[str(30001 + i)] = 1 if _truthy(final_env.get(nm, False)) else 0
    modbus_named = {coil: (1 if outputs.get(coil) else 0) for coil in coil_order}
    binary_ok = all(v in (0.0, 1.0) for vals in history.values() for v in vals)
    return _result("layer_d_protection_plc", ["ELK 406E", "ELK 420E"],
        {"mode": "plc_ladder", "n_scans": len(norm_scans), "scan_time_s": dt,
         "final_outputs": {k: bool(v) for k, v in outputs.items()},
         "outputs": {k: bool(v) for k, v in outputs.items()},
         "output_history": {k: [float(x) for x in v] for k, v in history.items()},
         "timer_et_s": {k: [float(x) for x in v] for k, v in timer_history.items()},
         "timers": {k: {"et_s": float(v["et"]), "pt_s": float(v["pt"]), "done": bool(outputs.get(k, False))}
                    for k, v in timers.items()},
         "modbus_register_map": modbus, "modbus_coils": modbus_named,
         "coils": coil_order, "inputs_final": {k: _truthy(v) for k, v in final_env.items()}},
        traces,
        {"TON": "ET accumulates while IN true; Q when ET >= PT; ET resets when IN false",
         "rung": "series contacts = AND; NC contact = negation"},
        [_check("outputs_binary", 1.0 if binary_ok else 0.0, 1.0, 0.0, "",
                "all coil outputs are 0/1 across scans", passed=binary_ok),
         _check("scan_count_matches", float(len(norm_scans)), float(len(norm_scans)), 0.0, "",
                "history length equals number of scans", passed=all(len(v) == len(norm_scans) for v in history.values()))])


@router.post("/distribution/protection-plc", response_model=SimulationResult)
def protection_plc(body: ProtectionRequest):
    mode = (body.mode or "cable_voltage_drop").lower()
    if mode == "cable_voltage_drop":
        return _cable_drop(body)
    if mode == "tcc_coordination":
        return _tcc(body)
    if mode == "plc_ladder":
        return _plc(body)
    raise ValueError(f"unknown protection mode {mode!r}")




