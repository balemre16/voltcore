"""Tests for VoltCore Layer D solvers (ELK 312E/322E/405E/406E/420E/421E)."""
from __future__ import annotations

import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from voltcore.app import app
from voltcore.registry import registry
import voltcore.layers.layer_d as layer_d  # noqa: F401  (registration on import)

client = TestClient(app)


def post(path: str, payload: dict):
    r = client.post(path, json=payload)
    assert r.status_code == 200, r.text
    data = r.json()
    assert_shape(data)
    return data


def assert_shape(data: dict) -> None:
    for key in ("module_id", "course_codes", "status", "metrics", "traces", "symbolic", "physics_checks"):
        assert key in data
    assert data["metrics"], "metrics must be non-empty"
    assert data["traces"], "traces must be non-empty"
    assert data["symbolic"], "symbolic must be non-empty"
    assert data["physics_checks"], "physics_checks must be non-empty"
    for tr in data["traces"]:
        assert len(tr["x"]) == len(tr["y"]) > 0
    for chk in data["physics_checks"]:
        assert "name" in chk and "passed" in chk and "measured" in chk


def check(data: dict, name: str) -> dict:
    return next(c for c in data["physics_checks"] if c["name"] == name)


def cx(pair) -> complex:
    return complex(pair[0], pair[1])


# ------------------------------------------------------------ registry ----
def test_all_four_modules_registered():
    ids = {m.id for m in registry.list_all()}
    for mid in ("layer_d_dielectric_impulse", "layer_d_transmission_loadflow",
                "layer_d_economic_dispatch", "layer_d_protection_plc"):
        assert mid in ids
    layer_d_mods = registry.list_by_layer("D")
    assert len(layer_d_mods) >= 4
    for m in layer_d_mods:
        assert m.endpoint.startswith("/api/d/")


# --------------------------------------------------------- dielectric -----
def test_schwaiger_coaxial_exact():
    r_m, d_m, v_kv = 0.01, 0.05, 100.0
    data = post("/api/d/hv/dielectric-impulse",
                {"mode": "schwaiger", "geometry": "coaxial", "r_m": r_m, "d_m": d_m, "v_kv": v_kv})
    eta_expected = r_m * math.log((r_m + d_m) / r_m) / d_m
    emax_expected = v_kv * 1e3 / (r_m * math.log((r_m + d_m) / r_m)) / 1e6  # MV/m == kV/mm
    assert data["metrics"]["eta"] == pytest.approx(eta_expected, rel=1e-12)
    assert data["metrics"]["E_max_kv_mm"] == pytest.approx(emax_expected, rel=1e-12)
    assert 0 < data["metrics"]["eta"] <= 1.0
    assert check(data, "schwaiger_eta_in_range")["passed"]


def test_schwaiger_sphere_sphere_in_range():
    data = post("/api/d/hv/dielectric-impulse",
                {"mode": "schwaiger", "geometry": "sphere_sphere",
                 "r_m": 0.05, "d_m": 0.05, "v_kv": 100.0})
    assert 0 < data["metrics"]["eta"] <= 1.0
    assert data["metrics"]["E_max_kv_mm"] > data["metrics"]["E_avg_kv_mm"]
    assert check(data, "schwaiger_eta_in_range")["passed"]


@pytest.mark.parametrize("gas", ["air", "sf6", "n2"])
def test_paschen_breakdown_and_curve(gas):
    data = post("/api/d/hv/dielectric-impulse",
                {"mode": "paschen", "gas": gas, "p_bar": 1.0, "d_cm": 1.0})
    assert data["metrics"]["V_b_kv"] > 0
    curve = next(t for t in data["traces"] if t["name"] == "paschen_curve")
    assert len(curve["x"]) > 50
    assert all(math.isfinite(y) and y > 0 for y in curve["y"])


def test_paschen_sf6_stronger_than_air():
    air = post("/api/d/hv/dielectric-impulse",
               {"mode": "paschen", "gas": "air", "p_bar": 1.0, "d_cm": 1.0})
    sf6 = post("/api/d/hv/dielectric-impulse",
               {"mode": "paschen", "gas": "sf6", "p_bar": 1.0, "d_cm": 1.0})
    assert sf6["metrics"]["V_b_kv"] > air["metrics"]["V_b_kv"]
    assert 20 < air["metrics"]["V_b_kv"] < 45  # ~30 kV/cm for air at 1 bar


