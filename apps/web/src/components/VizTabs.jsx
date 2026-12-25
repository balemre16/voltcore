import { useEffect, useMemo, useRef, useState } from "react";
import { fmt, TRACE_COLORS } from "../data/defaults.js";

const HEAT_STOPS = [
  [13, 8, 48], [80, 18, 123], [156, 20, 87], [222, 70, 32],
  [251, 167, 37], [249, 219, 83], [252, 255, 164],
];

function heatColor(t) {
  const x = Math.min(1, Math.max(0, t)) * (HEAT_STOPS.length - 1);
  const i = Math.min(HEAT_STOPS.length - 2, Math.floor(x));
  const f = x - i;
  const a = HEAT_STOPS[i];
  const b = HEAT_STOPS[i + 1];
  return `rgb(${a.map((v, j) => Math.round(v + (b[j] - v) * f)).join(",")})`;
}

function fitCanvas(cv) {
  if (!cv) return null;
  const r = cv.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  const w = Math.max(50, Math.round(r.width));
  const h = Math.max(50, Math.round(r.height));
  if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
    cv.width = Math.round(w * dpr);
    cv.height = Math.round(h * dpr);
  }
  const ctx = cv.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w, h };
}

function traceIndexAt(xs, xval, logx) {
  if (!xs?.length) return 0;
  if (logx) {
    let bi = 0;
    let bd = Infinity;
    xs.forEach((x, i) => {
      const d = Math.abs(Math.log10(Math.max(x, 1e-300)) - Math.log10(Math.max(xval, 1e-300)));
      if (d < bd) { bd = d; bi = i; }
    });
    return bi;
  }
  let lo = 0;
  let hi = xs.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (xs[mid] < xval) lo = mid + 1; else hi = mid;
  }
  const loIdx = Math.min(xs.length - 1, Math.max(0, lo));
  const prevIdx = Math.max(0, loIdx - 1);
  return Math.abs(xs[loIdx] - xval) < Math.abs(xs[prevIdx] - xval) ? loIdx : prevIdx;
}

function useResizeSize(ref, deps) {
  const [size, setSize] = useState({ w: 0, h: 0 });
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof ResizeObserver === "undefined") return undefined;
    const ro = new ResizeObserver((entries) => {
      const r = entries[0]?.contentRect;
      if (r) setSize({ w: Math.round(r.width), h: Math.round(r.height) });
    });
    ro.observe(el);
    return () => ro.disconnect();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return size;
}

function valueText(v) {
  if (typeof v === "string" || typeof v === "number" || typeof v === "boolean" || v == null) return fmt(v);
  if (Array.isArray(v)) return fmt(v);
  try { return JSON.stringify(v); } catch { return fmt(v); }
}

