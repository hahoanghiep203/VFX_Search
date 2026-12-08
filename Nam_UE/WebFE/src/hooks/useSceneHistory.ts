import { useCallback, useEffect, useRef, useState } from 'react';
import type { ScenePresetFile, SceneVfxInstance } from '../types/vfx';

const STORAGE_KEY = 'vfx_studio_scene_v1';
const MAX_HISTORY = 40;

function cloneInstances(list: SceneVfxInstance[]): SceneVfxInstance[] {
  return list.map((item) => ({
    ...item,
    position: [...item.position] as [number, number, number],
    rotationDeg: [...item.rotationDeg] as [number, number, number],
    scale: [...item.scale] as [number, number, number],
    hiddenEmitterIds: [...(item.hiddenEmitterIds || [])],
    userParams: item.userParams
      ? item.userParams.map((p) => ({
          ...p,
          value: Array.isArray(p.value) ? [...p.value] : p.value,
          defaultValue: Array.isArray(p.defaultValue) ? [...p.defaultValue] : p.defaultValue,
        }))
      : undefined,
  }));
}

function makeInstanceId(): string {
  return `vfx_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`;
}

function sanitizeInstance(raw: unknown, index: number): SceneVfxInstance | null {
  if (!raw || typeof raw !== 'object') return null;
  const obj = raw as Record<string, unknown>;
  const effectId = String(obj.effectId || '').trim();
  if (!effectId) return null;

  const toVec3 = (val: unknown, fallback: [number, number, number]): [number, number, number] => {
    if (!Array.isArray(val) || val.length < 3) return fallback;
    return [
      Number.isFinite(Number(val[0])) ? Number(val[0]) : fallback[0],
      Number.isFinite(Number(val[1])) ? Number(val[1]) : fallback[1],
      Number.isFinite(Number(val[2])) ? Number(val[2]) : fallback[2],
    ];
  };

  return {
    instanceId: String(obj.instanceId || makeInstanceId()),
    effectId,
    assetPath: typeof obj.assetPath === 'string' && obj.assetPath ? obj.assetPath : undefined,
    label: String(obj.label || `${effectId} #${index + 1}`),
    position: toVec3(obj.position, [0, 0, 0]),
    rotationDeg: toVec3(obj.rotationDeg, [0, 0, 0]),
    scale: toVec3(obj.scale, [1, 1, 1]),
    tintColor: typeof obj.tintColor === 'string' && /^#[0-9a-fA-F]{6}$/.test(obj.tintColor) ? obj.tintColor : '#ffffff',
    emissiveBoost: Number.isFinite(Number(obj.emissiveBoost)) ? Math.max(0.2, Math.min(3.0, Number(obj.emissiveBoost))) : 1.0,
    speed: Number.isFinite(Number(obj.speed)) ? Math.max(0.1, Math.min(3.0, Number(obj.speed))) : 1.0,
    delaySeconds: Number.isFinite(Number(obj.delaySeconds)) ? Math.max(0, Math.min(10, Number(obj.delaySeconds))) : 0,
    visible: obj.visible !== false,
    hiddenEmitterIds: Array.isArray(obj.hiddenEmitterIds) ? obj.hiddenEmitterIds.map(String) : [],
  };
}

export function loadInitialSceneFromStorage(): SceneVfxInstance[] {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as unknown;
    const list = Array.isArray(parsed)
      ? parsed
      : (parsed && typeof parsed === 'object' && Array.isArray((parsed as { instances?: unknown[] }).instances))
      ? (parsed as { instances: unknown[] }).instances
      : [];
    return list
      .map((item, idx) => sanitizeInstance(item, idx))
      .filter((x): x is SceneVfxInstance => x !== null);
  } catch {
    return [];
  }
}

export function parseScenePresetJson(text: string): SceneVfxInstance[] {
  const parsed = JSON.parse(text) as unknown;
  const rawList = Array.isArray(parsed)
    ? parsed
    : (parsed && typeof parsed === 'object' && Array.isArray((parsed as ScenePresetFile).instances))
    ? (parsed as ScenePresetFile).instances
    : null;
  if (!rawList) {
    throw new Error('File JSON không đúng định dạng ScenePreset (thiếu mảng instances).');
  }
  const clean = rawList
    .map((item, idx) => sanitizeInstance(item, idx))
    .filter((x): x is SceneVfxInstance => x !== null);
  if (clean.length === 0) {
    throw new Error('Scene JSON không chứa hiệu ứng hợp lệ nào.');
  }
  return clean;
}