def test_marx_lightning_impulse():
    data = post("/api/d/hv/dielectric-impulse",
                {"mode": "marx_impulse", "impulse_type": "lightning", "v0_kv": 500.0})
    m = data["metrics"]
    assert m["peak_kv"] == pytest.approx(500.0, rel=1e-9)
    assert 0.6 < m["T1_front_us"] < 2.0
    assert 35 < m["T2_tail_us"] < 70
    assert check(data, "impulse_peak_equals_target")["passed"]


def test_marx_switching_impulse():
    data = post("/api/d/hv/dielectric-impulse",
                {"mode": "marx_impulse", "impulse_type": "switching", "v0_kv": 300.0})
    m = data["metrics"]
    assert m["peak_kv"] == pytest.approx(300.0, rel=1e-9)
    assert 150 < m["T1_front_us"] < 400
    assert 1500 < m["T2_tail_us"] < 3400


def test_bewley_reflection_exact():
    z1, z2, vs = 400.0, 1000.0, 200.0
    data = post("/api/d/hv/dielectric-impulse",
                {"mode": "bewley_lattice", "z1_ohm": z1, "z2_ohm": z2,
                 "v_surge_kv": vs, "tau_us": 50.0, "n_reflections": 6})
    m = data["metrics"]
    gamma = (z2 - z1) / (z2 + z1)
    trans = 2 * z2 / (z2 + z1)
    assert m["Gamma"] == pytest.approx(gamma, abs=1e-15)
    assert m["T"] == pytest.approx(trans, abs=1e-15)
    assert abs(1 + m["Gamma"] - m["T"]) < 1e-12
    assert m["first_arrival_kv"] == pytest.approx(vs * trans, rel=1e-12)
    assert check(data, "bewley_1_plus_gamma_eq_T")["passed"]
    stair = next(t for t in data["traces"] if t["name"] == "load_voltage_staircase")
    assert stair["y"][-1] == pytest.approx(m["final_load_voltage_kv"], rel=1e-12)


# -------------------------------------------------------- transmission ----
def test_line_params_gmd_l_c_zc():
    coords = [[0, 10], [4, 10], [8, 10]]
    data = post("/api/d/grid/transmission-loadflow",
                {"mode": "line_params", "phase_coords": coords, "subconductors": 2,
                 "bundle_spacing_m": 0.45, "gmr_m": 0.01, "r_dc_ohm_km": 0.03, "freq_hz": 50.0})
    m = data["metrics"]
    gmd = (4 * 4 * 8) ** (1 / 3)
    assert m["GMD_m"] == pytest.approx(gmd, rel=1e-12)
    assert m["L_mH_km"] == pytest.approx(0.2 * math.log(gmd / m["GMR_m"]), rel=1e-9)
    assert 150 < m["Z_c_ohm"] < 600
    assert m["X_ohm_km"] == pytest.approx(2 * math.pi * 50 * m["L_mH_km"] / 1e3, rel=1e-9)


def test_abcd_reciprocity_ferranti_regulation():
    data = post("/api/d/grid/transmission-loadflow",
                {"mode": "abcd_ferranti", "length_km": 300.0, "r_ohm_km": 0.02,
                 "x_ohm_km": 0.3, "b_s_km": 4e-6, "v_send_kv": 400.0,
                 "p_load_mw": 200.0, "pf": 0.95})
    m = data["metrics"]
    a, b, c, d = (cx(m[k]) for k in "ABCD")
    assert abs(a * d - b * c - 1.0) < 1e-10
    assert m["V_rec_noload_kv"] > 400.0  # Ferranti rise
    assert m["ferranti_rise_pct"] > 0
    assert 0 < m["V_rec_kv"] != 0
    assert m["voltage_regulation_pct"] > -50  # finite, physically sane
    assert check(data, "abcd_determinant")["passed"]


@pytest.mark.parametrize("preset,nbus", [("ieee_9bus", 9), ("ieee_14bus", 14), ("ieee_3bus", 3)])
def test_load_flow_presets_converge(preset, nbus):
    data = post("/api/d/grid/transmission-loadflow",
                {"mode": "load_flow", "preset": preset})
    m = data["metrics"]
    assert data["status"] == "ok"
    assert m["converged"] is True
    assert m["max_mismatch_pu"] < 1e-7
    assert abs(m["power_balance_residual_pu"]) < 1e-5
    assert len(m["bus_voltages_pu"]) == nbus
    assert abs(m["total_gen_mw"] - m["total_load_mw"] - m["total_loss_mw"]) / m["base_mva"] < 1e-5
    assert m["bus_angles_deg"]["1"] == pytest.approx(0.0, abs=1e-9)  # slack


