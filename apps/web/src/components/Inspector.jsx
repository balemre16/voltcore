import { SELECTS, isScalar } from "../data/defaults.js";

function pick(...values) {
  return values.find((v) => v !== undefined && v !== null && v !== "");
}

function structuredHintText(t, value) {
  const kind = Array.isArray(value) ? "array" : "object";
  const candidate =
    t?.structuredHint ?? t?.structuredValueHint ?? t?.structuredFieldHint ?? t?.editInJsonHint ?? t?.editInJson;
  if (typeof candidate === "function") {
    try {
      const text = candidate(kind);
      if (text) return text;
    } catch {
      // Fall through to the plain hint below.
    }
  } else if (typeof candidate === "string" && candidate) {
    return candidate;
  }
  return kind === "array"
    ? "Edit this array in the Request JSON below."
    : "Edit this object in the Request JSON below.";
}

function warningsText(warnings, t) {
  if (Array.isArray(warnings)) {
    if (!warnings.length) return pick(t.none, "None");
    return warnings
      .map((w) => {
        if (w === null || w === undefined) return "";
        if (typeof w === "object") return String(w.message || w.text || w.warning || JSON.stringify(w));
        return String(w);
      })
      .filter(Boolean)
      .join("\n") || pick(t.none, "None");
  }
  if (typeof warnings === "string" && warnings) return warnings;
  if (warnings && typeof warnings === "object") {
    return String(warnings.message || warnings.text || JSON.stringify(warnings));
  }
  return pick(t.none, "None");
}

export default function Inspector({
  activeModule,
  payload,
  jsonText,
  jsonError,
  warnings,
  onFieldChange,
  onJsonChange,
  t,
}) {
  const s = t || {};
  const data = payload && typeof payload === "object" && !Array.isArray(payload) ? payload : {};
  const entries = Object.entries(data);
  const endpoint = typeof activeModule === "string" ? activeModule : activeModule?.endpoint || "";
  const selects = SELECTS || {};

  return (
    <aside id="inspector">
      <div className="panel-head">
        <span>{pick(s.inspectorTitle, "Parameter Inspector")}</span>
        <span className="spacer" />
        {endpoint ? (
          <span id="insp-endpoint" className="mono muted">{endpoint}</span>
        ) : null}
      </div>

      <form
        id="insp-form"
        autoComplete="off"
        onSubmit={(e) => e.preventDefault()}
      >
        {entries.length === 0 ? (
          <div className="muted">
            {pick(s.noDefaultPayload, s.noPayload, "No default payload for this module — edit the JSON and run.")}
          </div>
        ) : (
          entries.map(([key, value]) => {
            const fieldId = `field-${key}`;
            const selectOptions = selects[`${key}|${endpoint}`];

            if (Array.isArray(selectOptions) && selectOptions.length) {
              return (
                <div className="field" key={key}>
                  <label htmlFor={fieldId}>{key}</label>
                  <select
                    id={fieldId}
                    data-key={key}
                    value={value === null || value === undefined ? "" : String(value)}
                    onChange={(e) => onFieldChange && onFieldChange(key, e.target.value)}
                  >
                    {selectOptions.map((option) => (
                      <option key={String(option)} value={String(option)}>
                        {String(option)}
                      </option>
                    ))}
                  </select>
                </div>
              );
            }

            if (typeof value === "boolean") {
              return (
                <div className="field" key={key}>
                  <label htmlFor={fieldId}>{key}</label>
                  <input
                    id={fieldId}
                    data-key={key}
                    type="checkbox"
                    checked={value}
                    onChange={(e) => onFieldChange && onFieldChange(key, e.target.checked)}
                  />
                </div>
              );
            }

            if (isScalar(value)) {
              const isNumber = typeof value === "number";
              return (
                <div className="field" key={key}>
                  <label htmlFor={fieldId}>{key}</label>
                  <input
                    id={fieldId}
                    data-key={key}
                    type={isNumber ? "number" : "text"}
                    step={isNumber ? "any" : undefined}
                    value={value === null || value === undefined ? "" : value}
                    onChange={(e) => {
                      if (!onFieldChange) return;
                      if (isNumber) {
                        onFieldChange(key, e.target.value === "" ? null : Number(e.target.value));
                      } else {
                        onFieldChange(key, e.target.value);
                      }
                    }}
                  />
                </div>
              );
            }

            return (
              <div className="field" key={key}>
                <label htmlFor={fieldId}>{key}</label>
                <div className="fhint">{structuredHintText(s, value)}</div>
              </div>
            );
          })
        )}
      </form>

      <details id="json-editor-wrap" open>
        <summary>
          {pick(s.requestJson, "Request JSON")}
          {s.requestJsonHint ? (
            <span className="muted"> {s.requestJsonHint}</span>
          ) : null}
        </summary>
        <textarea
          id="json-editor"
          className={jsonError ? "mono bad" : "mono"}
          spellCheck={false}
          value={jsonText ?? ""}
          onChange={(e) => onJsonChange && onJsonChange(e.target.value)}
        />
        <div id="json-error" className="error-text">
          {jsonError || ""}
        </div>
      </details>

      <div className="insp-foot">
        <div className="muted">{pick(s.warningsTitle, s.warnings, "Warnings")}</div>
        <div id="result-warnings" className="muted">
          {warningsText(warnings, s)}
        </div>
      </div>
    </aside>
  );
}