export function useSceneHistory(initialInstances: SceneVfxInstance[]) {
  const [instances, setInstances] = useState<SceneVfxInstance[]>(() => cloneInstances(initialInstances));
  const [selectedInstanceId, setSelectedInstanceId] = useState<string | null>(
    () => initialInstances[0]?.instanceId ?? null
  );
  const [undoStack, setUndoStack] = useState<SceneVfxInstance[][]>([]);
  const [redoStack, setRedoStack] = useState<SceneVfxInstance[][]>([]);

  const instancesRef = useRef(instances);
  instancesRef.current = instances;
  const dragCheckpointRef = useRef<SceneVfxInstance[] | null>(null);

  // Persist to localStorage automatically
  useEffect(() => {
    try {
      const payload: ScenePresetFile = {
        schemaVersion: '1.0-web-scene',
        exportedAt: new Date().toISOString(),
        instances,
      };
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    } catch {
      // Ignore storage quota errors
    }
  }, [instances]);

  const commitState = useCallback((next: SceneVfxInstance[], recordHistory = true) => {
    const prev = instancesRef.current;
    if (recordHistory) {
      setUndoStack((u) => [...u.slice(-(MAX_HISTORY - 1)), cloneInstances(prev)]);
      setRedoStack([]);
    }
    setInstances(next);
  }, []);

  const beginDragCheckpoint = useCallback(() => {
    if (!dragCheckpointRef.current) {
      dragCheckpointRef.current = cloneInstances(instancesRef.current);
    }
  }, []);

  const endDragCheckpoint = useCallback(() => {
    const startSnap = dragCheckpointRef.current;
    dragCheckpointRef.current = null;
    if (!startSnap) return;
    if (JSON.stringify(startSnap) !== JSON.stringify(instancesRef.current)) {
      setUndoStack((u) => [...u.slice(-(MAX_HISTORY - 1)), startSnap]);
      setRedoStack([]);
    }
  }, []);

  const spawnInstance = useCallback(
    (
      effectId: string,
      opts?: { position?: [number, number, number]; replaceAll?: boolean; recordHistory?: boolean }
    ) => {
      const current = opts?.replaceAll ? [] : instancesRef.current;
      const existingCount = current.filter((i) => i.effectId === effectId).length;
      const newInst: SceneVfxInstance = {
        instanceId: makeInstanceId(),
        effectId,
        label: `${effectId} #${existingCount + 1}`,
        position: opts?.position ? [...opts.position] : [0, 0, 0],
        rotationDeg: [0, 0, 0],
        scale: [1, 1, 1],
        tintColor: '#ffffff',
        emissiveBoost: 1.0,
        speed: 1.0,
        delaySeconds: 0.0,
        visible: true,
        hiddenEmitterIds: [],
      };
      const next = [...current, newInst];
      commitState(next, opts?.recordHistory !== false);
      setSelectedInstanceId(newInst.instanceId);
      return newInst;
    },
    [commitState]
  );

  const updateInstance = useCallback(
    (instanceId: string, patch: Partial<SceneVfxInstance>, recordHistory = true) => {
      const next = instancesRef.current.map((inst) =>
        inst.instanceId === instanceId ? { ...inst, ...patch } : inst
      );
      commitState(next, recordHistory);
    },
    [commitState]
  );

  const removeInstance = useCallback(
    (instanceId: string) => {
      const next = instancesRef.current.filter((inst) => inst.instanceId !== instanceId);
      commitState(next, true);
      setSelectedInstanceId((prevSel) => {
        if (prevSel !== instanceId) return prevSel;
        return next[0]?.instanceId ?? null;
      });
    },
    [commitState]
  );

  const duplicateInstance = useCallback(
    (instanceId: string) => {
      const src = instancesRef.current.find((i) => i.instanceId === instanceId);
      if (!src) return;
      const sameCount = instancesRef.current.filter((i) => i.effectId === src.effectId).length;
      const copy: SceneVfxInstance = {
        ...cloneInstances([src])[0],
        instanceId: makeInstanceId(),
        label: `${src.effectId} #${sameCount + 1}`,
        position: [src.position[0] + 1.0, src.position[1], src.position[2]],
      };
      const next = [...instancesRef.current, copy];
      commitState(next, true);
      setSelectedInstanceId(copy.instanceId);
    },
    [commitState]
  );

  const clearScene = useCallback(() => {
    if (instancesRef.current.length === 0) return;
    commitState([], true);
    setSelectedInstanceId(null);
  }, [commitState]);

  const loadPresetInstances = useCallback(
    (nextList: SceneVfxInstance[]) => {
      const clean = cloneInstances(nextList);
      commitState(clean, true);
      setSelectedInstanceId(clean[0]?.instanceId ?? null);
    },
    [commitState]
  );

  const undo = useCallback(() => {
    setUndoStack((u) => {
      if (u.length === 0) return u;
      const prevSnap = u[u.length - 1];
      setRedoStack((r) => [...r, cloneInstances(instancesRef.current)]);
      setInstances(prevSnap);
      setSelectedInstanceId((cur) =>
        prevSnap.some((i) => i.instanceId === cur) ? cur : (prevSnap[0]?.instanceId ?? null)
      );
      return u.slice(0, -1);
    });
  }, []);

  const redo = useCallback(() => {
    setRedoStack((r) => {
      if (r.length === 0) return r;
      const nextSnap = r[r.length - 1];
      setUndoStack((u) => [...u, cloneInstances(instancesRef.current)]);
      setInstances(nextSnap);
      setSelectedInstanceId((cur) =>
        nextSnap.some((i) => i.instanceId === cur) ? cur : (nextSnap[0]?.instanceId ?? null)
      );
      return r.slice(0, -1);
    });
  }, []);

  return {
    instances,
    selectedInstanceId,
    setSelectedInstanceId,
    canUndo: undoStack.length > 0,
    canRedo: redoStack.length > 0,
    spawnInstance,
    updateInstance,
    beginDragCheckpoint,
    endDragCheckpoint,
    removeInstance,
    duplicateInstance,
    clearScene,
    loadPresetInstances,
    undo,
    redo,
  };
}
