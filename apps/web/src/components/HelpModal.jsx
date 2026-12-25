import { getModuleHelp, getConceptGuide } from "../data/defaults.js";
import { getModuleName } from "../data/i18n.js";

function pick(...values) {
  return values.find((v) => v !== undefined && v !== null && v !== "");
}

function asList(v) {
  if (Array.isArray(v)) return v;
  if (v === null || v === undefined || v === "") return [];
  return [v];
}

function courseCodes(mod) {
  if (!mod || typeof mod !== "object") return [];
  if (Array.isArray(mod.course_codes)) return mod.course_codes.map(String);
  if (Array.isArray(mod.courseCodes)) return mod.courseCodes.map(String);
  if (Array.isArray(mod.courses)) return mod.courses.map(String);
  if (mod.course_code) return [String(mod.course_code)];
  if (mod.courseCode) return [String(mod.courseCode)];
  if (typeof mod.courses === "string" && mod.courses) return mod.courses.split(",").map((c) => c.trim()).filter(Boolean);
  return [];
}

function courseList(value) {
  if (Array.isArray(value)) return value.map(String).filter(Boolean);
  if (typeof value === "string" && value) {
    return value.includes(",") ? value.split(",").map((c) => c.trim()).filter(Boolean) : [value];
  }
  if (value === null || value === undefined || value === "") return [];
  return [String(value)];
}

function layerOf(mod) {
  if (!mod || typeof mod !== "object") return "";
  if (mod.layer) return String(mod.layer).toUpperCase();
  const m = String(mod.endpoint || "").match(/^\/api\/([a-e])\b/);
  return m ? m[1].toUpperCase() : "";
}

function layerText(t, layer, lang) {
  if (!layer) return "";
  if (typeof t?.layerBadge === "function") {
    try { const x = t.layerBadge(layer); if (x) return x; } catch { /* fall through */ }
  } else if (typeof t?.layerLabel === "function") {
    try { const x = t.layerLabel(layer); if (x) return x; } catch { /* fall through */ }
  } else if (typeof t?.layerBadge === "string" && t.layerBadge) {
    return t.layerBadge.includes("{") ? t.layerBadge.replace(/\{l\}/g, layer) : `${t.layerBadge} ${layer}`;
  }
  return lang === "tr" ? `${layer} Katmanı` : `Layer ${layer}`;
}

function safeModuleName(mod, lang) {
  if (!mod) return "";
  try { return pick(getModuleName(mod, lang), mod.name, mod.id, mod.endpoint, ""); } catch { return pick(mod.name, mod.id, mod.endpoint, ""); }
}

function itemText(item, fields = ["desc", "description", "text", "title", "name"]) {
  if (item === null || item === undefined) return "";
  if (typeof item === "object") {
    for (const f of fields) if (item[f]) return String(item[f]);
    return "";
  }
  return String(item);
}

function resolveHelp(mod, lang) {
  if (!mod) return null;
  try {
    const h = getModuleHelp(mod, lang);
    if (h) return (h && typeof h === "object" && (h.en || h.tr) && !h.overview && !h.tagline) ? (h[lang] || h.en || h.tr) : h;
  } catch { /* missing help must not crash the modal */ }
  try {
    const h = getModuleHelp(mod.endpoint || mod.id, lang);
    if (h) return (h && typeof h === "object" && (h.en || h.tr) && !h.overview && !h.tagline) ? (h[lang] || h.en || h.tr) : h;
  } catch { /* ignore */ }
  return null;
}

function resolveConcept(lang) {
  try {
    const g = getConceptGuide(lang);
    if (g) return (g && typeof g === "object" && (g.en || g.tr) && !g.title && !g.summary) ? (g[lang] || g.en || g.tr) : g;
  } catch { /* ignore */ }
  try {
    const g = getConceptGuide();
    if (g) return (g && typeof g === "object" && (g.en || g.tr) && !g.title && !g.summary) ? (g[lang] || g.en || g.tr) : g;
  } catch { /* ignore */ }
  return null;
}