function ScopeView({ traces, result, t }) {
  const wrapRef = useRef(null);
  const canvasRef = useRef(null);
  const geomRef = useRef(null);
  const [hiddenTraces, setHiddenTraces] = useState(() => new Set());
  const [logX, setLogX] = useState(false);
  const [autoscale, setAutoscale] = useState(true);
  const [cursorIndex, setCursorIndex] = useState(null);
  const size = useResizeSize(wrapRef, []);

  useEffect(() => {
    setHiddenTraces(new Set());
    setCursorIndex(null);
  }, [traces]);

  const safeTraces = useMemo(
    () => (Array.isArray(traces) ? traces.filter((tr) => tr && Array.isArray(tr.x) && Array.isArray(tr.y)) : []),
    [traces],
  );
  const visible = useMemo(() => safeTraces.filter((tr) => !hiddenTraces.has(tr.name)), [safeTraces, hiddenTraces]);

  useEffect(() => {
    const cv = canvasRef.current;
    if (!cv || size.w < 10 || size.h < 10) return;
    const fitted = fitCanvas(cv);
    if (!fitted) return;
    const { ctx, w, h } = fitted;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#0a0d12";
    ctx.fillRect(0, 0, w, h);
    const L = 64; const R = 14; const T = 12; const B = 34;
    const pw = w - L - R;
    const ph = h - T - B;
    ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, monospace";
    if (!visible.length) {
      ctx.fillStyle = "#5f6d84";
      ctx.textAlign = "center";
      ctx.fillText(safeTraces.length ? (t?.scopeAllHidden ?? "") : (t?.scopeEmpty ?? ""), w / 2, h / 2);
      geomRef.current = null;
      return;
    }
    const rangeSource = autoscale ? visible : safeTraces;
    let x0 = Infinity; let x1 = -Infinity; let y0 = Infinity; let y1 = -Infinity;
    for (const tr of rangeSource) {
      for (let i = 0; i < tr.x.length; i += 1) {
        if (Number.isFinite(tr.x[i])) { x0 = Math.min(x0, tr.x[i]); x1 = Math.max(x1, tr.x[i]); }
        if (Number.isFinite(tr.y[i])) { y0 = Math.min(y0, tr.y[i]); y1 = Math.max(y1, tr.y[i]); }
      }
    }
    if (!Number.isFinite(x0)) { x0 = 0; x1 = 1; }
    if (x0 === x1) x1 = x0 + 1;
    if (!Number.isFinite(y0)) { y0 = 0; y1 = 1; }
    if (y0 === y1) y1 = y0 + 1;
    const ypad = (y1 - y0) * 0.08;
    y0 -= ypad; y1 += ypad;
    const lx0 = logX ? Math.log10(Math.max(x0, 1e-12)) : x0;
    const lx1 = logX ? Math.log10(Math.max(x1, 1e-12)) : x1;
    const X = (v) => L + (logX ? (Math.log10(Math.max(v, 1e-300)) - lx0) / ((lx1 - lx0) || 1) : (v - x0) / (x1 - x0)) * pw;
    const Y = (v) => T + (1 - (v - y0) / (y1 - y0)) * ph;
    geomRef.current = { L, T, pw, ph, x0, x1, lx0, lx1, logX };
    ctx.strokeStyle = "#1c2432";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 0; i <= 10; i += 1) {
      const gx = L + (pw * i) / 10;
      const gy = T + (ph * i) / 10;
      ctx.moveTo(gx, T); ctx.lineTo(gx, T + ph);
      ctx.moveTo(L, gy); ctx.lineTo(L + pw, gy);
    }
    ctx.stroke();
    ctx.strokeStyle = "#33415a";
    ctx.strokeRect(L, T, pw, ph);
    ctx.fillStyle = "#8b98ad";
    for (let i = 0; i <= 5; i += 1) {
      const yv = y0 + ((y1 - y0) * i) / 5;
      ctx.textAlign = "right";
      ctx.fillText(fmt(yv), L - 6, Y(yv) + 4);
      const xv = logX ? 10 ** (lx0 + ((lx1 - lx0) * i) / 5) : x0 + ((x1 - x0) * i) / 5;
      ctx.textAlign = "center";
      ctx.fillText(fmt(xv), X(xv), T + ph + 16);
    }
    const ref = visible[0];
    ctx.textAlign = "center";
    ctx.fillStyle = "#d7dee9";
    ctx.fillText(`${ref.x_label || "x"}${ref.x_unit ? ` [${ref.x_unit}]` : ""}`, L + pw / 2, h - 4);
    ctx.save();
    ctx.translate(13, T + ph / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(`${ref.y_label || "y"}${ref.y_unit ? ` [${ref.y_unit}]` : ""}`, 0, 0);
    ctx.restore();
    if (y0 < 0 && y1 > 0) {
      ctx.strokeStyle = "#2a3446";
      ctx.beginPath();
      ctx.moveTo(L, Y(0)); ctx.lineTo(L + pw, Y(0));
      ctx.stroke();
    }
    visible.forEach((tr) => {
      const ci = safeTraces.indexOf(tr);
      ctx.strokeStyle = TRACE_COLORS[ci % TRACE_COLORS.length];
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      let started = false;
      const stride = Math.max(1, Math.floor(tr.x.length / 4000));
      for (let i = 0; i < tr.x.length; i += stride) {
        if (!Number.isFinite(tr.x[i]) || !Number.isFinite(tr.y[i])) { started = false; continue; }
        const px = X(tr.x[i]);
        const py = Y(tr.y[i]);
        if (!started) { ctx.moveTo(px, py); started = true; } else ctx.lineTo(px, py);
      }
      ctx.stroke();
    });
    if (cursorIndex != null && visible.length) {
      const idx = Math.min(cursorIndex, ref.x.length - 1);
      const cx = X(ref.x[idx]);
      ctx.strokeStyle = "#e8a33d";
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.moveTo(cx, T); ctx.lineTo(cx, T + ph);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }, [visible, safeTraces, logX, autoscale, cursorIndex, size, t]);

  const cursorText = useMemo(() => {
    if (cursorIndex == null || !visible.length) return t?.scopeCursorHint ?? "";
    const ref = visible[0];
    const idx = Math.min(cursorIndex, ref.x.length - 1);
    if (idx < 0) return t?.scopeCursorHint ?? "";
    const parts = visible.map((tr) => `${tr.name}=${fmt(tr.y[Math.min(idx, tr.y.length - 1)])}${tr.y_unit || ""}`);
    return `${ref.x_label || "x"}=${fmt(ref.x[idx])} ${ref.x_unit || ""} · ${parts.join("  ")}`;
  }, [cursorIndex, visible, t]);

  function onMouseMove(e) {
    const g = geomRef.current;
    const cv = canvasRef.current;
    if (!g || !cv || !visible.length) return;
    const r = cv.getBoundingClientRect();
    const mx = e.clientX - r.left;
    const frac = Math.min(1, Math.max(0, (mx - g.L) / g.pw));
    const xv = g.logX ? 10 ** (g.lx0 + frac * (g.lx1 - g.lx0)) : g.x0 + frac * (g.x1 - g.x0);
    setCursorIndex(traceIndexAt(visible[0].x, xv, g.logX));
  }

  function toggleTrace(name) {
    setHiddenTraces((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name); else next.add(name);
      return next;
    });
  }

  return (
    <div id="tab-scope" className="tabpage active">
      <div className="scope-wrap" ref={wrapRef}>
        <canvas
          id="scope-canvas"
          ref={canvasRef}
          style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
          onMouseMove={onMouseMove}
          onMouseLeave={() => setCursorIndex(null)}
        />
        <div id="scope-legend" className="legend">
          {safeTraces.map((tr, i) => (
            <button
              key={`${tr.name}-${i}`}
              type="button"
              className={`legend-item${hiddenTraces.has(tr.name) ? " off" : ""}`}
              aria-pressed={!hiddenTraces.has(tr.name)}
              onClick={() => toggleTrace(tr.name)}
            >
              <span style={{ color: TRACE_COLORS[i % TRACE_COLORS.length] }}>━</span> {tr.name}
            </button>
          ))}
        </div>
      </div>
      <div className="scope-bar">
        <label>
          <input type="checkbox" id="scope-logx" checked={logX} onChange={(e) => setLogX(e.target.checked)} /> {t?.logX ?? ""}
        </label>
        <label>
          <input type="checkbox" id="scope-autoscale" checked={autoscale} onChange={(e) => setAutoscale(e.target.checked)} /> {t?.autoscale ?? ""}
        </label>
        <span id="scope-cursor" className="mono muted">{cursorText}</span>
        <span className="spacer" />
        <span id="scope-meta" className="mono muted">
          {typeof t?.tracesCount === "function" ? t.tracesCount(safeTraces.length) : `${safeTraces.length} · ${result?.module_id || ""}`}
        </span>
      </div>
    </div>
  );
}

