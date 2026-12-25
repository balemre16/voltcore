"use strict";
/* VoltCore Workbench help UI — vanilla ES2022, zero dependencies, offline.
   Data comes from help-data-ab.js / help-data-cde.js:
     window.VOLTCORE_HELP_MODULES[endpoint] -> { en: {...}, tr: {...} }
     window.VOLTCORE_CONCEPT_GUIDE          -> { en: {...}, tr: {...} }
   Listens for "voltcore:module-change" dispatched by app.js. */
(function () {
  const STORAGE_KEY = "voltcore_help_lang";

  const STRINGS = {
    en: {
      briefDefault: "Select a module from the sidebar to see what it solves.",
      briefMore: "What does this do? ?",
      briefConcept: "About Concept",
      layerLabel: (l) => `Layer ${l}`,
      noModuleTitle: "No module selected",
      noModuleBody: "Select a module from the sidebar, then press ? or the help button to see what it does.",
      noHelpTitle: "Help coming for this module",
      noHelpBody: "Detailed help for this module is not loaded yet. The module name, course codes and endpoint below are from the live workbench catalogue.",
      overview: "Overview",
      equations: "Governing Equations",
      parameters: "Key Parameters",
      outputs: "What to Look For",
      tryThis: "Try This",
      conceptFooter: "Learn about the overall VoltCore Concept →",
      noOutputs: "Run the simulation and check the Metrics / JSON tab for this module's outputs.",
      paramCol: "Parameter",
      descCol: "What it means",
      conceptMissing: "The VoltCore Concept guide is not loaded yet.",
    },
    tr: {
      briefDefault: "Neyi çözdüğünü görmek için kenar çubuğundan bir modül seçin.",
      briefMore: "Bu sayfa ne yapar? ?",
      briefConcept: "Konsept Hakkında",
      layerLabel: (l) => `${l} Katmanı`,
      noModuleTitle: "Modül seçilmedi",
      noModuleBody: "Kenar çubuğundan bir modül seçin; ardından ? tuşuna ya da yardım düğmesine basarak ne yaptığını görün.",
      noHelpTitle: "Bu modülün yardımı yakında hazır",
      noHelpBody: "Bu modüle ait ayrıntılı yardım henüz yüklenmedi. Aşağıdaki modül adı, ders kodları ve uç noktası canlı VoltCore katalogundan alınmıştır.",
      overview: "Genel Bakış",
      equations: "Yöneten Denklemler",
      parameters: "Temel Parametreler",
      outputs: "Nelere Bakın",
      tryThis: "Bunu Dene",
      conceptFooter: "VoltCore Konseptinin bütününe bak →",
      noOutputs: "Simülasyonu çalıştırın ve bu modülün çıktıları için Metrikler / JSON sekmesine bakın.",
      paramCol: "Parametre",
      descCol: "Ne anlama gelir",
      conceptMissing: "VoltCore Konsept kılavuzu henüz yüklenmedi.",
    },
  };

  function initialLang() {
    try {
      const saved = window.localStorage && window.localStorage.getItem(STORAGE_KEY);
      if (saved === "tr" || saved === "en") return saved;
    } catch { /* storage unavailable (e.g. blocked cookies) — fall through */ }
    const nav = (window.navigator && window.navigator.language) || "";
    return String(nav).toLowerCase().startsWith("tr") ? "tr" : "en";
  }

  let lang = initialLang();
  let currentModule = null;
  let currentTab = "module";
  let lastFocus = null;

  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const t = () => STRINGS[lang] || STRINGS.en;

  function localized(entry) {
    if (!entry || typeof entry !== "object") return null;
    return entry[lang] || entry.en || entry.tr || null;
  }

  function helpForModule(mod) {
    const all = window.VOLTCORE_HELP_MODULES || {};
    if (!mod) return null;
    const byEndpoint = mod.endpoint ? all[mod.endpoint] : undefined;
    if (byEndpoint) return localized(byEndpoint);
    if (mod.id && all[mod.id]) return localized(all[mod.id]);
    return null;
  }

  function conceptGuide() {
    return localized(window.VOLTCORE_CONCEPT_GUIDE || null);
  }

  function layerOf(mod) {
    if (!mod) return "";
    if (mod.layer) return String(mod.layer).toUpperCase();
    const m = String(mod.endpoint || "").match(/^\/api\/([a-e])\b/);
    return m ? m[1].toUpperCase() : "";
  }

  function courseCodes(mod) {
    if (!mod) return [];
    if (Array.isArray(mod.course_codes)) return mod.course_codes.map(String);
    if (Array.isArray(mod.courseCodes)) return mod.courseCodes.map(String);
    if (mod.course_code) return [String(mod.course_code)];
    return [];
  }

  function asList(v) { return Array.isArray(v) ? v : (v == null || v === "" ? [] : [v]); }

  /* ---------------- module brief strip ---------------- */
  function updateBrief() {
    const badge = $("#brief-layer");
    const text = $("#brief-text");
    const more = $("#btn-brief-more");
    const concept = $("#btn-brief-concept");
    if (!badge || !text) return;
    const s = t();
    const layer = layerOf(currentModule);
    badge.textContent = layer ? s.layerLabel(layer) : (lang === "tr" ? "Modül" : "Module");
    if (!currentModule) {
      text.textContent = s.briefDefault;
    } else {
      const help = helpForModule(currentModule);
      const tagline = help && (help.tagline || help.overview);
      text.textContent = tagline
        ? (currentModule.name ? `${currentModule.name} — ${tagline}` : String(tagline))
        : (currentModule.name
          ? `${currentModule.name}${currentModule.endpoint ? ` (${currentModule.endpoint})` : ""}`
          : s.briefDefault);
    }
    if (more) more.textContent = s.briefMore;
    if (concept) concept.textContent = s.briefConcept;
  }

  /* ---------------- modal chrome ---------------- */
  function syncChrome() {
    for (const btn of $$("[data-lang]")) {
      const on = btn.dataset.lang === lang;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    }
    for (const tab of $$("[data-help-tab]")) {
      const on = tab.dataset.helpTab === currentTab;
      tab.classList.toggle("active", on);
      tab.setAttribute("aria-selected", on ? "true" : "false");
    }
    const title = $("#help-modal-title");
    if (title) title.textContent = currentTab === "concept"
      ? (lang === "tr" ? "VoltCore Konsepti" : "About VoltCore Concept")
      : (lang === "tr" ? "Modül Yardımı" : "Module Help");
    const tabLabels = {
      module: lang === "tr" ? "Bu Modül" : "This Module",
      concept: lang === "tr" ? "VoltCore Konsepti Hakkında" : "About VoltCore Concept",
    };
    for (const tab of $$("[data-help-tab]")) {
      if (tabLabels[tab.dataset.helpTab]) tab.textContent = tabLabels[tab.dataset.helpTab];
    }
  }

  function isOpen() {
    const m = $("#help-modal");
    return !!m && !m.classList.contains("hidden");
  }

  function openModal(tab) {
    if (tab === "module" || tab === "concept") currentTab = tab;
    const m = $("#help-modal");
    if (!m) return;
    lastFocus = document.activeElement || null;
    syncChrome();
    renderBody();
    m.classList.remove("hidden");
    const body = $("#help-modal-body");
    if (body) body.scrollTop = 0;
    const closeBtn = $("#btn-help-close");
    if (closeBtn && typeof closeBtn.focus === "function") closeBtn.focus();
  }

  function closeModal() {
    const m = $("#help-modal");
    if (!m) return;
    m.classList.add("hidden");
    if (lastFocus && typeof lastFocus.focus === "function") {
      try { lastFocus.focus(); } catch { /* element gone — ignore */ }
    }
  }

  function setLang(next) {
    if (next !== "tr" && next !== "en") return;
    lang = next;
    try { if (window.localStorage) window.localStorage.setItem(STORAGE_KEY, lang); } catch { /* ignore */ }
    syncChrome();
    updateBrief();
    if (isOpen()) renderBody();
  }

  /* ---------------- module tab rendering ---------------- */
  function pillRow(mod) {
    const codes = courseCodes(mod).map((c) => `<span class="help-pill help-pill-course">${esc(c)}</span>`).join("");
    const ep = mod && mod.endpoint
      ? `<span class="help-pill help-pill-endpoint mono">${esc(mod.endpoint)}</span>` : "";
    const layer = layerOf(mod);
    const layerPill = layer ? `<span class="help-pill help-pill-layer">${esc(t().layerLabel(layer))}</span>` : "";
    return (codes || ep || layerPill) ? `<div class="help-pill-row">${layerPill}${codes}${ep}</div>` : "";
  }

  function renderModuleTab() {
    const s = t();
    const mod = currentModule;
    if (!mod) {
      return `<section class="help-section"><h3>${esc(s.noModuleTitle)}</h3><p>${esc(s.noModuleBody)}</p></section>`;
    }
    const help = helpForModule(mod);
    const head = `<div class="help-module-head"><h3 class="help-module-name">${esc(mod.name || mod.id || "")}</h3>${pillRow(mod)}</div>`;
    if (!help) {
      return `${head}<section class="help-section help-card"><h4>${esc(s.noHelpTitle)}</h4><p>${esc(s.noHelpBody)}</p></section>`
        + `<div class="help-footer"><button type="button" class="btn btn-ghost help-to-concept">${esc(s.conceptFooter)}</button></div>`;
    }
    let html = head;
    if (help.tagline) html += `<p class="help-tagline">${esc(help.tagline)}</p>`;
    if (help.overview) {
      html += `<section class="help-section help-card"><h4>${esc(s.overview)}</h4><p>${esc(help.overview)}</p></section>`;
    }
    const equations = asList(help.equations);
    if (equations.length) {
      html += `<section class="help-section"><h4>${esc(s.equations)}</h4><ul class="eq-list">`
        + equations.map((eq) => `<li><code class="mono">${esc(eq)}</code></li>`).join("")
        + `</ul></section>`;
    }
    const inputs = asList(help.inputs);
    if (inputs.length) {
      const rows = inputs.map((inp) => {
        if (inp && typeof inp === "object") {
          return `<tr><td class="mono param-name">${esc(inp.name ?? "")}</td><td>${esc(inp.desc ?? inp.description ?? "")}</td></tr>`;
        }
        return `<tr><td class="mono param-name">${esc(inp)}</td><td></td></tr>`;
      }).join("");
      html += `<section class="help-section"><h4>${esc(s.parameters)}</h4>`
        + `<table class="param-table"><thead><tr><th>${esc(s.paramCol)}</th><th>${esc(s.descCol)}</th></tr></thead><tbody>${rows}</tbody></table></section>`;
    }
    const outputs = asList(help.outputs);
    html += `<section class="help-section"><h4>${esc(s.outputs)}</h4>`;
    html += outputs.length
      ? `<ul class="help-output-list">${outputs.map((o) => `<li>${esc(o)}</li>`).join("")}</ul>`
      : `<p class="muted">${esc(s.noOutputs)}</p>`;
    html += `</section>`;
    if (help.tryThis) {
      html += `<section class="help-section try-box"><h4>${esc(s.tryThis)}</h4><p>${esc(help.tryThis)}</p></section>`;
    }
    html += `<div class="help-footer"><button type="button" class="btn btn-ghost help-to-concept">${esc(s.conceptFooter)}</button></div>`;
    return html;
  }

  /* ---------------- concept tab rendering ---------------- */
  function coursesText(courses) {
    if (Array.isArray(courses)) return courses.map(String);
    if (courses == null || courses === "") return [];
    return [String(courses)];
  }

  function renderConceptTab() {
    const s = t();
    const g = conceptGuide();
    if (!g) {
      return `<section class="help-section"><p>${esc(s.conceptMissing)}</p></section>`;
    }
    let html = `<div class="help-module-head">`;
    if (g.title) html += `<h3 class="help-module-name">${esc(g.title)}</h3>`;
    if (g.subtitle) html += `<p class="help-tagline">${esc(g.subtitle)}</p>`;
    html += `</div>`;
    if (g.summary) {
      html += `<section class="help-section help-card"><p>${esc(g.summary)}</p></section>`;
    }
    const pillars = asList(g.pillars);
    if (pillars.length) {
      html += `<section class="help-section"><div class="pillar-grid">` + pillars.map((p) => {
        if (p && typeof p === "object") {
          return `<div class="pillar-card"><h4>${esc(p.title ?? "")}</h4><p>${esc(p.desc ?? p.description ?? "")}</p></div>`;
        }
        return `<div class="pillar-card"><p>${esc(p)}</p></div>`;
      }).join("") + `</div></section>`;
    }
    const layers = asList(g.layers);
    if (layers.length) {
      html += `<section class="help-section"><div class="layer-grid">` + layers.map((l) => {
        if (!l || typeof l !== "object") return `<div class="layer-card"><p>${esc(l)}</p></div>`;
        const codes = coursesText(l.courses).map((c) => `<span class="help-pill help-pill-course">${esc(c)}</span>`).join("");
        const code = l.code ? `<span class="layer-code">${esc(l.code)}</span>` : "";
        const heading = [code, l.name ? `<span class="layer-name">${esc(l.name)}</span>` : ""].filter(Boolean).join(" ");
        return `<div class="layer-card"><div class="layer-head-row">${heading}</div>`
          + (codes ? `<div class="help-pill-row">${codes}</div>` : "")
          + `<p>${esc(l.desc ?? l.description ?? "")}</p></div>`;
      }).join("") + `</div></section>`;
    }
    const workflow = asList(g.workflow);
    if (workflow.length) {
      html += `<section class="help-section"><ol class="workflow-list">`
        + workflow.map((w) => `<li>${esc(w)}</li>`).join("")
        + `</ol></section>`;
    }
    if (g.modeNote) {
      html += `<section class="help-section mode-note"><p>${esc(g.modeNote)}</p></section>`;
    }
    return html;
  }

  function renderBody() {
    const body = $("#help-modal-body");
    if (!body) return;
    syncChrome();
    body.innerHTML = currentTab === "concept" ? renderConceptTab() : renderModuleTab();
  }

  function switchTab(tab) {
    if (tab !== "module" && tab !== "concept") return;
    currentTab = tab;
    syncChrome();
    renderBody();
    const body = $("#help-modal-body");
    if (body) body.scrollTop = 0;
  }

  /* ---------------- wiring ---------------- */
  function isTypingTarget(node) {
    if (!node) return false;
    if (node.isContentEditable) return true;
    const tag = String(node.tagName || "").toUpperCase();
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
  }

  function onKeydown(ev) {
    if (ev.key === "Escape" && isOpen()) {
      ev.preventDefault();
      closeModal();
      return;
    }
    if (ev.key === "?" && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      if (isTypingTarget(ev.target)) return;
      ev.preventDefault();
      openModal("module");
    }
  }

  function wire() {
    const on = (sel, evt, fn) => {
      const el = $(sel);
      if (el) el.addEventListener(evt, fn);
    };
    on("#btn-help", "click", () => openModal("module"));
    on("#btn-brief-more", "click", () => openModal("module"));
    on("#btn-concept", "click", () => openModal("concept"));
    on("#btn-brief-concept", "click", () => openModal("concept"));
    on("#btn-help-close", "click", () => closeModal());
    on("#lang-en", "click", () => setLang("en"));
    on("#lang-tr", "click", () => setLang("tr"));

    for (const tab of $$("[data-help-tab]")) {
      tab.addEventListener("click", () => switchTab(tab.dataset.helpTab));
    }

    const modal = $("#help-modal");
    if (modal) {
      modal.addEventListener("click", (ev) => {
        if (ev.target === modal) closeModal();
      });
    }

    const body = $("#help-modal-body");
    if (body) {
      body.addEventListener("click", (ev) => {
        const btn = ev.target && ev.target.closest ? ev.target.closest(".help-to-concept") : null;
        if (btn) switchTab("concept");
      });
    }

    document.addEventListener("keydown", onKeydown);
    syncChrome();
    updateBrief();
  }

  /* Registered immediately (before DOMContentLoaded) so the first
     module-change dispatched by app.js init() is never missed. */
  window.addEventListener("voltcore:module-change", (ev) => {
    const detail = (ev && ev.detail) || {};
    currentModule = detail.module || null;
    updateBrief();
    if (isOpen() && currentTab === "module") renderBody();
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", wire);
  } else {
    wire();
  }
})();
