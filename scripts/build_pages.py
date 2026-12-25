"""Build static GitHub Pages bundle in `docs/` with live pre-computed solver snapshots."""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "services" / "solver-py"))

from fastapi.testclient import TestClient  # noqa: E402
from voltcore.app import app  # noqa: E402


def main() -> int:
    web_dir = ROOT / "services" / "solver-py" / "voltcore" / "web"
    docs_dir = ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy static assets
    shutil.copy2(web_dir / "styles.css", docs_dir / "styles.css")
    if (web_dir / "help-data-ab.js").exists():
        shutil.copy2(web_dir / "help-data-ab.js", docs_dir / "help-data-ab.js")
    if (web_dir / "help-data-cde.js").exists():
        shutil.copy2(web_dir / "help-data-cde.js", docs_dir / "help-data-cde.js")
    if (web_dir / "help-ui.js").exists():
        shutil.copy2(web_dir / "help-ui.js", docs_dir / "help-ui.js")

    # 2. Rewrite asset links in index.html for relative GitHub Pages paths
    index_html = (web_dir / "index.html").read_text(encoding="utf-8")
    index_html = index_html.replace('href="/static/styles.css"', 'href="./styles.css"')
    index_html = index_html.replace('src="/static/app.js"', 'src="./app.js"')
    index_html = index_html.replace('src="/static/help-data-ab.js"', 'src="./help-data-ab.js"')
    index_html = index_html.replace('src="/static/help-data-cde.js"', 'src="./help-data-cde.js"')
    index_html = index_html.replace('src="/static/help-ui.js"', 'src="./help-ui.js"')
    (docs_dir / "index.html").write_text(index_html, encoding="utf-8")

    # 3. Extract DEFAULTS from app.js and pre-compute live SimulationResult snapshots
    app_js = (web_dir / "app.js").read_text(encoding="utf-8")
    m = re.search(r"/\*__DEFAULTS_START__\*/\s*(\{.*?\})\s*/\*__DEFAULTS_END__\*/", app_js, re.S)
    if not m:
        raise RuntimeError("Could not find DEFAULTS block in app.js")
    defaults = json.loads(m.group(1))

    client = TestClient(app)
    modules_resp = client.get("/api/modules").json()
    snapshots: dict[str, dict] = {}
    for endpoint, req_payload in defaults.items():
        r = client.post(endpoint, json=req_payload)
        if r.status_code == 200:
            snapshots[endpoint] = r.json()
        else:
            print(f"[WARN] {endpoint} returned {r.status_code}")

    demo_data = {
        "modules": modules_resp.get("modules", []),
        "responses": snapshots,
    }
    (docs_dir / "demo-data.json").write_text(
        json.dumps(demo_data, separators=(",", ":")),
        encoding="utf-8",
    )

    # 4. Patch docs/app.js with seamless GitHub Pages static-demo fallback
    static_shim = """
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
"""
    patched_js = app_js.replace('"use strict";', '"use strict";\n' + static_shim, 1)

    # Patch postJson to fall back to __DEMO_DATA.responses[url] when API is not running
    old_post_marker = "async function postJson(url, body) {"
    if old_post_marker in patched_js:
        patched_js = patched_js.replace(
            old_post_marker,
            """async function postJson(url, body) {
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
async function _unused_postJson(url, body) {""",
            1,
        )

    # Patch pollHealth to show Static Demo badge cleanly on GitHub Pages
    patched_js = patched_js.replace(
        'pill.textContent = "● API offline (static mode)";\n    pill.className = "pill pill-bad";',
        'const demo = await __loadDemoData();\n'
        '    if (demo && demo.modules) {\n'
        '      pill.textContent = `● Static Demo · ${demo.modules.length} modules`;\n'
        '      pill.className = "pill pill-ok";\n'
        '      pill.title = "Running verified pre-computed solver snapshots on GitHub Pages. Run FastAPI locally for live parameter solving.";\n'
        '    } else {\n'
        '      pill.textContent = "● API offline (static mode)";\n'
        '      pill.className = "pill pill-bad";\n'
        '    }',
    )

    # Patch init() to load all 22 modules from demo-data.json when /api/modules is unavailable
    patched_js = patched_js.replace(
        "} catch { modules = FALLBACK_MODULES; }",
        "} catch { const demo = await __loadDemoData(); modules = (demo && Array.isArray(demo.modules)) ? demo.modules : FALLBACK_MODULES; }",
    )

    (docs_dir / "app.js").write_text(patched_js, encoding="utf-8")
    # Add .nojekyll so GitHub Pages serves everything cleanly
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")

    print(f"[PAGES BUILD OK] {len(demo_data['modules'])} modules, {len(snapshots)}/{len(defaults)} verified endpoint snapshots written to docs/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
