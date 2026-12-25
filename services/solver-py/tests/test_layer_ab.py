"""Tests for VoltCore Layer A & B engineering solvers (ITU ELKE_LS Sem. 1-4)."""
from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from voltcore.app import app
from voltcore.layers.layer_ab import parse_ltspice_asc
from voltcore.registry import registry

client = TestClient(app)

EPS0 = 8.8541878128e-12
VT = 0.025852


def post(path, payload):
    r = client.post(path, json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ok", body
    assert body["metrics"], "metrics must be populated"
    assert body["traces"], "traces must be populated"
    assert body["symbolic"], "symbolic must be populated"
    assert body["physics_checks"], "physics_checks must be populated"
    for tr in body["traces"]:
        assert len(tr["x"]) == len(tr["y"]) > 0
    return body


def check(body, name):
    for c in body["physics_checks"]:
        if c["name"] == name:
            return c
    raise AssertionError(f"missing physics check {name}: {[c['name'] for c in body['physics_checks']]}")


def trace(body, name):
    for t in body["traces"]:
        if t["name"] == name:
            return t
    raise AssertionError(f"missing trace {name}: {[t['name'] for t in body['traces']]}")


# ---------------------------------------------------------------- registry
def test_all_nine_modules_registered():
    ids = {m.id for m in registry.list_all()}
    expected = {
        "ab_state_space", "ab_measurement_uncertainty", "ab_monte_carlo",
        "ab_pid_sandbox", "ab_circuit_mna", "ab_digital_fsm",
        "ab_electronics_analog", "ab_dsp_pole_zero", "ab_em_field_2d",
    }
    assert expected <= ids
    for m in registry.list_all():
        if m.id in expected:
            assert m.layer in ("A", "B")
            assert m.endpoint.startswith("/api/ab/")
            assert m.course_codes


# ---------------------------------------------------------------- state-space
def test_state_space_trace_det_identities():
    body = post("/api/ab/symbolic/state-space", {
        "A": [[0.0, 1.0], [-2.0, -0.5]],
        "B": [[0.0], [1.0]],
        "C": [[1.0, 0.0]],
        "D": [[0.0]],
        "x0": [1.0, 0.0],
        "t_end": 5.0,
    })
    assert body["module_id"] == "ab_state_space"
    assert "MAT 103E" in body["course_codes"]
    assert check(body, "trace_identity")["measured"] < 1e-9
    assert check(body, "trace_identity")["passed"]
    assert check(body, "det_identity")["measured"] < 1e-9
    assert check(body, "det_identity")["passed"]
    assert len(body["metrics"]["eigenvalues"]) == 2
    assert "exp_At_latex" in body["symbolic"]
    assert "transfer_function_latex" in body["symbolic"]
    assert trace(body, "x1")["x"][-1] == pytest.approx(5.0)
    assert trace(body, "phase_x2_vs_x1")


def test_state_space_default_system():
    body = post("/api/ab/symbolic/state-space", {})
    assert body["metrics"]["stable"] is True
    assert check(body, "det_identity")["passed"]


# ---------------------------------------------------------------- uncertainty
def test_uncertainty_propagation_fit_and_nernst():
    xs = [0.0, 1.0, 2.0, 3.0, 4.0]
    body = post("/api/ab/measurement/uncertainty", {
        "expression": "V / I",
        "variables": {"V": {"value": 10.0, "sigma": 0.1},
                      "I": {"value": 2.0, "sigma": 0.02}},
        "x_data": xs,
        "y_data": [2 * x + 1 for x in xs],
        "E0": 1.10, "n": 2, "Q": 10.0, "T_K": 298.15,
    })
    assert body["metrics"]["f_value"] == pytest.approx(5.0)
    expected_sigma = math.sqrt((0.1 / 2.0) ** 2 + (10.0 * 0.02 / 4.0) ** 2)
    assert body["metrics"]["sigma_f"] == pytest.approx(expected_sigma, rel=1e-9)
    assert check(body, "gaussian_vs_monte_carlo_std")["passed"]
    assert body["metrics"]["slope"] == pytest.approx(2.0, abs=1e-9)
    assert body["metrics"]["intercept"] == pytest.approx(1.0, abs=1e-9)
    assert body["metrics"]["r_squared"] == pytest.approx(1.0, abs=1e-9)
    expected_e = 1.10 - (8.31446261815324 * 298.15) / (2 * 96485.33212) * math.log(10.0)
    assert body["metrics"]["nernst_potential_V"] == pytest.approx(expected_e, rel=1e-9)
    assert trace(body, "fit")


# ---------------------------------------------------------------- monte-carlo
def test_monte_carlo_rc_and_weibull():
    body = post("/api/ab/stats/monte-carlo", {
        "R": 1000.0, "C": 1e-6, "tolerance_pct": 5.0,
        "n_runs": 5000, "seed": 42, "beta": 2.0, "eta": 1000.0,
    })
    m = body["metrics"]
    nominal = 1000.0 * 1e-6
    assert m["nominal"] == pytest.approx(nominal)
    assert m["mean"] == pytest.approx(nominal, rel=0.02)
    assert m["ci95_low"] <= m["mean"] <= m["ci95_high"]
    assert m["mtbf"] == pytest.approx(1000.0 * math.gamma(1.5), rel=1e-9)
    assert check(body, "empirical_vs_analytic_std")["passed"]
    assert len(trace(body, "histogram")["y"]) == 50
    rel = trace(body, "weibull_reliability")
    assert rel["y"][0] == pytest.approx(1.0)
    assert rel["y"][-1] == pytest.approx(math.exp(-4.0), abs=1e-3)


def test_monte_carlo_divider_and_cap():
    body = post("/api/ab/stats/monte-carlo", {
        "R1": 1000.0, "R2": 1000.0, "Vin": 10.0, "tolerance_pct": 10.0,
        "n_runs": 4000, "seed": 7,
    })
    assert body["metrics"]["nominal"] == pytest.approx(5.0)
    assert body["metrics"]["mean"] == pytest.approx(5.0, rel=0.02)


# ---------------------------------------------------------------- PID
def test_pid_sandbox_tracking_and_c_code():
    body = post("/api/ab/embedded/pid-sandbox", {
        "kp": 2.0, "ki": 1.0, "kd": 0.1, "dt": 0.01,
        "setpoint": 1.0, "tau": 1.0, "gain": 1.0, "steps": 1000,
    })
    m = body["metrics"]
    assert m["final_value"] == pytest.approx(1.0, abs=0.02)
    assert check(body, "steady_state_error")["passed"]
    c_code = body["symbolic"]["c_code"]
    assert "PID_Compute" in c_code and "2f" in c_code
    checklist = m["standards_checklist"]
    assert checklist["anti_windup_present"] == "pass"
    assert checklist["iec_61508_safe_state"] == "pass"
    out = trace(body, "output")
    assert out["y"][-1] == pytest.approx(1.0, abs=0.02)
    sp = trace(body, "setpoint")
    assert all(v == 1.0 for v in sp["y"])


# ---------------------------------------------------------------- MNA
DIVIDER = {
    "circuit": {
        "name": "divider", "ground_node": "0",
        "components": [
            {"id": "V1", "kind": "V", "nodes": ["in", "0"], "value": 10.0},
            {"id": "R1", "kind": "R", "nodes": ["in", "out"], "value": 1000.0},
            {"id": "R2", "kind": "R", "nodes": ["out", "0"], "value": 1000.0},
        ],
    },
    "mode": "dc",
}


def test_mna_dc_divider_kcl_and_power():
    body = post("/api/ab/circuit/mna", DIVIDER)
    vout = body["metrics"]["node_voltages"]["out"]["real"]
    assert vout == pytest.approx(5.0, abs=1e-9)
    kcl = check(body, "kcl_residual")
    assert kcl["measured"] < 1e-9 and kcl["passed"]
    p = check(body, "power_balance")
    assert p["measured"] < 1e-6 and p["passed"]
    assert body["metrics"]["power_generated_w"] == pytest.approx(
        body["metrics"]["power_dissipated_w"], abs=1e-6)
    # 10 V across 2 kOhm total -> 50 mW generated and dissipated.
    assert body["metrics"]["power_dissipated_w"] == pytest.approx(0.05, abs=1e-9)


def test_mna_dc_bridge_kcl():
    # Balanced bridge: each arm 1k/1k under 10 V -> midpoints both at 5 V.
    bridge = {
        "circuit": {"name": "bridge", "ground_node": "0", "components": [
            {"id": "V1", "kind": "V", "nodes": ["top", "0"], "value": 10.0},
            {"id": "Ra", "kind": "R", "nodes": ["top", "midL"], "value": 1000.0},
            {"id": "Rb", "kind": "R", "nodes": ["midL", "0"], "value": 1000.0},
            {"id": "Rc", "kind": "R", "nodes": ["top", "midR"], "value": 2000.0},
            {"id": "Rd", "kind": "R", "nodes": ["midR", "0"], "value": 2000.0},
            {"id": "Rbr", "kind": "R", "nodes": ["midL", "midR"], "value": 1000.0},
        ]},
        "mode": "dc",
    }
    body = post("/api/ab/circuit/mna", bridge)
    v = body["metrics"]["node_voltages"]
    assert v["midL"]["real"] == pytest.approx(5.0, abs=1e-9)
    assert v["midR"]["real"] == pytest.approx(5.0, abs=1e-9)
    assert check(body, "kcl_residual")["measured"] < 1e-9


def test_mna_ac_series_rlc_resonance():
    R, L, C = 10.0, 1e-3, 1e-6
    f0 = 1.0 / (2 * math.pi * math.sqrt(L * C))
    body = post("/api/ab/circuit/mna", {
        "circuit": {"name": "series RLC", "ground_node": "0", "components": [
            {"id": "V1", "kind": "VAC", "nodes": ["in", "0"], "value": 1.0},
            {"id": "R1", "kind": "R", "nodes": ["in", "n1"], "value": R},
            {"id": "L1", "kind": "L", "nodes": ["n1", "n2"], "value": L},
            {"id": "C1", "kind": "C", "nodes": ["n2", "0"], "value": C},
        ]},
        "mode": "ac", "freq_hz": f0,
    })
    z = body["metrics"]["input_impedance"]
    assert abs(z["real"] - R) < 1e-6
    assert abs(z["imag"]) < 1e-6
    assert check(body, "kcl_residual")["measured"] < 1e-9
    assert trace(body, "node_voltage_phase")


def test_mna_transient_rc_step_and_energy():
    R, C = 1000.0, 1e-6
    tau = R * C
    body = post("/api/ab/circuit/mna", {
        "circuit": {"name": "RC step", "ground_node": "0", "components": [
            {"id": "V1", "kind": "V", "nodes": ["in", "0"], "value": 5.0},
            {"id": "R1", "kind": "R", "nodes": ["in", "out"], "value": R},
            {"id": "C1", "kind": "C", "nodes": ["out", "0"], "value": C},
        ]},
        "mode": "transient", "t_end": 5 * tau, "dt": tau / 500.0,
    })
    v = trace(body, "V_out")
    expected_final = 5.0 * (1 - math.exp(-5.0))
    assert v["y"][-1] == pytest.approx(expected_final, rel=0.01)
    energy = check(body, "energy_balance")
    assert energy["measured"] < 0.01 and energy["passed"]
    assert check(body, "kcl_residual_final")["passed"]


def test_mna_thevenin_equivalent():
    payload = dict(DIVIDER)
    payload["thevenin_nodes"] = ["out", "0"]
    body = post("/api/ab/circuit/mna", payload)
    th = body["metrics"]["thevenin"]
    # R2 is the load removed at the port: Vth = open-circuit 10 V, Rth = R1.
    assert th["Vth"] == pytest.approx(10.0, abs=1e-9)
    assert th["Rth"] == pytest.approx(1000.0, abs=1e-6)
    assert th["In"] == pytest.approx(0.01, abs=1e-12)
    assert th["Rn"] == pytest.approx(th["Rth"])
    assert check(body, "thevenin_norton_consistency")["passed"]


ASC_SAMPLE = """Version 4
SHEET 1 880 680
WIRE 96 48 96 96
WIRE 320 96 224 96
SYMBOL res R1 160 80 R0
SYMATTR InstName R1
SYMATTR Value 1k
SYMBOL cap C1 224 96 R0
SYMATTR InstName C1
SYMATTR Value 10u
SYMBOL voltage V1 96 48 R0
SYMATTR InstName V1
SYMATTR Value 5
TEXT 96 200 Left 2 !.tran 10m
"""


def test_ltspice_asc_parser_unit():
    parsed = parse_ltspice_asc(ASC_SAMPLE)
    by_id = {c["id"]: c for c in parsed["components"]}
    assert by_id["R1"]["kind"] == "R"
    assert by_id["R1"]["value"] == pytest.approx(1000.0)
    assert by_id["C1"]["kind"] == "C"
    assert by_id["C1"]["value"] == pytest.approx(10e-6)
    assert by_id["V1"]["value"] == pytest.approx(5.0)
    assert any(".tran" in d for d in parsed["directives"])


def test_ltspice_import_endpoint():
    body = post("/api/ab/circuit/ltspice-import", {"ltspice_asc": ASC_SAMPLE})
    assert body["metrics"]["n_components"] >= 3
    assert check(body, "parsed_component_count")["passed"]


# ---------------------------------------------------------------- FSM / QM
def test_quine_mccluskey_majority():
    # 3-var majority: minterms 3,5,6,7 -> AB + AC + BC (A is MSB).
    body = post("/api/ab/digital/fsm", {"num_vars": 3, "minterms": [3, 5, 6, 7]})
    sop = body["metrics"]["minimized_sop"]
    for term in ("AB", "AC", "BC"):
        assert term in sop
    assert check(body, "sop_truth_table_mismatches")["measured"] == 0
    assert "module minimized_logic" in body["symbolic"]["verilog"]
    assert trace(body, "minimized_f")["y"] == [0, 0, 0, 1, 0, 1, 1, 1]


def test_fsm_moore_verilog_and_waveform():
    body = post("/api/ab/digital/fsm", {
        "num_vars": 2, "minterms": [1, 2, 3],
        "fsm": {
            "type": "moore",
            "states": [{"name": "S0", "output": 0}, {"name": "S1", "output": 1}],
            "transitions": [
                {"from": "S0", "to": "S1", "input": 1},
                {"from": "S0", "to": "S0", "input": 0},
                {"from": "S1", "to": "S0", "input": 0},
                {"from": "S1", "to": "S1", "input": 1},
            ],
        },
    })
    verilog = body["symbolic"]["verilog"]
    assert "module fsm" in verilog and "always @(posedge clk)" in verilog
    assert "S0" in verilog and "S1" in verilog
    st = trace(body, "state_index")
    assert st["y"][0] == 0
    assert 1 in st["y"]  # reaches S1 during the input sequence


# ---------------------------------------------------------------- analog
def test_bjt_q_point_and_hybrid_pi():
    Vcc, Rb, Rc, Re, beta, Vbe = 12.0, 470e3, 2200.0, 1000.0, 100.0, 0.7
    body = post("/api/ab/electronics/analog", {
        "device": "bjt", "Vcc": Vcc, "Rb": Rb, "Rc": Rc, "Re": Re,
        "beta": beta, "Vbe": Vbe,
    })
    ib = (Vcc - Vbe) / (Rb + (beta + 1) * Re)
    ic = beta * ib
    ie = (beta + 1) * ib
    vce = (Vcc - ic * Rc) - ie * Re
    m = body["metrics"]
    assert m["Icq"] == pytest.approx(ic, rel=1e-9)
    assert m["Vceq"] == pytest.approx(vce, abs=1e-9)
    gm = ic / VT
    assert m["gm"] == pytest.approx(gm, rel=1e-9)
    assert m["r_pi"] == pytest.approx(beta / gm, rel=1e-9)
    assert m["Av"] == pytest.approx(-gm * Rc, rel=1e-9)
    assert check(body, "kvl_residual_base_loop")["measured"] < 1e-9
    assert trace(body, "output_characteristic")


def test_mosfet_saturation_q_point():
    Vdd, Rd, kn, Vth, Vgs = 5.0, 1000.0, 2e-3, 1.0, 2.5
    body = post("/api/ab/electronics/analog", {
        "device": "mosfet", "Vdd": Vdd, "Rd": Rd, "kn": kn, "Vth": Vth, "Vgs": Vgs,
    })
    idq = 0.5 * kn * (Vgs - Vth) ** 2
    m = body["metrics"]
    assert m["region"] == "saturation"
    assert m["Idq"] == pytest.approx(idq, rel=1e-9)
    assert m["Vdsq"] == pytest.approx(Vdd - idq * Rd, abs=1e-12)
    assert m["gm"] == pytest.approx(kn * (Vgs - Vth), rel=1e-9)
    assert check(body, "kvl_residual")["measured"] < 1e-9


def test_opamp_gbwp_and_slew_clipping():
    gbwp, gain, vin = 1e6, 100.0, 0.1
    sr = 0.5  # V/us
    freq = 100e3
    body = post("/api/ab/electronics/analog", {
        "device": "opamp", "gbwp_hz": gbwp, "slew_rate_v_us": sr,
        "gain": gain, "vin_amp": vin, "freq_hz": freq,
    })
    m = body["metrics"]
    assert m["bandwidth_hz"] == pytest.approx(gbwp / gain)
    sr_si = sr * 1e6
    assert m["slew_limited"] is True
    assert m["output_amp_actual"] == pytest.approx(
        sr_si / (2 * math.pi * freq), rel=1e-9)
    out = trace(body, "output_waveform")
    assert max(abs(v) for v in out["y"]) <= m["output_amp_actual"] + 1e-9


def test_diode_iv():
    body = post("/api/ab/electronics/analog", {
        "device": "diode", "V": 0.7, "Is": 1e-14, "n": 1.0,
    })
    expected = 1e-14 * (math.exp(0.7 / VT) - 1)
    assert body["metrics"]["Id"] == pytest.approx(expected, rel=1e-9)
    assert trace(body, "diode_iv")["x"][-1] == pytest.approx(0.9)


# ---------------------------------------------------------------- DSP
def test_dsp_parseval_and_bode():
    sig = [math.sin(2 * math.pi * 5 * i / 64) + 0.5 * math.cos(2 * math.pi * 13 * i / 64)
           for i in range(64)]
    body = post("/api/ab/dsp/pole-zero", {
        "zeros": [[0.0, 0.0]], "poles": [[0.5, 0.0]],
        "gain": 1.0, "fs_hz": 1000.0, "signal": sig,
        "fir_taps": [0.25, 0.5, 0.25],
    })
    assert check(body, "parseval_energy")["measured"] < 1e-9
    assert check(body, "parseval_energy")["passed"]
    assert body["metrics"]["stable"] is True
    bode = trace(body, "bode_magnitude")
    assert len(bode["x"]) == 361
    assert len(trace(body, "impulse_response")["y"]) == 256
    assert "fir_taps" in body["symbolic"]["c_filter"]
    assert "0.25f" in body["symbolic"]["c_filter"]


# ---------------------------------------------------------------- EM field
def test_em_parallel_plate_capacitance():
    W, d, eps_r = 0.1, 0.01, 4.0
    body = post("/api/ab/em/field-2d", {
        "geometry": "parallel_plate", "nx": 41, "ny": 41,
        "lx": W, "ly": d, "v_top": 1.0, "v_bottom": 0.0, "eps_r": eps_r,
    })
    analytic = EPS0 * eps_r * W / d
    numeric = body["metrics"]["capacitance_per_m"]
    assert numeric == pytest.approx(analytic, rel=0.05)
    assert check(body, "capacitance_vs_analytical")["measured"] < 0.05
    assert check(body, "capacitance_vs_analytical")["passed"]
    pot = body["metrics"]["potential"]
    assert len(pot) == 41 and len(pot[0]) == 41
    assert pot[0][0] == pytest.approx(0.0)
    assert pot[-1][0] == pytest.approx(1.0)
    mid = trace(body, "potential_centerline")
    assert mid["y"][0] == pytest.approx(0.0, abs=1e-9)
    assert mid["y"][-1] == pytest.approx(1.0, abs=1e-9)


def test_em_coaxial_capacitance():
    r_in, r_out, eps_r = 0.02, 0.05, 2.0
    body = post("/api/ab/em/field-2d", {
        "geometry": "coaxial", "nx": 41, "ny": 36,
        "r_in": r_in, "r_out": r_out, "v_inner": 1.0, "v_outer": 0.0,
        "eps_r": eps_r,
    })
    analytic = 2 * math.pi * EPS0 * eps_r / math.log(r_out / r_in)
    numeric = body["metrics"]["capacitance_per_m"]
    assert numeric == pytest.approx(analytic, rel=0.05)
    assert check(body, "capacitance_vs_analytical")["passed"]
    pot = trace(body, "potential_vs_r")
    assert pot["y"][0] == pytest.approx(1.0)
    assert pot["y"][-1] == pytest.approx(0.0)
    # Analytic log profile at mid-radius.
    r_mid = 0.5 * (r_in + r_out)
    xs = pot["x"]
    i = min(range(len(xs)), key=lambda k: abs(xs[k] - r_mid))
    expected_mid = 1.0 - math.log(xs[i] / r_in) / math.log(r_out / r_in)
    assert pot["y"][i] == pytest.approx(expected_mid, abs=0.02)
