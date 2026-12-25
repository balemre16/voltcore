import { getModuleName } from "../data/i18n.js";

const LAYERS = ["A", "B", "C", "D", "E"];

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

function safeModuleName(mod, lang) {
  try {
    return getModuleName(mod, lang) || "";
  } catch {
    return "";
  }
}

function layerOf(mod) {
  if (!mod || typeof mod !== "object") return "";
  if (mod.layer) return String(mod.layer).toUpperCase();
  const match = String(mod.endpoint || "").match(/^\/api\/([a-e])\b/);
  return match ? match[1].toUpperCase() : "";
}

function moduleMatches(mod, query) {
  if (!query) return true;
  const haystack = [
    safeModuleName(mod, "en"),
    safeModuleName(mod, "tr"),
    mod?.name,
    mod?.name_en,
    mod?.nameEn,
    mod?.names?.en,
    mod?.names?.tr,
    mod?.name_tr,
    mod?.nameTr,
    mod?.id,
    mod?.endpoint,
    courseCodes(mod).join(" "),
  ]
    .filter((v) => v !== undefined && v !== null && v !== "")
    .join(" ")
    .toLowerCase();
  return haystack.includes(query);
}

function modulesCountText(t, count) {
  const value = t?.modulesCount;
  if (typeof value === "function") {
    try {
      const text = value(count);
      if (text) return text;
    } catch {
      // Fall through to the plain count below.
    }
  } else if (typeof value === "string" && value) {
    return value.replace(/\{n\}/g, String(count)).replace(/\{count\}/g, String(count));
  }
  return `${count} modules`;
}

function layerLabelText(t, layer) {
  if (typeof t?.layerBadge === "function") {
    try {
      const text = t.layerBadge(layer);
      if (text) return text;
    } catch {
      // Fall through to the plain layer label below.
    }
  }
  if (typeof t?.layerBadge === "string" && t.layerBadge) {
    return t.layerBadge.includes("{") ? t.layerBadge.replace(/\{l\}/g, layer) : `${t.layerBadge} ${layer}`;
  }
  return `Layer ${layer}`;
}

export default function Sidebar({ modules, activeModule, filter, onFilterChange, onSelectModule, lang, t }) {
  const s = t || {};
  const allModules = Array.isArray(modules) ? modules : [];
  const query = String(filter || "").trim().toLowerCase();
  const activeId =
    typeof activeModule === "string" ? activeModule : activeModule?.id;
  const activeEndpoint =
    typeof activeModule === "string" ? null : activeModule?.endpoint;

  return (
    <aside id="sidebar">
      <div className="side-head">
        <span>{pick(s.curriculum, "Curriculum")}</span>
        <span id="module-count" className="muted">{modulesCountText(s, allModules.length)}</span>
      </div>
      <div className="side-search">
        <input
          id="module-filter"
          type="search"
          placeholder={pick(s.filterPlaceholder, "Filter modules / codes…")}
          value={filter || ""}
          onChange={(e) => onFilterChange && onFilterChange(e.target.value)}
        />
      </div>
      <nav id="module-tree" aria-label={pick(s.curriculum, "Curriculum")}>
        {LAYERS.map((layer) => {
          const inLayer = allModules.filter(
            (mod) => layerOf(mod) === layer && moduleMatches(mod, query)
          );
          const subtitle =
            (s.layerNames && (s.layerNames[layer] || s.layerNames[layer.toLowerCase()])) || "";
          return (
            <div key={layer}>
              <div className="layer-head">
                <span className="lb">{layerLabelText(s, layer)}</span>
                {subtitle ? <span>{subtitle}</span> : null}
                <span>{inLayer.length}</span>
              </div>
              {inLayer.length === 0 ? (
                <div className="layer-empty">{pick(s.noModules, "no modules")}</div>
              ) : (
                inLayer.map((mod) => {
                  const isActive =
                    (activeId && mod?.id === activeId) ||
                    (activeEndpoint && mod?.endpoint === activeEndpoint);
                  let name = "";
                  try {
                    name = getModuleName(mod, lang) || "";
                  } catch {
                    name = "";
                  }
                  name = pick(name, mod?.name, mod?.id, "");
                  return (
                    <button
                      key={mod?.id || mod?.endpoint || name}
                      type="button"
                      className={`mod-btn${isActive ? " active" : ""}`}
                      aria-current={isActive ? "true" : undefined}
                      onClick={() => onSelectModule && onSelectModule(mod)}
                    >
                      <div className="mod-name">{name}</div>
                      {mod?.endpoint ? <div className="mod-endpoint">{mod.endpoint}</div> : null}
                      {courseCodes(mod).length ? (
                        <div className="mod-tags">
                          {courseCodes(mod).map((code) => (
                            <span key={code} className="mod-tag">{code}</span>
                          ))}
                        </div>
                      ) : null}
                    </button>
                  );
                })
              )}
            </div>
          );
        })}
      </nav>
      <div className="side-foot muted">{pick(s.sidebarFoot, "")}</div>
    </aside>
  );
}