function findMatrix(metrics) {
  if (!metrics || typeof metrics !== "object") return null;
  const preferred = ["potential", "illuminance_grid_lux", "grid_lux", "lux", "E", "ex", "ey"];
  for (const k of preferred) {
    if (Array.isArray(metrics[k]) && Array.isArray(metrics[k][0])) return { key: k, mat: metrics[k] };
  }
  for (const [k, v] of Object.entries(metrics)) {
    if (Array.isArray(v) && Array.isArray(v[0]) && v.every((r) => Array.isArray(r))) return { key: k, mat: v };
  }
  return null;
}

function HeatView({ result, t }) {
  const wrapRef = useRef(null);
  const canvasRef = useRef(null);
  const barRef = useRef(null);
  const [hover, setHover] = useState(null);
  const size = useResizeSize(wrapRef, []);
  const found = useMemo(() => findMatrix(result?.metrics), [result]);
  const mat = found?.mat && found.mat.length ? found.mat : null;
  const label = found?.key || "";
  const { mn, mx, rows, cols } = useMemo(() => {
    if (!mat) return { mn: 0, mx: 0, rows: 0, cols: 0 };
    let lo = Infinity;
    let hi = -Infinity;
    let c = 0;
    for (const row of mat) {
      c = Math.max(c, row.length);
      for (const v of row) {
        if (Number.isFinite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
      }
    }
    return { mn: Number.isFinite(lo) ? lo : 0, mx: Number.isFinite(hi) ? hi : 0, rows: mat.length, cols: c };
  }, [mat]);

  useEffect(() => {
    const cv = canvasRef.current;
    const bar = barRef.current;
    if (!cv || size.w < 10 || size.h < 10) return;
    const fitted = fitCanvas(cv);
    if (!fitted) return;
    const { ctx, w, h } = fitted;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#0a0d12";
    ctx.fillRect(0, 0, w, h);
    if (bar) {
      const bf = fitCanvas(bar);
      if (bf) {
        for (let y = 0; y < bf.h; y += 1) {
          bf.ctx.fillStyle = heatColor(1 - y / Math.max(1, bf.h - 1));
          bf.ctx.fillRect(0, y, bf.w, 1);
        }
      }
    }
    if (!mat || !cols || !rows) return;
    const cw = w / cols;
    const ch = h / rows;
    for (let i = 0; i < rows; i += 1) {
      const row = mat[i] || [];
      for (let j = 0; j < cols; j += 1) {
        const v = row[j];
        const tt = mx > mn && Number.isFinite(v) ? (v - mn) / (mx - mn) : 0.5;
        ctx.fillStyle = heatColor(tt);
        ctx.fillRect(j * cw, i * ch, Math.ceil(cw) + 1, Math.ceil(ch) + 1);
      }
    }
    if (hover && hover.i >= 0 && hover.j >= 0) {
      ctx.strokeStyle = "#fff";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(hover.j * cw, hover.i * ch, cw, ch);
    }
  }, [mat, mx, mn, rows, cols, hover, size]);

  function onMouseMove(e) {
    const cv = canvasRef.current;
    if (!cv || !mat || !cols || !rows) return;
    const r = cv.getBoundingClientRect();
    const cw = r.width / cols;
    const ch = r.height / rows;
    const j = Math.min(cols - 1, Math.max(0, Math.floor((e.clientX - r.left) / cw)));
    const i = Math.min(rows - 1, Math.max(0, Math.floor((e.clientY - r.top) / ch)));
    setHover((prev) => (prev && prev.i === i && prev.j === j ? prev : { i, j }));
  }

  const cursorText = hover && mat
    ? `${label}[${hover.i}][${hover.j}] = ${fmt((mat[hover.i] || [])[hover.j])}`
    : (t?.heatCursorHint ?? "");

  return (
    <div id="tab-heatmap" className="tabpage active">
      <div className="heat-wrap" ref={wrapRef}>
        <canvas id="heat-canvas" ref={canvasRef} onMouseMove={onMouseMove} onMouseLeave={() => setHover(null)} />
        <div className="heat-side">
          {mat ? (
            <div id="heat-info" className="muted">
              <b>{label}</b>
              <br />
              {`${rows} × ${cols}`}
            </div>
          ) : (
            <div id="heat-info" className="muted">{t?.heatEmpty ?? ""}</div>
          )}
          <canvas id="heat-bar" ref={barRef} style={{ width: 36, height: 180 }} aria-hidden="true" />
          <div id="heat-scale" className="mono muted">
            {mat ? <>{fmt(mx)}<br />{fmt(mn)}</> : null}
          </div>
        </div>
      </div>
      <div id="heat-cursor" className="mono muted">{cursorText}</div>
    </div>
  );
}

export default function VizTabs({ result, traces, status, statusTone, activeTab, onTabChange, t }) {
  const tab = activeTab || "scope";
  const checks = useMemo(() => (Array.isArray(result?.physics_checks) ? result.physics_checks : []), [result]);
  const passed = checks.filter((c) => c?.passed).length;
  const symbolic = result?.symbolic && typeof result.symbolic === "object" ? result.symbolic : {};
  const symbolicKeys = Object.keys(symbolic);
  const metrics = result?.metrics && typeof result.metrics === "object" ? result.metrics : {};
  const metricEntries = Object.entries(metrics);
  const rawJson = useMemo(() => {
    try { return JSON.stringify(result ?? {}, null, 2); } catch { return "{}"; }
  }, [result]);

  const statusKey = typeof status === "string" ? status.trim().toLowerCase().replace(/[^a-z]/g, "") : "";
  const statusText = (statusKey && t?.[`status${statusKey[0].toUpperCase()}${statusKey.slice(1)}`])
    || (typeof status === "string" ? status : "")
    || t?.statusIdle
    || "";

  const tabs = [
    { id: "scope", label: t?.tabScope ?? "" },
    { id: "heatmap", label: t?.tabHeatmap ?? "" },
    { id: "symbolic", label: t?.tabSymbolic ?? "" },
    { id: "physics", label: t?.tabPhysics ?? "" },
    { id: "metrics", label: t?.tabMetrics ?? "" },
  ];

  return (
    <section id="viz-panel" className="panel">
      <div className="tabs" role="tablist">
        {tabs.map((tb) => (
          <button
            key={tb.id}
            type="button"
            role="tab"
            aria-selected={tab === tb.id}
            className={`tab${tab === tb.id ? " active" : ""}`}
            data-tab={tb.id}
            onClick={() => onTabChange?.(tb.id)}
          >
            {tb.label}
            {tb.id === "physics" && checks.length ? (
              <span
                id="physics-badge"
                className="mini-badge"
                style={{ color: passed === checks.length ? "#7fe2a8" : "#ff9d9d" }}
              >
                {` ${passed}/${checks.length}`}
              </span>
            ) : null}
          </button>
        ))}
        <span className="spacer" />
        <span id="result-status" className={`pill ${statusTone || "pill-unknown"}`}>{statusText}</span>
      </div>

      {tab === "scope" && <ScopeView traces={traces} result={result} t={t} />}
      {tab === "heatmap" && <HeatView result={result} t={t} />}

      {tab === "symbolic" && (
        <div id="tab-symbolic" className="tabpage active">
          {symbolicKeys.length ? (
            symbolicKeys.map((k) => (
              <div key={k} className="sym-block">
                <div className="sym-key">{k}</div>
                <div className="sym-val">{valueText(symbolic[k])}</div>
              </div>
            ))
          ) : (
            <div className="empty">{t?.symbolicEmpty ?? ""}</div>
          )}
        </div>
      )}

      {tab === "physics" && (
        <div id="tab-physics" className="tabpage active">
          {checks.length ? checks.map((c, i) => {
            const exp = c?.expected == null ? "—" : fmt(c.expected);
            return (
              <div key={`${c?.name ?? "check"}-${i}`} className="check-row">
                <span className={`badge ${c?.passed ? "badge-pass" : "badge-fail"}`} style={{ textTransform: "uppercase" }}>
                  {c?.passed ? (t?.pass ?? "") : (t?.fail ?? "")}
                </span>
                <span className="cname">{c?.name ?? ""}</span>
                <span className="cvals">
                  {`${t?.measured ?? ""} ${fmt(c?.measured)}${c?.unit ? ` ${c.unit}` : ""} · ${t?.expected ?? ""} ${exp} · ${t?.tol ?? ""} ±${fmt(c?.tolerance)}`}
                </span>
                {c?.detail ? <span className="cdetail">{c.detail}</span> : null}
              </div>
            );
          }) : (
            <div className="empty">{t?.physicsEmpty ?? ""}</div>
          )}
        </div>
      )}

      {tab === "metrics" && (
        <div id="tab-metrics" className="tabpage active">
          {metricEntries.length ? (
            <div id="metrics-grid" className="metrics-grid">
              {metricEntries.map(([k, v]) => (
                <div
                  key={k}
                  className="metric-cell"
                  title={v && typeof v === "object" ? JSON.stringify(v).slice(0, 400) : undefined}
                >
                  <div className="mk">{k}</div>
                  <div className="mv">{valueText(v)}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty">{t?.metricsEmpty ?? ""}</div>
          )}
          <details className="raw-json">
            <summary>{t?.rawJsonTitle ?? ""}</summary>
            <pre id="raw-json" className="mono">{rawJson}</pre>
          </details>
        </div>
      )}
    </section>
  );
}
