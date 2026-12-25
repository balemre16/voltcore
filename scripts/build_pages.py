"""Build static GitHub Pages bundle in `docs/` from the Vite output.

Copies the built React bundle (`index.html`, `assets/*`, plus any other
static files) from `services/solver-py/voltcore/web/` into `docs/`, removing
stale hashed assets first, then pre-computes verified solver snapshots for
every endpoint in `DEFAULTS` (extracted from
`apps/web/src/data/defaults.js`) into `docs/demo-data.json`. The React app
falls back to that file natively, so no JS patching is needed here.
"""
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

WEB_DIR = ROOT / "services" / "solver-py" / "voltcore" / "web"
DOCS_DIR = ROOT / "docs"
DEFAULTS_JS = ROOT / "apps" / "web" / "src" / "data" / "defaults.js"

# Legacy vanilla-app artifacts that must not linger in the Vite Pages bundle.
LEGACY_FILES = ("app.js", "styles.css", "help-data-ab.js", "help-data-cde.js", "help-ui.js")


def extract_defaults() -> dict:
    text = DEFAULTS_JS.read_text(encoding="utf-8")
    m = re.search(r"/\*__DEFAULTS_START__\*/\s*(\{.*?\})\s*/\*__DEFAULTS_END__\*/", text, re.S)
    if not m:
        raise RuntimeError(f"Could not find DEFAULTS block in {DEFAULTS_JS}")
    raw = m.group(1)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Tolerate minor JS-object syntax: trailing commas, single-quoted
        # strings and bare true/false/undefined identifiers.
        cleaned = re.sub(r",\s*([}\]])", r"\1", raw)
        cleaned = cleaned.replace("true", "True").replace("false", "False").replace("undefined", "None")
        # Single-quoted strings without escapes -> double-quoted.
        cleaned = re.sub(r"'([^'\\]*)'", r'"\1"', cleaned)
        try:
            return json.loads(cleaned.replace("True", "true").replace("False", "false").replace("None", "null"))
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"DEFAULTS block in {DEFAULTS_JS} is not parseable JSON: {exc}") from exc


def copy_web_bundle() -> None:
    if not (WEB_DIR / "index.html").exists():
        raise RuntimeError(
            f"No Vite build found at {WEB_DIR} (missing index.html). "
            "Run `npm run build` in apps/web/ first."
        )
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    # Remove stale hashed assets (and legacy root files) so old hashes
    # never accumulate in docs/.
    stale_assets = DOCS_DIR / "assets"
    if stale_assets.is_dir():
        shutil.rmtree(stale_assets)
    for name in LEGACY_FILES:
        legacy = DOCS_DIR / name
        if legacy.is_file():
            legacy.unlink()

    for src in sorted(WEB_DIR.rglob("*")):
        if src.is_dir():
            continue
        dest = DOCS_DIR / src.relative_to(WEB_DIR)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)


def main() -> int:
    copy_web_bundle()

    defaults = extract_defaults()

    client = TestClient(app)
    modules_resp = client.get("/api/modules").json()
    health: dict | None = None
    health_resp = client.get("/api/health")
    if health_resp.status_code == 200:
        health = health_resp.json()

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
        "health": health,
    }
    (DOCS_DIR / "demo-data.json").write_text(
        json.dumps(demo_data, separators=(",", ":")),
        encoding="utf-8",
    )
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")

    print(f"[PAGES BUILD OK] {len(demo_data['modules'])} modules, {len(snapshots)}/{len(defaults)} verified endpoint snapshots written to docs/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