def test_load_flow_ieee9_pv_voltage_fixed():
    data = post("/api/d/grid/transmission-loadflow", {"mode": "load_flow", "preset": "ieee_9bus"})
    assert data["metrics"]["bus_voltages_pu"]["2"] == pytest.approx(1.025, abs=1e-6)
    assert data["metrics"]["bus_voltages_pu"]["1"] == pytest.approx(1.04, abs=1e-9)
    trace = next(t for t in data["traces"] if "mismatch" in t["name"])
    assert trace["y"][-1] < 1e-7


def test_load_flow_custom_grid():
    grid = {"name": "custom3", "base_mva": 100.0,
            "buses": [{"id": 1, "type": "slack", "vm": 1.0},
                      {"id": 2, "type": "PQ", "pd_mw": 80.0, "qd_mvar": 30.0},
                      {"id": 3, "type": "PV", "vm": 1.02, "pg_mw": 40.0, "pd_mw": 20.0, "qd_mvar": 10.0}],
            "lines": [{"from_bus": 1, "to_bus": 2, "r_pu": 0.01, "x_pu": 0.05, "b_pu": 0.02},
                      {"from_bus": 2, "to_bus": 3, "r_pu": 0.01, "x_pu": 0.04, "b_pu": 0.02},
                      {"from_bus": 1, "to_bus": 3, "r_pu": 0.005, "x_pu": 0.03, "b_pu": 0.0}]}
    data = post("/api/d/grid/transmission-loadflow", {"mode": "load_flow", "grid": grid})
    m = data["metrics"]
    assert m["converged"] is True
    assert m["max_mismatch_pu"] < 1e-7
    assert abs(m["power_balance_residual_pu"]) < 1e-5
    assert len(m["branch_flows"]) == 3


def test_fault_slg_exact():
    z0, z1, z2 = 0.3j, 0.1j, 0.1j
    V = 1.0
    data = post("/api/d/grid/transmission-loadflow",
                {"mode": "fault_analysis", "fault_type": "slg",
                 "Z0": {"re": 0, "im": 0.3}, "Z1": {"re": 0, "im": 0.1}, "Z2": {"re": 0, "im": 0.1},
                 "V_prefault_pu": V, "base_mva": 100.0, "v_base_kv": 132.0})
    m = data["metrics"]
    ia_expected = 3 * V / (z0 + z1 + z2)
    assert abs(cx(m["Ia_pu"]) - ia_expected) < 1e-9
    assert abs(m["Ia_mag_pu"] - abs(ia_expected)) < 1e-12
    assert m["Ib_mag_pu"] == pytest.approx(0.0, abs=1e-12)
    assert m["Ia_kA"] == pytest.approx(abs(ia_expected) * 100 / (math.sqrt(3) * 132), rel=1e-9)
    assert check(data, "slg_exact_formula")["passed"]


def test_fault_3ph_and_ll():
    data3 = post("/api/d/grid/transmission-loadflow",
                 {"mode": "fault_analysis", "fault_type": "3ph",
                  "Z1": {"re": 0, "im": 0.2}, "Z2": {"re": 0, "im": 0.2}, "Z0": {"re": 0, "im": 0.6},
                  "V_prefault_pu": 1.0})
    assert cx(data3["metrics"]["Ia_pu"]) == pytest.approx(1 / 0.2j, abs=1e-12)
    assert data3["metrics"]["Ia_mag_pu"] == pytest.approx(data3["metrics"]["Ib_mag_pu"], rel=1e-12)
    datall = post("/api/d/grid/transmission-loadflow",
                  {"mode": "fault_analysis", "fault_type": "ll",
                   "Z1": {"re": 0, "im": 0.1}, "Z2": {"re": 0, "im": 0.1}, "Z0": {"re": 0, "im": 0.3},
                   "V_prefault_pu": 1.0})
    assert datall["metrics"]["Ia_mag_pu"] == pytest.approx(0.0, abs=1e-12)
    assert datall["metrics"]["Ib_mag_pu"] == pytest.approx(math.sqrt(3) * 5.0, rel=1e-9)


