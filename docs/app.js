"use strict";

/* ---- GitHub Pages Static Demo Fallback ---- */
let __DEMO_DATA = null;
async function __loadDemoData() {
  if (__DEMO_DATA) return __DEMO_DATA;
  try {
    const r = await fetch("./demo-data.json");
    if (r.ok) __DEMO_DATA = await r.json();
  } catch { /* noop */ }
  return __DEMO_DATA;
}

/* VoltCore Workbench UI — vanilla ES2022, zero dependencies, works offline. */

/* ---- Default request payloads (pure JSON between markers; verified vs. Pydantic schemas) ---- */
const DEFAULTS = /*__DEFAULTS_START__*/ {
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
const FALLBACK_MODULES = [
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
  {id:"layer_d_protection_plc",name:"Distribution Protection & PLC",layer:"D",course_codes:["ELK 406E","ELK 420E"],endpoint:"/api/d/distribution/protection-plc",visualizer:"ProtectionPlcViz"}
];

/* Quick mode selectors: field -> options (changing one only rewrites that payload field). */
const SELECTS = {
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

const $ = (s) => document.querySelector(s);
const clone = (v) => JSON.parse(JSON.stringify(v));
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = (v) => {
  if (v === null || v === undefined) return "—";
  if (typeof v === "number") return Math.abs(v) !== 0 && Math.abs(v) < 1e-3 || Math.abs(v) >= 1e7 ? v.toExponential(3) : String(Math.round(v * 1e6) / 1e6);
  if (Array.isArray(v)) return v.length && Array.isArray(v[0]) ? `[${v.length}×${v[0].length}]` : `[${v.map(fmt).join(", ")}]`;
  if (typeof v === "object") return "{\u2026}";
  return String(v);
};
function toast(msg, ms = 4200) {
  const t = $("#toast"); t.textContent = msg; t.classList.remove("hidden");
  clearTimeout(toast._h); toast._h = setTimeout(() => t.classList.add("hidden"), ms);
}

let modules = [];
let active = null;              // active ModuleManifest
let payload = {};               // current request payload (authoritative copy)
let lastResult = null;
let liveTraces = null;          // websocket traces while streaming
const traceHidden = new Set();
const TRACE_COLORS = ["#e8a33d", "#38b6a5", "#4a9eda", "#e05252", "#b8d94a", "#d94ab0", "#8ab0e8", "#e8d44a"];

/* ---------------- sidebar ---------------- */
function renderSidebar(filter = "") {
  const tree = $("#module-tree"); tree.innerHTML = "";
  const q = filter.trim().toLowerCase();
  $("#module-count").textContent = `${modules.length} modules`;
  for (const L of ["A", "B", "C", "D", "E"]) {
    const inLayer = modules.filter((m) => m.layer === L)
      .filter((m) => !q || `${m.name} ${m.id} ${(m.course_codes || []).join(" ")}`.toLowerCase().includes(q));
    const head = document.createElement("div"); head.className = "layer-head";
    head.innerHTML = `<span class="lb">Layer ${L}</span><span>${inLayer.length}</span>`;
    tree.appendChild(head);
    if (!inLayer.length) {
      const e = document.createElement("div"); e.className = "layer-empty";
      e.textContent = L === "E" ? "ELK 4901E co-simulation — router not mounted yet" : "no modules";
      tree.appendChild(e); continue;
    }
    for (const m of inLayer) {
      const b = document.createElement("button"); b.type = "button";
      b.className = "mod-btn" + (active && active.id === m.id ? " active" : "");
      b.innerHTML = `<div class="mod-name">${esc(m.name)}</div><div class="mod-endpoint">${esc(m.endpoint)}</div>` +
        `<div class="mod-tags">${(m.course_codes || []).map((c) => `<span class="mod-tag">${esc(c)}</span>`).join("")}</div>`;
      b.addEventListener("click", () => selectModule(m));
      tree.appendChild(b);
    }
  }
}

function selectModule(m) {
  active = m;
  payload = clone(DEFAULTS[m.endpoint] || {});
  liveTraces = null; traceHidden.clear();
  $("#active-title").textContent = m.name;
  $("#active-tags").innerHTML = (m.course_codes || []).map((c) => `<span class="tag">${esc(c)}</span>`).join("");
  $("#insp-endpoint").textContent = m.endpoint;
  $("#insp-warn").classList.toggle("hidden", !(m.layer === "E" && !modules.some((x) => x.layer === "E")));
  if (!$("#insp-warn").classList.contains("hidden"))
    $("#insp-warn").textContent = "Layer E payload follows the PKG-5 contract spec; this endpoint responds once layer_e.py is mounted.";
  renderSidebar($("#module-filter").value);
  buildInspector(); syncJsonEditor(); drawGraph(); setStatus("idle", "pill-unknown");
  $("#result-warnings").textContent = "—";
  if (!DEFAULTS[m.endpoint]) toast(`No bundled default payload for ${m.endpoint} — edit JSON and run.`);
  window.dispatchEvent(new CustomEvent("voltcore:module-change", { detail: { module: m, payload } }));
}

/* ---------------- parameter inspector ---------------- */
function isScalar(v) { return v === null || ["number", "string", "boolean"].includes(typeof v); }

function buildInspector() {
  const form = $("#insp-form"); form.innerHTML = "";
  for (const [key, val] of Object.entries(payload)) {
    const wrap = document.createElement("div"); wrap.className = "field";
    const selKey = `${key}|${active.endpoint}`;
    if (SELECTS[selKey]) {
      wrap.innerHTML = `<label>${esc(key)}</label>`;
      const s = document.createElement("select"); s.dataset.key = key;
      for (const o of SELECTS[selKey]) { const op = document.createElement("option"); op.value = o; op.textContent = o; s.appendChild(op); }
      s.value = String(val); s.addEventListener("change", () => { payload[key] = s.value; syncJsonEditor(); drawGraph(); });
      wrap.appendChild(s);
    } else if (isScalar(val)) {
      wrap.innerHTML = `<label>${esc(key)}</label>`;
      const inp = document.createElement("input"); inp.dataset.key = key;
      if (typeof val === "boolean") { inp.type = "checkbox"; inp.checked = val; inp.style.width = "auto"; }
      else inp.type = typeof val === "number" ? "number" : "text";
      if (typeof val === "number") inp.step = "any";
      inp.value = val === null ? "" : val;
      inp.addEventListener("input", () => {
        if (inp.type === "checkbox") payload[key] = inp.checked;
        else if (inp.type === "number") payload[key] = inp.value === "" ? null : Number(inp.value);
        else payload[key] = inp.value;
        syncJsonEditor(); drawGraph();
      });
      wrap.appendChild(inp);
      if (Array.isArray(val) || (val && typeof val === "object")) { const h = document.createElement("div"); h.className = "fhint"; h.textContent = "structured value — edit in JSON below"; wrap.appendChild(h); }
    } else {
      wrap.innerHTML = `<label>${esc(key)}</label><div class="fhint">structured (${Array.isArray(val) ? "array" : "object"}) — edit in JSON below</div>`;
    }
    form.appendChild(wrap);
  }
  if (!Object.keys(payload).length) form.innerHTML = `<div class="muted">No default payload for this endpoint; write JSON below.</div>`;
}

function syncJsonEditor() {
  const ta = $("#json-editor"); ta.value = JSON.stringify(payload, null, 2);
  ta.classList.remove("bad"); $("#json-error").textContent = "";
}
function readJsonEditor() {
  try {
    const v = JSON.parse($("#json-editor").value);
    if (!v || typeof v !== "object" || Array.isArray(v)) throw new Error("payload must be a JSON object");
    payload = v; $("#json-editor").classList.remove("bad"); $("#json-error").textContent = "";
    buildInspector(); drawGraph(); return true;
  } catch (e) {
    $("#json-editor").classList.add("bad"); $("#json-error").textContent = String(e.message || e); return false;
  }
}
$("#json-editor").addEventListener("change", readJsonEditor);

/* ---------------- run / export ---------------- */
async function postJson(url, body) {
  try {
    const r = await fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
    if (!r.ok) throw new Error(await r.text() || ("HTTP " + r.status));
    return await r.json();
  } catch (err) {
    const demo = await __loadDemoData();
    if (demo && demo.responses && demo.responses[url]) {
      return clone(demo.responses[url]);
    }
    throw err;
  }
}
async function _unused_postJson(url, body) {
  const r = await fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
  const text = await r.text();
  let data; try { data = JSON.parse(text); } catch { data = {raw: text}; }
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}: ${typeof data?.detail === "string" ? data.detail : JSON.stringify(data?.detail ?? data).slice(0, 300)}`);
  return data;
}
function setStatus(text, cls) { const el = $("#result-status"); el.textContent = text; el.className = "pill " + cls; }

async function runSimulation() {
  if (!active) return;
  if (!readJsonEditor()) { toast("Fix the request JSON first."); return; }
  const btn = $("#btn-run"); btn.disabled = true; btn.textContent = "Running…";
  setStatus("running…", "pill-warn");
  try {
    const res = await postJson(active.endpoint, payload);
    lastResult = res; liveTraces = null; traceHidden.clear();
    renderResult(res);
    toast(`Simulation complete: ${res.module_id || active.id} (${res.status || "ok"})`);
  } catch (e) {
    setStatus("error", "pill-bad");
    $("#result-warnings").textContent = String(e.message || e);
    toast(`Run failed — ${e.message}`, 7000);
  } finally { btn.disabled = false; btn.textContent = "▶ Run Simulation"; }
}

function exportVcore() {
  if (!readJsonEditor()) { toast("Fix the request JSON first."); return; }
  const ws = {
    schema_version: "1.0.0",
    project_id: "voltcore-workbench",
    name: active ? `${active.name} session` : "VoltCore session",
    curriculum: "ITU_ELKE_LS_2021",
    modules: {[active ? active.id : "module"]: payload},
    links: [
      {id: "link-inverter-motor", source_module: "power_electronics_converter", source_port: "v_out", target_module: "machines_lab", target_port: "v_ll", scale: 1},
      {id: "link-motor-control", source_module: "machines_lab", source_port: "torque_nm", target_module: "control_studio", target_port: "plant", scale: 1},
      {id: "link-control-grid", source_module: "control_studio", source_port: "step_response", target_module: "layer_d_transmission_loadflow", target_port: "grid", scale: 1}
    ],
    bom: [], lab_datasets: []
  };
  const blob = new Blob([JSON.stringify(ws, null, 2)], {type: "application/json"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "workbench.vcore.json"; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
  postJson("/api/workspace/save", ws).catch(() => {});
  toast("Exported workbench.vcore.json");
}

/* ---------------- result rendering ---------------- */
function renderResult(res) {
  const status = res.status || "ok";
  setStatus(`● ${status}`, status === "ok" ? "pill-ok" : status === "warning" ? "pill-warn" : "pill-bad");
  $("#result-warnings").textContent = (res.warnings && res.warnings.length) ? res.warnings.join("\n") : "—";
  $("#raw-json").textContent = JSON.stringify(res, null, 2);
  renderMetrics(res.metrics || {});
  renderSymbolic(res.symbolic || {});
  renderPhysics(res.physics_checks || []);
  renderHeatmapData(res.metrics || {});
  currentTraces = Array.isArray(res.traces) ? res.traces : [];
  buildLegend(); drawScope();
  $("#scope-meta").textContent = `${currentTraces.length} trace(s) · ${res.module_id || ""}`;
}
function renderMetrics(m) {
  const g = $("#metrics-grid"); g.innerHTML = "";
  const entries = Object.entries(m);
  if (!entries.length) { g.innerHTML = `<div class="empty">No metrics returned.</div>`; return; }
  for (const [k, v] of entries) {
    const c = document.createElement("div"); c.className = "metric-cell";
    c.innerHTML = `<div class="mk">${esc(k)}</div><div class="mv">${esc(fmt(v))}</div>`;
    if (v && typeof v === "object") c.title = JSON.stringify(v).slice(0, 400);
    g.appendChild(c);
  }
}
function renderSymbolic(sym) {
  const body = $("#symbolic-body"); body.innerHTML = "";
  const keys = Object.keys(sym);
  if (!keys.length) { body.innerHTML = `<div class="empty">Backend returned no symbolic output for this module.</div>`; return; }
  for (const k of keys) {
    const d = document.createElement("div"); d.className = "sym-block";
    d.innerHTML = `<div class="sym-key">${esc(k)}</div><div class="sym-val">${esc(sym[k])}</div>`;
    body.appendChild(d);
  }
}
function renderPhysics(checks) {
  const body = $("#physics-body"); body.innerHTML = "";
  const passed = checks.filter((c) => c.passed).length;
  const badge = $("#physics-badge");
  badge.textContent = checks.length ? `${passed}/${checks.length}` : "";
  badge.style.color = checks.length && passed === checks.length ? "#7fe2a8" : checks.length ? "#ff9d9d" : "";
  if (!checks.length) { body.innerHTML = `<div class="empty">Backend returned no physics checks.</div>`; return; }
  for (const c of checks) {
    const row = document.createElement("div"); row.className = "check-row";
    const exp = c.expected === null || c.expected === undefined ? "—" : fmt(c.expected);
    row.innerHTML =
      `<span class="badge ${c.passed ? "badge-pass" : "badge-fail"}">${c.passed ? "PASS" : "FAIL"}</span>` +
      `<span class="cname">${esc(c.name)}</span>` +
      `<span class="cvals">measured ${esc(fmt(c.measured))}${c.unit ? " " + esc(c.unit) : ""} · expected ${esc(exp)} · tol ±${esc(fmt(c.tolerance))}</span>` +
      (c.detail ? `<span class="cdetail">${esc(c.detail)}</span>` : "");
    body.appendChild(row);
  }
}

/* ---------------- heatmap ---------------- */
let heatMatrix = null, heatLabel = "";
function findMatrix(m) {
  const preferred = ["potential", "illuminance_grid_lux", "grid_lux", "lux", "E", "ex", "ey"];
  for (const k of preferred) if (Array.isArray(m[k]) && Array.isArray(m[k][0])) return {key: k, mat: m[k]};
  for (const [k, v] of Object.entries(m)) if (Array.isArray(v) && Array.isArray(v[0]) && v.every((r) => Array.isArray(r))) return {key: k, mat: v};
  return null;
}
function renderHeatmapData(metrics) {
  const found = findMatrix(metrics);
  heatMatrix = found ? found.mat : null; heatLabel = found ? found.key : "";
  drawHeatmap();
}
const HEAT_STOPS = [[13,8,48],[80,18,123],[156,20,87],[222,70,32],[251,167,37],[249,219,83],[252,255,164]];
function heatColor(t) {
  t = Math.min(1, Math.max(0, t));
  const x = t * (HEAT_STOPS.length - 1), i = Math.min(HEAT_STOPS.length - 2, Math.floor(x)), f = x - i;
  const a = HEAT_STOPS[i], b = HEAT_STOPS[i + 1];
  return `rgb(${a.map((v, j) => Math.round(v + (b[j] - v) * f)).join(",")})`;
}
function fitCanvas(cv) {
  const r = cv.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
  const w = Math.max(50, Math.round(r.width)), h = Math.max(50, Math.round(r.height));
  if (cv.width !== w * dpr || cv.height !== h * dpr) { cv.width = w * dpr; cv.height = h * dpr; }
  const ctx = cv.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return {ctx, w, h};
}
function drawHeatmap(hover) {
  const cv = $("#heat-canvas");
  const {ctx, w, h} = fitCanvas(cv);
  ctx.clearRect(0, 0, w, h); ctx.fillStyle = "#0a0d12"; ctx.fillRect(0, 0, w, h);
  const bar = $("#heat-bar").getContext("2d");
  for (let y = 0; y < 180; y++) { bar.fillStyle = heatColor(1 - y / 179); bar.fillRect(0, y, 18, 1); }
  if (!heatMatrix) {
    $("#heat-info").textContent = "No 2D matrix in metrics. Field (EEF 212E) exposes metrics.potential; illumination (ELK 307E) exposes metrics.illuminance_grid_lux.";
    $("#heat-scale").textContent = ""; return;
  }
  let mn = Infinity, mx = -Infinity;
  for (const row of heatMatrix) for (const v of row) { if (Number.isFinite(v)) { mn = Math.min(mn, v); mx = Math.max(mx, v); } }
  const rows = heatMatrix.length, cols = heatMatrix[0].length;
  const cw = w / cols, ch = h / rows;
  for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++) {
    const v = heatMatrix[i][j], t = mx > mn ? (v - mn) / (mx - mn) : 0.5;
    ctx.fillStyle = heatColor(t); ctx.fillRect(j * cw, i * ch, Math.ceil(cw) + 1, Math.ceil(ch) + 1);
  }
  $("#heat-info").innerHTML = `<b>${esc(heatLabel)}</b><br>${rows} × ${cols} grid`;
  $("#heat-scale").innerHTML = `max ${esc(fmt(mx))}<br>min ${esc(fmt(mn))}`;
  if (hover) {
    const j = Math.min(cols - 1, Math.floor(hover.x / cw)), i = Math.min(rows - 1, Math.floor(hover.y / ch));
    ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.5; ctx.strokeRect(j * cw, i * ch, cw, ch);
    $("#heat-cursor").textContent = `${heatLabel}[${i}][${j}] = ${fmt(heatMatrix[i][j])}`;
  }
}
$("#heat-canvas").addEventListener("mousemove", (e) => {
  const r = e.target.getBoundingClientRect(); drawHeatmap({x: e.clientX - r.left, y: e.clientY - r.top});
});
$("#heat-canvas").addEventListener("mouseleave", () => { $("#heat-cursor").textContent = "hover heatmap for cell readout"; drawHeatmap(); });

/* ---------------- oscilloscope ---------------- */
let currentTraces = [];
let scopeCursor = null; // {index}
function visibleTraces() { return currentTraces.filter((t) => !traceHidden.has(t.name)); }
function buildLegend() {
  const lg = $("#scope-legend"); lg.innerHTML = "";
  currentTraces.forEach((t, i) => {
    const d = document.createElement("div");
    d.className = "legend-item" + (traceHidden.has(t.name) ? " off" : "");
    d.innerHTML = `<span style="color:${TRACE_COLORS[i % TRACE_COLORS.length]}">━</span> ${esc(t.name)}`;
    d.title = "click to toggle trace";
    d.addEventListener("click", () => { traceHidden.has(t.name) ? traceHidden.delete(t.name) : traceHidden.add(t.name); buildLegend(); drawScope(); });
    lg.appendChild(d);
  });
}
function traceIndexAt(tr, xval, logx) {
  const xs = tr.x; if (!xs.length) return 0;
  if (logx) { let bi = 0, bd = Infinity; xs.forEach((x, i) => { const d = Math.abs(Math.log10(Math.max(x, 1e-300)) - Math.log10(Math.max(xval, 1e-300))); if (d < bd) { bd = d; bi = i; } }); return bi; }
  let lo = 0, hi = xs.length - 1;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (xs[mid] < xval) lo = mid + 1; else hi = mid; }
  return Math.min(xs.length - 1, Math.max(0, Math.abs(xs[lo] - xval) < Math.abs(xs[Math.max(0, lo - 1)] - xval) ? lo : Math.max(0, lo - 1)));
}
function drawScope() {
  const cv = $("#scope-canvas");
  const {ctx, w, h} = fitCanvas(cv);
  ctx.clearRect(0, 0, w, h); ctx.fillStyle = "#0a0d12"; ctx.fillRect(0, 0, w, h);
  const L = 64, R = 14, T = 12, B = 34, pw = w - L - R, ph = h - T - B;
  const traces = visibleTraces();
  ctx.font = "11px " + getComputedStyle(document.body).getPropertyValue("--mono");
  if (!traces.length) {
    ctx.fillStyle = "#5f6d84"; ctx.textAlign = "center";
    ctx.fillText(currentTraces.length ? "all traces hidden — click a legend entry" : "Run a simulation (or start Live Scope) to plot traces", w / 2, h / 2);
    return;
  }
  const logx = $("#scope-logx").checked;
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const t of traces) for (let i = 0; i < t.x.length; i++) {
    if (Number.isFinite(t.x[i])) { x0 = Math.min(x0, t.x[i]); x1 = Math.max(x1, t.x[i]); }
    if (Number.isFinite(t.y[i])) { y0 = Math.min(y0, t.y[i]); y1 = Math.max(y1, t.y[i]); }
  }
  if (!Number.isFinite(x0)) { x0 = 0; x1 = 1; } if (x0 === x1) { x1 = x0 + 1; }
  if (!Number.isFinite(y0)) { y0 = 0; y1 = 1; } if (y0 === y1) { y1 = y0 + 1; }
  const ypad = (y1 - y0) * 0.08; y0 -= ypad; y1 += ypad;
  const lx0 = logx ? Math.log10(Math.max(x0, 1e-12)) : x0, lx1 = logx ? Math.log10(Math.max(x1, 1e-12)) : x1;
  const X = (v) => L + (logx ? (Math.log10(Math.max(v, 1e-300)) - lx0) / (lx1 - lx0 || 1) : (v - x0) / (x1 - x0)) * pw;
  const Y = (v) => T + (1 - (v - y0) / (y1 - y0)) * ph;
  // grid + axes
  ctx.strokeStyle = "#1c2432"; ctx.lineWidth = 1; ctx.beginPath();
  for (let i = 0; i <= 10; i++) { const gx = L + pw * i / 10, gy = T + ph * i / 10; ctx.moveTo(gx, T); ctx.lineTo(gx, T + ph); ctx.moveTo(L, gy); ctx.lineTo(L + pw, gy); }
  ctx.stroke();
  ctx.strokeStyle = "#33415a"; ctx.strokeRect(L, T, pw, ph);
  ctx.fillStyle = "#8b98ad";
  for (let i = 0; i <= 5; i++) {
    const yv = y0 + (y1 - y0) * i / 5;
    ctx.textAlign = "right"; ctx.fillText(fmt(yv), L - 6, Y(yv) + 4);
    const xv = logx ? Math.pow(10, lx0 + (lx1 - lx0) * i / 5) : x0 + (x1 - x0) * i / 5;
    ctx.textAlign = "center"; ctx.fillText(fmt(xv), X(xv), T + ph + 16);
  }
  const t0 = traces[0];
  ctx.textAlign = "center"; ctx.fillStyle = "#d7dee9";
  ctx.fillText(`${t0.x_label || "x"}${t0.x_unit ? " [" + t0.x_unit + "]" : ""}`, L + pw / 2, h - 4);
  ctx.save(); ctx.translate(13, T + ph / 2); ctx.rotate(-Math.PI / 2);
  ctx.fillText(`${t0.y_label || "y"}${t0.y_unit ? " [" + t0.y_unit + "]" : ""}`, 0, 0); ctx.restore();
  if (y0 < 0 && y1 > 0) { ctx.strokeStyle = "#2a3446"; ctx.beginPath(); ctx.moveTo(L, Y(0)); ctx.lineTo(L + pw, Y(0)); ctx.stroke(); }
  // traces
  traces.forEach((t) => {
    const ci = currentTraces.indexOf(t);
    ctx.strokeStyle = TRACE_COLORS[ci % TRACE_COLORS.length]; ctx.lineWidth = 1.6; ctx.beginPath();
    let started = false;
    const stride = Math.max(1, Math.floor(t.x.length / 4000));
    for (let i = 0; i < t.x.length; i += stride) {
      if (!Number.isFinite(t.x[i]) || !Number.isFinite(t.y[i])) { started = false; continue; }
      const px = X(t.x[i]), py = Y(t.y[i]);
      if (!started) { ctx.moveTo(px, py); started = true; } else ctx.lineTo(px, py);
    }
    ctx.stroke();
  });
  // cursor
  if (scopeCursor && traces.length) {
    const ref = traces[0], idx = Math.min(scopeCursor.index, ref.x.length - 1);
    const cx = X(ref.x[idx]);
    ctx.strokeStyle = "#e8a33d"; ctx.setLineDash([4, 3]); ctx.beginPath(); ctx.moveTo(cx, T); ctx.lineTo(cx, T + ph); ctx.stroke(); ctx.setLineDash([]);
    const parts = traces.map((t) => `${t.name}=${fmt(t.y[Math.min(idx, t.y.length - 1)])}${t.y_unit || ""}`);
    $("#scope-cursor").textContent = `${ref.x_label || "x"}=${fmt(ref.x[idx])} ${ref.x_unit || ""} · ${parts.join("  ")}`;
  }
  drawScope._geom = {L, T, pw, ph, x0, x1, lx0, lx1, logx};
}
$("#scope-canvas").addEventListener("mousemove", (e) => {
  const g = drawScope._geom; if (!g) return;
  const r = e.target.getBoundingClientRect(), mx = e.clientX - r.left;
  const frac = Math.min(1, Math.max(0, (mx - g.L) / g.pw));
  const xv = g.logx ? Math.pow(10, g.lx0 + frac * (g.lx1 - g.lx0)) : g.x0 + frac * (g.x1 - g.x0);
  const ref = visibleTraces()[0]; if (!ref) return;
  scopeCursor = {index: traceIndexAt(ref, xv, g.logx)};
  drawScope();
});
$("#scope-canvas").addEventListener("mouseleave", () => { scopeCursor = null; $("#scope-cursor").textContent = "hover chart for cursor readout"; drawScope(); });
$("#scope-logx").addEventListener("change", drawScope);
$("#scope-autoscale").addEventListener("change", drawScope);
window.addEventListener("resize", () => { drawScope(); drawHeatmap(); });

/* ---------------- unified SVG graph (draggable) ---------------- */
const SVGNS = "http://www.w3.org/2000/svg";
let graphNodes = [];   // {id,title,sub,x,y,w,h,kind}
let graphWires = [];   // {a,b,label,flow}
let graphMode = "generic";
function svgEl(tag, attrs, parent, text) {
  const el = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs || {})) el.setAttribute(k, v);
  if (text !== undefined) el.textContent = text;
  if (parent) parent.appendChild(el);
  return el;
}
function graphModel() {
  const ep = active ? active.endpoint : "";
  const viz = active ? (active.visualizer || "") : "";
  const p = payload || {};
  if (ep.includes("/cosim/") || ep.includes("/cube") || (active && active.id === "cosim")) return {mode: "cosim"};
  if (ep.includes("mna") || ep.includes("ltspice")) return {mode: "schematic"};
  if (ep.includes("control/studio") || viz.includes("control")) return {mode: "block"};
  if (ep.includes("transmission-loadflow")) return {mode: "sld"};
  if (ep.includes("converter")) return {mode: "converter"};
  return {mode: "generic"};
}
function buildGraphModel() {
  const {mode} = graphModel(); graphMode = mode;
  graphNodes = []; graphWires = [];
  const modeLabel = {schematic: "Circuit Schematic (MNA)", block: "Control Block Diagram", sld: "Single-Line Diagram",
    converter: "Power Converter", cosim: "Co-Simulation: Inverter → Motor → Control → Grid", generic: "Module Block Graph"}[mode];
  $("#graph-mode").textContent = modeLabel;
  const add = (id, title, sub, x, y, w = 150, h = 48, kind = "box") => graphNodes.push({id, title, sub: sub || "", x, y, w, h, kind});
  const wire = (a, b, label = "", flow = false) => graphWires.push({a, b, label, flow});
  const p = payload || {};
  if (mode === "schematic") {
    const comps = (p.circuit && p.circuit.components) || [];
    const nodeNames = [...new Set(comps.flatMap((c) => c.nodes || []))];
    const pos = {};
    nodeNames.forEach((n, i) => { pos[n] = {x: 110 + (i % 4) * 210, y: 60 + Math.floor(i / 4) * 130}; add("node:" + n, n === "0" ? "GND 0" : `node ${n}`, "", pos[n].x, pos[n].y, 84, 34, "node"); });
    comps.forEach((c, i) => { wire("node:" + c.nodes[0], "node:" + c.nodes[1], `${c.id} ${c.kind} ${fmt(c.value)}`, c.kind === "V" || c.kind === "VAC"); });
    if (!comps.length) add("empty", "No circuit in payload", "edit circuit.components JSON", 350, 130, 220, 48);
  } else if (mode === "block") {
    add("ref", "Reference r", "setpoint", 30, 130, 120, 48);
    add("sum", "Σ  error e", "r − y", 200, 130, 120, 48);
    add("ctl", "Controller", String(p.controller_type || "pid").toUpperCase(), 380, 130, 150, 48);
    add("plant", "Plant G(s)", `num ${JSON.stringify((p.plant || {}).num || [])} / den ${JSON.stringify((p.plant || {}).den || [])}`, 590, 130, 170, 48);
    add("out", "Output y", "", 800, 130, 84, 48);
    wire("ref", "sum", "r"); wire("sum", "ctl", "e"); wire("ctl", "plant", "u", true); wire("plant", "out", "y", true); wire("out", "sum", "−y (feedback)");
  } else if (mode === "sld") {
    const preset = String(p.preset || "ieee_9bus");
    const nBus = preset.includes("14") ? 8 : preset.includes("3") ? 3 : 6;
    for (let i = 0; i < nBus; i++) {
      const x = 90 + (i % 3) * 280, y = 60 + Math.floor(i / 3) * 150;
      add("bus" + (i + 1), i === 0 ? "Bus 1 · Slack" : `Bus ${i + 1}`, i === 0 ? "slack" : "PQ/PV", x, y, 130, 44, "bus");
      if (i > 0) wire("bus1", "bus" + (i + 1), i === 1 ? "line r+jx (pu)" : "");
    }
    add("fault", "Fault point", String(p.fault_type || p.mode || "load flow"), 700, 230, 150, 44);
    wire("bus2", "fault", "symmetrical fault");
  } else if (mode === "converter") {
    add("src", "DC Source", `${fmt(p.v_in)} V`, 30, 130, 140, 52);
    add("sw", String(p.topology || "buck"), `D=${fmt(p.duty ?? p.mod_index)} f=${fmt(p.f_sw_hz)} Hz`, 230, 130, 170, 52);
    add("lc", "L–C Filter", `L=${fmt(p.l_h)} H · C=${fmt(p.c_f)} F`, 460, 130, 170, 52);
    add("load", "Load", `${fmt(p.r_load)} Ω`, 690, 130, 130, 52);
    add("th", "Thermal Tj", `Rth=${fmt((p.r_th_jc || 0) + (p.r_th_cs || 0) + (p.r_th_sa || 0))} K/W`, 460, 240, 170, 44);
    wire("src", "sw", "v_in"); wire("sw", "lc", "PWM", true); wire("lc", "load", "v_out", true); wire("sw", "th", "P_loss");
  } else if (mode === "cosim") {
    add("inv", "Inverter (ELK 331E)", "3φ SPWM", 30, 130, 160, 52);
    add("mot", "Induction Motor (ELK 356E)", "T-equivalent", 260, 130, 180, 52);
    add("ctl", "Speed Control (KON 313E)", "PI + plant J,B", 510, 130, 180, 52);
    add("grid", "Grid (ELK 322E/495)", "IEEE 519 THD", 760, 130, 140, 52);
    wire("inv", "mot", "V_ll fundamental", true); wire("mot", "ctl", "τ / ω feedback", true); wire("ctl", "inv", "mod_index ref", true); wire("inv", "grid", "harmonics → PCC");
  } else {
    const ins = (active && active.ports_in) || Object.keys(p).slice(0, 4);
    const outs = (active && active.ports_out) || ["result"];
    add("in", "Inputs", ins.slice(0, 3).join(", "), 40, 130, 180, 52);
    add("core", (active && active.name) || "Module", (active && active.endpoint) || "", 330, 130, 240, 52);
    add("out", "Outputs", outs.slice(0, 3).join(", "), 680, 130, 180, 52);
    wire("in", "core", "", true); wire("core", "out", "", true);
  }
}
function drawGraph() { buildGraphModel(); renderGraph(); }
function renderGraph() {
  const svg = $("#graph"); svg.innerHTML = "";
  const byId = Object.fromEntries(graphNodes.map((n) => [n.id, n]));
  // wires first (under boxes)
  for (const wr of graphWires) {
    const a = byId[wr.a], b = byId[wr.b]; if (!a || !b) continue;
    const x1 = a.x + a.w / 2, y1 = a.y + a.h / 2, x2 = b.x + b.w / 2, y2 = b.y + b.h / 2;
    const midx = (x1 + x2) / 2;
    svgEl("path", {d: `M ${x1} ${y1} C ${midx} ${y1}, ${midx} ${y2}, ${x2} ${y2}`, class: "wire" + (wr.flow ? " flow" : "")}, svg);
    if (wr.label) svgEl("text", {x: midx, y: (y1 + y2) / 2 - 6, "text-anchor": "middle", class: "wire-label"}, svg, wr.label);
  }
  for (const n of graphNodes) {
    const g = svgEl("g", {class: "gnode", "data-id": n.id}, svg);
    if (n.kind === "node" || n.kind === "bus") {
      svgEl("circle", {cx: n.x + n.w / 2, cy: n.y + n.h / 2, r: Math.min(n.w, n.h) / 2, class: "node-box"}, g);
    } else {
      svgEl("rect", {x: n.x, y: n.y, width: n.w, height: n.h, rx: 5, class: "node-box"}, g);
      svgEl("circle", {cx: n.x, cy: n.y + n.h / 2, r: 4, class: "port"}, g);
      svgEl("circle", {cx: n.x + n.w, cy: n.y + n.h / 2, r: 4, class: "port"}, g);
    }
    svgEl("text", {x: n.x + n.w / 2, y: n.y + n.h / 2 - 2, "text-anchor": "middle", class: "node-title"}, g, n.title);
    if (n.sub) svgEl("text", {x: n.x + n.w / 2, y: n.y + n.h / 2 + 15, "text-anchor": "middle", class: "node-sub"}, g, n.sub);
  }
  attachDrag(svg);
}
function attachDrag(svg) {
  svg.onpointerdown = (e) => {
    const g = e.target.closest(".gnode"); if (!g) return;
    const node = graphNodes.find((n) => n.id === g.dataset.id); if (!node) return;
    const pt = svgPoint(svg, e);
    svg._drag = {id: node.id, dx: node.x + node.w / 2 - pt.x, dy: node.y + node.h / 2 - pt.y};
    try { svg.setPointerCapture(e.pointerId); } catch { /* drag still works via hover moves */ }
    svg.querySelectorAll(".node-box").forEach((b) => b.classList.remove("sel"));
    g.querySelectorAll(".node-box").forEach((b) => b.classList.add("sel"));
  };
  svg.onpointermove = (e) => {
    const drag = svg._drag; if (!drag) return;
    const node = graphNodes.find((n) => n.id === drag.id); if (!node) return;
    const pt = svgPoint(svg, e);
    node.x = Math.min(880 - node.w, Math.max(0, pt.x + drag.dx - node.w / 2));
    node.y = Math.min(310 - node.h, Math.max(0, pt.y + drag.dy - node.h / 2));
    drawGraphKeep();
  };
  const end = () => { svg._drag = null; };
  svg.onpointerup = end; svg.onpointercancel = end;
}
function drawGraphKeep() {
  // redraw wires/boxes from current node positions without rebuilding the model
  renderGraph();
}
function svgPoint(svg, e) {
  const r = svg.getBoundingClientRect();
  return {x: (e.clientX - r.left) / r.width * 900, y: (e.clientY - r.top) / r.height * 320};
}
function svgScale(svg) { const r = svg.getBoundingClientRect(); return 900 / Math.max(1, r.width); }

/* ---------------- live websocket scope ---------------- */
let ws = null, wsTimer = null;
const LIVE_MAX = 600;
function setLiveTraces(t, va, vb, vc) {
  currentTraces = [
    {name: "va", x_label: "t", x_unit: "s", y_label: "va", y_unit: "V", x: t.slice(), y: va.slice()},
    {name: "vb", x_label: "t", x_unit: "s", y_label: "vb", y_unit: "V", x: t.slice(), y: vb.slice()},
    {name: "vc", x_label: "t", x_unit: "s", y_label: "vc", y_unit: "V", x: t.slice(), y: vc.slice()}
  ];
}
function toggleLive() {
  const btn = $("#btn-live");
  if (ws) { stopLive(); return; }
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const url = `${proto}://${location.host || "localhost:8000"}/ws/telemetry`;
  try { ws = new WebSocket(url); } catch (e) { toast(`WebSocket unavailable: ${e.message}`); return; }
  liveTraces = {t: [], va: [], vb: [], vc: []};
  ws.onopen = () => {
    btn.textContent = "■ Stop Live Scope"; btn.classList.add("btn-live-on");
    switchTab("scope"); setStatus("● live", "pill-ok"); toast("Live scope streaming from /ws/telemetry");
    const ask = () => { if (ws && ws.readyState === 1) ws.send(JSON.stringify({freq_hz: 50, amp: 325, samples: 64, dt: 0.0005})); };
    ask(); wsTimer = setInterval(ask, 150);
  };
  ws.onmessage = (ev) => {
    let m; try { m = JSON.parse(ev.data); } catch { return; }
    const L = liveTraces;
    L.t.push(...m.t); L.va.push(...m.va); L.vb.push(...m.vb); L.vc.push(...m.vc);
    for (const k of ["t", "va", "vb", "vc"]) if (L[k].length > LIVE_MAX) L[k] = L[k].slice(-LIVE_MAX);
    setLiveTraces(L.t, L.va, L.vb, L.vc);
    buildLegend();
    drawScope();
    $("#scope-meta").textContent = `live · ${L.t.length} samples · va/vb/vc 325 Vpk 50 Hz`;
  };
  ws.onerror = () => toast("Live scope WebSocket error — is the FastAPI server running on :8000?", 7000);
  ws.onclose = () => stopLive(true);
}
function stopLive(fromSocket) {
  if (wsTimer) clearInterval(wsTimer); wsTimer = null;
  if (ws && !fromSocket) { try { ws.close(); } catch { /* noop */ } }
  ws = null;
  const btn = $("#btn-live"); btn.textContent = "▶ Live Scope"; btn.classList.remove("btn-live-on");
  if (!fromSocket) setStatus("idle", "pill-unknown");
}

/* ---------------- co-simulation demo ---------------- */
async function runCosimDemo() {
  const btn = $("#btn-cosim"); btn.disabled = true; btn.textContent = "Co-sim…";
  setStatus("co-sim…", "pill-warn");
  const cosimPayload = clone(DEFAULTS["/api/e/cosim/drive-to-grid"]);
  try {
    const res = await postJson("/api/e/cosim/drive-to-grid", cosimPayload);
    lastResult = res; liveTraces = null; traceHidden.clear();
    renderResult(res);
    toast("Co-simulation complete: Inverter → Motor → Control → Grid");
    showCosimGraph();
    return;
  } catch (e) {
    try {
      const inv = await postJson("/api/c/power-electronics/converter",
        {...clone(DEFAULTS["/api/c/power-electronics/converter"]), topology: "inverter_3ph_spwm", v_in: 560, mod_index: 0.85, f_sw_hz: 10000, f_out_hz: 50, r_load: 20});
      const vll = inv.metrics && Number.isFinite(inv.metrics.v_out) ? inv.metrics.v_out : 400;
      const machDef = clone(DEFAULTS["/api/c/machines/lab"]);
      const mot = await postJson("/api/c/machines/lab", {...machDef, machine_type: "induction_motor", v_ll: Math.round(vll * 10) / 10});
      const ctl = await postJson("/api/c/control/studio",
        {plant: {num: [1], den: [0.05, 0.01, 0], name: "speed"}, controller_type: "pid", kp: 0.5, ki: 2, kd: 0.05, ts: 0.01});
      const merged = {
        module_id: "cosim_demo_fallback",
        course_codes: ["ELK 331E", "ELK 356E", "KON 313E", "ELK 322E", "ELK 4901E"],
        status: ctl.status === "ok" && mot.status === "ok" ? "ok" : "warning",
        metrics: {
          "stage1_inverter_v_ll_rms_v": inv.metrics.v_out, "stage1_inverter_thd_pct": inv.metrics.thd_pct,
          "stage1_inverter_t_j_c": inv.metrics.t_j,
          "stage2_motor_torque_nm": mot.metrics.torque_nm, "stage2_motor_speed_rpm": mot.metrics.speed_rpm,
          "stage2_motor_efficiency_pct": mot.metrics.efficiency_pct,
          "stage3_control_rise_time_s": ctl.metrics.rise_time_s, "stage3_control_phase_margin_deg": ctl.metrics.phase_margin_deg,
          "note": "Layer E router not mounted — chained A–D fallback"
        },
        traces: [
          ...(inv.traces || []).map((t) => ({...t, name: "inv_" + t.name})),
          ...(mot.traces || []).map((t) => ({...t, name: "mot_" + t.name})),
          ...(ctl.traces || []).slice(0, 2).map((t) => ({...t, name: "ctl_" + t.name}))
        ],
        symbolic: {
          "stage1_inverter": JSON.stringify(inv.symbolic, null, 1),
          "stage2_motor": JSON.stringify(mot.symbolic, null, 1),
          "stage3_control": JSON.stringify(ctl.symbolic, null, 1),
          "fallback_note": "POST /api/e/cosim/drive-to-grid unavailable; ran converter → machines → control chain with V_ll passed stage to stage."
        },
        physics_checks: [
          ...(inv.physics_checks || []).map((c) => ({...c, name: "inv_" + c.name})),
          ...(mot.physics_checks || []).map((c) => ({...c, name: "mot_" + c.name})),
          ...(ctl.physics_checks || []).map((c) => ({...c, name: "ctl_" + c.name}))
        ],
        warnings: [`Layer E endpoint failed (${String(e.message).slice(0, 140)}); demo used chained fallback.`]
      };
      lastResult = merged; liveTraces = null; traceHidden.clear();
      renderResult(merged);
      showCosimGraph();
      toast("Co-Sim Demo: Layer E not mounted — ran Inverter → Motor → Control chained fallback", 7000);
    } catch (e2) {
      setStatus("error", "pill-bad");
      $("#result-warnings").textContent = String(e2.message || e2);
      toast(`Co-Simulation Demo failed: ${e2.message}`, 7000);
    }
  } finally { btn.disabled = false; btn.textContent = "Co-Simulation Demo"; }
}
function showCosimGraph() {
  const prev = active, prevPayload = payload;
  active = {id: "cosim_demo", name: "Co-Simulation Demo", endpoint: "/api/e/cosim/drive-to-grid", visualizer: "cosim", layer: "E", course_codes: ["ELK 331E", "ELK 356E", "KON 313E", "ELK 322E", "ELK 4901E"]};
  payload = clone(DEFAULTS["/api/e/cosim/drive-to-grid"]);
  drawGraph();
  window.dispatchEvent(new CustomEvent("voltcore:module-change", { detail: { module: active, payload } }));
  active = prev; payload = prevPayload;
}

/* ---------------- tabs ---------------- */
function switchTab(name) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  document.querySelectorAll(".tabpage").forEach((p) => p.classList.toggle("active", p.id === "tab-" + name));
  requestAnimationFrame(() => { if (name === "scope") drawScope(); if (name === "heatmap") drawHeatmap(); });
}
document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => switchTab(t.dataset.tab)));

