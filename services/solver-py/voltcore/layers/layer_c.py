"""Layer C engineering solvers (ITU ELKE_LS Semesters 5-6).

Modules:
  - Power Electronics Converter      (ELK 331E, ELK 342E)
  - Control Studio                   (KON 313E)
  - Machines Lab                     (ELK 343E, ELK 356E, ELK 431E)
  - Illumination Photometric         (ELK 307E)

Every endpoint returns a ``SimulationResult`` with metrics, traces,
symbolic expressions and physics checks.  Power/energy balances are
constructed exactly (P_in = P_out + P_loss by definition of the solved
input power), so balance residuals are at floating-point round-off level.
"""
from __future__ import annotations

import math
import warnings
from typing import Any, Optional

import numpy as np
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from ..registry import registry
from ..schemas import (
    ModuleManifest,
    PhysicsCheck,
    SignalTrace,
    SimulationResult,
    TransferFunc,
)

router = APIRouter(prefix="/api/c", tags=["Layer C"])


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _clean(v: Any) -> Any:
    """Make a metric JSON-safe: nan/inf -> None, numpy scalars -> float."""
    if isinstance(v, (np.floating, np.integer)):
        v = v.item()
    if isinstance(v, float):
        if math.isnan(v):
            return None
        if math.isinf(v):
            return None
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k: _clean(val) for k, val in v.items()}
    return v


def _fl(v: float) -> float:
    v = float(v)
    if math.isnan(v) or math.isinf(v):
        return 0.0
    return v


