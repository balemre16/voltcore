import { useCallback, useEffect, useRef, useState } from "react";
import TopBar from "./components/TopBar.jsx";
import Sidebar from "./components/Sidebar.jsx";
import GraphCanvas from "./components/GraphCanvas.jsx";
import VizTabs from "./components/VizTabs.jsx";
import Inspector from "./components/Inspector.jsx";
import HelpModal from "./components/HelpModal.jsx";
import { DEFAULTS, FALLBACK_MODULES, clone, getModuleHelp } from "./data/defaults.js";
import { I18N, getInitialLang, saveLang } from "./data/i18n.js";

const cloneData = typeof clone === "function" ? clone : (v) => JSON.parse(JSON.stringify(v));
const FALLBACKS = FALLBACK_MODULES || [];

let demoCache = null;
let demoPromise = null;

function loadDemoData() {
  if (demoCache) return Promise.resolve(demoCache);
  if (demoPromise) return demoPromise;
  demoPromise = fetch("./demo-data.json")
    .then((r) => (r.ok ? r.json() : null))
    .then((data) => {
      demoCache = data || null;
      return demoCache;
    })
    .catch(() => null)
    .finally(() => {
      demoPromise = null;
    });
  return demoPromise;
}

async function postJson(url, body) {
  try {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) {
      const text = await r.text().catch(() => "");
      let detail = text;
      try {
        const parsed = JSON.parse(text);
        detail = parsed?.detail ?? text;
        if (typeof detail !== "string") detail = JSON.stringify(detail);
      } catch { /* keep raw text */ }
      throw new Error(detail || `HTTP ${r.status}`);
    }
    return await r.json();
  } catch (err) {
    const demo = await loadDemoData();
    if (demo && demo.responses && demo.responses[url]) {
      return cloneData(demo.responses[url]);
    }
    throw err;
  }
}

function formatCount(value, n) {
  if (typeof value === "function") return value(n);
  if (typeof value === "string") {
    return value.replace(/\{n\}|\{count\}|%s|%d/g, String(n));
  }
  return value;
}

function pickText(t, key, fallback) {
  const v = t ? t[key] : undefined;
  if (typeof v === "string" && v) return v;
  if (typeof v === "function") {
    try { const out = v(); if (typeof out === "string" && out) return out; } catch { /* fall through */ }
  }
  return fallback;
}

const COSIM_ENDPOINT = "/api/e/cosim/drive-to-grid";
const COSIM_MODULE = {
  id: "cosim_demo",
  name: "Co-Simulation Demo",
  endpoint: COSIM_ENDPOINT,
  visualizer: "cosim",
  layer: "E",
  course_codes: ["ELK 331E", "ELK 356E", "KON 313E", "ELK 322E", "ELK 4901E"],
};

