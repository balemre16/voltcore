import { getModuleName } from "../data/i18n.js";

function pick(...values) {
  return values.find((v) => v !== undefined && v !== null && v !== "");
}

function courseCodes(mod) {
  if (!mod || typeof mod !== "object") return [];
  if (Array.isArray(mod.course_codes)) return mod.course_codes.map(String);
  if (Array.isArray(mod.courseCodes)) return mod.courseCodes.map(String);
  if (Array.isArray(mod.courses)) return mod.courses.map(String);
  if (mod.course_code) return [String(mod.course_code)];
  if (mod.courseCode) return [String(mod.courseCode)];
  return [];
}

function moduleTitle(activeModule, lang, t) {
  const fallback = pick(t.selectModule, "Select a module");
  if (!activeModule) return fallback;
  if (typeof activeModule === "string") return pick(activeModule, fallback);
  try {
    const name = getModuleName(activeModule, lang);
    return pick(name, activeModule.name, activeModule.id, fallback);
  } catch {
    return pick(activeModule.name, activeModule.id, fallback);
  }
}

export default function TopBar({
  activeModule,
  lang,
  onLangChange,
  health,
  isLive,
  isRunning,
  isCosimRunning,
  onToggleLive,
  onRunCosim,
  onExport,
  onRun,
  onOpenConcept,
  onOpenHelp,
  t,
}) {
  const s = t || {};
  const healthText = pick(health?.text, health?.label, s.connecting, "… connecting");
  const healthTone = pick(health?.tone, "unknown");
  const codes = courseCodes(activeModule);

  return (
    <header id="topbar">
      <div className="brand">
        <div className="logo" aria-hidden="true">VC</div>
        <div className="brand-text">
          <div className="app-title">{pick(s.appTitle, "VoltCore Workbench")}</div>
          <div className="app-sub">{pick(s.appSub, "ITU ELKE_LS · Unified Engineering Graph")}</div>
        </div>
      </div>

      <div className="module-head">
        <div id="active-title" className="active-title">
          {moduleTitle(activeModule, lang, s)}
        </div>
        <div id="active-tags" className="tags">
          {codes.map((code) => (
            <span key={code} className="tag">{code}</span>
          ))}
        </div>
      </div>

      <div className="toolbar">
        <span className={`pill pill-${healthTone}`} title={health?.title || ""}>
          {healthText}
        </span>

        <div className="lang-switch" role="group" aria-label="Language / Dil">
          <button
            type="button"
            className={`lang-btn${lang === "tr" ? " active" : ""}`}
            aria-pressed={lang === "tr"}
            onClick={() => onLangChange && onLangChange("tr")}
          >
            TR
          </button>
          <button
            type="button"
            className={`lang-btn${lang === "en" ? " active" : ""}`}
            aria-pressed={lang === "en"}
            onClick={() => onLangChange && onLangChange("en")}
          >
            EN
          </button>
        </div>

        <button
          type="button"
          className={`btn btn-ghost${isLive ? " btn-live-on" : ""}`}
          onClick={onToggleLive}
        >
          {isLive ? pick(s.stopLive, "■ Stop Live") : pick(s.liveScope, "▶ Live Scope")}
        </button>
        <button
          type="button"
          className="btn btn-ghost"
          disabled={!!isCosimRunning}
          onClick={onRunCosim}
        >
          {isCosimRunning
            ? pick(s.cosimRunning, s.cosimDemo, "Co-Simulation Demo")
            : pick(s.cosimDemo, "Co-Simulation Demo")}
        </button>
        <button type="button" className="btn btn-ghost" onClick={onExport}>
          {pick(s.exportVcore, "Export .vcore JSON")}
        </button>
        <button
          type="button"
          className="btn btn-primary"
          disabled={!!isRunning}
          onClick={onRun}
        >
          {isRunning ? pick(s.running, "Running…") : pick(s.runSim, "▶ Run Simulation")}
        </button>
        <button type="button" className="btn btn-ghost" onClick={onOpenConcept}>
          {pick(s.conceptBtn, "ⓘ Concept")}
        </button>
        <button
          type="button"
          className="btn btn-help"
          aria-label={pick(s.helpBtnTitle, s.help, "Module Help")}
          title={pick(s.helpBtnTitle, s.help, "Module Help")}
          onClick={onOpenHelp}
        >
          ?
        </button>
      </div>
    </header>
  );
}
