from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class UnitValue(BaseModel):
    value: float
    unit: str


class SignalTrace(BaseModel):
    name: str
    x_label: str
    x_unit: str
    y_label: str
    y_unit: str
    x: list[float]
    y: list[float]
    metadata: dict[str, Any] = Field(default_factory=dict)


class PhysicsCheck(BaseModel):
    name: str
    passed: bool
    measured: float
    expected: Optional[float] = None
    tolerance: float
    unit: str = ""
    detail: str = ""


class SimulationResult(BaseModel):
    module_id: str
    course_codes: list[str]
    status: Literal["ok", "warning", "error"] = "ok"
    metrics: dict[str, Any] = Field(default_factory=dict)
    traces: list[SignalTrace] = Field(default_factory=list)
    symbolic: dict[str, str] = Field(default_factory=dict)
    physics_checks: list[PhysicsCheck] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


ComponentKind = Literal[
    "R", "L", "C", "V", "I", "VAC", "D", "BJT", "MOSFET", "OPAMP", "VCVS", "VCCS"
]


class CircuitComponent(BaseModel):
    id: str
    kind: ComponentKind
    nodes: list[str] = Field(..., min_length=2)
    value: float
    params: dict[str, Any] = Field(default_factory=dict)


class CircuitGraph(BaseModel):
    name: str = "Untitled Circuit"
    ground_node: str = "0"
    components: list[CircuitComponent]


class TransferFunc(BaseModel):
    num: list[float]
    den: list[float]
    dt: Optional[float] = None
    name: str = "G(s)"


class GridModel(BaseModel):
    name: str = "IEEE Grid"
    base_mva: float = 100.0
    frequency_hz: float = 50.0
    buses: list[dict[str, Any]]
    lines: list[dict[str, Any]]
    generators: list[dict[str, Any]] = Field(default_factory=list)
    loads: list[dict[str, Any]] = Field(default_factory=list)


class FieldMesh(BaseModel):
    nx: int
    ny: int
    lx: float
    ly: float
    potential: list[list[float]]
    ex: Optional[list[list[float]]] = None
    ey: Optional[list[list[float]]] = None


class CoSimLink(BaseModel):
    id: str
    source_module: str
    source_port: str
    target_module: str
    target_port: str
    scale: float = 1.0


class ModuleManifest(BaseModel):
    id: str
    name: str
    layer: Literal["A", "B", "C", "D", "E"]
    course_codes: list[str]
    endpoint: str
    visualizer: str
    ports_in: list[str] = Field(default_factory=list)
    ports_out: list[str] = Field(default_factory=list)
    description: str = ""


class ProjectWorkspace(BaseModel):
    schema_version: Literal["1.0.0"] = "1.0.0"
    project_id: str
    name: str
    curriculum: str = "ITU_ELKE_LS_2021"
    modules: dict[str, Any] = Field(default_factory=dict)
    links: list[CoSimLink] = Field(default_factory=list)
    bom: list[dict[str, Any]] = Field(default_factory=list)
    lab_datasets: list[dict[str, Any]] = Field(default_factory=list)