export default function App() {
  const [lang, setLang] = useState(() => {
    try { return getInitialLang() || "en"; } catch { return "en"; }
  });
  const t = (I18N && (I18N[lang] || I18N.en)) || {};
  const langRef = useRef(lang);
  langRef.current = lang;
  const tRef = useRef(t);
  tRef.current = t;

  const [modules, setModules] = useState([]);
  const [activeModule, setActiveModule] = useState(null);
  const [payload, setPayload] = useState({});
  const [jsonText, setJsonText] = useState("{}");
  const [jsonError, setJsonError] = useState("");
  const [result, setResult] = useState(null);
  const [traces, setTraces] = useState([]);
  const [status, setStatus] = useState(pickText(t, "idle", lang === "tr" ? "hazır" : "idle"));
  const [statusTone, setStatusTone] = useState("unknown");
  const [activeTab, setActiveTab] = useState("scope");
  const [filter, setFilter] = useState("");
  const [isLive, setIsLive] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [isCosimRunning, setIsCosimRunning] = useState(false);
  const [isCosimGraph, setIsCosimGraph] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const [helpTab, setHelpTab] = useState("module");
  const [health, setHealth] = useState({
    text: "… connecting",
    label: "… connecting",
    tone: "unknown",
    ok: false,
    mode: "unknown",
    moduleCount: 0,
    className: "pill pill-unknown",
    title: "",
  });
  const [toastMsg, setToastMsg] = useState("");

  const wsRef = useRef(null);
  const wsTimerRef = useRef(null);
  const liveTracesRef = useRef({ t: [], va: [], vb: [], vc: [] });
  const toastTimerRef = useRef(null);
  const activeModuleRef = useRef(null);
  activeModuleRef.current = activeModule;
  const payloadRef = useRef(payload);
  payloadRef.current = payload;

  const showToast = useCallback((msg, ms = 4200) => {
    if (!msg) return;
    setToastMsg(String(msg));
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => setToastMsg(""), ms);
  }, []);

  const handleLangChange = useCallback((next) => {
    if (next !== "tr" && next !== "en") return;
    setLang(next);
    try { saveLang(next); } catch { /* storage unavailable */ }
  }, []);

  const selectModule = useCallback((mod) => {
    const m = typeof mod === "string"
      ? (modules.find((x) => x.id === mod || x.endpoint === mod) || null)
      : mod;
    if (!m) return;
    const base = (DEFAULTS && (DEFAULTS[m.endpoint] || DEFAULTS[m.id])) || {};
    const nextPayload = cloneData(base);
    setActiveModule(m);
    setPayload(nextPayload);
    setJsonText(JSON.stringify(nextPayload, null, 2));
    setJsonError("");
    setResult(null);
    setTraces([]);
    setIsCosimGraph(false);
    setStatusTone("unknown");
    setStatus(pickText(tRef.current, "idle", langRef.current === "tr" ? "hazır" : "idle"));
    if (!(DEFAULTS && (DEFAULTS[m.endpoint] || DEFAULTS[m.id]))) {
      showToast(m.endpoint ? `${m.endpoint} — ${langRef.current === "tr" ? "varsayılan veri yok, JSON düzenleyip çalıştırın." : "no bundled default payload — edit JSON and run."}` : "");
    }
  }, [modules, showToast]);

  const selectModuleRef = useRef(selectModule);
  selectModuleRef.current = selectModule;

  // --- health polling (live API vs. static demo) ---
  useEffect(() => {
    let cancelled = false;
    async function pollHealth() {
      const tt = tRef.current;
      const lg = langRef.current;
      try {
        const r = await fetch("/api/health");
        if (!r.ok) throw new Error(String(r.status));
        const h = await r.json();
        if (cancelled) return;
        const count = h.module_count ?? (Array.isArray(h.modules) ? h.modules.length : 0);
        const text = formatCount(tt.apiOk, count)
          || pickText(tt, "apiOk", `● API ok · ${count} modules`);
        setHealth({
          text: String(text),
          label: String(text),
          status: "ok",
          tone: "ok",
          ok: true,
          mode: "live",
          moduleCount: count,
          className: "pill pill-ok",
          title: `mounted: ${(h.mounted_routers || []).join(", ")}`,
        });
      } catch {
        const demo = await loadDemoData();
        if (cancelled) return;
        if (demo && Array.isArray(demo.modules)) {
          const text = formatCount(tt.staticDemo, demo.modules.length)
            || pickText(tt, "staticDemo", `● Static Demo · ${demo.modules.length} modules`);
          setHealth({
            text: String(text),
            label: String(text),
            status: "ok",
            tone: "ok",
            ok: true,
            mode: "static-demo",
            moduleCount: demo.modules.length,
            className: "pill pill-ok",
            title: lg === "tr"
              ? "GitHub Pages üzerinde doğrulanmış önceden hesaplanmış çözücü anlık görüntüleri çalışıyor. Canlı çözüm için FastAPI'yi yerel çalıştırın."
              : "Running verified pre-computed solver snapshots on GitHub Pages. Run FastAPI locally for live parameter solving.",
          });
        } else {
          const text = pickText(tt, "apiOffline", lg === "tr" ? "● API çevrimdışı (statik mod)" : "● API offline (static mode)");
          setHealth({
            text: String(text),
            label: String(text),
            status: "bad",
            tone: "bad",
            ok: false,
            mode: "offline",
            moduleCount: 0,
            className: "pill pill-bad",
            title: "",
          });
        }
      }
    }
    pollHealth();
    const id = setInterval(pollHealth, 15000);
    return () => { cancelled = true; clearInterval(id); };
  }, [lang]);

  // --- initial module load ---
  useEffect(() => {
    let cancelled = false;
    (async () => {
      let list = null;
      try {
        const r = await fetch("/api/modules");
        if (!r.ok) throw new Error(String(r.status));
        const data = await r.json();
        list = Array.isArray(data.modules) ? data.modules : (Array.isArray(data) ? data : null);
      } catch { /* fall through to demo / fallback */ }
      if (!list) {
        const demo = await loadDemoData();
        if (demo && Array.isArray(demo.modules)) list = demo.modules;
      }
      if (!list || !list.length) list = FALLBACKS;
      if (cancelled || !list.length) return;
      setModules(list);
      const first = list.find((m) => m.endpoint === "/api/ab/circuit/mna") || list[0];
      if (first) selectModuleRef.current(first);
    })();
    return () => { cancelled = true; };
  }, []);

  // selection needs the loaded list for id-string lookups; keep modules fresh
  useEffect(() => { selectModuleRef.current = selectModule; }, [selectModule]);

  // --- keyboard shortcuts ---
  useEffect(() => {
    function onKeyDown(ev) {
      if (ev.key === "Escape") {
        setHelpOpen(false);
        return;
      }
      if (ev.key === "?" && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
        const node = ev.target;
        const tag = node ? String(node.tagName || "").toUpperCase() : "";
        if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (node && node.isContentEditable)) return;
        ev.preventDefault();
        setHelpTab("module");
        setHelpOpen(true);
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, []);

  // --- cleanup ---
  useEffect(() => () => {
    if (wsTimerRef.current) clearInterval(wsTimerRef.current);
    if (wsRef.current) { try { wsRef.current.close(); } catch { /* noop */ } }
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
  }, []);

  function currentPayload() {
    try {
      const parsed = jsonText ? JSON.parse(jsonText) : payloadRef.current;
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : payloadRef.current;
    } catch {
      setJsonError(lang === "tr" ? "Önce istek JSON'unu düzeltin." : "Fix the request JSON first.");
      return null;
    }
  }

  async function runSimulation() {
    const active = activeModuleRef.current;
    if (!active) return;
    const body = currentPayload();
    if (!body) { showToast(lang === "tr" ? "Önce istek JSON'unu düzeltin." : "Fix the request JSON first."); return; }
    setIsRunning(true);
    setStatus(pickText(t, "running", lang === "tr" ? "çalışıyor…" : "running…"));
    setStatusTone("warn");
    try {
      const res = await postJson(active.endpoint, body);
      setResult(res);
      setTraces(Array.isArray(res.traces) ? res.traces : []);
      const st = res.status || "ok";
      setStatus(`● ${st}`);
      setStatusTone(st === "ok" ? "ok" : st === "warning" ? "warn" : "bad");
      showToast(`${pickText(t, "simulationComplete", lang === "tr" ? "Simülasyon tamam" : "Simulation complete")}: ${res.module_id || active.id} (${st})`);
    } catch (e) {
      setStatus(pickText(t, "error", "error"));
      setStatusTone("bad");
      setResult({ module_id: active.id, status: "error", warnings: [String(e?.message || e)], metrics: {}, symbolic: {}, physics_checks: [], traces: [] });
      showToast(`${pickText(t, "runFailed", lang === "tr" ? "Çalıştırma başarısız" : "Run failed")} — ${e?.message || e}`, 7000);
    } finally {
      setIsRunning(false);
    }
  }

  async function runCosimDemo() {
    setIsCosimRunning(true);
    setStatus(pickText(t, "cosimRunning", "co-sim…"));
    setStatusTone("warn");
    const cosimPayload = cloneData((DEFAULTS && DEFAULTS[COSIM_ENDPOINT]) || {});
    try {
      const res = await postJson(COSIM_ENDPOINT, cosimPayload);
      setResult(res);
      setTraces(Array.isArray(res.traces) ? res.traces : []);
      setIsCosimGraph(true);
      const st = res.status || "ok";
      setStatus(`● ${st}`);
      setStatusTone(st === "ok" ? "ok" : st === "warning" ? "warn" : "bad");
      showToast(pickText(t, "cosimComplete", "Co-simulation complete: Inverter → Motor → Control → Grid"));
      return;
    } catch (e) {
      try {
        const convDef = (DEFAULTS && DEFAULTS["/api/c/power-electronics/converter"]) || {};
        const inv = await postJson("/api/c/power-electronics/converter", {
          ...cloneData(convDef), topology: "inverter_3ph_spwm", v_in: 560, mod_index: 0.85, f_sw_hz: 10000, f_out_hz: 50, r_load: 20,
        });
        const vll = inv.metrics && Number.isFinite(inv.metrics.v_out) ? inv.metrics.v_out : 400;
        const machDef = (DEFAULTS && DEFAULTS["/api/c/machines/lab"]) || {};
        const mot = await postJson("/api/c/machines/lab", {
          ...cloneData(machDef), machine_type: "induction_motor", v_ll: Math.round(vll * 10) / 10,
        });
        const ctl = await postJson("/api/c/control/studio", {
          plant: { num: [1], den: [0.05, 0.01, 0], name: "speed" }, controller_type: "pid", kp: 0.5, ki: 2, kd: 0.05, ts: 0.01,
        });
        const merged = {
          module_id: "cosim_demo_fallback",
          course_codes: COSIM_MODULE.course_codes,
          status: ctl.status === "ok" && mot.status === "ok" ? "ok" : "warning",
          metrics: {
            stage1_inverter_v_ll_rms_v: inv.metrics?.v_out, stage1_inverter_thd_pct: inv.metrics?.thd_pct,
            stage1_inverter_t_j_c: inv.metrics?.t_j,
            stage2_motor_torque_nm: mot.metrics?.torque_nm, stage2_motor_speed_rpm: mot.metrics?.speed_rpm,
            stage2_motor_efficiency_pct: mot.metrics?.efficiency_pct,
            stage3_control_rise_time_s: ctl.metrics?.rise_time_s, stage3_control_phase_margin_deg: ctl.metrics?.phase_margin_deg,
            note: "Layer E router not mounted — chained A–D fallback",
          },
          traces: [
            ...(inv.traces || []).map((tr) => ({ ...tr, name: "inv_" + tr.name })),
            ...(mot.traces || []).map((tr) => ({ ...tr, name: "mot_" + tr.name })),
            ...(ctl.traces || []).slice(0, 2).map((tr) => ({ ...tr, name: "ctl_" + tr.name })),
          ],
          symbolic: {
            stage1_inverter: JSON.stringify(inv.symbolic, null, 1),
            stage2_motor: JSON.stringify(mot.symbolic, null, 1),
            stage3_control: JSON.stringify(ctl.symbolic, null, 1),
            fallback_note: "POST /api/e/cosim/drive-to-grid unavailable; ran converter → machines → control chain with V_ll passed stage to stage.",
          },
          physics_checks: [
            ...(inv.physics_checks || []).map((c) => ({ ...c, name: "inv_" + c.name })),
            ...(mot.physics_checks || []).map((c) => ({ ...c, name: "mot_" + c.name })),
            ...(ctl.physics_checks || []).map((c) => ({ ...c, name: "ctl_" + c.name })),
          ],
          warnings: [`Layer E endpoint failed (${String(e?.message || e).slice(0, 140)}); demo used chained fallback.`],
        };
        setResult(merged);
        setTraces(merged.traces);
        setIsCosimGraph(true);
        setStatus(`● ${merged.status}`);
        setStatusTone(merged.status === "ok" ? "ok" : "warn");
        showToast(pickText(t, "cosimFallback", "Co-Sim Demo: Layer E not mounted — ran Inverter → Motor → Control chained fallback"), 7000);
      } catch (e2) {
        setStatus(pickText(t, "error", "error"));
        setStatusTone("bad");
        setResult({ module_id: "cosim_demo", status: "error", warnings: [String(e2?.message || e2)], metrics: {}, symbolic: {}, physics_checks: [], traces: [] });
        setTraces([]);
        showToast(`${pickText(t, "cosimFailed", "Co-Simulation Demo failed")}: ${e2?.message || e2}`, 7000);
      }
    } finally {
      setIsCosimRunning(false);
    }
  }

  function exportVcore() {
    const body = currentPayload();
    if (!body) { showToast(lang === "tr" ? "Önce istek JSON'unu düzeltin." : "Fix the request JSON first."); return; }
    const active = activeModuleRef.current;
    const ws = {
      schema_version: "1.0.0",
      project_id: "voltcore-workbench",
      name: active ? `${active.name} session` : "VoltCore session",
      curriculum: "ITU_ELKE_LS_2021",
      modules: { [active ? active.id : "module"]: body },
      links: [
        { id: "link-inverter-motor", source_module: "power_electronics_converter", source_port: "v_out", target_module: "machines_lab", target_port: "v_ll", scale: 1 },
        { id: "link-motor-control", source_module: "machines_lab", source_port: "torque_nm", target_module: "control_studio", target_port: "plant", scale: 1 },
        { id: "link-control-grid", source_module: "control_studio", source_port: "step_response", target_module: "layer_d_transmission_loadflow", target_port: "grid", scale: 1 },
      ],
      bom: [], lab_datasets: [],
    };
    const blob = new Blob([JSON.stringify(ws, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "workbench.vcore.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 3000);
    postJson("/api/workspace/save", ws).catch(() => {});
    showToast(pickText(t, "exported", lang === "tr" ? "workbench.vcore.json dışa aktarıldı" : "Exported workbench.vcore.json"));
  }

  function stopLive() {
    if (wsTimerRef.current) { clearInterval(wsTimerRef.current); wsTimerRef.current = null; }
    if (wsRef.current) { try { wsRef.current.close(); } catch { /* noop */ } wsRef.current = null; }
    setIsLive(false);
  }

  function toggleLive() {
    if (wsRef.current) { stopLive(); setStatus(pickText(t, "idle", lang === "tr" ? "hazır" : "idle")); setStatusTone("unknown"); return; }
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    const host = window.location.host || "localhost:8000";
    let ws;
    try { ws = new WebSocket(`${proto}://${host}/ws/telemetry`); }
    catch (e) { showToast(`${pickText(t, "wsUnavailable", "WebSocket unavailable")}: ${e.message}`); return; }
    wsRef.current = ws;
    liveTracesRef.current = { t: [], va: [], vb: [], vc: [] };
    ws.onopen = () => {
      setIsLive(true);
      setActiveTab("scope");
      setStatus("● live");
      setStatusTone("ok");
      showToast(pickText(t, "liveStreaming", "Live scope streaming from /ws/telemetry"));
      const ask = () => { if (ws.readyState === 1) ws.send(JSON.stringify({ freq_hz: 50, amp: 325, samples: 64, dt: 0.0005 })); };
      ask();
      if (wsTimerRef.current) clearInterval(wsTimerRef.current);
      wsTimerRef.current = setInterval(ask, 150);
    };
    ws.onmessage = (ev) => {
      let m; try { m = JSON.parse(ev.data); } catch { return; }
      const L = liveTracesRef.current;
      if (Array.isArray(m.t)) L.t.push(...m.t);
      if (Array.isArray(m.va)) L.va.push(...m.va);
      if (Array.isArray(m.vb)) L.vb.push(...m.vb);
      if (Array.isArray(m.vc)) L.vc.push(...m.vc);
      for (const k of ["t", "va", "vb", "vc"]) if (L[k].length > 600) L[k] = L[k].slice(-600);
      setTraces([
        { name: "va", x_label: "t", x_unit: "s", y_label: "va", y_unit: "V", x: L.t.slice(), y: L.va.slice() },
        { name: "vb", x_label: "t", x_unit: "s", y_label: "vb", y_unit: "V", x: L.t.slice(), y: L.vb.slice() },
        { name: "vc", x_label: "t", x_unit: "s", y_label: "vc", y_unit: "V", x: L.t.slice(), y: L.vc.slice() },
      ]);
    };
    ws.onerror = () => showToast(pickText(t, "wsError", "Live scope WebSocket error — is the FastAPI server running on :8000?"), 7000);
    ws.onclose = () => {
      if (wsTimerRef.current) { clearInterval(wsTimerRef.current); wsTimerRef.current = null; }
      if (wsRef.current === ws) wsRef.current = null;
      setIsLive(false);
    };
  }

  function handleFieldChange(key, value) {
    if (key && typeof key === "object") {
      const k = key.key ?? key.name;
      const v = key.value;
      if (!k) return;
      const next = { ...payloadRef.current, [k]: v };
      setPayload(next);
      setJsonText(JSON.stringify(next, null, 2));
      setJsonError("");
      return;
    }
    const next = { ...payloadRef.current, [key]: value };
    setPayload(next);
    setJsonText(JSON.stringify(next, null, 2));
    setJsonError("");
  }

  function handleJsonChange(text) {
    setJsonText(text);
    try {
      const parsed = JSON.parse(text);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) throw new Error(lang === "tr" ? "payload bir JSON nesnesi olmalı" : "payload must be a JSON object");
      setPayload(parsed);
      setJsonError("");
    } catch (e) {
      setJsonError(String(e?.message || e));
    }
  }

  function openHelp(tab) {
    setHelpTab(tab === "concept" ? "concept" : "module");
    setHelpOpen(true);
  }

  const warnings = (result && Array.isArray(result.warnings)) ? result.warnings : [];

  let briefText;
  if (!activeModule) {
    briefText = pickText(t, "briefDefault", lang === "tr" ? "Neyi çözdüğünü görmek için kenar çubuğundan bir modül seçin." : "Select a module from the sidebar to see what it solves.");
  } else {
    let helpText = "";
    try {
      const extract = (help) => {
        if (typeof help === "string") return help;
        if (help && typeof help === "object") {
          const inner = help[lang] || help.en || help.tr || help;
          if (typeof inner === "string") return inner;
          if (inner && typeof inner === "object") return inner.tagline || inner.overview || inner.summary || inner.description || inner.desc || "";
        }
        return "";
      };
      if (typeof getModuleHelp === "function") {
        helpText = extract(getModuleHelp(activeModule, lang));
        if (!helpText && activeModule.endpoint) helpText = extract(getModuleHelp(activeModule.endpoint, lang));
        if (!helpText && activeModule.id) helpText = extract(getModuleHelp(activeModule.id, lang));
      }
    } catch { helpText = ""; }
    const modTitle = typeof getModuleName === "function" ? getModuleName(activeModule, lang) : (activeModule.name || activeModule.id || "");
    briefText = helpText
      ? (modTitle ? `${modTitle} — ${helpText}` : helpText)
      : `${modTitle}${activeModule.endpoint ? ` (${activeModule.endpoint})` : ""}`;
  }
  const layer = activeModule ? String(activeModule.layer || "").toUpperCase() : "";
  let layerLabel;
  if (layer && t && typeof t.layerLabel === "function") {
    try { layerLabel = t.layerLabel(layer); } catch { layerLabel = ""; }
  }
  if (!layerLabel) layerLabel = layer ? (lang === "tr" ? `${layer} Katmanı` : `Layer ${layer}`) : (lang === "tr" ? "Modül" : "Module");

  const graphModule = isCosimGraph ? COSIM_MODULE : activeModule;

  return (
    <>
      <TopBar
        activeModule={activeModule}
        lang={lang}
        onLangChange={handleLangChange}
        health={health}
        isLive={isLive}
        isRunning={isRunning}
        isCosimRunning={isCosimRunning}
        onToggleLive={toggleLive}
        onRunCosim={runCosimDemo}
        onExport={exportVcore}
        onRun={runSimulation}
        onOpenConcept={() => openHelp("concept")}
        onOpenHelp={() => openHelp("module")}
        t={t}
      />
      <div id="layout">
        <Sidebar
          modules={modules}
          activeModule={activeModule}
          filter={filter}
          onFilterChange={setFilter}
          onSelectModule={selectModule}
          lang={lang}
          t={t}
        />
        <main id="center">
          <div className="module-brief" aria-live="polite">
            <div className="brief-main">
              <span className="brief-badge">{layerLabel}</span>
              <span className="brief-text">{briefText}</span>
            </div>
            <div className="brief-actions">
              <button type="button" className="brief-link" onClick={() => openHelp("module")}>
                {pickText(t, "briefMore", lang === "tr" ? "Bu sayfa ne yapar? ?" : "What does this do? ?")}
              </button>
              <button type="button" className="brief-link" onClick={() => openHelp("concept")}>
                {pickText(t, "briefConcept", lang === "tr" ? "Konsept Hakkında" : "About Concept")}
              </button>
            </div>
          </div>
          <GraphCanvas activeModule={graphModule} payload={payload} isCosimGraph={isCosimGraph} t={t} />
          <VizTabs
            result={result}
            traces={traces}
            status={status}
            statusTone={`pill-${statusTone || "unknown"}`}
            activeTab={activeTab}
            onTabChange={setActiveTab}
            t={t}
          />
        </main>
        <Inspector
          activeModule={activeModule}
          payload={payload}
          jsonText={jsonText}
          jsonError={jsonError}
          warnings={warnings}
          onFieldChange={handleFieldChange}
          onJsonChange={handleJsonChange}
          t={t}
        />
      </div>
      <HelpModal
        isOpen={helpOpen}
        tab={helpTab}
        onTabChange={(tab) => setHelpTab(tab === "concept" ? "concept" : "module")}
        onClose={() => setHelpOpen(false)}
        activeModule={activeModule}
        lang={lang}
        onLangChange={handleLangChange}
        t={t}
      />
      {toastMsg ? <div id="toast">{toastMsg}</div> : null}
    </>
  );
}