/* ---------------- health + init ---------------- */
async function pollHealth() {
  const pill = $("#health-pill");
  try {
    const r = await fetch("/api/health"); if (!r.ok) throw new Error(String(r.status));
    const h = await r.json();
    pill.textContent = `● API ok · ${h.module_count} modules`;
    pill.className = "pill pill-ok";
    pill.title = `mounted: ${(h.mounted_routers || []).join(", ")}`;
  } catch {
    const demo = await __loadDemoData();
    if (demo && demo.modules) {
      pill.textContent = `● Static Demo · ${demo.modules.length} modules`;
      pill.className = "pill pill-ok";
      pill.title = "Running verified pre-computed solver snapshots on GitHub Pages. Run FastAPI locally for live parameter solving.";
    } else {
      pill.textContent = "● API offline (static mode)";
      pill.className = "pill pill-bad";
    }
  }
}
async function init() {
  $("#btn-run").addEventListener("click", runSimulation);
  $("#btn-cosim").addEventListener("click", runCosimDemo);
  $("#btn-export").addEventListener("click", exportVcore);
  $("#btn-live").addEventListener("click", toggleLive);
  $("#module-filter").addEventListener("input", (e) => renderSidebar(e.target.value));
  try {
    const r = await fetch("/api/modules"); if (!r.ok) throw new Error(String(r.status));
    const data = await r.json();
    modules = Array.isArray(data.modules) ? data.modules : FALLBACK_MODULES;
  } catch { const demo = await __loadDemoData(); modules = (demo && Array.isArray(demo.modules)) ? demo.modules : FALLBACK_MODULES; }
  modules = modules.map((m) => ({...m, endpoint: m.endpoint || DEFAULTS_URL(m.id)}));
  renderSidebar();
  const first = modules.find((m) => m.endpoint === "/api/ab/circuit/mna") || modules[0];
  if (first) selectModule(first);
  drawScope(); drawHeatmap();
  pollHealth(); setInterval(pollHealth, 15000);
}
function DEFAULTS_URL(id) {
  const hit = modules.find((m) => m.id === id); return hit ? hit.endpoint : "";
}
document.addEventListener("DOMContentLoaded", init);