# ------------------------------------------------- economic dispatch ------
GENS = [
    {"name": "G1", "a": 100.0, "b": 20.0, "c": 0.1, "p_min": 50.0, "p_max": 300.0},
    {"name": "G2", "a": 120.0, "b": 22.0, "c": 0.12, "p_min": 50.0, "p_max": 250.0},
    {"name": "G3", "a": 80.0, "b": 16.0, "c": 0.08, "p_min": 30.0, "p_max": 200.0},
]


def test_economic_dispatch_lambda_optimality():
    data = post("/api/d/generation/economic-dispatch",
                {"generators": GENS, "p_demand_mw": 400.0})
    m = data["metrics"]
    assert abs(sum(m["P_mw"]) - 400.0) < 1e-4
    assert abs(m["balance_residual_mw"]) < 1e-4
    lam = m["lambda"]
    for g, p in zip(GENS, m["P_mw"]):
        if g["p_min"] + 1e-6 < p < g["p_max"] - 1e-6:  # unclamped unit
            assert (g["b"] + 2 * g["c"] * p) == pytest.approx(lam, abs=1e-4)
    for g, p in zip(GENS, m["P_mw"]):
        assert g["p_min"] - 1e-9 <= p <= g["p_max"] + 1e-9
    expected_cost = sum(g["a"] + g["b"] * p + g["c"] * p ** 2 for g, p in zip(GENS, m["P_mw"]))
    assert m["total_cost_usd_per_h"] == pytest.approx(expected_cost, rel=1e-9)
    assert check(data, "demand_balance")["passed"]
    assert check(data, "generator_limits")["passed"]


def test_economic_dispatch_clamping():
    data = post("/api/d/generation/economic-dispatch",
                {"generators": GENS, "p_demand_mw": 650.0})
    m = data["metrics"]
    assert abs(sum(m["P_mw"]) - 650.0) < 1e-4
    assert m["P_mw"][2] == pytest.approx(GENS[2]["p_max"], abs=1e-9)  # cheapest marginal unit saturated
    assert all(g["p_min"] <= p <= g["p_max"] for g, p in zip(GENS, m["P_mw"]))


def test_economic_dispatch_with_losses():
    b_diag = [1e-5, 8e-6, 5e-6]
    data = post("/api/d/generation/economic-dispatch",
                {"generators": GENS, "p_demand_mw": 400.0, "B_diag": b_diag})
    m = data["metrics"]
    loss = sum(b * p ** 2 for b, p in zip(b_diag, m["P_mw"]))
    assert m["P_loss_mw"] == pytest.approx(loss, rel=1e-9)
    assert abs(sum(m["P_mw"]) - loss - 400.0) < 1e-4
    assert check(data, "demand_balance")["passed"]


def test_economic_dispatch_renewables_and_ldc():
    load_curve = [300.0 + 100.0 * math.sin(i / 3.0) ** 2 for i in range(24)]
    data = post("/api/d/generation/economic-dispatch",
                {"generators": GENS, "p_demand_mw": 400.0, "pv_mw": 50.0, "wind_mw": 30.0,
                 "load_curve_24h": load_curve})
    m = data["metrics"]
    assert m["net_demand_mw"] == pytest.approx(320.0)
    assert abs(sum(m["P_mw"]) - 320.0) < 1e-4
    ldc = next(t for t in data["traces"] if t["name"] == "load_duration_curve")
    ys = ldc["y"]
    assert len(ys) == 24
    assert all(ys[i] >= ys[i + 1] for i in range(len(ys) - 1))  # descending LDC
    assert m["reserve_margin_pct"] == pytest.approx(
        (750.0 - max(ldc["y"])) / max(ldc["y"]) * 100, rel=1e-9)


# ---------------------------------------------------- protection / PLC ----
def test_cable_voltage_drop_selection():
    data = post("/api/d/distribution/protection-plc",
                {"mode": "cable_voltage_drop", "current_a": 30.0, "length_m": 80.0,
                 "voltage_v": 400.0, "pf": 0.9, "max_drop_pct": 3.0})
    m = data["metrics"]
    assert m["cable_mm2"] in (1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240)
    assert m["voltage_drop_pct"] <= 3.0
    assert m["breaker_rating_a"] == pytest.approx(32.0)
    assert m["breaker_type"] == "MCB"
    assert check(data, "voltage_drop_within_limit")["passed"]
    tr = data["traces"][0]
    assert tr["y"][-1] < tr["y"][0]  # larger cable -> smaller drop


