import "./helpDataAb.js";
import "./helpDataCde.js";

/* Default request payloads (pure JSON between markers; verified vs. Pydantic schemas) */
export const DEFAULTS = /*__DEFAULTS_START__*/ {
  "/api/ab/symbolic/state-space": {"A": [[0, 1], [-2, -0.5]], "B": [[0], [1]], "C": [[1, 0]], "D": [[0]], "x0": [1, 0], "u": 0, "t_end": 10, "n_points": 201},
  "/api/ab/measurement/uncertainty": {"expression": "V / I", "variables": {"V": {"value": 10, "sigma": 0.1}, "I": {"value": 2, "sigma": 0.02}}, "x_data": [0, 1, 2, 3, 4, 5], "y_data": [1.1, 2.9, 5.2, 6.8, 9.1, 11.0], "fit_degree": 1, "E0": 0.34, "n": 1, "Q": 10, "T_K": 298.15},
  "/api/ab/stats/monte-carlo": {"R1": 1000, "R2": 1000, "Vin": 10, "tolerance_pct": 5, "n_runs": 5000, "seed": 42, "beta": 2.5, "eta": 50000},
  "/api/ab/embedded/pid-sandbox": {"kp": 2, "ki": 1, "kd": 0.1, "dt": 0.01, "setpoint": 1, "tau": 1, "gain": 1, "steps": 1000, "y0": 0, "u_min": -10, "u_max": 10},
  "/api/ab/circuit/mna": {"circuit": {"name": "RLC divider", "ground_node": "0", "components": [{"id": "V1", "kind": "VAC", "nodes": ["in", "0"], "value": 10, "params": {"freq_hz": 50, "phase_deg": 0}}, {"id": "R1", "kind": "R", "nodes": ["in", "a"], "value": 100, "params": {}}, {"id": "L1", "kind": "L", "nodes": ["a", "out"], "value": 0.01, "params": {}}, {"id": "C1", "kind": "C", "nodes": ["out", "0"], "value": 0.0001, "params": {}}]}, "mode": "ac", "freq_hz": 50, "t_end": 0.1, "dt": 0.0002, "thevenin_nodes": ["out", "0"]},
  "/api/ab/circuit/ltspice-import": {"ltspice_asc": "Version 4\nSHEET 1 880 680\nSYMBOL voltage 48 48 R0\nWINDOW 3 24 44 Left 2\nSYMATTR Value 10\nSYMBOL res 192 64 R90\nWINDOW 0 0 56 VBottom 2\nSYMATTR Value 1k\nSYMBOL res 192 160 R0\nSYMATTR Value 1k\nTEXT 48 144 Left 2 !.tran 0 100m 0 1m\nTEXT -128 -32 Left 2 !V1 in 0 10\nTEXT -128 32 Left 2 !R1 in out 1k\nTEXT -128 96 Left 2 !R2 out 0 1k\n"},
  "/api/ab/digital/fsm": {"num_vars": 3, "minterms": [0, 2, 4, 6, 7], "dont_cares": [1], "fsm": {"type": "moore", "states": [{"name": "IDLE", "output": 0}, {"name": "RUN", "output": 1}], "transitions": [{"from": "IDLE", "to": "RUN", "input": 1, "output": 1}, {"from": "RUN", "to": "IDLE", "input": 0, "output": 0}]}},
  "/api/ab/electronics/analog": {"device": "bjt", "Vcc": 12, "Rb": 470000, "Rc": 2200, "Re": 1000, "beta": 100, "Vbe": 0.7, "VA": 100},
  "/api/ab/dsp/pole-zero": {"zeros": [[0, 0]], "poles": [[0.8, 0], [0, 0.5]], "gain": 0.5, "fs_hz": 1000, "signal": [0, 0.7071, 1, 0.7071, 0, -0.7071, -1, -0.7071, 0, 0.7071, 1, 0.7071, 0, -0.7071, -1, -0.7071], "fir_taps": [0.1, 0.2, 0.4, 0.2, 0.1]},
  "/api/ab/em/field-2d": {"geometry": "parallel_plate", "nx": 31, "ny": 31, "lx": 0.1, "ly": 0.01, "v_top": 1, "v_bottom": 0, "eps_r": 1},
  "/api/c/power-electronics/converter": {"topology": "buck", "v_in": 24, "duty": 0.5, "mod_index": 0.8, "f_sw_hz": 50000, "l_h": 0.0001, "c_f": 0.0001, "r_load": 10, "r_ds_on": 0.01, "t_rise_s": 5e-08, "t_fall_s": 5e-08, "t_amb_c": 25, "r_th_jc": 1, "r_th_cs": 0.5, "r_th_sa": 2, "f_out_hz": 50, "turns_ratio": 1, "v_f_diode": 0},
  "/api/c/control/studio": {"plant": {"num": [1], "den": [1, 3, 2], "name": "G(s)"}, "controller_type": "pid", "kp": 2, "ki": 1, "kd": 0.5, "ts": 0.01},
  "/api/c/machines/lab": {"machine_type": "induction_motor", "voc": 230, "ioc": 0.5, "poc": 50, "vsc": 20, "isc": 10, "psc": 100, "s_rated_va": 2300, "power_factor": 0.8, "r1": 0.5, "x1": 1, "r2": 0.4, "x2": 1.2, "xm": 30, "v_ll": 400, "f_hz": 50, "poles": 4, "slip": 0.04, "p_core_w": 0, "p_fw_w": 0, "v_t_ll": 400, "xs_ohm": 10, "power_mw": 0.5, "v_a": 220, "r_a": 0.5, "k_e": 1.5, "b_sat_t": 1.8, "h0_a_per_m": 1000, "core_length_m": 0.5, "core_area_m2": 0.001, "turns": 200, "mmf_at": 400},
  "/api/c/illumination/photometric": {"length_m": 10, "width_m": 8, "height_m": 3.2, "workplane_m": 0.8, "rho_c": 0.7, "rho_w": 0.5, "rho_f": 0.2, "nx_lum": 3, "ny_lum": 2, "lumens_per_lum": 4000, "beam_angle_deg": 120, "maintenance_factor": 0.8, "grid_nx": 21, "grid_ny": 17, "luminaire_area_m2": 0.25},
  "/api/d/hv/dielectric-impulse": {"mode": "schwaiger", "geometry": "coaxial", "r_m": 0.01, "d_m": 0.05, "v_kv": 100, "gas": "air", "p_bar": 1, "d_cm": 1, "impulse_type": "lightning", "v0_kv": 100, "z1_ohm": 400, "z2_ohm": 800, "v_surge_kv": 100, "tau_us": 100, "n_reflections": 6},
  "/api/d/grid/transmission-loadflow": {"mode": "load_flow", "preset": "ieee_9bus", "base_mva": 100},
  "/api/d/generation/economic-dispatch": {"generators": [{"name": "G1", "a": 100, "b": 15, "c": 0.02, "p_min": 50, "p_max": 200}, {"name": "G2", "a": 150, "b": 20, "c": 0.025, "p_min": 50, "p_max": 250}, {"name": "G3", "a": 200, "b": 25, "c": 0.03, "p_min": 50, "p_max": 300}], "p_demand_mw": 400, "B_diag": [0, 0, 0], "pv_mw": 20, "wind_mw": 30},
  "/api/d/distribution/protection-plc": {"mode": "cable_voltage_drop", "current_a": 32, "length_m": 50, "voltage_v": 400, "pf": 0.9, "phases": 3, "max_drop_pct": 3},
  "/api/e/cosim/drive-to-grid": {"v_dc": 560, "mod_index": 0.85, "f_sw_hz": 10000, "f_out_hz": 50, "V_ll": 400, "f_hz": 50, "slip": 0.04, "r1": 0.5, "x1": 1, "r2": 0.4, "x2": 1.2, "xm": 30, "poles": 4, "r_load": 20, "kp": 2, "ki": 1, "kd": 0.1, "J": 0.05, "B": 0.01, "thd_limit_pct": 5},
  "/api/e/lab/verify-and-report": {"experiment_title": "RC Transient Lab", "course_code": "ELK 4901E", "sim_trace": {"x": [0, 0.1, 0.2, 0.3, 0.4, 0.5], "y": [0, 0.39, 0.63, 0.78, 0.86, 0.92]}, "measured_csv": "time,value\n0,0\n0.1,0.391\n0.2,0.628\n0.3,0.779\n0.4,0.861\n0.5,0.921\n", "bom": [{"ref": "R1", "description": "Resistor 10k", "qty": 1}, {"ref": "C1", "description": "Capacitor 100uF", "qty": 1}]},
  "/api/e/electives/digital-protection": {"line_length_km": 100, "z_line_ohm": [2, 30], "fault_impedance_ohm": [5, 10], "i_diff_a": 1200, "i_bias_a": 1500},
  "/api/e/electives/ev-drive-cycle": {"time_s": [0, 10, 20, 30, 40, 50, 60], "speed_kmh": [0, 30, 50, 50, 20, 0, 0], "vehicle_mass_kg": 1500, "battery_capacity_kwh": 60},
  "/api/e/electives/power-quality": {"harmonic_spectrum_pct": {"3": 4.5, "5": 3.0, "7": 2.0, "9": 0.8}, "fundamental_v": 400, "thd_limit_pct": 5}
} /*__DEFAULTS_END__*/;

