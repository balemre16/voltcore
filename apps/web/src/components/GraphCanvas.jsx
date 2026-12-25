import { useEffect, useMemo, useRef, useState } from "react";
import { fmt } from "../data/defaults.js";

const W = 900;
const H = 320;

function clamp(v, lo, hi) {
  return Math.min(hi, Math.max(lo, v));
}

function truncate(text, maxChars) {
  const s = String(text ?? "");
  return s.length > maxChars ? `${s.slice(0, Math.max(1, maxChars - 1))}…` : s;
}

function graphModeFor(activeModule, isCosimGraph) {
  const ep = activeModule?.endpoint || "";
  const viz = activeModule?.visualizer || "";
  if (isCosimGraph || ep.includes("/cosim/") || ep.includes("/cube") || activeModule?.id === "cosim") return "cosim";
  if (ep.includes("mna") || ep.includes("ltspice")) return "schematic";
  if (ep.includes("control/studio") || viz.includes("control")) return "block";
  if (ep.includes("transmission-loadflow")) return "sld";
  if (ep.includes("converter")) return "converter";
  return "generic";
}

function buildModel(activeModule, payload, isCosimGraph, t) {
  const mode = graphModeFor(activeModule, isCosimGraph);
  const nodes = [];
  const wires = [];
  const add = (id, title, sub, x, y, w = 150, h = 48, kind = "box") =>
    nodes.push({ id, title: String(title ?? ""), sub: String(sub ?? ""), x, y, w, h, kind });
  const wire = (a, b, label = "", flow = false) => wires.push({ a, b, label, flow });
  const p = payload && typeof payload === "object" ? payload : {};

  if (mode === "schematic") {
    const comps = Array.isArray(p.circuit?.components) ? p.circuit.components : [];
    const nodeNames = [...new Set(comps.flatMap((c) => (Array.isArray(c?.nodes) ? c.nodes : [])))];
    nodeNames.forEach((n, i) => {
      add(
        `node:${n}`,
        n === "0" || n === "gnd" || n === "GND" ? "GND 0" : `node ${n}`,
        "",
        110 + (i % 4) * 210,
        60 + Math.floor(i / 4) * 130,
        84,
        34,
        "node",
      );
    });
    comps.forEach((c) => {
      if (!c || !Array.isArray(c.nodes) || c.nodes.length < 2) return;
      wire(`node:${c.nodes[0]}`, `node:${c.nodes[1]}`, `${c.id ?? ""} ${c.kind ?? ""} ${fmt(c.value)}`.trim(), c.kind === "V" || c.kind === "VAC");
    });
    if (!comps.length) add("empty", t?.noCircuit ?? "", t?.editCircuitJson ?? "", 340, 130, 220, 48);
  } else if (mode === "block") {
    add("ref", "Reference r", "setpoint", 30, 130, 120, 48);
    add("sum", "Σ  error e", "r − y", 200, 130, 120, 48);
    add("ctl", "Controller", String(p.controller_type || "pid").toUpperCase(), 380, 130, 150, 48);
    add("plant", "Plant G(s)", `num ${JSON.stringify(p.plant?.num || [])} / den ${JSON.stringify(p.plant?.den || [])}`, 590, 130, 170, 48);
    add("out", "Output y", "", 800, 130, 84, 48);
    wire("ref", "sum", "r");
    wire("sum", "ctl", "e");
    wire("ctl", "plant", "u", true);
    wire("plant", "out", "y", true);
    wire("out", "sum", "−y");
  } else if (mode === "sld") {
    const preset = String(p.preset || "ieee_9bus");
    const nBus = preset.includes("14") ? 8 : preset.includes("3") ? 3 : 6;
    for (let i = 0; i < nBus; i += 1) {
      add(
        `bus${i + 1}`,
        i === 0 ? "Bus 1 · Slack" : `Bus ${i + 1}`,
        i === 0 ? "slack" : "PQ/PV",
        90 + (i % 3) * 280,
        60 + Math.floor(i / 3) * 150,
        130,
        44,
        "bus",
      );
      if (i > 0) wire("bus1", `bus${i + 1}`, i === 1 ? "r+jx (pu)" : "");
    }
    add("fault", t?.faultPoint ?? "⚡", String(p.fault_type || p.mode || ""), 700, 230, 150, 44);
    wire("bus2", "fault", "");
  } else if (mode === "converter") {
    add("src", "DC Source", `${fmt(p.v_in)} V`, 30, 130, 140, 52);
    add("sw", String(p.topology || "buck"), `D=${fmt(p.duty ?? p.mod_index)} f=${fmt(p.f_sw_hz)} Hz`, 230, 130, 170, 52);
    add("lc", "L–C Filter", `L=${fmt(p.l_h)} H · C=${fmt(p.c_f)} F`, 460, 130, 170, 52);
    add("load", "Load", `${fmt(p.r_load)} Ω`, 690, 130, 130, 52);
    add("th", "Thermal Tj", `Rth=${fmt((p.r_th_jc || 0) + (p.r_th_cs || 0) + (p.r_th_sa || 0))} K/W`, 460, 240, 170, 44);
    wire("src", "sw", "v_in");
    wire("sw", "lc", "PWM", true);
    wire("lc", "load", "v_out", true);
    wire("sw", "th", "P_loss");
  } else if (mode === "cosim") {
    add("inv", "Inverter (ELK 331E)", "3φ SPWM", 30, 130, 160, 52);
    add("mot", "Induction Motor (ELK 356E)", "T-equivalent", 260, 130, 180, 52);
    add("ctl", "Speed Control (KON 313E)", "PI + J,B", 510, 130, 180, 52);
    add("grid", "Grid (ELK 322E/495)", "IEEE 519 THD", 760, 130, 140, 52);
    wire("inv", "mot", "V_ll", true);
    wire("mot", "ctl", "τ / ω", true);
    wire("ctl", "inv", "mod_index", true);
    wire("inv", "grid", "harmonics → PCC");
  } else {
    const ins = Array.isArray(activeModule?.ports_in) ? activeModule.ports_in : Object.keys(p).slice(0, 4);
    const outs = Array.isArray(activeModule?.ports_out) ? activeModule.ports_out : ["result"];
    add("in", "Inputs", ins.slice(0, 3).join(", "), 40, 130, 180, 52);
    add("core", activeModule?.name || "", activeModule?.endpoint || "", 330, 130, 240, 52);
    add("out", "Outputs", outs.slice(0, 3).join(", "), 680, 130, 180, 52);
    wire("in", "core", "", true);
    wire("core", "out", "", true);
  }
  return { mode, nodes, wires };
}

