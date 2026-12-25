export interface UnitValue {
  value: number;
  unit: string;
}

export interface SignalTrace {
  name: string;
  x_label: string;
  x_unit: string;
  y_label: string;
  y_unit: string;
  x: number[];
  y: number[];
  metadata?: Record<string, unknown>;
}

export interface PhysicsCheck {
  name: string;
  passed: boolean;
  measured: number;
  expected?: number | null;
  tolerance: number;
  unit: string;
  detail?: string;
}

export interface SimulationResult {
  module_id: string;
  course_codes: string[];
  status: "ok" | "warning" | "error";
  metrics: Record<string, unknown>;
  traces: SignalTrace[];
  symbolic: Record<string, string>;
  physics_checks: PhysicsCheck[];
  warnings?: string[];
}

export type ComponentKind =
  | "R"
  | "L"
  | "C"
  | "V"
  | "I"
  | "VAC"
  | "D"
  | "BJT"
  | "MOSFET"
  | "OPAMP"
  | "VCVS"
  | "VCCS";

export interface CircuitComponent {
  id: string;
  kind: ComponentKind;
  nodes: string[];
  value: number;
  params?: Record<string, number | string>;
}

export interface CircuitGraph {
  name: string;
  ground_node?: string;
  components: CircuitComponent[];
}

export interface TransferFunc {
  num: number[];
  den: number[];
  dt?: number | null;
  name?: string;
}

export interface GridModel {
  name: string;
  base_mva: number;
  frequency_hz?: number;
  buses: Record<string, unknown>[];
  lines: Record<string, unknown>[];
  generators?: Record<string, unknown>[];
  loads?: Record<string, unknown>[];
}

export interface FieldMesh {
  nx: number;
  ny: number;
  lx: number;
  ly: number;
  potential: number[][];
  ex?: number[][];
  ey?: number[][];
}

export interface CoSimLink {
  id: string;
  source_module: string;
  source_port: string;
  target_module: string;
  target_port: string;
  scale?: number;
}

export interface ModuleManifest {
  id: string;
  name: string;
  layer: "A" | "B" | "C" | "D" | "E";
  course_codes: string[];
  endpoint: string;
  visualizer: string;
  ports_in: string[];
  ports_out: string[];
  description?: string;
}

export interface ProjectWorkspace {
  schema_version: "1.0.0";
  project_id: string;
  name: string;
  curriculum: string;
  modules: Record<string, unknown>;
  links: CoSimLink[];
  bom?: Record<string, unknown>[];
  lab_datasets?: Record<string, unknown>[];
}
