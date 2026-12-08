export interface KMenuFilter {
  shape?: string;
  role?: string;
  duration?: string;
  speed?: string;
  motion?: string;
  color?: string;
  countCurve?: string;
  componentCount?: string;
  tags: Record<string, string[]>;
}

export interface KMenuOptions {
  shapes: string[];
  roles: string[];
  durations: string[];
  speeds: string[];
  motions: string[];
  colors: string[];
  countCurves: string[];
  componentCounts: string[];
  packs?: string[];
  tags: Record<string, string[]>;
}

export interface SearchResultItem {
  id: string;
  pack?: string;
  asset_path: string;
  preview_strip_path: string;
  preview_strip_url: string;
  has_sim3d: boolean;
  has_particles?: boolean;
  sim3d_url: string;
  distance: number;
  d_sem: number;
  d_kin: number;
  summary: string;
  tags: Record<string, string[]>;
}

export interface EmitterTelemetryFrame {
  t: number;
  centroid: [number, number, number];
  aabb: {
    min: [number, number, number];
    max: [number, number, number];
  } | null;
  emissive: { r: number; g: number; b: number };
  alpha: number;
  count: number;
  cylindricalVelocity: [number, number, number];
  meanSpeed: number;
  avgScale: number;
}

export interface EmitterMetadata {
  id: string;
  simTarget: string;
  role: string;
  rendererTypes: string[];
  static: {
    localSpace?: boolean;
    materialFlags?: {
      hasEmissive?: boolean;
      blendMode?: string;
      usesDynamicParameter?: boolean;
    };
  };
  frames?: EmitterTelemetryFrame[];
}

export interface ReferenceFrameStep {
  step: number;
  t: number;
  views: string[];
}

export interface EffectDetail {
  id: string;
  asset_path: string;
  summary: string;
  preview_strip_url: string;
  has_sim3d: boolean;
  has_particles?: boolean;
  sim3d_url: string;
  has_mesh_renderers?: boolean;
  has_ribbon_renderers?: boolean;
  has_light_renderers?: boolean;
  needs_demo_stage?: boolean;
  simulationDuration: number;
  frameCount: number;
  K: Record<string, unknown>;
  emitters: EmitterMetadata[];
  referenceFrames: ReferenceFrameStep[];
}

export interface SimCache3DFrame {
  t: number;
  count: number;
  /** Packed flat array: [x, y, z, r, g, b, a, sizeMeters, ...] */
  particles: number[];
  /** Optional v2 flat array: [qx, qy, qz, qw, ...] */
  orientations?: number[];
  /** Optional v2 flat array: [sx, sy, sz, ...] */
  scales3d?: number[];
  /** Optional v2 flat array: [angleDeg, ...] */
  rotations?: number[];
  /** Optional v2 flat array: [subIndex, ...] */
  subImages?: number[];
  /** Optional v2 flat array: [ribbonId, linkOrder, widthMeters, ...] */
  ribbonOrder?: number[];
}

export interface SimCache3DEmitter {
  id: string;
  role: string;
  simTarget: string;
  blendMode: string;
  hasEmissive: boolean;
  isDistortion?: boolean;
  meshAssetId?: string;
  meshScale?: [number, number, number];
  materialAssetId?: string;
  subImageSize?: [number, number];
  lightRadiusScale?: number;
  rendererTypes: string[];
  frames: SimCache3DFrame[];
}

export interface MeshAssetData {
  schemaVersion: string;
  id: string;
  assetPath: string;
  lod: number;
  vertexCount: number;
  triangleCount: number;
  positions: number[];
  normals: number[];
  uvs: number[];
  indices: number[];
  boundsMin?: [number, number, number];
  boundsMax?: [number, number, number];
}

export interface MaterialAssetData {
  schemaVersion: string;
  id: string;
  assetPath: string;
  blendMode: string;
  twoSided: boolean;
  isDistortion: boolean;
  tint: [number, number, number];
  emissiveScale: number;
  texture: string | null;
  textureWidth?: number;
  textureHeight?: number;
  alphaFromLuma: boolean;
}

export type DemoStageMode = 'off' | 'pbr' | 'checker';

export interface SimCache3DData {
  schemaVersion: string;
  assetName: string;
  assetPath: string;
  coordinateConvention: string;
  simulationDuration: number;
  frameCount: number;
  frameRate: number;
  emitters: SimCache3DEmitter[];
}

export type SceneTheme = 'dark' | 'slate' | 'light';

export type SearchMode = 'description' | 'description_and_name';

export type GizmoMode = 'translate' | 'rotate' | 'scale' | 'off';

export type CameraPreset = 'persp' | 'front' | 'top' | 'side';

export type NiagaraParamType = 'float' | 'int' | 'bool' | 'vec3' | 'position' | 'color';

export interface NiagaraUserParam {
  name: string;
  displayName: string;
  type: NiagaraParamType;
  value: number | boolean | number[];
  defaultValue: number | boolean | number[];
}

export interface SceneVfxInstance {
  instanceId: string;
  effectId: string;
  assetPath?: string;
  label: string;
  position: [number, number, number];
  rotationDeg: [number, number, number];
  scale: [number, number, number];
  tintColor: string;
  emissiveBoost: number;
  speed: number;
  delaySeconds: number;
  visible: boolean;
  hiddenEmitterIds: string[];
  userParams?: NiagaraUserParam[];
}

export interface ScenePresetFile {
  schemaVersion: string;
  exportedAt: string;
  instances: SceneVfxInstance[];
}

export interface EffectBundle {
  detail: EffectDetail;
  simCache: SimCache3DData | null;
}
