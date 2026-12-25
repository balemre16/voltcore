"""FastAPI application entry point for VoltCore Workbench."""
from __future__ import annotations

import importlib
import json
import math
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from .registry import registry
from .schemas import ProjectWorkspace

app = FastAPI(
    title="VoltCore Workbench API",
    description="ITU Electrical Engineering (ELKE_LS) Unified Engineering Graph & Co-Simulation Engine",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory active workspace store (also serializable to .vcore JSON)
_WORKSPACES: dict[str, ProjectWorkspace] = {}


def _mount_optional_routers() -> list[str]:
    """Mount layer routers if present so parallel module builds integrate cleanly."""
    mounted: list[str] = []
    router_modules = [
        "voltcore.layers.layer_ab",
        "voltcore.layers.layer_c",
        "voltcore.layers.layer_d",
        "voltcore.layers.layer_e",
    ]
    for mod_name in router_modules:
        try:
            mod = importlib.import_module(mod_name)
            if hasattr(mod, "router"):
                app.include_router(mod.router)
                mounted.append(mod_name)
        except ModuleNotFoundError:
            continue
    return mounted


MOUNTED_ROUTERS = _mount_optional_routers()

WEB_DIR = Path(__file__).resolve().parent / "web"
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")
if (WEB_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIR / "assets")), name="assets")


@app.get("/", response_class=HTMLResponse)
def serve_ui() -> Any:
    index_path = WEB_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return HTMLResponse(
        "<h1>VoltCore Workbench API</h1><p>Interactive UI not built yet. Visit <a href='/docs'>/docs</a>.</p>"
    )


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "version": "1.0.0",
        "mounted_routers": MOUNTED_ROUTERS,
        "module_count": len(registry.list_all()),
    }


@app.get("/api/modules")
def list_modules() -> dict[str, Any]:
    return {
        "modules": [m.model_dump() for m in registry.list_all()],
        "count": len(registry.list_all()),
    }


@app.post("/api/workspace/save")
def save_workspace(ws: ProjectWorkspace) -> dict[str, Any]:
    _WORKSPACES[ws.project_id] = ws
    return {"saved": True, "project_id": ws.project_id, "schema_version": ws.schema_version}


@app.get("/api/workspace/{project_id}")
def get_workspace(project_id: str) -> dict[str, Any]:
    ws = _WORKSPACES.get(project_id)
    if ws is None:
        return {"found": False, "project_id": project_id}
    return {"found": True, "workspace": ws.model_dump()}


@app.websocket("/ws/telemetry")
async def telemetry_ws(websocket: WebSocket) -> None:
    """Live telemetry stream (hardware bridge / simulated real-time scope)."""
    await websocket.accept()
    try:
        t = 0.0
        while True:
            msg = await websocket.receive_text()
            req = json.loads(msg) if msg.strip().startswith("{") else {"freq_hz": 50.0, "amp": 325.0}
            freq = float(req.get("freq_hz", 50.0))
            amp = float(req.get("amp", 325.0))
            n = int(req.get("samples", 64))
            dt = float(req.get("dt", 0.0005))
            ts = [t + i * dt for i in range(n)]
            va = [amp * math.sin(2.0 * math.pi * freq * x) for x in ts]
            vb = [amp * math.sin(2.0 * math.pi * freq * x - 2.0 * math.pi / 3.0) for x in ts]
            vc = [amp * math.sin(2.0 * math.pi * freq * x + 2.0 * math.pi / 3.0) for x in ts]
            t = ts[-1] + dt
            await websocket.send_json({"t": ts, "va": va, "vb": vb, "vc": vc})
    except WebSocketDisconnect:
        return