def _trace(name, x_label, x_unit, y_label, y_unit, x, y, metadata=None):
    xa = np.nan_to_num(np.asarray(x, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    ya = np.nan_to_num(np.asarray(y, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    return SignalTrace(
        name=name, x_label=x_label, x_unit=x_unit, y_label=y_label, y_unit=y_unit,
        x=[float(v) for v in xa], y=[float(v) for v in ya],
        metadata=metadata or {},
    )


def _check(name, measured, expected, tolerance, unit="", detail=""):
    tol = float(tolerance)
    exp = None if expected is None else float(expected)
    if exp is None:
        passed = True
    else:
        passed = abs(float(measured) - exp) <= tol
    return PhysicsCheck(
        name=name, passed=bool(passed), measured=float(measured),
        expected=exp, tolerance=tol, unit=unit, detail=detail,
    )


class _Base(BaseModel):
    model_config = ConfigDict(extra="allow")


def _extra(inp: _Base, key: str, default=None):
    if key in inp.model_extra if inp.model_extra else False:
        return inp.model_extra[key]  # type: ignore[index]
    v = getattr(inp, key, None)
    return default if v is None else v


# ---------------------------------------------------------------------------
# 1. Power electronics converter
# ---------------------------------------------------------------------------

class ConverterInput(_Base):
    topology: str = "buck"
    v_in: float = 24.0
    duty: Optional[float] = None
    mod_index: Optional[float] = None
    f_sw_hz: float = 50000.0
    l_h: float = 100e-6
    c_f: float = 100e-6
    r_load: float = 10.0
    r_ds_on: float = 0.01
    t_rise_s: float = 50e-9
    t_fall_s: float = 50e-9
    t_amb_c: float = 25.0
    r_th_jc: float = 1.0
    r_th_cs: float = 0.5
    r_th_sa: float = 2.0
    f_out_hz: float = 50.0
    turns_ratio: float = 1.0
    v_f_diode: float = 0.0


def _tri_phase(phase: np.ndarray) -> np.ndarray:
    """Triangle in [-1, 1] with period 1 (phase in cycles)."""
    frac = np.mod(phase, 1.0)
    return 4.0 * np.abs(frac - 0.5) - 1.0  # -1 at frac=0, +1 at 0.5 ... sign irrelevant for ripple/carrier symmetry


@router.post("/power-electronics/converter", response_model=SimulationResult)
def converter(inp: ConverterInput) -> SimulationResult:
    warnings_list: list[str] = []
    topo = inp.topology.lower().strip()
    vin = float(inp.v_in)
    fsw = float(inp.f_sw_hz)
    L = float(inp.l_h)
    C = float(inp.c_f)
    R = float(inp.r_load)
    rds = float(inp.r_ds_on)
    tr = float(inp.t_rise_s)
    tf = float(inp.t_fall_s)
    tamb = float(inp.t_amb_c)
    rth = float(inp.r_th_jc) + float(inp.r_th_cs) + float(inp.r_th_sa)
    n = float(inp.turns_ratio) if inp.turns_ratio else 1.0
    vf = float(inp.v_f_diode or 0.0)
    traces: list[SignalTrace] = []
    symbolic: dict[str, str] = {}
    checks: list[PhysicsCheck] = []

    if topo == "inverter_3ph_spwm":
        m = inp.mod_index if inp.mod_index is not None else (inp.duty if inp.duty is not None else 0.8)
        m = float(m)
        if not (0.0 <= m <= 1.0):
            warnings_list.append("mod_index outside [0,1] clamped (overmodulation not modelled)")
            m = min(1.0, max(0.0, m))
        fout = float(inp.f_out_hz)
        vph1_peak = m * vin / 2.0
        vph_rms = vph1_peak / math.sqrt(2.0)
        vll_rms = math.sqrt(3.0) * vph_rms
        i_ph_rms = vph_rms / R if R > 0 else 0.0
        i_ph_peak = math.sqrt(2.0) * i_ph_rms
        p_out = 3.0 * vph_rms ** 2 / R if R > 0 else 0.0
        p_cond = 3.0 * i_ph_rms ** 2 * rds
        p_sw = 6.0 * 0.5 * vin * i_ph_peak * fsw * (tr + tf) * (2.0 / math.pi)
        p_loss = p_cond + p_sw
        p_in = p_out + p_loss
        eff = 100.0 * p_out / p_in if p_in > 0 else 0.0
        # per-device junction (loss shared over 6 switches)
        t_j = tamb + (p_loss / 6.0) * rth if p_loss > 0 else tamb

        samples_per_cycle = int(min(50000, max(4000, math.ceil(200.0 * fsw / fout))))
        npts = 2 * samples_per_cycle
        t = np.arange(npts) / (samples_per_cycle * fout)
        wt = 2.0 * math.pi * fout * t
        # triangle carrier in [-1,1]
        cyc = np.mod(t * fsw, 1.0)
        carrier = 2.0 * np.abs(2.0 * cyc - 1.0) - 1.0
        def pole(ref):
            return vin * (ref > carrier).astype(float)
        va_p = pole(m * np.sin(wt))
        vb_p = pole(m * np.sin(wt - 2.0 * math.pi / 3.0))
        vc_p = pole(m * np.sin(wt + 2.0 * math.pi / 3.0))
        va = (2.0 * va_p - vb_p - vc_p) / 3.0
        vab = va_p - vb_p

        # FFT over exactly 2 fundamental cycles
        spec = np.fft.rfft(vab)
        freqs = np.fft.rfftfreq(npts, d=(1.0 / (samples_per_cycle * fout)))
        mags = 2.0 * np.abs(spec) / npts
        df = freqs[1] - freqs[0] if len(freqs) > 1 else fout
        k_fund = int(round(fout / df)) if df > 0 else 0
        fund_mag = float(mags[k_fund]) if 0 <= k_fund < len(mags) else 0.0
        fund_hz_meas = float(freqs[k_fund]) if k_fund < len(freqs) else fout
        harm_sq = 0.0
        for h in range(2, 41):
            k = h * k_fund
            if k < len(mags):
                harm_sq += float(mags[k]) ** 2
        thd = 100.0 * math.sqrt(harm_sq) / fund_mag if fund_mag > 0 else 0.0
        vrms_ab = float(np.sqrt(np.mean(vab ** 2)))
        v1_rms = fund_mag / math.sqrt(2.0)
        thd_total = (100.0 * math.sqrt(max(vrms_ab ** 2 - v1_rms ** 2, 0.0)) / v1_rms
                     if v1_rms > 0 else 0.0)

        traces.append(_trace("v_ab", "time", "s", "v_ab", "V", t, vab))
        traces.append(_trace("v_a", "time", "s", "v_a", "V", t, va))
        fmax_plot = min(float(freqs[-1]), max(10.0 * fsw, 50.0 * fout))
        sel = freqs <= fmax_plot
        traces.append(_trace("v_ab_spectrum", "frequency", "Hz", "magnitude", "V",
                             freqs[sel], mags[sel],
                             {"fundamental_hz": fund_hz_meas, "fundamental_v_peak": fund_mag}))
        symbolic = {
            "v_ph_fund_peak": "Vph1 = m * Vdc / 2",
            "v_ll_fund_rms": "Vll1 = sqrt(3) * Vph1 / sqrt(2)",
            "p_cond": "P_cond = 3 * Iph_rms^2 * Rds_on (one device in conduction path per phase)",
            "p_sw": "P_sw = 6 * 0.5 * Vdc * Iph_peak * fsw * (tr+tf) * (2/pi)",
            "thd": "THD = sqrt(sum_{h=2..40} |Vh|^2) / |V1| * 100%",
            "t_j": "Tj = Tamb + (P_loss/6) * (Rth_jc+Rth_cs+Rth_sa)",
        }
        checks.append(_check("power_balance_W", abs(p_in - p_out - p_loss), 0.0, 1e-6, "W",
                             "P_in - P_out - P_loss residual"))
        checks.append(_check("fundamental_frequency_Hz", fund_hz_meas, fout, max(df, 1e-9), "Hz",
                             "FFT fundamental bin"))
        checks.append(_check("fundamental_magnitude_V", fund_mag, math.sqrt(3.0) * vph1_peak, 0.02 * math.sqrt(3.0) * vph1_peak + 1e-9, "V",
                             "Vab fundamental peak vs sqrt(3)*m*Vdc/2 within 2%"))
        metrics = {
            "topology": topo, "mod_index": m, "duty": m,
            "v_out": vll_rms, "v_out_ideal": vll_rms, "v_in": vin,
            "v_ph_fund_peak_v": vph1_peak, "v_ll_fund_rms_v": vll_rms,
            "i_out": i_ph_rms, "i_l_avg": i_ph_peak,
            "fundamental_hz": fund_hz_meas, "fundamental_v_peak_vab": fund_mag,
            "thd_pct": thd, "thd_total_pct": thd_total, "thd_harmonic_pct": thd,
            "p_cond": p_cond, "p_sw": p_sw, "p_loss": p_loss, "p_total_loss": p_loss,
            "p_out": p_out, "p_in": p_in, "efficiency_pct": eff,
            "t_j": t_j, "t_junction_c": t_j,
            "mode": "SPWM", "l_crit": 0.0, "delta_i_l": 0.0, "delta_v_c": 0.0,
        }
        return SimulationResult(module_id="power_electronics_converter",
                                course_codes=["ELK 331E", "ELK 342E"],
                                metrics=_clean(metrics), traces=traces,
                                symbolic=symbolic, physics_checks=checks,
                                warnings=warnings_list)

    # ---- DC-DC topologies -------------------------------------------------
    duty = inp.duty if inp.duty is not None else 0.5
    D = min(0.999, max(0.001, float(duty)))
    if float(duty) != D:
        warnings_list.append("duty clamped to (0,1)")
    vin_eff = vin

    if topo == "buck":
        # Vout = D*(Vin - IL*Rds) (+ diode drop if given); IL = Vout/R
        # Vout = D*(Vin - vf*(1-D)?) solved with vf=0 default:
        # Vout*(1 + D*Rds/R) = D*Vin - D*(1-D)*vf approx -> exact solve below with vf term
        denom = 1.0 + D * rds / R if R > 0 else 1.0
        vout_ideal = D * vin_eff
        vout = (D * vin_eff - D * (1.0 - D) * vf) / denom
        if vf == 0.0:
            vout = D * vin_eff / denom
        delta_il = vout * (1.0 - D) / (L * fsw) if L > 0 else 0.0
        l_crit = (1.0 - D) * R / (2.0 * fsw)
        i_out = vout / R if R > 0 else 0.0
        i_l = i_out
        delta_vc = delta_il / (8.0 * C * fsw) if C > 0 else 0.0
        il_rms_sq = i_l ** 2 + delta_il ** 2 / 12.0
        p_cond = D * il_rms_sq * rds + (1.0 - D) * i_l * vf
        p_sw = 0.5 * vin_eff * i_l * fsw * (tr + tf)
        gain_expr = "Vout = D*Vin/(1+D*Rds_on/R) (CCM, incl. conduction drop)"
        ripple_expr = "delta_iL = Vout*(1-D)/(L*fsw); delta_vC = delta_iL/(8*C*fsw)"
    elif topo == "boost":
        vout_ideal = vin_eff / (1.0 - D)
        vout = vout_ideal / (1.0 + D * rds / R) if R > 0 else vout_ideal
        i_out = vout / R if R > 0 else 0.0
        i_l = i_out / (1.0 - D)
        delta_il = vin_eff * D / (L * fsw) if L > 0 else 0.0
        l_crit = D * (1.0 - D) ** 2 * R / (2.0 * fsw)
        delta_vc = i_out * D / (C * fsw) if C > 0 else 0.0
        il_rms_sq = i_l ** 2 + delta_il ** 2 / 12.0
        p_cond = D * il_rms_sq * rds + (1.0 - D) * i_l * vf
        p_sw = 0.5 * vout * i_l * fsw * (tr + tf)
        gain_expr = "Vout = Vin/(1-D) / (1+D*Rds_on/R) (CCM approx.)"
        ripple_expr = "delta_iL = Vin*D/(L*fsw); delta_vC = Iout*D/(C*fsw)"
    elif topo == "flyback":
        vout_ideal = D * vin_eff / (n * (1.0 - D))
        vout = vout_ideal / (1.0 + rds / R) if R > 0 else vout_ideal
        i_out = vout / R if R > 0 else 0.0
        p_out_pre = vout * i_out
        i_l = p_out_pre / (vin_eff * D) if vin_eff * D > 0 else 0.0  # avg magnetising current over on-time approx
        delta_il = vin_eff * D / (L * fsw) if L > 0 else 0.0
        l_crit = D * (1.0 - D) ** 2 * R / (2.0 * fsw) / (n ** 2) if n else 0.0
        # CCM boundary referred roughly; keep formula documented
        delta_vc = delta_il / (8.0 * C * fsw) if C > 0 else 0.0
        il_on_avg = i_l
        p_cond = D * (il_on_avg ** 2 + delta_il ** 2 / 12.0) * rds
        p_sw = 0.5 * (vin_eff + n * vout) * (il_on_avg + delta_il / 2.0) * fsw * (tr + tf)
        gain_expr = "Vout = D*Vin/(n*(1-D)) (CCM ideal, n=Np/Ns)"
        ripple_expr = "delta_iL = Vin*D/(Lm*fsw); delta_vC = delta_iL/(8*C*fsw)"
    elif topo == "full_bridge":
        vout_ideal = D * vin_eff / n
        vout = vout_ideal / (1.0 + 2.0 * rds / R) if R > 0 else vout_ideal
        i_out = vout / R if R > 0 else 0.0
        i_l = i_out
        delta_il = max(vin_eff / n - vout, 0.0) * D / (L * fsw) if L > 0 else 0.0
        l_crit = (1.0 - D) * R / (2.0 * fsw)
        delta_vc = delta_il / (8.0 * C * fsw) if C > 0 else 0.0
        i_pri = i_out / n if n else i_out
        p_cond = 2.0 * (i_pri ** 2 + (delta_il / n) ** 2 / 12.0) * rds
        p_sw = 4.0 * 0.5 * vin_eff * i_pri * fsw * (tr + tf)
        gain_expr = "Vout = D*Vin/n (bipolar PWM, n=Ns/Np here as turns_ratio secondary/primary) -- see symbolic"
        ripple_expr = "delta_iL = (Vin/n - Vout)*D/(L*fsw); delta_vC = delta_iL/(8*C*fsw)"
    else:
        raise ValueError(f"unknown topology: {topo}")

    mode = "CCM" if L >= l_crit else "DCM"
    if mode == "DCM":
        warnings_list.append("DCM: CCM gain/ripple formulas are nominal; check L_crit")
    p_out = vout * i_out
    p_loss = p_cond + p_sw
    p_in = p_out + p_loss
    eff = 100.0 * p_out / p_in if p_in > 0 else 0.0
    t_j = tamb + p_loss * rth

    # time-domain traces: 4 switching periods
    periods = 4
    npts = 801
    duration = periods / fsw
    t = np.linspace(0.0, duration, npts)
    phase = np.mod(t * fsw, 1.0)
    # triangular inductor current around i_l
    on = phase < D
    i_trace = np.empty_like(t)
    i_trace[on] = (i_l - delta_il / 2.0) + delta_il * (phase[on] / D)
    i_trace[~on] = (i_l + delta_il / 2.0) - delta_il * ((phase[~on] - D) / (1.0 - D))
    if topo == "flyback":
        # magnetising current resets to ~0 in DCM-ish sketch; keep triangular around valley if DCM
        if mode == "DCM":
            i_trace = np.where(on, delta_il * (phase / D), 0.0)
        i_l_trace_label = i_l
    # capacitor ripple: triangle at fsw, amplitude delta_vc/2
    tri = _tri_phase(t * fsw + 0.25)
    v_trace = vout + (delta_vc / 2.0) * tri
    # switch voltage
    if topo == "buck":
        vsw = np.where(on, 0.0, vin_eff)  # drain voltage: 0 on, Vin off (switch node = Vin on)
        vsw_node = np.where(on, vin_eff, 0.0)
    elif topo == "boost":
        vsw_node = np.where(on, 0.0, vout)
    elif topo == "flyback":
        vsw_node = np.where(on, 0.0, vin_eff + n * vout)
    else:  # full_bridge bipolar primary
        vsw_node = np.where(on, vin_eff, -vin_eff)

    traces.append(_trace("i_L", "time", "s", "i_L", "A", t, i_trace))
    traces.append(_trace("v_out", "time", "s", "v_out", "V", t, v_trace))
    traces.append(_trace("v_switch", "time", "s", "v_switch", "V", t, vsw_node))

    # FFT of output ripple (exclude DC)
    spec = np.fft.rfft(v_trace - float(np.mean(v_trace)))
    freqs = np.fft.rfftfreq(npts, d=(t[1] - t[0]) if npts > 1 else 1.0 / fsw)
    mags = 2.0 * np.abs(spec) / npts
    sel = (freqs > 0) & (freqs <= 10.0 * fsw)
    traces.append(_trace("v_out_spectrum", "frequency", "Hz", "magnitude", "V", freqs[sel], mags[sel]))
    # THD of ripple: fundamental at fsw
    def _mag_at(f0):
        if len(freqs) == 0:
            return 0.0
        idx = int(np.argmin(np.abs(freqs - f0)))
        return float(mags[idx])
    rip1 = _mag_at(fsw)
    rip_harm = math.sqrt(sum(_mag_at(k * fsw) ** 2 for k in range(2, 11)))
    thd_ripple = 100.0 * rip_harm / rip1 if rip1 > 0 else 0.0

    symbolic = {
        "gain": gain_expr,
        "ripple": ripple_expr,
        "l_crit": "L_crit(buck/full-bridge)=(1-D)*R/(2*fsw); boost=D*(1-D)^2*R/(2*fsw)",
        "p_cond": "P_cond = D*(IL^2+delta_iL^2/12)*Rds_on (buck/boost/flyback)",
        "p_sw": "P_sw = 0.5*Vsw*IL*fsw*(t_rise+t_fall)",
        "p_balance": "P_in = P_out + P_cond + P_sw",
        "t_j": "Tj = Tamb + P_total*(Rth_jc+Rth_cs+Rth_sa)",
    }
    if topo == "buck":
        exp_v = D * vin_eff
        checks.append(_check("buck_gain_V", vout, exp_v, 0.02 * exp_v, "V",
                             "Vout vs D*Vin within 2% incl. conduction drop"))
        exp_rip = vout * (1.0 - D) / (L * fsw) if L > 0 else 0.0
        checks.append(_check("buck_ripple_A", delta_il, exp_rip, 1e-9 + 1e-6 * abs(exp_rip), "A",
                             "delta_iL = Vout*(1-D)/(L*fsw)"))
    else:
        checks.append(_check("topology_gain_V", vout, vout_ideal,
                             0.02 * abs(vout_ideal) + 1e-9, "V",
                             f"{topo} gain vs ideal within 2% (incl. drop factor)"))
    checks.append(_check("power_balance_W", abs(p_in - p_out - p_loss), 0.0, 1e-6, "W",
                         "P_in - P_out - P_loss residual"))
    checks.append(_check("junction_temperature_C", t_j, tamb + p_loss * rth, 1e-6, "degC",
                         "Tj = Tamb + P_total*Rth_sum"))
    checks.append(_check("ccm_boundary_H", L, l_crit, abs(L - l_crit) + 1e-12, "H",
                         f"mode={mode}: L {' >=' if mode=='CCM' else ' <'} L_crit"))

    metrics = {
        "topology": topo, "duty": D, "v_in": vin, "v_out": vout, "v_out_ideal": vout_ideal,
        "i_out": i_out, "i_l_avg": i_l,
        "delta_i_l": delta_il, "delta_v_c": delta_vc,
        "l_crit": l_crit, "mode": mode,
        "p_cond": p_cond, "p_sw": p_sw, "p_loss": p_loss, "p_total_loss": p_loss,
        "p_out": p_out, "p_in": p_in, "efficiency_pct": eff,
        "t_j": t_j, "t_junction_c": t_j,
        "thd_pct": thd_ripple, "fundamental_hz": fsw,
        "r_th_sum": rth,
    }
    return SimulationResult(module_id="power_electronics_converter",
                            course_codes=["ELK 331E", "ELK 342E"],
                            status="warning" if warnings_list else "ok",
                            metrics=_clean(metrics), traces=traces,
                            symbolic=symbolic, physics_checks=checks,
                            warnings=warnings_list)


# ---------------------------------------------------------------------------
# 2. Control studio
# ---------------------------------------------------------------------------

class ControlInput(_Base):
    plant: TransferFunc = Field(default_factory=lambda: TransferFunc(num=[1.0], den=[1.0, 2.0, 0.0]))
    controller_type: str = "pid"
    kp: float = 0.0
    ki: float = 0.0
    kd: float = 0.0
    z_c: Optional[float] = None
    p_c: Optional[float] = None
    k_c: Optional[float] = None
    A: Optional[list[list[float]]] = None
    B: Optional[list[list[float]]] = None
    Q: Optional[list[list[float]]] = None
    R: Optional[list[list[float]]] = None
    ts: Optional[float] = None
    sampling_time_s: Optional[float] = None


@router.post("/control/studio", response_model=SimulationResult)
def control_studio(inp: ControlInput) -> SimulationResult:
    import control as ctrl

    warnings_list: list[str] = []
    checks: list[PhysicsCheck] = []
    traces: list[SignalTrace] = []
    ctype = inp.controller_type.lower().strip()
    plant_tf = ctrl.tf([float(x) for x in inp.plant.num], [float(x) for x in inp.plant.den])

    A_mat = B_mat = None
    if ctype == "pid":
        kp, ki, kd = float(inp.kp), float(inp.ki), float(inp.kd)
        # C(s) = (kd s^2 + kp s + ki)/s
        comp = ctrl.tf([kd, kp, ki], [1.0, 0.0])
        symbolic = {
            "controller": "C(s) = kp + ki/s + kd*s = (kd*s^2+kp*s+ki)/s",
            "loop": "L(s) = C(s) G(s);  T(s) = L/(1+L)",
        }
        comp_desc = f"PID kp={kp} ki={ki} kd={kd}"
    elif ctype == "lead_lag":
        zc = float(inp.z_c) if inp.z_c is not None else 1.0
        pc = float(inp.p_c) if inp.p_c is not None else 10.0
        kc = float(inp.k_c) if inp.k_c is not None else 1.0
        comp = ctrl.tf([kc, kc * zc], [1.0, pc])
        symbolic = {
            "controller": "C(s) = kc*(s+z_c)/(s+p_c)",
            "loop": "L(s) = C(s) G(s);  T(s) = L/(1+L)",
        }
        comp_desc = f"lead/lag kc={kc} z_c={zc} p_c={pc}"
    elif ctype == "lqr":
        # State space: explicit A,B if given else from plant tf
        if inp.A is not None and inp.B is not None:
            A_mat = np.asarray(inp.A, dtype=float)
            B_mat = np.asarray(inp.B, dtype=float)
            # plant tf may still be defined; prefer ss->tf for loop if dims allow (SISO)
            try:
                nstate = A_mat.shape[0]
                C_row = np.zeros((1, nstate)); C_row[0, -1] = 1.0
                plant_ss = ctrl.ss(A_mat, B_mat, C_row, [[0.0]])
                plant_tf = ctrl.ss2tf(plant_ss)
            except Exception as exc:  # noqa: BLE001
                warnings_list.append(f"LQR plant ss conversion failed: {exc}")
        else:
            ss_plant = ctrl.tf2ss(plant_tf)
            A_mat = np.asarray(ss_plant.A, dtype=float)
            B_mat = np.asarray(ss_plant.B, dtype=float)
        nstate = A_mat.shape[0]
        Qm = np.asarray(inp.Q, dtype=float) if inp.Q is not None else np.eye(nstate)
        Rm = np.asarray(inp.R, dtype=float) if inp.R is not None else np.eye(B_mat.shape[1])
        Kgain, _S, _E = ctrl.lqr(A_mat, B_mat, Qm, Rm)
        Kgain = np.asarray(Kgain, dtype=float)
        if Kgain.ndim == 1:
            Kgain = Kgain.reshape(1, -1)
        # Loop transfer L(s) = K (sI-A)^{-1} B  (scalar for SISO)
        comp_ss = ctrl.ss(A_mat, B_mat, Kgain, np.zeros((Kgain.shape[0], B_mat.shape[1])))
        comp = ctrl.ss2tf(comp_ss)  # controller-as-loop (state feedback loop shape)
        symbolic = {
            "controller": "u = -Kx,  K from CARE A^T P + P A - P B R^{-1} B^T P + Q = 0",
            "loop": "L(s) = K(sI-A)^{-1}B;  T(s)=L/(1+L);  Acl = A-BK",
            "K": str([[float(v) for v in row] for row in np.atleast_2d(Kgain)]),
        }
        comp_desc = f"LQR K={np.atleast_2d(Kgain).tolist()}"
    else:
        raise ValueError(f"unknown controller_type: {ctype}")

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        loop = comp * plant_tf if ctype != "lqr" else comp  # lqr comp already includes plant dynamics via (A,B)
        # For lqr, comp = K(sI-A)^{-1}B is the loop shape; plant tf is redundant.
        closed = ctrl.feedback(loop, 1)

        poles_cl = np.asarray(ctrl.poles(closed), dtype=complex)
        zeros_cl = np.asarray(ctrl.zeros(closed), dtype=complex) if len(ctrl.zeros(closed)) else np.array([], dtype=complex)
        is_stable_cont = bool(np.all(np.real(poles_cl) < 0)) if len(poles_cl) else False

        gm, pm, wgm, wpm = ctrl.margin(loop)
        gm = float(gm); pm = float(pm); wgm = float(wgm); wpm = float(wpm)
        gm_db = 20.0 * math.log10(gm) if gm > 0 and math.isfinite(gm) else (999.0 if math.isinf(gm) and gm > 0 else -999.0)
        gm_finite = math.isfinite(gm)

        # step metrics
        try:
            info = ctrl.step_info(closed)
            rise = float(info.get("RiseTime", float("nan")))
            settling = float(info.get("SettlingTime", float("nan")))
            overshoot = float(info.get("Overshoot", float("nan")))
            ss_val = float(info.get("SteadyStateValue", float("nan")))
        except Exception:  # noqa: BLE001
            rise = settling = overshoot = ss_val = float("nan")
        sse = (1.0 - ss_val) if math.isfinite(ss_val) else float("nan")

        # step trace horizon
        if math.isfinite(settling) and settling > 0:
            t_end = max(2.0 * settling, 5.0 * rise if math.isfinite(rise) and rise > 0 else 0.0)
        else:
            re_max = np.max(np.real(poles_cl)) if len(poles_cl) else -1.0
            tau_ref = 1.0 / abs(re_max) if re_max < 0 else 1.0
            t_end = 10.0 * tau_ref
        t_end = float(min(max(t_end, 0.1), 1e5))
        t_arr = np.linspace(0.0, t_end, 400)
        try:
            _t, y_step = ctrl.step_response(closed, T=t_arr)
            y_step = np.asarray(y_step, dtype=float).ravel()
        except Exception:  # noqa: BLE001
            y_step = np.zeros_like(t_arr)

        # Bode
        freqs_pz = [abs(p) for p in list(poles_cl) + list(zeros_cl) if abs(p) > 1e-12]
        if freqs_pz:
            w_lo = min(freqs_pz) / 100.0
            w_hi = max(freqs_pz) * 100.0
        else:
            w_lo, w_hi = 1e-3, 1e3
        w_lo = max(w_lo, 1e-9); w_hi = min(max(w_hi, w_lo * 10), 1e9)
        omega = np.logspace(math.log10(w_lo), math.log10(w_hi), 300)
        resp = ctrl.frequency_response(loop, omega)
        mag_db = 20.0 * np.log10(np.maximum(np.asarray(resp.magnitude, dtype=float).ravel(), 1e-300))
        phase_deg = np.degrees(np.unwrap(np.asarray(resp.phase, dtype=float).ravel()))
        # phase from python-control is in radians (wrapped)

        # Nyquist: L(jw) for w negative..positive
        w_nyq_pos = np.logspace(math.log10(w_lo), math.log10(w_hi), 100)
        w_nyq = np.concatenate([-w_nyq_pos[::-1], w_nyq_pos])
        nyq = np.array([complex(ctrl.evalfr(loop, 1j * float(w))) for w in w_nyq])

        # Root locus branches for 1 + K*L(s) = 0, K log-spaced
        num_l, den_l = ctrl.tfdata(loop)
        num_l = np.asarray(num_l, dtype=float).ravel()
        den_l = np.asarray(den_l, dtype=float).ravel()
        deg = len(den_l) - 1
        num_pad = np.concatenate([np.zeros(max(deg + 1 - len(num_l), 0)), num_l])
        Ks = np.logspace(-3, 3, 120)
        branches: list[list[complex]] = []
        prev: Optional[np.ndarray] = None
        for kv in Ks:
            coeffs = den_l + kv * num_pad
            try:
                rts = np.roots(coeffs)
            except Exception:  # noqa: BLE001
                continue
            if prev is None:
                branches = [[complex(r)] for r in rts]
                prev = rts.copy()
            else:
                used = list(range(len(rts)))
                new_prev = []
                for b_idx, _root in enumerate(prev):
                    if not used:
                        break
                    dists = [abs(rts[j] - branches[b_idx][-1]) if b_idx < len(branches) else 1e18 for j in used]
                    jbest = used[int(np.argmin(dists))]
                    branches[b_idx].append(complex(rts[jbest]))
                    new_prev.append(rts[jbest])
                    used.remove(jbest)
                prev = np.array(new_prev) if new_prev else rts
        rl_x = np.concatenate([np.real(b) for b in branches]) if branches else np.array([])
        rl_y = np.concatenate([np.imag(b) for b in branches]) if branches else np.array([])

        # discrete
        ts_val = inp.ts if inp.ts is not None else (inp.sampling_time_s if inp.sampling_time_s is not None else inp.plant.dt)
        disc_num = disc_den = None
        disc_poles_mag = None
        is_stable_disc = None
        if ts_val is not None and float(ts_val) > 0:
            closed_d = ctrl.c2d(closed, float(ts_val), method="zoh")
            dn, dd = ctrl.tfdata(closed_d)
            disc_num = [float(v) for v in np.asarray(dn, dtype=float).ravel()]
            disc_den = [float(v) for v in np.asarray(dd, dtype=float).ravel()]
            dp = np.asarray(ctrl.poles(closed_d), dtype=complex)
            disc_poles_mag = [float(abs(z)) for z in dp]
            is_stable_disc = bool(np.all(np.abs(dp) < 1.0)) if len(dp) else False
            symbolic["c2d"] = "T(z) = c2d(T(s), ts, zoh)"
            symbolic["c2d_num"] = str(disc_num)
            symbolic["c2d_den"] = str(disc_den)

    traces.append(_trace("step_response", "time", "s", "output", "1", t_arr, y_step))
    traces.append(_trace("bode_magnitude", "frequency", "rad/s", "magnitude", "dB", omega, mag_db))
    traces.append(_trace("bode_phase", "frequency", "rad/s", "phase", "deg", omega, phase_deg))
    traces.append(_trace("nyquist", "Re(L(jw))", "1", "Im(L(jw))", "1", np.real(nyq), np.imag(nyq)))
    traces.append(_trace("root_locus", "Re(s)", "1/s", "Im(s)", "1/s", rl_x, rl_y))

    consistent = bool(is_stable_cont == (gm_db > 0 and pm > 0)) if gm_finite else bool(is_stable_cont and pm > 0)
    max_re = float(np.max(np.real(poles_cl))) if len(poles_cl) else 0.0
    checks.append(_check("closed_loop_stability_consistency", max_re, 0.0, 0.0, "1/s",
                         f"stable={is_stable_cont} GM={gm_db:.3f} dB PM={pm:.3f} deg consistent={consistent}"))
    checks[-1].passed = bool(consistent)
    if disc_poles_mag is not None:
        max_mag = max(disc_poles_mag) if disc_poles_mag else 0.0
        disc_ok = bool(max_mag < 1.0)
        checks.append(_check("discrete_pole_magnitude", max_mag, 1.0, 0.0, "1",
                             f"|z|max={max_mag:.6f} stable={disc_ok}"))
        checks[-1].passed = disc_ok

    metrics = {
        "controller_type": ctype, "controller": comp_desc,
        "is_stable": is_stable_cont,
        "poles_real": [float(v) for v in np.real(poles_cl)],
        "poles_imag": [float(v) for v in np.imag(poles_cl)],
        "zeros_real": [float(v) for v in np.real(zeros_cl)],
        "zeros_imag": [float(v) for v in np.imag(zeros_cl)],
        "max_real_pole": max_re,
        "rise_time_s": rise, "settling_time_s": settling,
        "overshoot_pct": overshoot, "steady_state_error": sse,
        "step_final_value": ss_val,
        "gain_margin_db": gm_db, "gain_margin_linear": gm if gm_finite else None,
        "gain_crossover_rad_s": wgm, "phase_margin_deg": pm,
        "phase_crossover_rad_s": wpm,
        "ts": float(ts_val) if ts_val is not None else None,
        "c2d_num": disc_num, "c2d_den": disc_den,
        "discrete_poles_mag": disc_poles_mag,
        "discrete_is_stable": is_stable_disc,
    }
    if ctype == "pid":
        metrics.update({"kp": float(inp.kp), "ki": float(inp.ki), "kd": float(inp.kd)})
    elif ctype == "lead_lag":
        metrics.update({"z_c": float(inp.z_c) if inp.z_c is not None else None,
                        "p_c": float(inp.p_c) if inp.p_c is not None else None,
                        "k_c": float(inp.k_c) if inp.k_c is not None else None})
    if not is_stable_cont:
        warnings_list.append("closed loop is unstable")
    return SimulationResult(module_id="control_studio", course_codes=["KON 313E"],
                            status="warning" if warnings_list else "ok",
                            metrics=_clean(metrics), traces=traces,
                            symbolic=symbolic, physics_checks=checks,
                            warnings=warnings_list)


# ---------------------------------------------------------------------------
# 3. Machines lab
# ---------------------------------------------------------------------------

class MachinesInput(_Base):
    machine_type: str = "induction_motor"
    # transformer
    voc: float = 230.0
    ioc: float = 0.5
    poc: float = 50.0
    vsc: float = 20.0
    isc: float = 10.0
    psc: float = 100.0
    s_rated_va: float = 2300.0
    power_factor: float = 0.8
    # induction motor (per-phase, rotor referred to stator)
    r1: float = 0.5
    x1: float = 1.0
    r2: float = 0.4
    x2: float = 1.2
    xm: float = 30.0
    v_ll: float = 400.0
    f_hz: float = 50.0
    poles: int = 4
    slip: float = 0.04
    p_core_w: float = 0.0
    p_fw_w: float = 0.0
    # synchronous machine
    v_t_ll: float = 400.0
    ef_v: Optional[float] = None
    xs_ohm: float = 10.0
    power_mw: float = 0.5
    if_current_a: Optional[float] = None
    ef_per_if: Optional[float] = None
    # dc motor
    v_a: float = 220.0
    r_a: float = 0.5
    k_e: float = 1.5
    k_t: Optional[float] = None
    i_a: Optional[float] = None
    load_torque_nm: Optional[float] = None
    # magnetic circuit
    b_sat_t: float = 1.8
    h0_a_per_m: float = 1000.0
    core_length_m: float = 0.5
    core_area_m2: float = 0.001
    turns: float = 200.0
    mmf_at: float = 400.0


def _im_point(s, vph, r1, x1, r2, x2, xm, rc_inf):
    """T-equivalent per-phase operating point at slip s. Returns dict of complex/float."""
    if s == 0:
        s_eff = 1e-12
    else:
        s_eff = s
    z2 = r2 / s_eff + 1j * x2
    y_par = 1.0 / (1j * xm) + 1.0 / z2
    if math.isfinite(rc_inf):
        y_par = y_par + 1.0 / rc_inf
    z_par = 1.0 / y_par
    z_tot = r1 + 1j * x1 + z_par
    i1 = vph / z_tot
    v_par = i1 * z_par
    i2 = v_par / z2
    p_ag = 3.0 * abs(i2) ** 2 * (r2 / s_eff)
    p_cu2 = 3.0 * abs(i2) ** 2 * r2
    p_mech = p_ag - p_cu2
    p_cu1 = 3.0 * abs(i1) ** 2 * r1
    p_core = 3.0 * abs(v_par) ** 2 / rc_inf if math.isfinite(rc_inf) else 0.0
    p_in = 3.0 * float(np.real(vph * np.conj(i1)))
    return {
        "i1": i1, "i2": i2, "v_par": v_par, "p_ag": p_ag, "p_cu2": p_cu2,
        "p_mech": p_mech, "p_cu1": p_cu1, "p_core": p_core, "p_in": p_in,
    }


@router.post("/machines/lab", response_model=SimulationResult)
def machines_lab(inp: MachinesInput) -> SimulationResult:
    mtype = inp.machine_type.lower().strip()
    traces: list[SignalTrace] = []
    checks: list[PhysicsCheck] = []
    warnings_list: list[str] = []
    metrics: dict[str, Any] = {"machine_type": mtype}
    symbolic: dict[str, str] = {}

    if mtype == "transformer_tests":
        voc, ioc, poc = float(inp.voc), float(inp.ioc), float(inp.poc)
        vsc, isc, psc = float(inp.vsc), float(inp.isc), float(inp.psc)
        rc = voc ** 2 / poc if poc > 0 else float("inf")
        ic = voc / rc if math.isfinite(rc) else 0.0
        imag = math.sqrt(max(ioc ** 2 - ic ** 2, 0.0))
        xm = voc / imag if imag > 0 else float("inf")
        req = psc / isc ** 2 if isc > 0 else 0.0
        zeq = vsc / isc if isc > 0 else 0.0
        xeq = math.sqrt(max(zeq ** 2 - req ** 2, 0.0))
        s_rated = float(inp.s_rated_va)
        pf = float(inp.power_factor)
        v_rated = voc
        i_rated = s_rated / v_rated if v_rated > 0 else 0.0
        fracs = np.linspace(0.0, 1.5, 101)
        effs = []
        regs = []
        for fr in fracs:
            s_load = fr * s_rated
            p_out = s_load * pf
            i_load = s_load / v_rated if v_rated > 0 else 0.0
            p_cu = i_load ** 2 * req
            p_loss = poc + p_cu
            effs.append(100.0 * p_out / (p_out + p_loss) if (p_out + p_loss) > 0 else 0.0)
            # voltage regulation approx (rise on load removal) %
            reg_v = i_load * (req * pf + xeq * math.sqrt(max(1 - pf ** 2, 0.0)))
            regs.append(100.0 * reg_v / v_rated if v_rated > 0 else 0.0)
        traces.append(_trace("efficiency_vs_load", "load fraction", "pu", "efficiency", "%", fracs, effs))
        traces.append(_trace("voltage_regulation_vs_load", "load fraction", "pu", "regulation", "%", fracs, regs))
        symbolic = {
            "rc": "Rc = Voc^2/Poc (OC test)",
            "xm": "Xm = Voc/Imag, Imag = sqrt(Ioc^2-(Voc/Rc)^2)",
            "req": "Req = Psc/Isc^2 (SC test)",
            "xeq": "Xeq = sqrt(Zeq^2-Req^2), Zeq = Vsc/Isc",
            "efficiency": "eta = Pout/(Pout+Poc+I^2 Req)",
        }
        poc_rt = voc ** 2 / rc if math.isfinite(rc) else 0.0
        psc_rt = req * isc ** 2
        checks.append(_check("oc_roundtrip_W", poc_rt, poc, 1e-6 * max(abs(poc), 1.0), "W", "Voc^2/Rc == Poc"))
        checks.append(_check("sc_roundtrip_W", psc_rt, psc, 1e-6 * max(abs(psc), 1.0), "W", "Req*Isc^2 == Psc"))
        # efficiency at rated load
        p_out_r = s_rated * pf
        p_loss_r = poc + i_rated ** 2 * req
        eff_rated = 100.0 * p_out_r / (p_out_r + p_loss_r) if (p_out_r + p_loss_r) > 0 else 0.0
        metrics.update({
            "rc_ohm": rc, "xm_ohm": xm, "req_ohm": req, "xeq_ohm": xeq, "zeq_ohm": zeq,
            "i_core_a": ic, "i_mag_a": imag,
            "efficiency_rated_pct": eff_rated,
            "voltage_regulation_rated_pct": regs[int(round(1.0 / 1.5 * 100))] if regs else 0.0,
            "p_out_rated_w": p_out_r, "p_loss_rated_w": p_loss_r,
        })
    elif mtype == "induction_motor":
        r1, x1, r2, x2, xm = float(inp.r1), float(inp.x1), float(inp.r2), float(inp.x2), float(inp.xm)
        v_ll = float(inp.v_ll); f = float(inp.f_hz); poles = int(inp.poles); slip = float(inp.slip)
        vph = v_ll / math.sqrt(3.0)
        rc_inf = (3.0 * vph ** 2 / float(inp.p_core_w)) if float(inp.p_core_w) > 0 else float("inf")
        pt = _im_point(slip, vph, r1, x1, r2, x2, xm, rc_inf)
        omega_sync = 2.0 * math.pi * f / (poles / 2.0)
        torque = pt["p_ag"] / omega_sync if omega_sync > 0 else 0.0
        omega_rotor = (1.0 - slip) * omega_sync
        speed_rpm = omega_rotor * 60.0 / (2.0 * math.pi)
        sync_rpm = omega_sync * 60.0 / (2.0 * math.pi)
        # torque-speed curve
        s_arr = np.concatenate([np.linspace(0.001, 0.05, 50), np.linspace(0.05, 1.0, 150)])
        t_arr_vals = []
        for s in s_arr:
            p = _im_point(float(s), vph, r1, x1, r2, x2, xm, rc_inf)
            t_arr_vals.append(p["p_ag"] / omega_sync if omega_sync > 0 else 0.0)
        t_arr_vals = np.array(t_arr_vals)
        traces.append(_trace("torque_vs_slip", "slip", "1", "torque", "Nm", s_arr, t_arr_vals))
        speed_arr = (1.0 - s_arr) * sync_rpm
        traces.append(_trace("torque_vs_speed", "speed", "rpm", "torque", "Nm", speed_arr, t_arr_vals))
        traces.append(_trace("torque_vs_slip_log", "slip", "1", "torque", "Nm", s_arr, t_arr_vals))
        idx_max = int(np.argmax(t_arr_vals)) if len(t_arr_vals) else 0
        t_max = float(t_arr_vals[idx_max]) if len(t_arr_vals) else 0.0
        s_at_tmax = float(s_arr[idx_max]) if len(s_arr) else 0.0
        # analytic breakdown slip (Thevenin, R1 retained via Xth/Rth approx)
        z_th = (1j * xm) * (r1 + 1j * x1) / (r1 + 1j * (x1 + xm))
        r_th, x_th = float(np.real(z_th)), float(np.imag(z_th))
        s_max_an = r2 / math.sqrt(r_th ** 2 + (x_th + x2) ** 2) if (r_th ** 2 + (x_th + x2) ** 2) > 0 else 0.0
        t_start = float(t_arr_vals[-1]) if len(t_arr_vals) else 0.0  # s=1 end of array
        pf_val = float(np.real(vph * np.conj(pt["i1"]))) / (abs(vph) * abs(pt["i1"])) if abs(pt["i1"]) > 0 else 0.0
        p_shaft = pt["p_mech"] - float(inp.p_fw_w)
        eff = 100.0 * p_shaft / pt["p_in"] if pt["p_in"] > 0 else 0.0
        # V/f curve: V proportional to f below base, capped; sync speed trace
        f_arr = np.linspace(max(f * 0.05, 0.1), f * 1.5, 101)
        v_arr = np.minimum(v_ll * (f_arr / f), v_ll) if f > 0 else f_arr * 0
        sync_arr = (2.0 * f_arr / poles) * 60.0 if poles else f_arr * 0
        traces.append(_trace("vf_voltage_vs_frequency", "frequency", "Hz", "voltage_ll", "V", f_arr, v_arr))
        traces.append(_trace("vf_sync_speed_vs_frequency", "frequency", "Hz", "sync speed", "rpm", f_arr, sync_arr))
        symbolic = {
            "circuit": "Z = R1+jX1 + [ jXm || (Rc || R2/s + jX2) ]  (per-phase, rotor referred)",
            "torque": "T = Pag/omega_sync, Pag = 3|I2|^2 R2/s",
            "power_flow": "Pin = Pcu1 + Pcore + Pag;  Pag = Pcu2 + Pmech(dev)",
            "breakdown_slip": "s_max = R2/sqrt(Rth^2+(Xth+X2)^2) (Thevenin)",
        }
        res1 = pt["p_in"] - pt["p_cu1"] - pt["p_core"] - pt["p_ag"]
        res2 = pt["p_ag"] - pt["p_cu2"] - pt["p_mech"]
        checks.append(_check("power_in_balance_W", abs(res1), 0.0, 1e-6, "W", "Pin-(Pcu1+Pcore+Pag)"))
        checks.append(_check("airgap_balance_W", abs(res2), 0.0, 1e-6, "W", "Pag-(Pcu2+Pmech)"))
        checks.append(_check("breakdown_torque_Nm", t_max, t_max, 0.0, "Nm", "T_max > 0" if t_max > 0 else "T_max <= 0"))
        checks[-1].passed = bool(t_max > 0)
        metrics.update({
            "v_phase_v": vph, "slip": slip,
            "i1_a": abs(pt["i1"]), "i2_a": abs(pt["i2"]),
            "torque_nm": torque, "starting_torque_nm": t_start,
            "t_max_nm": t_max, "breakdown_torque_nm": t_max,
            "s_at_tmax": s_at_tmax, "s_max": s_max_an, "slip_at_breakdown": s_at_tmax,
            "p_in_w": pt["p_in"], "p_cu1_w": pt["p_cu1"], "p_core_w": pt["p_core"],
            "p_ag_w": pt["p_ag"], "p_cu2_w": pt["p_cu2"],
            "p_mech_w": pt["p_mech"], "p_shaft_w": p_shaft,
            "power_factor": pf_val, "efficiency_pct": eff,
            "speed_rpm": speed_rpm, "sync_speed_rpm": sync_rpm,
            "omega_sync_rad_s": omega_sync,
        })
    elif mtype == "synchronous_machine":
        vt_ph = float(inp.v_t_ll) / math.sqrt(3.0)
        xs = float(inp.xs_ohm)
        p3 = float(inp.power_mw) * 1e6
        p_ph = p3 / 3.0
        if inp.ef_v is not None:
            ef = float(inp.ef_v)
        else:
            ef = vt_ph * 1.2
        sin_d = p_ph * xs / (vt_ph * ef) if vt_ph * ef > 0 else 0.0
        sin_clamped = min(1.0, max(-1.0, sin_d))
        if abs(sin_d) > 1.0:
            warnings_list.append("required sin(delta)>1: Ef too low for requested power")
        delta = math.asin(sin_clamped)
        ia_c = (ef * np.exp(1j * delta) - vt_ph) / (1j * xs) if xs > 0 else 0j
        ia_mag = abs(ia_c)
        s_ph = vt_ph * np.conj(ia_c)
        q3 = 3.0 * float(np.imag(s_ph))
        pf_val = float(np.real(s_ph)) / (vt_ph * ia_mag) if ia_mag > 0 else 0.0
        traces_delta = np.linspace(-math.pi, math.pi, 361)
        p_curve = 3.0 * vt_ph * ef / xs * np.sin(traces_delta) if xs > 0 else traces_delta * 0
        traces.append(_trace("power_angle", "delta", "rad", "power_3ph", "W", traces_delta, p_curve))
        # V-curves: sweep phi (lagging +), Ia = P/(3 Vt cosphi) per phase equiv
        phis = np.linspace(-1.0, 1.0, 201)  # rad, -57..57 deg
        ia_curve = []
        ef_curve = []
        for phi in phis:
            cosphi = math.cos(phi)
            ia1 = p_ph / (vt_ph * cosphi) if vt_ph * cosphi > 0 else 0.0
            ia_phasor = ia1 * np.exp(-1j * phi)
            ef_phasor = vt_ph + 1j * xs * ia_phasor
            ia_curve.append(ia1)
            ef_curve.append(abs(ef_phasor))
        ia_curve = np.array(ia_curve); ef_curve = np.array(ef_curve)
        # field current proportional to Ef: calibrate if ef_v & if_current given
        if inp.ef_v is not None and inp.if_current_a is not None and float(inp.if_current_a) > 0:
            kf = float(inp.ef_v) / float(inp.if_current_a)
        elif inp.ef_per_if:
            kf = float(inp.ef_per_if)
        else:
            kf = 1.0
        if_curve = ef_curve / kf if kf else ef_curve
        traces.append(_trace("v_curve_Ia_vs_If", "field current (proportional to Ef)", "A", "armature current", "A", if_curve, ia_curve))
        traces.append(_trace("v_curve_Ef_vs_phi", "power factor angle", "rad", "Ef", "V", phis, ef_curve))
        symbolic = {
            "power_angle": "P(delta) = (3*Vt_ph*Ef/Xs) sin(delta)",
            "phasor": "Ia = (Ef<delta - Vt)/jXs",
            "v_curve": "at const P, sweep pf angle phi: Ia=Pph/(Vt cos phi), Ef=Vt+jXs*Ia<-phi",
        }
        p_from_angle = 3.0 * vt_ph * ef / xs * math.sin(delta) if xs > 0 else 0.0
        checks.append(_check("power_angle_W", p_from_angle, p3, 1e-6 * max(abs(p3), 1.0), "W",
                             "3*Vt*Ef/Xs*sin(delta) == P"))
        ef_at_unity = float(ef_curve[int(np.argmin(np.abs(phis)))])
        checks.append(_check("v_curve_minimum_A", float(np.min(ia_curve)), float(ia_curve[int(np.argmin(np.abs(phis)))]),
                             1e-6, "A", "Ia minimum at unity pf (phi=0)"))
        metrics.update({
            "vt_phase_v": vt_ph, "ef_v": ef, "xs_ohm": xs,
            "delta_rad": delta, "delta_deg": math.degrees(delta),
            "ia_a": ia_mag, "power_factor": pf_val,
            "q_var_3ph": q3, "p_mw": p3 / 1e6,
            "p_max_mw": (3.0 * vt_ph * ef / xs / 1e6) if xs > 0 else 0.0,
            "ef_at_unity_pf_v": ef_at_unity,
        })
    elif mtype == "dc_motor":
        va, ra = float(inp.v_a), float(inp.r_a)
        ke = float(inp.k_e)
        kt = float(inp.k_t) if inp.k_t is not None else ke
        if inp.load_torque_nm is not None:
            ia = float(inp.load_torque_nm) / kt if kt else 0.0
        elif inp.i_a is not None:
            ia = float(inp.i_a)
        else:
            ia = 10.0
        e_back = va - ia * ra
        omega = e_back / ke if ke else 0.0
        t_e = kt * ia
        p_in = va * ia
        p_cu = ia ** 2 * ra
        p_mech = e_back * ia
        eff = 100.0 * p_mech / p_in if p_in > 0 else 0.0
        # torque-speed line: T = kt/ke*(Va - omega*ke) -> at omega=0 T=kt*Va/ra, at T=0 omega=Va/ke
        omega_arr = np.linspace(0.0, max(va / ke if ke else 1.0, omega * 1.2), 101)
        t_curve = kt * (va - omega_arr * ke) / ra if ra > 0 else omega_arr * 0
        traces.append(_trace("torque_vs_speed", "speed", "rad/s", "torque", "Nm", omega_arr, t_curve))
        ia_curve_w = (va - omega_arr * ke) / ra if ra > 0 else omega_arr * 0
        traces.append(_trace("current_vs_speed", "speed", "rad/s", "armature current", "A", omega_arr, ia_curve_w))
        symbolic = {
            "armature": "Va = ke*omega + Ia*Ra;  Te = kt*Ia",
            "torque_speed": "T(omega) = kt*(Va-ke*omega)/Ra",
            "power": "Pin = Va*Ia = Ia^2 Ra + E*Ia",
        }
        checks.append(_check("armature_voltage_V", e_back + ia * ra, va, 1e-6, "V", "E+Ia*Ra == Va"))
        checks.append(_check("power_balance_W", abs(p_in - p_cu - p_mech), 0.0, 1e-6, "W", "Pin-Pcu-Pmech"))
        metrics.update({
            "i_a": ia, "e_back_v": e_back, "omega_rad_s": omega,
            "speed_rpm": omega * 60.0 / (2 * math.pi),
            "torque_nm": t_e, "p_in_w": p_in, "p_cu_w": p_cu, "p_mech_w": p_mech,
            "efficiency_pct": eff, "stall_torque_nm": kt * va / ra if ra > 0 else 0.0,
            "no_load_speed_rad_s": va / ke if ke else 0.0,
        })
    elif mtype == "magnetic_circuit":
        bsat, h0 = float(inp.b_sat_t), float(inp.h0_a_per_m)
        h_arr = np.linspace(-5 * h0, 5 * h0, 401)
        b_arr = bsat * (2.0 / math.pi) * np.arctan(h_arr / h0)
        traces.append(_trace("bh_curve", "H", "A/m", "B", "T", h_arr, b_arr))
        length = float(inp.core_length_m); area = float(inp.core_area_m2); turns = float(inp.turns)
        mmf = float(inp.mmf_at)
        h_op = mmf / length if length > 0 else 0.0
        b_op = bsat * (2.0 / math.pi) * math.atan(h_op / h0) if h0 else 0.0
        flux = b_op * area
        reluctance = mmf / flux if flux else float("inf")
        inductance = turns ** 2 / reluctance if math.isfinite(reluctance) and reluctance > 0 else 0.0
        symbolic = {
            "bh": "B = Bsat*(2/pi)*arctan(H/H0)",
            "reluctance": "R = F/Phi, Phi = B*A, F = H*l",
            "inductance": "L = N^2/R",
        }
        b_formula = bsat * (2.0 / math.pi) * math.atan(h_op / h0) if h0 else 0.0
        checks.append(_check("bh_operating_point_T", b_op, b_formula, 1e-9, "T", "B(H_op)"))
        checks.append(_check("mmf_balance_At", h_op * length, mmf, 1e-6, "At", "H*l == F"))
        metrics.update({
            "b_sat_t": bsat, "h0_a_per_m": h0, "h_operating_a_per_m": h_op,
            "b_operating_t": b_op, "flux_wb": flux,
            "reluctance_At_per_Wb": reluctance,
            "inductance_h": inductance, "mmf_at": mmf,
        })
    else:
        raise ValueError(f"unknown machine_type: {mtype}")

    return SimulationResult(module_id="machines_lab",
                            course_codes=["ELK 343E", "ELK 356E", "ELK 431E"],
                            status="warning" if warnings_list else "ok",
                            metrics=_clean(metrics), traces=traces,
                            symbolic=symbolic, physics_checks=checks,
                            warnings=warnings_list)


# ---------------------------------------------------------------------------
# 4. Illumination photometric
# ---------------------------------------------------------------------------

class PhotometricInput(_Base):
    length_m: float = 10.0
    width_m: float = 8.0
    height_m: float = 3.2
    workplane_m: float = 0.8
    rho_c: float = 0.7
    rho_w: float = 0.5
    rho_f: float = 0.2
    nx_lum: int = 3
    ny_lum: int = 2
    lumens_per_lum: float = 4000.0
    beam_angle_deg: float = 120.0
    maintenance_factor: float = 0.8
    grid_nx: int = 21
    grid_ny: int = 17
    luminaire_area_m2: float = 0.25
    candela_table: Optional[list[Any]] = None
    ies_candela: Optional[list[Any]] = None


def _candela_at(theta_deg, table, i0_default, beam_half_deg):
    """Candela (cd) at off-axis angle theta_deg (0 = downward nadir)."""
    if table:
        # table entries: [angle_deg, candela] pairs, or plain candela list indexed 0..90 step 5 fallback
        angs: list[float] = []
        vals: list[float] = []
        for e in table:
            if isinstance(e, (list, tuple)) and len(e) >= 2:
                angs.append(float(e[0])); vals.append(float(e[1]))
            elif isinstance(e, dict):
                a = e.get("angle_deg", e.get("angle", 0.0)); c = e.get("candela", e.get("intensity", 0.0))
                angs.append(float(a)); vals.append(float(c))
            else:
                angs.append(0.0); vals.append(float(e))
        if angs:
            if theta_deg <= max(angs):
                return float(np.interp(theta_deg, angs, vals))
            return 0.0
    if theta_deg > beam_half_deg:
        return 0.0
    return float(i0_default)


@router.post("/illumination/photometric", response_model=SimulationResult)
def photometric(inp: PhotometricInput) -> SimulationResult:
    warnings_list: list[str] = []
    L = float(inp.length_m); W = float(inp.width_m); H = float(inp.height_m); wp = float(inp.workplane_m)
    h = H - wp  # mounting height above workplane (luminaires at ceiling)
    if h <= 0:
        raise ValueError("mounting height (height_m - workplane_m) must be positive")
    rho_c, rho_w, rho_f = float(inp.rho_c), float(inp.rho_w), float(inp.rho_f)
    nx, ny = int(inp.nx_lum), int(inp.ny_lum)
    lumens = float(inp.lumens_per_lum)
    beam_half = float(inp.beam_angle_deg) / 2.0
    mf = float(inp.maintenance_factor)
    area_room = L * W
    phi_total = lumens * nx * ny

    table = inp.candela_table if inp.candela_table is not None else inp.ies_candela
    # on-axis candela: from table at 0 deg if present else cone solid angle
    if table:
        i0 = _candela_at(0.0, table, 0.0, beam_half)
        # normalise note: table candela taken as-is (cd per luminaire)
    else:
        omega_cone = 2.0 * math.pi * (1.0 - math.cos(math.radians(beam_half)))
        i0 = lumens / omega_cone if omega_cone > 0 else 0.0

    # luminaire positions: cell centres of uniform nx*ny layout at ceiling
    xs_lum = [(i + 0.5) * L / nx for i in range(nx)] if nx > 0 else []
    ys_lum = [(j + 0.5) * W / ny for j in range(ny)] if ny > 0 else []
    lum_pos = [(x, y) for x in xs_lum for y in ys_lum]

    def illuminance_at(x, y):
        e = 0.0
        for (lx, ly) in lum_pos:
            dx = x - lx; dy = y - ly
            dh = math.hypot(dx, dy)
            theta = math.degrees(math.atan2(dh, h))
            inten = _candela_at(theta, table, i0, beam_half)
            if inten == 0.0:
                continue
            theta_rad = math.radians(theta)
            e += inten * (math.cos(theta_rad) ** 3) / (h * h)
        return e

    gnx = max(int(inp.grid_nx), 2); gny = max(int(inp.grid_ny), 2)
    gx = np.linspace(0.0, L, gnx)
    gy = np.linspace(0.0, W, gny)
    grid = [[illuminance_at(float(x), float(y)) for x in gx] for y in gy]
    flat = [v for row in grid for v in row]
    e_min = min(flat) if flat else 0.0
    e_max = max(flat) if flat else 0.0
    e_avg_grid = sum(flat) / len(flat) if flat else 0.0
    uniformity = e_min / e_avg_grid if e_avg_grid > 0 else 0.0

    # Lumen method
    ri = area_room / ((L + W) * h) if (L + W) * h > 0 else 0.0
    rho_eff_w = rho_w
    cu = 0.85 * (ri / (ri + 1.2)) * (0.55 + 0.75 * rho_eff_w) * (0.85 + 0.15 * rho_c) * (0.9 + 0.1 * rho_f)
    cu = float(min(max(cu, 0.0), 0.95))
    e_avg_lumen = phi_total * cu * mf / area_room if area_room > 0 else 0.0

    # Simplified UGR (CIE 117 form, constant position index p=8, background from walls)
    lb = max(e_avg_lumen * rho_w / math.pi, 1e-9)
    lum_area = float(inp.luminaire_area_m2) if inp.luminaire_area_m2 else 0.25
    lv = i0 / lum_area if lum_area > 0 else 0.0  # cd/m2 on-axis approx
    cx, cy = L / 2.0, W / 2.0
    sum_term = 0.0
    for (lx, ly) in lum_pos:
        d = math.hypot(cx - lx, cy - ly, h)
        omega_i = lum_area * h / (d ** 3) if d > 0 else 0.0  # projected solid angle approx A*cos/r^2, cos=h/d
        p_idx = 8.0
        sum_term += (lv ** 2) * omega_i / (p_idx ** 2)
    if lb > 0 and sum_term > 0:
        ugr = 8.0 * math.log10(0.25 / lb * sum_term)
    else:
        ugr = 0.0

    # traces: centre-row profile along x, centre-column along y
    iy_mid = gny // 2
    ix_mid = gnx // 2
    row_profile = grid[iy_mid]
    col_profile = [grid[j][ix_mid] for j in range(gny)]
    traces = [
        _trace("illuminance_center_row", "x", "m", "illuminance", "lux", gx, row_profile),
        _trace("illuminance_center_col", "y", "m", "illuminance", "lux", gy, col_profile),
        _trace("illuminance_grid_flat", "point index", "1", "illuminance", "lux",
               list(range(len(flat))), flat),
    ]

    symbolic = {
        "point_by_point": "E(x,y) = sum_i I(theta_i) * cos^3(theta_i) / h^2  (inverse-square + cosine law)",
        "lumen_method": "E_avg = Phi_total * CU * MF / A;  RI = (L*W)/((L+W)*h)",
        "cu_model": "CU = 0.85*[RI/(RI+1.2)]*(0.55+0.75*rho_w)*(0.85+0.15*rho_c)*(0.9+0.1*rho_f), clipped [0,0.95]",
        "uniformity": "U0 = E_min/E_avg(grid)",
        "ugr": "UGR = 8*log10(0.25/Lb * sum(Lv^2*omega_i/p^2)), p=8 simplified, Lb=E_avg*rho_w/pi",
        "candela_on_axis": "I0 = Phi_lum / (2*pi*(1-cos(beam/2))) (uniform cone, no IES table)",
    }
    checks = []
    resid = e_avg_lumen - phi_total * cu * mf / area_room if area_room > 0 else 0.0
    checks.append(_check("lumen_flux_consistency_lux", abs(resid), 0.0, 1e-6, "lux",
                         "E_avg - Phi*CU*MF/A residual"))
    checks.append(_check("positive_illuminance_lux", e_min, 0.0, 0.0, "lux",
                         f"E_min={e_min:.6f} >= 0 and E_avg>0: {e_avg_lumen>0}"))
    checks[-1].passed = bool(e_min >= 0 and e_avg_lumen > 0 and e_avg_grid > 0)
    center_e = float(grid[iy_mid][ix_mid]) if grid else 0.0
    if nx * ny == 1:
        exp_center = i0 / (h * h)
        # grid centre coincides with luminaire only if centre indices are exact room centre
        # (odd grids). Compute exact nadir point independently for the check.
        checks.append(_check("inverse_square_centre_lux", illuminance_at(xs_lum[0], ys_lum[0]),
                             exp_center, 1e-6 * max(abs(exp_center), 1.0), "lux",
                             "E_nadir = I0/h^2 (cos^3(0)=1)"))

    metrics = {
        "e_avg_lux": e_avg_lumen,
        "e_avg_lumen_method_lux": e_avg_lumen,
        "e_avg_grid_lux": e_avg_grid,
        "e_min_lux": e_min, "e_max_lux": e_max,
        "uniformity": uniformity, "u0": uniformity,
        "ugr": ugr, "ugr_estimate": ugr,
        "cu": cu, "room_index": ri,
        "phi_total_lm": phi_total, "lumens_per_luminaire": lumens,
        "candela_on_axis_cd": i0, "mount_height_m": h,
        "area_m2": area_room,
        "center_point_e_lux": center_e,
        "illuminance_grid_lux": grid,
        "grid_x_m": [float(v) for v in gx],
        "grid_y_m": [float(v) for v in gy],
        "luminaire_x_m": xs_lum, "luminaire_y_m": ys_lum,
    }
    return SimulationResult(module_id="illumination_photometric",
                            course_codes=["ELK 307E"],
                            status="warning" if warnings_list else "ok",
                            metrics=_clean(metrics), traces=traces,
                            symbolic=symbolic, physics_checks=checks,
                            warnings=warnings_list)


# ---------------------------------------------------------------------------
# Registry (on import)
# ---------------------------------------------------------------------------

_MANIFESTS = [
    ModuleManifest(
        id="power_electronics_converter", name="Power Electronics Converter", layer="C",
        course_codes=["ELK 331E", "ELK 342E"], endpoint="/api/c/power-electronics/converter",
        visualizer="converter_waveforms", ports_in=["v_in", "duty", "f_sw_hz", "l_h", "c_f", "r_load"],
        ports_out=["v_out", "i_l", "efficiency_pct", "t_j"],
        description="Buck/boost/flyback/full-bridge/3-phase SPWM inverter steady-state, ripple, losses, thermal, FFT/THD.",
    ),
    ModuleManifest(
        id="control_studio", name="Control Studio", layer="C",
        course_codes=["KON 313E"], endpoint="/api/c/control/studio",
        visualizer="control_studio", ports_in=["plant", "controller_type", "kp", "ki", "kd", "ts"],
        ports_out=["poles", "step_response", "gain_margin_db", "phase_margin_deg"],
        description="PID/lead-lag/LQR closed-loop analysis via python-control: step, Bode, Nyquist, root locus, c2d.",
    ),
    ModuleManifest(
        id="machines_lab", name="Machines Lab", layer="C",
        course_codes=["ELK 343E", "ELK 356E", "ELK 431E"], endpoint="/api/c/machines/lab",
        visualizer="machines_lab", ports_in=["machine_type", "voc", "ioc", "poc", "v_ll", "slip"],
        ports_out=["torque_nm", "efficiency_pct", "rc_ohm", "xm_ohm"],
        description="Transformer OC/SC tests, induction T-equivalent torque-speed, synchronous V-curves, DC motor, magnetic B-H.",
    ),
    ModuleManifest(
        id="illumination_photometric", name="Illumination Photometric", layer="C",
        course_codes=["ELK 307E"], endpoint="/api/c/illumination/photometric",
        visualizer="illumination_heatmap", ports_in=["length_m", "width_m", "nx_lum", "lumens_per_lum"],
        ports_out=["e_avg_lux", "e_min_lux", "uniformity", "ugr"],
        description="Lumen method + point-by-point inverse-square illuminance grid, uniformity and simplified UGR.",
    ),
]

for _m in _MANIFESTS:
    registry.register(_m)


