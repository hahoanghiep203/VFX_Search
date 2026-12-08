import type { NiagaraParamType, NiagaraUserParam } from '../types/vfx';

const UE5_LIVE_BASE = (import.meta.env.VITE_UE5_LIVE_BASE as string | undefined) || '/ue5';

export interface Ue5LiveHealth {
  status: string;
  liveMode: boolean;
  signallingReady: boolean;
  streamerStreaming: boolean;
  connectedPlayers?: number;
}

export interface Ue5LiveInstanceState {
  instanceId: string;
  effectId: string;
  position: [number, number, number];
  rotationDeg: [number, number, number];
  scale: [number, number, number];
  visible: boolean;
  userParams?: NiagaraUserParam[];
}

export interface Ue5LiveStudioState {
  selectedInstanceId: string;
  gizmoMode: string;
  theme: string;
  stageMode: string;
  showGrid: boolean;
  isPlaying: boolean;
  speed: number;
  simTime: number;
  instances: Ue5LiveInstanceState[];
}

export interface Ue5LiveCommandResponse {
  ok: boolean;
  userParams?: NiagaraUserParam[];
  state?: Ue5LiveStudioState;
}

export async function fetchLiveHealth(): Promise<Ue5LiveHealth> {
  const res = await fetch(`${UE5_LIVE_BASE}/live/health`);
  if (!res.ok) throw new Error(`UE5 Live health failed (${res.status})`);
  return res.json();
}

export async function fetchLiveState(): Promise<Ue5LiveStudioState> {
  const res = await fetch(`${UE5_LIVE_BASE}/live/state`);
  if (!res.ok) throw new Error(`UE5 Live state failed (${res.status})`);
  return res.json();
}

export async function sendLiveCommand(
  cmd: Record<string, unknown>
): Promise<Ue5LiveCommandResponse> {
  const res = await fetch(`${UE5_LIVE_BASE}/live/command`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(cmd),
  });
  if (!res.ok) throw new Error(`UE5 Live command failed (${res.status})`);
  return res.json();
}

export function buildUserParamCommand(
  instanceId: string,
  name: string,
  type: NiagaraParamType,
  value: number | boolean | number[]
): Record<string, unknown> {
  return {
    action: 'setUserParam',
    instanceId,
    name,
    type,
    value,
  };
}