export default function GraphCanvas({ activeModule, payload, isCosimGraph, t }) {
  const endpoint = activeModule?.endpoint || "";
  const model = useMemo(
    () => buildModel(activeModule, payload, isCosimGraph, t),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [endpoint, activeModule?.id, activeModule?.visualizer, isCosimGraph, payload],
  );
  const signature = `${endpoint}|${model.mode}|${isCosimGraph ? 1 : 0}|${model.nodes.map((n) => n.id).join(",")}`;
  const [overrides, setOverrides] = useState({});
  const [selectedId, setSelectedId] = useState(null);
  const svgRef = useRef(null);
  const dragRef = useRef(null);

  useEffect(() => {
    setOverrides({});
    setSelectedId(null);
    dragRef.current = null;
  }, [signature]);

  const nodes = useMemo(
    () => model.nodes.map((n) => ({ ...n, ...(overrides[n.id] || {}) })),
    [model.nodes, overrides],
  );
  const byId = useMemo(() => Object.fromEntries(nodes.map((n) => [n.id, n])), [nodes]);

  function svgPoint(e) {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect || !rect.width || !rect.height) return { x: 0, y: 0 };
    return { x: ((e.clientX - rect.left) / rect.width) * W, y: ((e.clientY - rect.top) / rect.height) * H };
  }

  function onNodePointerDown(e, node) {
    e.stopPropagation();
    setSelectedId(node.id);
    const pt = svgPoint(e);
    dragRef.current = { id: node.id, dx: node.x + node.w / 2 - pt.x, dy: node.y + node.h / 2 - pt.y };
    try {
      svgRef.current?.setPointerCapture?.(e.pointerId);
    } catch {
      // Drag still works via pointermove on the svg.
    }
  }

  function onPointerMove(e) {
    const drag = dragRef.current;
    if (!drag) return;
    const node = byId[drag.id];
    if (!node) return;
    const pt = svgPoint(e);
    const x = clamp(pt.x + drag.dx - node.w / 2, 0, W - node.w);
    const y = clamp(pt.y + drag.dy - node.h / 2, 0, H - node.h);
    setOverrides((prev) => ({ ...prev, [drag.id]: { x, y } }));
  }

  function endDrag() {
    dragRef.current = null;
  }

  const modeLabel = t?.graphModes?.[model.mode] ?? model.mode;

  return (
    <section id="graph-panel" className="panel">
      <div className="panel-head">
        <span>{t?.unifiedGraph ?? ""}</span>
        <span className="muted">{modeLabel}</span>
        <span className="spacer" />
        <span className="muted hint">{t?.graphHint ?? ""}</span>
      </div>
      <svg
        id="graph"
        ref={svgRef}
        viewBox={`0 0 ${W} ${H}`}
        preserveAspectRatio="xMidYMid meet"
        role="img"
        aria-label={t?.unifiedGraph ?? ""}
        onPointerMove={onPointerMove}
        onPointerUp={endDrag}
        onPointerCancel={endDrag}
      >
        {model.wires.map((wr, i) => {
          const a = byId[wr.a];
          const b = byId[wr.b];
          if (!a || !b) return null;
          const x1 = a.x + a.w / 2;
          const y1 = a.y + a.h / 2;
          const x2 = b.x + b.w / 2;
          const y2 = b.y + b.h / 2;
          const midx = (x1 + x2) / 2;
          return (
            <g key={`${wr.a}-${wr.b}-${i}`}>
              <path d={`M ${x1} ${y1} C ${midx} ${y1}, ${midx} ${y2}, ${x2} ${y2}`} className={`wire${wr.flow ? " flow" : ""}`} />
              {wr.label ? (
                <text x={midx} y={(y1 + y2) / 2 - 6} textAnchor="middle" className="wire-label">
                  {wr.label}
                </text>
              ) : null}
            </g>
          );
        })}
        {nodes.map((n) => {
          const cx = n.x + n.w / 2;
          const cy = n.y + n.h / 2;
          const isRound = n.kind === "node" || n.kind === "bus";
          const maxChars = Math.max(4, Math.floor(n.w / 7));
          return (
            <g
              key={n.id}
              className="gnode"
              data-id={n.id}
              onPointerDown={(e) => onNodePointerDown(e, n)}
              style={{ cursor: "grab" }}
            >
              {isRound ? (
                <circle cx={cx} cy={cy} r={Math.min(n.w, n.h) / 2} className={`node-box${selectedId === n.id ? " sel" : ""}`} />
              ) : (
                <>
                  <rect x={n.x} y={n.y} width={n.w} height={n.h} rx={5} className={`node-box${selectedId === n.id ? " sel" : ""}`} />
                  <circle cx={n.x} cy={cy} r={4} className="port" />
                  <circle cx={n.x + n.w} cy={cy} r={4} className="port" />
                </>
              )}
              <text x={cx} y={cy - 2} textAnchor="middle" className="node-title" style={{ pointerEvents: "none" }}>
                {truncate(n.title, maxChars)}
              </text>
              {n.sub ? (
                <text x={cx} y={cy + 15} textAnchor="middle" className="node-sub" style={{ pointerEvents: "none" }}>
                  {truncate(n.sub, maxChars)}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
    </section>
  );
}
