"""Physics-First Golden Reference QA Suite (VoltCore Workbench).

Cross-layer physical invariants: MNA KCL/energy, DSP Parseval, EM coaxial
capacitance, power-electronics/machine power flow, IEEE-14 load flow & ABCD,
end-to-end co-simulation, lab verification/LaTeX, MT electives.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from fastapi.testclient import TestClient

import voltcore.layers.layer_e  # noqa: F401  (registers Layer E on import)
from voltcore.app import app
from voltcore.registry import registry

client = TestClient(app)
EPS0 = 8.8541878128e-12


def post(url, payload):
    r = client.post(url, json=payload)
    assert r.status_code == 200, r.text
    return r.json()


def check(body, name):
    for c in body["physics_checks"]:
        if c["name"] == name:
            return c
    raise AssertionError(f"check {name} missing; have {[c['name'] for c in body['physics_checks']]}")


def trace(body, name):
    for t in body["traces"]:
        if t["name"] == name:
            return t
    raise AssertionError(f"trace {name} missing; have {[t['name'] for t in body['traces']]}")


def cx(pair):
    return complex(pair[0], pair[1])


# --------------------------------------------------------------- health/registry

def test_health_all_layers_mounted():
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    mounted = body["mounted_routers"]
    for layer in ("layer_ab", "layer_c", "layer_d", "layer_e"):
        assert any(m.endswith(layer) for m in mounted), mounted
    assert body["module_count"] >= 20
    assert body["module_count"] == len(registry.list_all())
    ids_e = {m.id for m in registry.list_all() if m.layer == "E"}
    assert {"e_cosim_drive_to_grid", "e_lab_verify_report",
            "e_electives_digital_protection", "e_electives_ev_drive_cycle",
            "e_electives_power_quality"} <= ids_e
    for m in registry.list_all():
        if m.layer == "E":
            assert m.endpoint.startswith("/api/e/")


# --------------------------------------------------------------- Golden 1: MNA

def test_golden1_mna_kcl_and_dc_power_conservation():
    body = post("/api/ab/circuit/mna", {
        "circuit": {"name": "divider", "ground_node": "0", "components": [
            {"id": "V1", "kind": "V", "nodes": ["in", "0"], "value": 10.0},
            {"id": "R1", "kind": "R", "nodes": ["in", "out"], "value": 1000.0},
            {"id": "R2", "kind": "R", "nodes": ["out", "0"], "value": 1000.0},
        ]},
        "mode": "dc",
    })
    assert body["metrics"]["node_voltages"]["out"]["real"] == pytest.approx(5.0, abs=1e-9)
    assert check(body, "kcl_residual")["measured"] < 1e-9
    assert check(body, "kcl_residual")["passed"]
    assert check(body, "power_balance")["measured"] < 1e-6
    assert abs(body["metrics"]["power_generated_w"] - body["metrics"]["power_dissipated_w"]) < 1e-6
    assert body["metrics"]["power_dissipated_w"] == pytest.approx(0.05, abs=1e-9)


def test_golden1b_mna_transient_energy_balance():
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
    assert check(body, "energy_balance")["passed"]
    assert check(body, "energy_balance")["measured"] < 0.01
    assert check(body, "kcl_residual_final")["passed"]
    v = trace(body, "V_out")
    assert v["y"][-1] == pytest.approx(5.0 * (1 - math.exp(-5.0)), rel=0.01)


# --------------------------------------------------------------- Golden 2: Parseval

def test_golden2_dsp_parseval():
    sig = [0.05 * math.sin(i * 0.7) + 0.02 * math.cos(i * 1.9) for i in range(32)]
    body = post("/api/ab/dsp/pole-zero", {
        "zeros": [[0.0, 0.0]], "poles": [[0.5, 0.0]], "gain": 1.0,
        "fs_hz": 1000.0, "signal": sig, "fir_taps": [0.25, 0.5, 0.25],
    })
    m = body["metrics"]
    e_time, e_freq = m["energy_time_domain"], m["energy_freq_domain"]
    assert abs(e_time - e_freq) < 1e-9, (e_time, e_freq)
    assert check(body, "parseval_energy")["passed"]
    # independent recomputation from the raw signal
    assert e_time == pytest.approx(sum(x * x for x in sig), rel=1e-12)


# --------------------------------------------------------------- Golden 3: EM coaxial

def test_golden3_em_coaxial_capacitance():
    r_in, r_out, eps_r = 0.02, 0.05, 4.0
    body = post("/api/ab/em/field-2d", {
        "geometry": "coaxial", "nx": 41, "ny": 36,
        "r_in": r_in, "r_out": r_out, "v_inner": 1.0, "v_outer": 0.0, "eps_r": eps_r,
    })
    exact = 2 * math.pi * EPS0 * eps_r / math.log(r_out / r_in)
    numeric = body["metrics"]["capacitance_per_m"]
    assert numeric == pytest.approx(exact, rel=0.05)
    assert abs(numeric - exact) / exact < 0.05
    assert check(body, "capacitance_vs_analytical")["passed"]
    pot = trace(body, "potential_vs_r")
    assert pot["y"][0] == pytest.approx(1.0)
    assert pot["y"][-1] == pytest.approx(0.0)


# --------------------------------------------------------------- Golden 4: power flow

def test_golden4_buck_and_induction_motor_power_flow():
    buck = post("/api/c/power-electronics/converter", {
        "topology": "buck", "v_in": 24.0, "duty": 0.5, "f_sw_hz": 50000.0,
        "l_h": 100e-6, "c_f": 100e-6, "r_load": 12.0, "r_ds_on": 0.01,
        "t_rise_s": 50e-9, "t_fall_s": 50e-9, "t_amb_c": 25.0,
        "r_th_jc": 1.0, "r_th_cs": 0.5, "r_th_sa": 2.0,
    })
    bm = buck["metrics"]
    assert abs(bm["p_in"] - bm["p_out"] - bm["p_total_loss"]) < 1e-6
    assert check(buck, "power_balance_W")["passed"]
    assert 0 < bm["efficiency_pct"] < 100

    im = post("/api/c/machines/lab", {
        "machine_type": "induction_motor", "r1": 0.5, "x1": 1.0, "r2": 0.4, "x2": 1.2,
        "xm": 30.0, "v_ll": 400.0, "f_hz": 50.0, "poles": 4, "slip": 0.04,
    })
    mm = im["metrics"]
    resid = mm["p_in_w"] - mm["p_cu1_w"] - mm["p_core_w"] - mm["p_cu2_w"] - mm["p_mech_w"]
    assert abs(resid) < 1e-6, resid
    assert check(im, "power_in_balance_W")["passed"]
    assert check(im, "airgap_balance_W")["passed"]
    assert mm["p_mech_w"] > 0 and mm["torque_nm"] > 0


# --------------------------------------------------------------- Golden 5: grid

def test_golden5_ieee14_loadflow_and_abcd():
    lf = post("/api/d/grid/transmission-loadflow", {"mode": "load_flow", "preset": "ieee_14bus"})
    m = lf["metrics"]
    assert m["converged"] is True
    assert m["max_mismatch_pu"] < 1e-7
    assert abs(m["power_balance_residual_pu"]) < 1e-5
    assert len(m["bus_voltages_pu"]) == 14
    assert check(lf, "nr_max_mismatch")["passed"]
    assert check(lf, "global_power_balance")["passed"]

    abcd = post("/api/d/grid/transmission-loadflow", {
        "mode": "abcd_ferranti", "length_km": 300.0, "r_ohm_km": 0.02,
        "x_ohm_km": 0.3, "b_s_km": 4e-6, "v_send_kv": 400.0,
    })
    am = abcd["metrics"]
    A, B, C, D = (cx(am[k]) for k in "ABCD")
    assert abs(A * D - B * C - 1.0) < 1e-9
    assert check(abcd, "abcd_determinant")["passed"]


# --------------------------------------------------------------- Golden 6: co-sim

def test_golden6_end_to_end_cosimulation():
    body = post("/api/e/cosim/drive-to-grid", {
        "v_dc": 400.0, "mod_index": 0.8, "f_sw_hz": 5000.0, "f_out_hz": 50.0,
        "slip": 0.04, "kp": 2.0, "ki": 3.0, "J": 0.2, "B": 0.1, "thd_limit_pct": 5.0,
    })
    assert body["module_id"] == "e_cosim_drive_to_grid"
    assert set(body["course_codes"]) == {"ELK 4901E", "ELK 4902E"}
    assert body["status"] == "ok", body["physics_checks"]
    assert all(c["passed"] for c in body["physics_checks"]), body["physics_checks"]
    m = body["metrics"]
    # coherent power flow DC -> inverter -> motor -> shaft
    assert m["p_dc_in_w"] > m["p_inv_out_w"] > m["p_shaft_w"] > 0
    assert abs(m["p_inv_out_w"] - m["p_motor_in_w"]) < 1e-6
    resid = m["p_dc_in_w"] - m["p_shaft_w"] - m["p_inv_loss_w"] - m["p_motor_losses_w"]
    assert abs(resid) < 1e-6
    assert m["motor"]["p_in_w"] == pytest.approx(m["p_motor_in_w"], rel=1e-12)
    assert m["grid"]["compliant"] is True
    assert m["thd_pct"] <= m["thd_limit_pct"]
    links = m["links"]
    assert len(links) >= 4
    assert {l["source_module"] for l in links} >= {"power_electronics_converter", "machines_lab"}
    for name in ("speed_response", "torque_command", "inverter_v_ab", "motor_torque_vs_speed"):
        tr = trace(body, name)
        assert len(tr["x"]) == len(tr["y"]) > 10
    sp = trace(body, "speed_response")
    assert sp["y"][-1] == pytest.approx(m["control"]["omega_ref_rad_s"], rel=0.05)
    assert 0 < m["speed_rpm_final"] < 1500


# --------------------------------------------------------------- Golden 7: lab + LaTeX

def test_golden7_lab_verification_and_latex():
    xs = [i * 0.05 for i in range(21)]
    ys = [math.sin(2 * math.pi * x) + 0.3 * x for x in xs]
    csv_text = "time,value\n" + "\n".join(f"{x!r},{y!r}" for x, y in zip(xs, ys)) + "\n"
    body = post("/api/e/lab/verify-and-report", {
        "experiment_title": "RC Step Response Verification",
        "course_code": "ELK 4901E",
        "sim_trace": {"x": xs, "y": ys},
        "measured_csv": csv_text,
        "bom": [{"name": "Resistor 1k", "quantity": 1, "unit": "pcs"},
                {"name": "Capacitor 1uF", "quantity": 2, "unit": "pcs"}],
    })
    m = body["metrics"]
    assert m["rmse"] < 1e-9
    assert m["mae"] < 1e-9
    assert m["r_squared"] == pytest.approx(1.0, abs=1e-9)
    assert m["n_sim_points"] == 21 and m["n_measured_points"] == 21
    assert all(c["passed"] for c in body["physics_checks"])
    latex = body["symbolic"]["latex_report"]
    assert r"\documentclass" in latex
    assert r"\begin{abstract}" in latex
    assert r"\begin{equation}" in latex
    assert "RC Step Response Verification" in latex
    assert "Resistor 1k" in latex
    assert "Conclusion" in latex
    aligned = trace(body, "measured_aligned")
    assert aligned["y"] == pytest.approx(ys, abs=1e-9)


# --------------------------------------------------------------- Golden 8: MT electives

def test_golden8a_mho_zone1_trip_inside_80pct():
    body = post("/api/e/electives/digital-protection", {
        "z_line": {"r": 2.0, "x": 20.0}, "fault_distance_pct": 50.0,
        "i_in_a": 1000.0, "i_out_a": -900.0,
    })
    m = body["metrics"]
    assert m["inside_zone1"] is True
    assert m["zone"] == "zone1"
    assert m["trip"] is True
    assert m["z_app_ohm"] == pytest.approx([1.0, 10.0], abs=1e-9)
    assert m["reach_zone1_ohm"] == pytest.approx([1.6, 16.0], abs=1e-9)
    for name in ("mho_zone1", "mho_zone2", "mho_zone3", "impedance_trajectory",
                 "diff_characteristic_threshold"):
        assert len(trace(body, name)["x"]) > 10
    assert all(c["passed"] for c in body["physics_checks"])

    far = post("/api/e/electives/digital-protection", {
        "z_line": {"r": 2.0, "x": 20.0}, "fault_distance_pct": 150.0})
    assert far["metrics"]["zone"] == "zone3"
    assert far["metrics"]["inside_zone1"] is False


def test_golden8b_ev_drive_cycle_soc_monotonic_on_positive_speed():
    times = [i * 10.0 for i in range(11)]
    body = post("/api/e/electives/ev-drive-cycle", {
        "time_s": times, "speed_kmh": [50.0] * len(times),
        "mass_kg": 1500.0, "battery_capacity_kwh": 50.0, "initial_soc_pct": 80.0,
    })
    m = body["metrics"]
    soc = trace(body, "soc")["y"]
    assert len(soc) == len(times)
    assert all(b < a for a, b in zip(soc, soc[1:])), soc  # strictly decreasing at +speed
    assert m["final_soc_pct"] < m["initial_soc_pct"]
    assert m["final_soc_pct"] == pytest.approx(soc[-1], abs=1e-12)
    assert m["distance_km"] > 0
    assert m["energy_consumption_wh_per_km"] > 0
    assert m["regen_energy_wh"] >= 0
    for name in ("traction_power", "battery_power", "iq_ref"):
        assert len(trace(body, name)["x"]) == len(times)
    assert all(c["passed"] for c in body["physics_checks"])

    # braking segment recovers energy
    cyc = post("/api/e/electives/ev-drive-cycle", {
        "time_s": [0, 10, 20, 30, 40, 50],
        "speed_kmh": [0, 40, 60, 60, 20, 0],
    })
    assert cyc["metrics"]["regen_energy_wh"] > 0
    assert cyc["metrics"]["energy_consumption_wh_per_km"] > 0


def test_golden8c_ieee519_thd_flag():
    bad = post("/api/e/electives/power-quality", {
        "voltage_kv": 0.4,
        "harmonics": [{"order": 5, "voltage_pct": 9.0, "current_pct": 9.0}],
    })
    m = bad["metrics"]
    assert m["thd_v_pct"] > 8.0
    assert m["compliant"] is False
    assert m["violations"]
    assert check(bad, "ieee519_thd_v_compliance")["passed"] is False
    assert bad["status"] == "warning"

    good = post("/api/e/electives/power-quality", {
        "voltage_kv": 0.4,
        "harmonics": [{"order": 5, "voltage_pct": 3.0, "current_pct": 3.0},
                      {"order": 7, "voltage_pct": 2.0, "current_pct": 2.0}],
    })
    gm = good["metrics"]
    assert gm["thd_v_pct"] == pytest.approx(math.sqrt(13.0), rel=1e-12)
    assert gm["thd_v_pct"] <= 8.0
    assert gm["compliant"] is True
    assert gm["k_factor"] > 1.0
    assert all(c["passed"] for c in good["physics_checks"])