def test_tcc_coordination_cti():
    data = post("/api/d/distribution/protection-plc",
                {"mode": "tcc_coordination", "I_fault_a": 2000.0,
                 "primary": {"curve": "very_inverse", "tms": 0.3, "pickup_a": 100.0},
                 "backup": {"curve": "very_inverse", "tms": 1.0, "pickup_a": 150.0}})
    m = data["metrics"]
    t_p = 0.3 * 13.5 / ((2000 / 100) - 1)
    t_b = 1.0 * 13.5 / ((2000 / 150) - 1)
    assert m["t_primary_s"] == pytest.approx(t_p, rel=1e-12)
    assert m["t_backup_s"] == pytest.approx(t_b, rel=1e-12)
    assert m["CTI_s"] == pytest.approx(t_b - t_p, rel=1e-12)
    assert m["CTI_s"] >= 0.3
    assert check(data, "cti_at_least_0p3s")["passed"]
    names = {t["name"] for t in data["traces"]}
    assert {"tcc_primary", "tcc_backup"} <= names


def test_tcc_standard_inverse_formula():
    data = post("/api/d/distribution/protection-plc",
                {"mode": "tcc_coordination", "I_fault_a": 1000.0,
                 "primary": {"curve": "standard_inverse", "tms": 0.5, "pickup_a": 100.0},
                 "backup": {"curve": "extremely_inverse", "tms": 0.5, "pickup_a": 200.0}})
    m = data["metrics"]
    t_p = 0.5 * 0.14 / ((1000 / 100) ** 0.02 - 1)
    assert m["t_primary_s"] == pytest.approx(t_p, rel=1e-12)


def test_plc_ladder_scan_and_ton():
    rungs = [
        {"contacts": [{"input": "I0", "type": "NO"}, {"input": "I1", "type": "NC"}], "coil": "Y1"},
        {"contacts": [{"input": "I0", "type": "NO"}], "coil": "Y2",
         "timer": {"type": "TON", "preset_s": 0.3}},
    ]
    scans = [{"I0": True, "I1": False}, {"I0": True, "I1": False},
             {"I0": True, "I1": True}, {"I0": False, "I1": False},
             {"I0": True, "I1": False}]
    data = post("/api/d/distribution/protection-plc",
                {"mode": "plc_ladder", "rungs": rungs, "input_states": scans,
                 "scan_time_s": 0.1})
    m = data["metrics"]
    assert m["output_history"]["Y1"] == [1.0, 1.0, 0.0, 0.0, 1.0]
    assert m["output_history"]["Y2"] == [0.0, 0.0, 1.0, 0.0, 0.0]  # TON: on at 3rd scan, resets off
    assert m["final_outputs"]["Y1"] is True
    assert m["final_outputs"]["Y2"] is False
    assert m["timers"]["Y2"]["pt_s"] == pytest.approx(0.3)
    assert m["modbus_register_map"]["40001"] == 1  # Y1 holding register
    assert m["modbus_register_map"]["40002"] == 0  # Y2
    assert m["modbus_register_map"]["30001"] == 1  # I0 final input register
    assert m["modbus_register_map"]["30002"] == 0  # I1 final
    assert m["n_scans"] == 5
    assert check(data, "outputs_binary")["passed"]
    assert any(t["name"] == "output_Y1" for t in data["traces"])


def test_plc_expression_rung():
    data = post("/api/d/distribution/protection-plc",
                {"mode": "plc_ladder",
                 "rungs": [{"expression": "I0 AND (I1 OR NOT I2)", "coil": "Q0"}],
                 "input_states": [{"I0": True, "I1": False, "I2": False},
                                  {"I0": True, "I1": False, "I2": True}]})
    assert data["metrics"]["output_history"]["Q0"] == [1.0, 0.0]


@pytest.mark.parametrize("payload,path", [
    ({"mode": "schwaiger", "geometry": "coaxial", "r_m": 0.02, "d_m": 0.1, "v_kv": 50.0},
     "/api/d/hv/dielectric-impulse"),
    ({"mode": "load_flow", "preset": "ieee_9bus"}, "/api/d/grid/transmission-loadflow"),
    ({"generators": GENS, "p_demand_mw": 300.0}, "/api/d/generation/economic-dispatch"),
    ({"mode": "cable_voltage_drop", "current_a": 16.0, "length_m": 30.0},
     "/api/d/distribution/protection-plc"),
])
def test_endpoint_shape_and_course_codes(payload, path):
    data = post(path, payload)
    assert data["status"] == "ok"
    assert data["course_codes"]
    assert all(c["passed"] for c in data["physics_checks"]), data["physics_checks"]