/* Embedded fallback catalogue (mirrors the backend registry) so the UI still renders offline / from disk. */
export const FALLBACK_MODULES = [
  {id:"ab_measurement_uncertainty",name:"Measurement Uncertainty",layer:"A",course_codes:["FIZ 101E","FIZ 102E","KIM 101E"],endpoint:"/api/ab/measurement/uncertainty",visualizer:"measurement"},
  {id:"ab_pid_sandbox",name:"Embedded PID Sandbox",layer:"A",course_codes:["EEF 110E","ELK 101E"],endpoint:"/api/ab/embedded/pid-sandbox",visualizer:"pid"},
  {id:"ab_digital_fsm",name:"Digital Logic & FSM",layer:"A",course_codes:["EEF 205E"],endpoint:"/api/ab/digital/fsm",visualizer:"fsm"},
  {id:"ab_state_space",name:"Symbolic State-Space",layer:"B",course_codes:["MAT 103E","EEF 281E","EEF 210E"],endpoint:"/api/ab/symbolic/state-space",visualizer:"state-space"},
  {id:"ab_monte_carlo",name:"Monte-Carlo Tolerance & Reliability",layer:"B",course_codes:["EEF 271E"],endpoint:"/api/ab/stats/monte-carlo",visualizer:"monte-carlo"},
  {id:"ab_circuit_mna",name:"MNA Circuit Solver",layer:"B",course_codes:["EEF 211E","EEF 232E","EEF 221E"],endpoint:"/api/ab/circuit/mna",visualizer:"mna"},
  {id:"ab_electronics_analog",name:"Analog Electronics",layer:"B",course_codes:["EEF 262E"],endpoint:"/api/ab/electronics/analog",visualizer:"analog"},
  {id:"ab_dsp_pole_zero",name:"DSP Pole-Zero",layer:"B",course_codes:["EEF 206E"],endpoint:"/api/ab/dsp/pole-zero",visualizer:"dsp"},
  {id:"ab_em_field_2d",name:"2D Electric Field (Laplace)",layer:"B",course_codes:["EEF 212E"],endpoint:"/api/ab/em/field-2d",visualizer:"em-field"},
  {id:"power_electronics_converter",name:"Power Electronics Converter",layer:"C",course_codes:["ELK 331E","ELK 342E"],endpoint:"/api/c/power-electronics/converter",visualizer:"converter_waveforms"},
  {id:"control_studio",name:"Control Studio",layer:"C",course_codes:["KON 313E"],endpoint:"/api/c/control/studio",visualizer:"control_studio"},
  {id:"machines_lab",name:"Machines Lab",layer:"C",course_codes:["ELK 343E","ELK 356E","ELK 431E"],endpoint:"/api/c/machines/lab",visualizer:"machines_lab"},
  {id:"illumination_photometric",name:"Illumination Photometric",layer:"C",course_codes:["ELK 307E"],endpoint:"/api/c/illumination/photometric",visualizer:"illumination_heatmap"},
  {id:"layer_d_dielectric_impulse",name:"HV Dielectric & Impulse",layer:"D",course_codes:["ELK 312E","ELK 405E"],endpoint:"/api/d/hv/dielectric-impulse",visualizer:"DielectricImpulseViz"},
  {id:"layer_d_transmission_loadflow",name:"Transmission & Load Flow",layer:"D",course_codes:["ELK 322E"],endpoint:"/api/d/grid/transmission-loadflow",visualizer:"LoadFlowViz"},
  {id:"layer_d_economic_dispatch",name:"Economic Dispatch",layer:"D",course_codes:["ELK 421E"],endpoint:"/api/d/generation/economic-dispatch",visualizer:"EconomicDispatchViz"},
  {id:"layer_d_protection_plc",name:"Distribution Protection & PLC",layer:"D",course_codes:["ELK 406E","ELK 420E"],endpoint:"/api/d/distribution/protection-plc",visualizer:"ProtectionPlcViz"},
  {id:"e_cosim_drive_to_grid",name:"Unified Engineering Graph Co-Simulation",layer:"E",course_codes:["ELK 4901E","ELK 4902E"],endpoint:"/api/e/cosim/drive-to-grid",visualizer:"CosimDriveViz"},
  {id:"e_lab_verify_report",name:"Lab Verification & LaTeX Report",layer:"E",course_codes:["ELK 4901E","ELK 4902E"],endpoint:"/api/e/lab/verify-and-report",visualizer:"LabReportViz"},
  {id:"e_electives_digital_protection",name:"Digital Protection (Mho + Differential)",layer:"E",course_codes:["ELK 415E"],endpoint:"/api/e/electives/digital-protection",visualizer:"ProtectionViz"},
  {id:"e_electives_ev_drive_cycle",name:"EV Drive Cycle & Battery",layer:"E",course_codes:["ELK 428E","ELK 488E"],endpoint:"/api/e/electives/ev-drive-cycle",visualizer:"EvDriveViz"},
  {id:"e_electives_power_quality",name:"Power Quality & IEEE 519",layer:"E",course_codes:["ELK 495"],endpoint:"/api/e/electives/power-quality",visualizer:"PowerQualityViz"}
];