export default function HelpModal({ isOpen, tab, onTabChange, onClose, activeModule, lang, onLangChange, t }) {
  if (!isOpen) return null;
  const s = t || {};
  const lg = lang === "tr" ? "tr" : "en";
  const activeTab = tab === "concept" ? "concept" : "module";
  const L = (en, tr) => (lg === "tr" ? tr : en);

  const backdropClick = (e) => { if (e.target === e.currentTarget && onClose) onClose(); };

  let moduleBody = null;
  let conceptBody = null;

  const conceptFooter = (
    <div className="help-footer">
      <button type="button" className="btn btn-ghost help-to-concept" onClick={() => onTabChange && onTabChange("concept")}>
        {pick(s.conceptFooter, L("Learn about the overall VoltCore Concept →", "VoltCore Konseptinin bütününe bak →"))}
      </button>
    </div>
  );

  if (!activeModule) {
    moduleBody = (
      <section className="help-section">
        <h3>{pick(s.noModuleTitle, L("No module selected", "Modül seçilmedi"))}</h3>
        <p>{pick(s.noModuleBody, L("Select a module from the sidebar, then press ? or the help button to see what it does.", "Kenar çubuğundan bir modül seçin; ardından ne yaptığını görmek için ? tuşuna ya da yardım düğmesine basın."))}</p>
      </section>
    );
  } else {
    const help = resolveHelp(activeModule, lg);
    const layer = layerOf(activeModule);
    const codes = courseCodes(activeModule);
    const head = (
      <div className="help-module-head">
        <h3 className="help-module-name">{safeModuleName(activeModule, lg)}</h3>
        {(layer || codes.length || activeModule.endpoint) ? (
          <div className="help-pill-row">
            {layer ? <span className="help-pill help-pill-layer">{layerText(s, layer, lg)}</span> : null}
            {codes.map((c) => <span key={c} className="help-pill help-pill-course">{c}</span>)}
            {activeModule.endpoint ? <span className="help-pill help-pill-endpoint mono">{activeModule.endpoint}</span> : null}
          </div>
        ) : null}
      </div>
    );

    if (!help) {
      moduleBody = (
        <>
          {head}
          <section className="help-section help-card">
            <h4>{pick(s.noHelpTitle, L("Help coming for this module", "Bu modülün yardımı yakında hazır"))}</h4>
            <p>{pick(s.noHelpBody, L("Detailed help for this module is not loaded yet. The module name, course codes and endpoint below are from the live workbench catalogue.", "Bu modüle ait ayrıntılı yardım henüz yüklenmedi. Aşağıdaki modül adı, ders kodları ve uç noktası canlı VoltCore katalogundan alınmıştır."))}</p>
          </section>
          {conceptFooter}
        </>
      );
    } else {
      const equations = asList(pick(help.equations, help.governingEquations));
      const inputs = asList(pick(help.inputs, help.parameters, help.keyParameters));
      const outputs = asList(pick(help.outputs, help.whatToLookFor));
      const overview = pick(help.overview, help.summary, help.description);
      moduleBody = (
        <>
          {head}
          {help.tagline ? <p className="help-tagline">{help.tagline}</p> : null}
          {overview ? (
            <section className="help-section help-card">
              <h4>{pick(s.overview, L("Overview", "Genel Bakış"))}</h4>
              <p>{overview}</p>
            </section>
          ) : null}
          {equations.length ? (
            <section className="help-section">
              <h4>{pick(s.equations, L("Governing Equations", "Yöneten Denklemler"))}</h4>
              <ul className="eq-list">
                {equations.map((eq, i) => {
                  let text;
                  if (eq && typeof eq === "object") text = String(pick(eq.equation, eq.expr, eq.formula, eq.name, JSON.stringify(eq)));
                  else text = String(eq ?? "");
                  return <li key={i}><code className="mono">{text}</code></li>;
                })}
              </ul>
            </section>
          ) : null}
          {inputs.length ? (
            <section className="help-section">
              <h4>{pick(s.parameters, L("Key Parameters", "Temel Parametreler"))}</h4>
              <table className="param-table">
                <thead><tr><th>{pick(s.paramCol, L("Parameter", "Parametre"))}</th><th>{pick(s.descCol, L("What it means", "Ne anlama gelir"))}</th></tr></thead>
                <tbody>
                  {inputs.map((inp, i) => {
                    if (inp && typeof inp === "object") {
                      return <tr key={i}><td className="mono param-name">{pick(inp.name, inp.parameter, inp.key, "")}</td><td>{pick(inp.desc, inp.description, inp.meaning, "")}</td></tr>;
                    }
                    return <tr key={i}><td className="mono param-name">{String(inp ?? "")}</td><td /></tr>;
                  })}
                </tbody>
              </table>
            </section>
          ) : null}
          <section className="help-section">
            <h4>{pick(s.outputs, s.whatToLookFor, L("What to Look For", "Nelere Bakın"))}</h4>
            {outputs.length ? (
              <ul className="help-output-list">
                {outputs.map((o, i) => <li key={i}>{itemText(o, ["text", "name", "desc", "description", "output"])}</li>)}
              </ul>
            ) : (
              <p className="muted">{pick(s.noOutputs, L("Run the simulation and check the Metrics / JSON tab for this module's outputs.", "Simülasyonu çalıştırın ve bu modülün çıktıları için Metrikler / JSON sekmesine bakın."))}</p>
            )}
          </section>
          {help.tryThis ? (
            <section className="help-section try-box">
              <h4>{pick(s.tryThis, L("Try This", "Bunu Dene"))}</h4>
              <p>{help.tryThis}</p>
            </section>
          ) : null}
          {conceptFooter}
        </>
      );
    }
  }

  const guide = resolveConcept(lg);
  if (!guide) {
    conceptBody = (
      <section className="help-section">
        <p>{pick(s.conceptMissing, L("The VoltCore Concept guide is not loaded yet.", "VoltCore Konsept kılavuzu henüz yüklenmedi."))}</p>
      </section>
    );
  } else {
    const pillars = asList(guide.pillars);
    const layers = asList(guide.layers);
    const workflow = asList(guide.workflow);
    const summary = pick(guide.summary, guide.overview);
    const modeNote = pick(guide.modeNote, guide.mode_note, guide.modeNoteText);
    conceptBody = (
      <>
        <div className="help-module-head">
          {guide.title ? <h3 className="help-module-name">{guide.title}</h3> : null}
          {guide.subtitle ? <p className="help-tagline">{guide.subtitle}</p> : null}
        </div>
        {summary ? (
          <section className="help-section help-card"><p>{summary}</p></section>
        ) : null}
        {pillars.length ? (
          <section className="help-section">
            <div className="pillar-grid">
              {pillars.map((p, i) => p && typeof p === "object" ? (
                <div className="pillar-card" key={i}>
                  {p.title ? <h4>{p.title}</h4> : null}
                  <p>{pick(p.desc, p.description, "")}</p>
                </div>
              ) : <div className="pillar-card" key={i}><p>{String(p ?? "")}</p></div>)}
            </div>
          </section>
        ) : null}
        {layers.length ? (
          <section className="help-section">
            <div className="layer-grid">
              {layers.map((l, i) => {
                if (!l || typeof l !== "object") return <div className="layer-card" key={i}><p>{String(l ?? "")}</p></div>;
                const codes = courseList(pick(l.courses, l.course_codes, l.courseCodes, l.courseCodesText, l.course_code));
                return (
                  <div className="layer-card" key={i}>
                    <div className="layer-head-row">
                      {l.code ? <span className="layer-code">{l.code}</span> : null}
                      {l.name ? <span className="layer-name">{l.name}</span> : null}
                    </div>
                    {codes.length ? (
                      <div className="help-pill-row">
                        {codes.map((c) => <span key={c} className="help-pill help-pill-course">{c}</span>)}
                      </div>
                    ) : null}
                    <p>{pick(l.desc, l.description, "")}</p>
                  </div>
                );
              })}
            </div>
          </section>
        ) : null}
        {workflow.length ? (
          <section className="help-section">
            <ol className="workflow-list">
              {workflow.map((w, i) => <li key={i}>{itemText(w, ["text", "step", "title", "desc", "description"])}</li>)}
            </ol>
          </section>
        ) : null}
        {modeNote ? (
          <section className="help-section mode-note"><p>{modeNote}</p></section>
        ) : null}
      </>
    );
  }

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="help-modal-title" onClick={backdropClick}>
      <div className="modal-card">
        <div className="modal-head">
          <h2 id="help-modal-title" className="modal-title">
            {activeTab === "concept"
              ? pick(s.helpModalConceptTitle, L("About VoltCore Concept", "VoltCore Konsepti Hakkında"))
              : pick(s.helpModalModuleTitle, L("VoltCore Help", "VoltCore Yardımı"))}
          </h2>
          <div className="lang-toggle" role="group" aria-label="Language / Dil">
            <button type="button" className={`lang-btn${lg === "en" ? " active" : ""}`} aria-pressed={lg === "en"} onClick={() => onLangChange && onLangChange("en")}>EN</button>
            <button type="button" className={`lang-btn${lg === "tr" ? " active" : ""}`} aria-pressed={lg === "tr"} onClick={() => onLangChange && onLangChange("tr")}>TR</button>
          </div>
          <button type="button" className="modal-close" aria-label={pick(s.close, L("Close", "Kapat"))} title={pick(s.close, L("Close", "Kapat"))} onClick={() => onClose && onClose()}>×</button>
        </div>
        <div className="help-tabs" role="tablist" aria-label={pick(s.helpModalModuleTitle, "Help")}>
          <button type="button" role="tab" aria-selected={activeTab === "module"} className={`help-tab${activeTab === "module" ? " active" : ""}`} onClick={() => onTabChange && onTabChange("module")}>
            {pick(s.tabThisModule, L("This Module", "Bu Modül"))}
          </button>
          <button type="button" role="tab" aria-selected={activeTab === "concept"} className={`help-tab${activeTab === "concept" ? " active" : ""}`} onClick={() => onTabChange && onTabChange("concept")}>
            {pick(s.tabAboutConcept, L("About VoltCore Concept", "VoltCore Konsepti Hakkında"))}
          </button>
        </div>
        <div className="modal-body">{activeTab === "concept" ? conceptBody : moduleBody}</div>
      </div>
    </div>
  );
}
