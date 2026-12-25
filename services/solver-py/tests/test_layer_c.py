"""Layer C pytest suite: all 4 endpoints via TestClient + physics invariants."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from fastapi.testclient import TestClient

import voltcore.layers.layer_c as lc  # noqa: F401  (registers modules on import)
from voltcore.app import app
from voltcore.registry import registry

client = TestClient(app)


def _post(url, payload):
    r = client.post(url, json=payload)
    assert r.status_code == 200, r.text
    return r.json()


def _check_by_name(result, name):
    for c in result["physics_checks"]:
        if c["name"] == name:
            return c
    raise AssertionError(f"physics check {name} not found in {[c['name'] for c in result['physics_checks']]}")


def _trace(result, name):
    for t in result["traces"]:
        if t["name"] == name:
            return t
    raise AssertionError(f"trace {name} not found in {[t['name'] for t in result['traces']]}")


# ---------------------------------------------------------------- registry

def test_all_four_modules_registered():
    ids = {m.id for m in registry.list_all() if m.layer == "C"}
    assert {"power_electronics_converter", "control_studio",
            "machines_lab", "illumination_photometric"} <= ids
    for mid, codes in [
        ("power_electronics_converter", {"ELK 331E", "ELK 342E"}),
        ("control_studio", {"KON 313E"}),
        ("machines_lab", {"ELK 343E", "ELK 356E", "ELK 431E"}),
        ("illumination_photometric", {"ELK 307E"}),
    ]:
        m = registry.get(mid)
        assert m is not None and m.layer == "C" and set(m.course_codes) == codes


# ---------------------------------------------------------------- converter buck

BUCK = {
    "topology": "buck", "v_in": 24.0, "duty": 0.5, "f_sw_hz": 50000.0,
    "l_h": 100e-6, "c_f": 100e-6, "r_load": 12.0, "r_ds_on": 0.01,
    "t_rise_s": 50e-9, "t_fall_s": 50e-9, "t_amb_c": 25.0,
    "r_th_jc": 1.0, "r_th_cs": 0.5, "r_th_sa": 2.0,
}


def test_buck_ccm_voltage():
    r = _post("/api/c/power-electronics/converter", BUCK)
    assert r["module_id"] == "power_electronics_converter"
    assert r["status"] == "ok"
    m = r["metrics"]
    # CCM?
    assert m["mode"] == "CCM", m
    expected = BUCK["duty"] * BUCK["v_in"]
    assert abs(m["v_out"] - expected) / expected < 0.01
    assert _check_by_name(r, "buck_gain_V")["passed"]


def test_buck_ripple_formula():
    r = _post("/api/c/power-electronics/converter", BUCK)
    m = r["metrics"]
    expected = m["v_out"] * (1 - BUCK["duty"]) / (BUCK["l_h"] * BUCK["f_sw_hz"])
    assert abs(m["delta_i_l"] - expected) / expected < 0.01
    # traces present and shaped correctly
    il = _trace(r, "i_L")
    assert len(il["x"]) == len(il["y"]) > 100
    assert max(il["y"]) - min(il["y"]) > 0


def test_buck_power_balance_and_thermal():
    r = _post("/api/c/power-electronics/converter", BUCK)
    m = r["metrics"]
    resid = abs(m["p_in"] - m["p_out"] - m["p_total_loss"])
    assert resid < 1e-6
    assert _check_by_name(r, "power_balance_W")["passed"]
    assert 0 < m["efficiency_pct"] < 100
    rth = BUCK["r_th_jc"] + BUCK["r_th_cs"] + BUCK["r_th_sa"]
    assert abs(m["t_j"] - (BUCK["t_amb_c"] + m["p_total_loss"] * rth)) < 1e-9
    assert all(c["passed"] for c in r["physics_checks"])


def test_buck_dcm_flag():
    # tiny L -> DCM
    r = _post("/api/c/power-electronics/converter", {**BUCK, "l_h": 1e-6})
    assert r["metrics"]["mode"] == "DCM"
    assert r["status"] == "warning"


def test_boost_and_flyback_and_full_bridge_smoke():
    rb = _post("/api/c/power-electronics/converter",
               {**BUCK, "topology": "boost", "duty": 0.5})
    assert rb["metrics"]["v_out"] > BUCK["v_in"]
    assert abs(rb["metrics"]["p_in"] - rb["metrics"]["p_out"] - rb["metrics"]["p_total_loss"]) < 1e-6

    rf = _post("/api/c/power-electronics/converter",
               {**BUCK, "topology": "flyback", "duty": 0.4, "turns_ratio": 2.0})
    assert rf["metrics"]["v_out"] > 0
    assert abs(rf["metrics"]["p_in"] - rf["metrics"]["p_out"] - rf["metrics"]["p_total_loss"]) < 1e-6

    rfb = _post("/api/c/power-electronics/converter",
                {**BUCK, "topology": "full_bridge", "duty": 0.6, "turns_ratio": 2.0})
    assert abs(rfb["metrics"]["v_out"] - 0.6 * 24.0 / 2.0) / (0.6 * 24.0 / 2.0) < 0.02
    assert abs(rfb["metrics"]["p_in"] - rfb["metrics"]["p_out"] - rfb["metrics"]["p_total_loss"]) < 1e-6


# ---------------------------------------------------------------- inverter SPWM

def test_spwm_thd_and_fundamental():
    payload = {
        "topology": "inverter_3ph_spwm", "v_in": 400.0, "mod_index": 0.8,
        "f_sw_hz": 5000.0, "f_out_hz": 50.0, "l_h": 100e-6, "c_f": 100e-6,
        "r_load": 20.0, "r_ds_on": 0.01, "t_rise_s": 100e-9, "t_fall_s": 100e-9,
        "t_amb_c": 25.0, "r_th_jc": 1.0, "r_th_cs": 0.5, "r_th_sa": 2.0,
    }
    r = _post("/api/c/power-electronics/converter", payload)
    m = r["metrics"]
    assert m["fundamental_hz"] == pytest.approx(50.0, abs=1.0)
    # fundamental Vab peak = sqrt(3)*m*Vdc/2
    assert m["fundamental_v_peak_vab"] == pytest.approx(math.sqrt(3) * 0.8 * 400 / 2, rel=0.02)
    # low-order harmonic THD of ideal SPWM is small
    assert m["thd_pct"] < 5.0
    assert all(c["passed"] for c in r["physics_checks"])
    vab = _trace(r, "v_ab")
    assert len(vab["x"]) > 1000


# ---------------------------------------------------------------- control

def test_control_pid_stability_gm_pm_step():
    payload = {
        "plant": {"num": [1.0], "den": [1.0, 2.0, 0.0]},
        "controller_type": "pid", "kp": 4.0, "ki": 1.0, "kd": 0.5,
    }
    r = _post("/api/c/control/studio", payload)
    m = r["metrics"]
    assert m["is_stable"] is True
    assert max(m["poles_real"]) < 0
    assert m["gain_margin_db"] > 0
    assert m["phase_margin_deg"] > 0
    # type-1 plant + integral action -> zero steady-state step error
    assert abs(m["steady_state_error"]) < 1e-6
    assert m["rise_time_s"] > 0 and m["settling_time_s"] > 0
    assert m["overshoot_pct"] is not None and m["overshoot_pct"] >= 0
    assert all(c["passed"] for c in r["physics_checks"])
    for name in ("step_response", "bode_magnitude", "bode_phase", "nyquist", "root_locus"):
        tr = _trace(r, name)
        assert len(tr["x"]) == len(tr["y"]) > 10


def test_control_discrete_c2d():
    payload = {
        "plant": {"num": [1.0], "den": [1.0, 2.0, 0.0]},
        "controller_type": "pid", "kp": 4.0, "ki": 1.0, "kd": 0.5, "ts": 0.01,
    }
    r = _post("/api/c/control/studio", payload)
    m = r["metrics"]
    assert m["c2d_num"] is not None and m["c2d_den"] is not None
    assert m["ts"] == pytest.approx(0.01)
    assert max(m["discrete_poles_mag"]) < 1.0
    assert m["discrete_is_stable"] is True
    assert _check_by_name(r, "discrete_pole_magnitude")["passed"]


def test_control_lead_lag_and_lqr_smoke():
    r1 = _post("/api/c/control/studio", {
        "plant": {"num": [1.0], "den": [1.0, 3.0, 2.0]},
        "controller_type": "lead_lag", "z_c": 2.0, "p_c": 10.0, "k_c": 5.0})
    assert r1["metrics"]["is_stable"] is True

    r2 = _post("/api/c/control/studio", {
        "plant": {"num": [1.0], "den": [1.0, 2.0, 0.0]},
        "controller_type": "lqr",
        "Q": [[1.0, 0.0], [0.0, 1.0]], "R": [[1.0]]})
    assert r2["metrics"]["is_stable"] is True
    assert max(r2["metrics"]["poles_real"]) < 0


def test_control_unstable_flagged():
    r = _post("/api/c/control/studio", {
        "plant": {"num": [1.0], "den": [1.0, 2.0, 0.0]},
        "controller_type": "pid", "kp": -50.0, "ki": 0.0, "kd": 0.0})
    assert r["metrics"]["is_stable"] is False
    assert r["status"] == "warning"


# ---------------------------------------------------------------- machines

IM = {
    "machine_type": "induction_motor", "r1": 0.5, "x1": 1.0, "r2": 0.4, "x2": 1.2,
    "xm": 30.0, "v_ll": 400.0, "f_hz": 50.0, "poles": 4, "slip": 0.04,
}


def test_induction_power_balance():
    r = _post("/api/c/machines/lab", IM)
    m = r["metrics"]
    resid = abs(m["p_in_w"] - m["p_cu1_w"] - m["p_core_w"] - m["p_ag_w"])
    # p_in is ~kW scale; spec residual <1e-6 relative to the balance identity
    # (checks inside the solver use the same absolute 1e-6 on the computed
    # residual, which is at float round-off for these magnitudes only if
    # scaled; assert the solver check passes and relative resid tiny)
    assert resid / m["p_in_w"] < 1e-9
    assert _check_by_name(r, "power_in_balance_W")["passed"]
    assert _check_by_name(r, "airgap_balance_W")["passed"]
    assert abs(m["p_ag_w"] - m["p_cu2_w"] - m["p_mech_w"]) / m["p_ag_w"] < 1e-9


def test_induction_torque_breakdown():
    r = _post("/api/c/machines/lab", IM)
    m = r["metrics"]
    assert m["t_max_nm"] > 0
    assert m["t_max_nm"] > m["torque_nm"]
    assert m["t_max_nm"] > m["starting_torque_nm"] or m["starting_torque_nm"] >= 0
    assert 0 < m["s_at_tmax"] < 1
    assert 0 < m["power_factor"] <= 1
    assert 0 < m["efficiency_pct"] < 100
    assert m["speed_rpm"] < m["sync_speed_rpm"]
    assert abs(m["speed_rpm"] - (1 - IM["slip"]) * m["sync_speed_rpm"]) < 1e-6
    tq = _trace(r, "torque_vs_speed")
    assert len(tq["x"]) > 100 and max(tq["y"]) == pytest.approx(m["t_max_nm"], rel=0.05)


def test_transformer_roundtrip():
    payload = {
        "machine_type": "transformer_tests",
        "voc": 230.0, "ioc": 0.5, "poc": 50.0, "vsc": 20.0, "isc": 10.0, "psc": 100.0,
        "s_rated_va": 2300.0, "power_factor": 0.8,
    }
    r = _post("/api/c/machines/lab", payload)
    m = r["metrics"]
    assert m["rc_ohm"] == pytest.approx(230.0 ** 2 / 50.0, rel=1e-12)
    assert m["req_ohm"] == pytest.approx(100.0 / 10.0 ** 2, rel=1e-12)
    # exact round-trip
    assert abs(230.0 ** 2 / m["rc_ohm"] - 50.0) < 1e-9
    assert abs(m["req_ohm"] * 10.0 ** 2 - 100.0) < 1e-9
    assert m["xeq_ohm"] == pytest.approx(math.sqrt(2.0 ** 2 - 1.0 ** 2), rel=1e-12)
    assert 0 < m["efficiency_rated_pct"] < 100
    assert all(c["passed"] for c in r["physics_checks"])


def test_synchronous_dc_magnetic_smoke():
    rs = _post("/api/c/machines/lab", {
        "machine_type": "synchronous_machine", "v_t_ll": 400.0, "ef_v": 300.0,
        "xs_ohm": 10.0, "power_mw": 0.01})
    assert rs["metrics"]["ia_a"] > 0
    assert 0 < rs["metrics"]["delta_deg"] < 90
    assert _check_by_name(rs, "power_angle_W")["passed"]
    assert len(_trace(rs, "power_angle")["x"]) > 100
    assert len(_trace(rs, "v_curve_Ia_vs_If")["x"]) > 100

    rd = _post("/api/c/machines/lab", {
        "machine_type": "dc_motor", "v_a": 220.0, "r_a": 0.5, "k_e": 1.5, "i_a": 20.0})
    md = rd["metrics"]
    assert md["omega_rad_s"] == pytest.approx((220 - 20 * 0.5) / 1.5)
    assert abs(md["p_in_w"] - md["p_cu_w"] - md["p_mech_w"]) < 1e-6
    assert all(c["passed"] for c in rd["physics_checks"])

    rm = _post("/api/c/machines/lab", {
        "machine_type": "magnetic_circuit", "b_sat_t": 1.8, "h0_a_per_m": 1000.0,
        "core_length_m": 0.5, "core_area_m2": 0.001, "turns": 200.0, "mmf_at": 500.0})
    mm = rm["metrics"]
    assert mm["h_operating_a_per_m"] == pytest.approx(1000.0)
    assert mm["b_operating_t"] == pytest.approx(1.8 * 2 / math.pi * math.atan(1.0))
    assert all(c["passed"] for c in rm["physics_checks"])
    bh = _trace(rm, "bh_curve")
    assert len(bh["x"]) > 100


# ---------------------------------------------------------------- photometric

def test_photometric_inverse_square_center():
    payload = {
        "length_m": 6.0, "width_m": 6.0, "height_m": 3.0, "workplane_m": 0.0,
        "rho_c": 0.7, "rho_w": 0.5, "rho_f": 0.2,
        "nx_lum": 1, "ny_lum": 1, "lumens_per_lum": 3000.0, "beam_angle_deg": 120.0,
        "maintenance_factor": 1.0, "grid_nx": 3, "grid_ny": 3,
    }
    r = _post("/api/c/photometric".replace("photometric", "illumination/photometric"), payload)
    m = r["metrics"]
    h = 3.0
    i0 = m["candela_on_axis_cd"]
    expected_i0 = 3000.0 / (2 * math.pi * (1 - math.cos(math.radians(60.0))))
    assert i0 == pytest.approx(expected_i0, rel=1e-12)
    # grid centre (index 1,1) is directly below the single luminaire: E = I0/h^2
    grid = m["illuminance_grid_lux"]
    assert grid[1][1] == pytest.approx(i0 / h ** 2, rel=1e-9)
    assert abs(grid[1][1] - i0 * math.cos(0.0) ** 3 / h ** 2) < 1e-6
    assert m["e_min_lux"] >= 0 and m["e_avg_lux"] > 0
    assert all(c["passed"] for c in r["physics_checks"])


def test_photometric_room_uniformity_ugr():
    payload = {
        "length_m": 10.0, "width_m": 8.0, "height_m": 3.2, "workplane_m": 0.8,
        "rho_c": 0.7, "rho_w": 0.5, "rho_f": 0.2,
        "nx_lum": 3, "ny_lum": 2, "lumens_per_lum": 4000.0, "beam_angle_deg": 120.0,
        "maintenance_factor": 0.8, "grid_nx": 21, "grid_ny": 17,
    }
    r = _post("/api/c/illumination/photometric", payload)
    m = r["metrics"]
    assert m["e_avg_lux"] > 0
    assert m["e_min_lux"] >= 0
    assert 0 <= m["uniformity"] <= 1.0
    assert m["uniformity"] == pytest.approx(m["e_min_lux"] / m["e_avg_grid_lux"], rel=1e-9)
    # lumen-method identity
    phi = 4000.0 * 6
    assert m["e_avg_lumen_method_lux"] == pytest.approx(phi * m["cu"] * 0.8 / 80.0, rel=1e-12)
    assert 0 < m["cu"] <= 0.95
    assert m["ugr"] == pytest.approx(m["ugr_estimate"])
    tr = _trace(r, "illuminance_center_row")
    assert len(tr["x"]) == 21
    assert all(c["passed"] for c in r["physics_checks"])


def test_all_endpoints_return_simulation_result_shape():
    cases = [
        ("/api/c/power-electronics/converter", BUCK),
        ("/api/c/control/studio", {
            "plant": {"num": [1.0], "den": [1.0, 2.0, 0.0]},
            "controller_type": "pid", "kp": 4.0, "ki": 1.0, "kd": 0.5}),
        ("/api/c/machines/lab", IM),
        ("/api/c/illumination/photometric", {
            "length_m": 6.0, "width_m": 6.0, "height_m": 3.0, "workplane_m": 0.8,
            "nx_lum": 2, "ny_lum": 2, "lumens_per_lum": 3000.0}),
    ]
    for url, payload in cases:
        r = _post(url, payload)
        for key in ("module_id", "course_codes", "status", "metrics", "traces", "symbolic", "physics_checks"):
            assert key in r, (url, key)
        assert r["status"] in ("ok", "warning", "error")
        assert r["metrics"] and r["traces"] and r["symbolic"] and r["physics_checks"]
        for tr in r["traces"]:
            assert len(tr["x"]) == len(tr["y"]) and len(tr["x"]) > 0
            for k in ("name", "x_label", "x_unit", "y_label", "y_unit"):
                assert tr[k]