/* Quick mode selectors: field -> options (changing one only rewrites that payload field). */
export const SELECTS = {
  "mode|/api/d/hv/dielectric-impulse": ["schwaiger", "paschen", "marx_impulse", "bewley_lattice"],
  "mode|/api/d/grid/transmission-loadflow": ["load_flow", "line_params", "abcd_ferranti", "fault_analysis"],
  "mode|/api/d/distribution/protection-plc": ["cable_voltage_drop", "tcc_coordination", "plc_ladder"],
  "mode|/api/ab/circuit/mna": ["ac", "dc", "transient"],
  "machine_type|/api/c/machines/lab": ["induction_motor", "transformer_tests", "synchronous_machine", "dc_motor", "magnetic_circuit"],
  "device|/api/ab/electronics/analog": ["bjt", "mosfet", "diode", "opamp"],
  "topology|/api/c/power-electronics/converter": ["buck", "boost", "flyback", "full_bridge", "inverter_3ph_spwm"],
  "controller_type|/api/c/control/studio": ["pid", "lead_lag", "lqr"],
  "geometry|/api/ab/em/field-2d": ["parallel_plate", "coaxial"],
  "geometry|/api/d/hv/dielectric-impulse": ["coaxial", "sphere_sphere"]
};

export const TRACE_COLORS = ["#f59e0b", "#14b8a6", "#38bdf8", "#f43f5e", "#a3e635", "#e879f9", "#60a5fa", "#facc15"];

export const clone = (v) => JSON.parse(JSON.stringify(v));

export const isScalar = (v) => v === null || ["number", "string", "boolean"].includes(typeof v);

export function fmt(v) {
  if (v === null || v === undefined) return "—";
  if (typeof v === "number") return Math.abs(v) !== 0 && Math.abs(v) < 1e-3 || Math.abs(v) >= 1e7 ? v.toExponential(3) : String(Math.round(v * 1e6) / 1e6);
  if (Array.isArray(v)) return v.length && Array.isArray(v[0]) ? `[${v.length}×${v[0].length}]` : `[${v.map(fmt).join(", ")}]`;
  if (typeof v === "object") return "{\u2026}";
  return String(v);
}

export function getModuleHelp(mod, lang) {
  if (!mod) return null;
  const all = (typeof window !== "undefined" && window.VOLTCORE_HELP_MODULES) || {};
  const entry = all[mod.endpoint] || all[mod.id];
  if (!entry) return null;
  return entry[lang] || entry.en || entry.tr || null;
}

export function getConceptGuide(lang) {
  const guide = (typeof window !== "undefined" && window.VOLTCORE_CONCEPT_GUIDE) || {};
  return guide[lang] || guide.en || null;
}
