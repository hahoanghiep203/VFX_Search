import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Box,
  ChevronDown,
  Download,
  Eye,
  HelpCircle,
  Redo2,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
  Undo2,
  Upload,
} from 'lucide-react';
import {
  buildUserParamCommand,
  fetchLiveHealth,
  sendLiveCommand,
  type Ue5LiveStudioState,
} from './api/ue5LiveApi';
import {
  fetchEffectDetail,
  fetchHealth,
  fetchKMenuOptions,
  inferKMenu,
  searchVfx,
} from './api/vfxApi';
import { PlaybackControlsBar } from './components/PlaybackControlsBar';
import { ReferencePreviewPanel, type RightInspectorTab } from './components/ReferencePreviewPanel';
import { SearchSidebar } from './components/SearchSidebar';
import { Ue5LiveViewport } from './components/Ue5LiveViewport';
import { usePixelStreaming, type Ue5BroadcastMessage } from './hooks/usePixelStreaming';
import {
  loadInitialSceneFromStorage,
  parseScenePresetJson,
  useSceneHistory,
} from './hooks/useSceneHistory';
import type {
  CameraPreset,
  DemoStageMode,
  EffectBundle,
  EffectDetail,
  GizmoMode,
  KMenuFilter,
  KMenuOptions,
  NiagaraParamType,
  NiagaraUserParam,
  ScenePresetFile,
  SceneTheme,
  SceneVfxInstance,
  SearchMode,
  SearchResultItem,
} from './types/vfx';

type MobileTab = 'search' | 'scene' | 'reference';

const THEMES: SceneTheme[] = ['dark', 'slate', 'light'];

function computePeakMetrics(detail: EffectDetail | null): { peakCount: number; peakSpeed: number } {
  if (!detail) return { peakCount: 0, peakSpeed: 0 };
  let peakCount = 0;
  let peakSpeed = 0;
  const maxSteps = Math.max(0, ...detail.emitters.map((e) => e.frames?.length || 0));
  for (let s = 0; s < maxSteps; s++) {
    let stepCount = 0;
    for (const em of detail.emitters) {
      const f = em.frames?.[s];
      if (!f) continue;
      stepCount += f.count || 0;
      if ((f.meanSpeed || 0) > peakSpeed) peakSpeed = f.meanSpeed;
    }
    if (stepCount > peakCount) peakCount = stepCount;
  }
  return { peakCount, peakSpeed };
}

export default function App() {
  const [healthText, setHealthText] = useState('Đang kết nối SearchBE...');
  const [connected, setConnected] = useState(false);

  const [query, setQuery] = useState('');
  const [searchMode, setSearchMode] = useState<SearchMode>('description');
  const [wK, setWK] = useState(0.7);
  const [kMenu, setKMenu] = useState<KMenuFilter>({ tags: {} });
  const [selectedPack, setSelectedPack] = useState<string>('all');
  const [kOptions, setKOptions] = useState<KMenuOptions | null>(null);
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);

  const storedInitial = useMemo(() => loadInitialSceneFromStorage(), []);
  const {
    instances,
    selectedInstanceId,
    setSelectedInstanceId,
    canUndo,
    canRedo,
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
  } = useSceneHistory(storedInitial);

  const [bundles, setBundles] = useState<Record<string, EffectBundle>>({});
  const inFlightBundlesRef = useRef<Set<string>>(new Set());
  const [sceneLoading, setSceneLoading] = useState(false);
  const [importError, setImportError] = useState<string | null>(null);

  // Dual Compare Slot
  const [compareId, setCompareId] = useState<string | null>(null);
  const [compareLoading, setCompareLoading] = useState(false);

  // Viewport & Playback States
  const [isPlaying, setIsPlaying] = useState(true);
  const [speed, setSpeed] = useState(1.0);
  const [showGrid, setShowGrid] = useState(true);
  const [showHitbox, setShowHitbox] = useState(false);
  const [showRefractionProp, setShowRefractionProp] = useState(false);
  const [showKOverlay, setShowKOverlay] = useState(false);
  const [demoStageMode] = useState<DemoStageMode>('off');
  const [theme, setTheme] = useState<SceneTheme>('dark');
  const [gizmoMode, setGizmoMode] = useState<GizmoMode>('off');
  const [autoOrbit, setAutoOrbit] = useState(false);

  const [currentTime, setCurrentTime] = useState(0);
  const [currentStep, setCurrentStep] = useState(0);
  const [selectedView, setSelectedView] = useState(0);
  const [liveUserParamsById, setLiveUserParamsById] = useState<Record<string, NiagaraUserParam[]>>({});
  const [ue5ControlReady, setUe5ControlReady] = useState(false);
  const [ue5Preloading, setUe5Preloading] = useState(false);

  const [rightTab, setRightTab] = useState<RightInspectorTab>('reference');
  const [mobileTab, setMobileTab] = useState<MobileTab>('scene');
  const [showStatusPopover, setShowStatusPopover] = useState(false);
  const [showSceneMenu, setShowSceneMenu] = useState(false);
  const [showHelpPopover, setShowHelpPopover] = useState(false);
  const sceneImportRef = useRef<HTMLInputElement>(null);

  const videoRef = useRef<HTMLVideoElement>(null);
  const suppressNextSyncRef = useRef(false);
  const preloadReadyAckRef = useRef(0);
  const syncSeqRef = useRef(0);
  const debounceRef = useRef<number | null>(null);
  const bundlesRef = useRef(bundles);
  bundlesRef.current = bundles;
  const instancesRef = useRef(instances);
  instancesRef.current = instances;

  const applyStateUserParams = useCallback((state?: Ue5LiveStudioState) => {
    if (!state?.instances) return;
    setLiveUserParamsById((prev) => {
      const next = { ...prev };
      let changed = false;
      for (const item of state.instances) {
        if (Array.isArray(item.userParams)) {
          next[item.instanceId] = item.userParams;
          changed = true;
        }
      }
      return changed ? next : prev;
    });
  }, []);

  const handleUe5StudioEvent = useCallback(
    (msg: Ue5BroadcastMessage) => {
      if (msg.event === 'preloadReady') {
        preloadReadyAckRef.current = syncSeqRef.current;
        setUe5Preloading(false);
        setCurrentTime(0);
        setCurrentStep(0);
        return;
      }
      if (msg.event === 'transformUpdated') {
        const id = String(msg.data?.instanceId || '');
        if (!id) return;
        const patch: Partial<SceneVfxInstance> = {};
        if (Array.isArray(msg.data.position)) {
          patch.position = msg.data.position as [number, number, number];
        }
        if (Array.isArray(msg.data.rotationDeg)) {
          patch.rotationDeg = msg.data.rotationDeg as [number, number, number];
        }
        if (Array.isArray(msg.data.scale)) {
          patch.scale = msg.data.scale as [number, number, number];
        }
        suppressNextSyncRef.current = true;
        updateInstance(id, patch, Boolean(msg.data?.committed));
      } else if (msg.event === 'selectionChanged') {
        const selId = String(msg.data?.selectedInstanceId || '');
        if (selId) setSelectedInstanceId(selId);
      }
    },
    [setSelectedInstanceId, updateInstance]
  );

  const {
    status: streamStatus,
    resolution: streamResolution,
    sendCommand: sendUe5Command,
    reconnect: reconnectUe5Stream,
  } = usePixelStreaming({
    videoRef,
    onStudioEvent: handleUe5StudioEvent,
  });

  const ensureEffectBundle = useCallback(async (effectId: string): Promise<EffectBundle | null> => {
    if (!effectId) return null;
    if (bundlesRef.current[effectId]) return bundlesRef.current[effectId];
    if (inFlightBundlesRef.current.has(effectId)) return null;

    inFlightBundlesRef.current.add(effectId);
    try {
      const detail = await fetchEffectDetail(effectId);
      const bundle: EffectBundle = { detail, simCache: null };
      setBundles((prev) => ({ ...prev, [effectId]: bundle }));
      return bundle;
    } catch {
      return null;
    } finally {
      inFlightBundlesRef.current.delete(effectId);
    }
  }, []);

  // Hydrate all bundles required by active instances & compare slot
  useEffect(() => {
    const needed = new Set<string>(instances.map((i) => i.effectId));
    if (compareId) needed.add(compareId);
    needed.forEach((eid) => {
      if (!bundlesRef.current[eid]) {
        void ensureEffectBundle(eid);
      }
    });
  }, [instances, compareId, ensureEffectBundle]);

  const runSearchNow = useCallback(
    async (
      nextQuery: string,
      nextWK: number,
      nextMenu: KMenuFilter,
      nextPack: string = selectedPack,
      nextMode: SearchMode = searchMode
    ) => {
      setSearchLoading(true);
      try {
        const items = await searchVfx({
          query: nextQuery,
          wS: Math.max(0, 1 - nextWK),
          wK: nextWK,
          topK: 1000,
          kMenu: nextMenu,
          pack: nextPack,
          searchMode: nextMode,
        });
        setResults(items);
        return items;
      } catch {
        setResults([]);
        return [];
      } finally {
        setSearchLoading(false);
      }
    },
    [selectedPack, searchMode]
  );

  // Initial mount: check health, fetch K-Menu, run default search, seed initial effect if storage was empty
  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const h = await fetchHealth();
        if (!mounted) return;
        setConnected(true);
        setHealthText(`Connected • ${h.records} Niagara VFX`);
      } catch {
        if (!mounted) return;
        setConnected(false);
        setHealthText('SearchBE Offline (:8008)');
      }

      try {
        const opts = await fetchKMenuOptions();
        if (mounted) setKOptions(opts);
      } catch {
        // Ignore K-Menu failure
      }

      const initialItems = await runSearchNow('', 0.7, { tags: {} }, 'all');
      if (!mounted) return;

      if (instancesRef.current.length === 0 && initialItems.length > 0) {
        const preferred =
          initialItems.find((r) => r.id === 'NS_FireworkBurst' && r.has_particles) ||
          initialItems.find((r) => r.has_particles) ||
          initialItems.find((r) => r.has_sim3d) ||
          initialItems[0];
        setSceneLoading(true);
        await ensureEffectBundle(preferred.id);
        if (mounted && instancesRef.current.length === 0) {
          spawnInstance(preferred.id, { replaceAll: true, recordHistory: false });
        }
        if (mounted) setSceneLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Global Studio Keyboard Shortcuts (W/E/R, Ctrl+Z, Ctrl+Y, Delete)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName?.toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select' || target?.isContentEditable) {
        return;
      }

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        if (e.shiftKey) redo();
        else undo();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') {
        e.preventDefault();
        redo();
        return;
      }

      const key = e.key.toLowerCase();
      if (key === 'w') setGizmoMode('translate');
      else if (key === 'e') setGizmoMode('rotate');
      else if (key === 'r') setGizmoMode('scale');
      else if (e.key === 'Delete' && selectedInstanceId) {
        removeInstance(selectedInstanceId);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [undo, redo, selectedInstanceId, removeInstance]);

  // Quick preview click: replaces scene if <= 1 item, else spawns cleanly into scene
  const handleSelectEffect = useCallback(
    async (item: SearchResultItem) => {
      setSceneLoading(true);
      await ensureEffectBundle(item.id);
      if (instancesRef.current.length <= 1) {
        spawnInstance(item.id, { replaceAll: true, recordHistory: true });
      } else {
        const idx = instancesRef.current.length;
        const offsetX = ((idx % 4) - 1.5) * 1.6;
        spawnInstance(item.id, { position: [offsetX, 0, 0], recordHistory: true });
      }
      setIsPlaying(true);
      setCurrentTime(0);
      setCurrentStep(0);
      setSceneLoading(false);
      if (window.innerWidth < 1024) setMobileTab('scene');
    },
    [ensureEffectBundle, spawnInstance]
  );

  // Explicit "+ Spawn" button: always adds new instance into current Scene
  const handleSpawnToScene = useCallback(
    async (item: SearchResultItem, dropPos?: [number, number, number]) => {
      setSceneLoading(true);
      await ensureEffectBundle(item.id);
      const idx = instancesRef.current.length;
      const defaultPos: [number, number, number] =
        dropPos || (idx === 0 ? [0, 0, 0] : [((idx % 4) - 1.5) * 1.6, 0, Math.floor(idx / 4) * 1.5]);
      spawnInstance(item.id, { position: defaultPos, recordHistory: true });
      setIsPlaying(true);
      setSceneLoading(false);
      if (window.innerWidth < 1024) setMobileTab('scene');
    },
    [ensureEffectBundle, spawnInstance]
  );

  const handleDropEffectOnFloor = useCallback(
    async (effectId: string, pos: [number, number, number]) => {
      setSceneLoading(true);
      await ensureEffectBundle(effectId);
      spawnInstance(effectId, { position: pos, recordHistory: true });
      setIsPlaying(true);
      setSceneLoading(false);
    },
    [ensureEffectBundle, spawnInstance]
  );

  const handleCompareEffect = useCallback(
    async (item: SearchResultItem) => {
      if (compareId === item.id) {
        setCompareId(null);
        return;
      }
      setCompareId(item.id);
      setCompareLoading(true);
      await ensureEffectBundle(item.id);
      setCompareLoading(false);
      if (window.innerWidth < 1024) setMobileTab('scene');
    },
    [compareId, ensureEffectBundle]
  );

  const scheduleSearch = useCallback(
    (q: string, weightK: number, menu: KMenuFilter, packName: string, mode: SearchMode = searchMode) => {
      if (debounceRef.current) window.clearTimeout(debounceRef.current);
      debounceRef.current = window.setTimeout(() => {
        runSearchNow(q, weightK, menu, packName, mode);
      }, 220);
    },
    [runSearchNow, searchMode]
  );

  const handleQueryChange = (q: string) => {
    setQuery(q);
    scheduleSearch(q, wK, kMenu, selectedPack, searchMode);
  };

  const handleSearchModeChange = (nextMode: SearchMode) => {
    setSearchMode(nextMode);
    void runSearchNow(query, wK, kMenu, selectedPack, nextMode);
  };

  const handleWeightChange = (nextWK: number) => {
    setWK(nextWK);
    scheduleSearch(query, nextWK, kMenu, selectedPack);
  };

  const handleKMenuChange = (nextMenu: KMenuFilter) => {
    setKMenu(nextMenu);
    scheduleSearch(query, wK, nextMenu, selectedPack);
  };

  const handlePackChange = (nextPack: string) => {
    setSelectedPack(nextPack);
    void runSearchNow(query, wK, kMenu, nextPack);
  };

  const handleSuggestK = async () => {
    if (!query.trim()) return;
    try {
      const inferred = await inferKMenu(query);
      setKMenu(inferred);
      runSearchNow(query, wK, inferred, selectedPack);
    } catch {
      // Ignore fallback error
    }
  };

  // Max scene timeline duration & frame count across active instances
  let maxSceneDuration = 5.0;
  let maxFrameCount = 40;
  for (const inst of instances) {
    const b = bundles[inst.effectId];
    const dur = (b?.simCache?.simulationDuration || b?.detail?.simulationDuration || 5.0) + inst.delaySeconds;
    const fc = b?.simCache?.frameCount || b?.detail?.frameCount || 40;
    if (dur > maxSceneDuration) maxSceneDuration = dur;
    if (fc > maxFrameCount) maxFrameCount = fc;
  }

  // Local UI timeline scrubber progression matching UE5 studio playback speed (paused during UE5 preload)
  useEffect(() => {
    if (!isPlaying || ue5Preloading || streamStatus !== 'connected') return;
    let lastMs = performance.now();
    let rafId = 0;
    const tick = (nowMs: number) => {
      const dt = Math.min(0.1, (nowMs - lastMs) / 1000);
      lastMs = nowMs;
      setCurrentTime((prev) => {
        const dur = Math.max(0.5, maxSceneDuration);
        const next = (prev + dt * speed) % dur;
        setCurrentStep(Math.min(Math.max(0, maxFrameCount - 1), Math.floor((next / dur) * maxFrameCount)));
        return next;
      });
      rafId = window.requestAnimationFrame(tick);
    };
    rafId = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(rafId);
  }, [isPlaying, speed, maxSceneDuration, maxFrameCount, streamStatus]);

  const handleScrubStep = (step: number) => {
    setUe5Preloading(false);
    setIsPlaying(false);
    const ratio = maxFrameCount > 1 ? step / (maxFrameCount - 1) : 0;
    const seekTime = ratio * maxSceneDuration;
    setCurrentStep(step);
    setCurrentTime(seekTime);
    sendUe5Command({ action: 'setPlayback', isPlaying: false, seekTime });
  };

  const handleRestart = () => {
    setUe5Preloading(false);
    setCurrentTime(0);
    setCurrentStep(0);
    setIsPlaying(true);
    sendUe5Command({ action: 'setPlayback', isPlaying: true, restart: true });
  };

  const handleCycleTheme = () => {
    const idx = THEMES.indexOf(theme);
    setTheme(THEMES[(idx + 1) % THEMES.length]);
  };

  // Sync full scene list & asset paths to UE5 Live Studio (once connected / instances or assetPaths update)
  const syncKey = instances
    .map((inst) => {
      const ap = inst.assetPath || bundles[inst.effectId]?.detail?.asset_path || '';
      return `${inst.instanceId}:${inst.effectId}:${ap}:${inst.position.join(',')}:${inst.rotationDeg.join(',')}:${inst.scale.join(',')}:${inst.visible}:${inst.speed}:${inst.delaySeconds}:${inst.tintColor}:${inst.emissiveBoost}:${(inst.hiddenEmitterIds || []).join(',')}`;
    })
    .join('|');

  // Poll UE5 Live Control health lightly until ready so syncScene populates User Params immediately
  useEffect(() => {
    let cancelled = false;
    const probe = async () => {
      try {
        const h = await fetchLiveHealth();
        if (!cancelled && h.liveMode) setUe5ControlReady(true);
      } catch {
        if (!cancelled) setUe5ControlReady(false);
      }
    };
    void probe();
    const id = window.setInterval(() => {
      if (!ue5ControlReady) void probe();
    }, 2500);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [ue5ControlReady]);

  useEffect(() => {
    if (suppressNextSyncRef.current) {
      suppressNextSyncRef.current = false;
      return;
    }
    if (!ue5ControlReady && streamStatus !== 'connected' && streamStatus !== 'waiting-ue5') return;
    const payloadInstances = instances
      .map((inst) => ({
        instanceId: inst.instanceId,
        effectId: inst.effectId,
        assetPath: inst.assetPath || bundles[inst.effectId]?.detail?.asset_path || '',
        position: inst.position,
        rotationDeg: inst.rotationDeg,
        scale: inst.scale,
        speed: inst.speed,
        delaySeconds: inst.delaySeconds,
        visible: inst.visible,
        tintColor: inst.tintColor,
        emissiveBoost: inst.emissiveBoost,
        hiddenEmitterIds: inst.hiddenEmitterIds || [],
        userParams: liveUserParamsById[inst.instanceId] || inst.userParams || [],
      }))
      .filter((x) => Boolean(x.assetPath));

    if (payloadInstances.length === 0 && instances.length > 0) return;

    // Compute world bounds in Web meters (3D X, Y=up, Z) for primary effect auto-framing
    let focusBounds: { min: [number, number, number]; max: [number, number, number] } | undefined;
    const primaryEffectId = payloadInstances[0]?.effectId;
    const primaryDetail = primaryEffectId ? bundles[primaryEffectId]?.detail : undefined;
    if (primaryDetail?.emitters) {
      let minX = Infinity, minY = Infinity, minZ = Infinity;
      let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
      for (const em of primaryDetail.emitters) {
        for (const f of em.frames || []) {
          if (!f.aabb) continue;
          minX = Math.min(minX, f.aabb.min[0]);
          minY = Math.min(minY, f.aabb.min[2]); // telemetry AABB is UE Z-up -> Web Y-up
          minZ = Math.min(minZ, -f.aabb.max[1]);
          maxX = Math.max(maxX, f.aabb.max[0]);
          maxY = Math.max(maxY, f.aabb.max[2]);
          maxZ = Math.max(maxZ, -f.aabb.min[1]);
        }
      }
      if (Number.isFinite(minX)) {
        focusBounds = {
          min: [minX, Math.max(-2, minY), minZ],
          max: [maxX, Math.max(0.18, maxY), maxZ],
        };
      }
    }

    const seq = ++syncSeqRef.current;
    const timer = window.setTimeout(() => {
      setUe5Preloading(true);
      const safetyTimer = window.setTimeout(() => {
        if (syncSeqRef.current === seq) {
          setUe5Preloading(false);
        }
      }, 1500);
      void sendLiveCommand({
        action: 'syncScene',
        instances: payloadInstances,
        selectedInstanceId: selectedInstanceId || '',
        gizmoMode,
        ...(focusBounds ? { focusBounds } : {}),
      })
        .then((res) => {
          applyStateUserParams(res.state);
          const preloading = Boolean((res.state as { preloading?: boolean } | undefined)?.preloading);
          if (!preloading || preloadReadyAckRef.current >= seq) {
            window.clearTimeout(safetyTimer);
            setUe5Preloading(false);
          }
        })
        .catch(() => {
          window.clearTimeout(safetyTimer);
          setUe5Preloading(false);
        });
    }, 45);

    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [syncKey, streamStatus, ue5ControlReady]);

  // Sync environment settings (theme, stage, grid, hitbox, refractionProp, gizmo, autoOrbit, selectedInstanceId)
  useEffect(() => {
    if (streamStatus !== 'connected') return;
    sendUe5Command({
      action: 'setEnvironment',
      theme,
      stageMode: demoStageMode,
      showGrid,
      showHitbox,
      showRefractionProp,
      gizmoMode,
      selectedInstanceId: selectedInstanceId || '',
      autoOrbit,
    });
  }, [streamStatus, theme, demoStageMode, showGrid, showHitbox, showRefractionProp, gizmoMode, selectedInstanceId, autoOrbit, sendUe5Command]);

  // Sync playback state
  useEffect(() => {
    if (streamStatus !== 'connected') return;
    sendUe5Command({
      action: 'setPlayback',
      isPlaying,
      speed,
      maxDuration: maxSceneDuration,
    });
  }, [streamStatus, isPlaying, speed, maxSceneDuration, sendUe5Command]);

  // Sync Dual Compare slot into UE5 viewport
  const compareAssetPath = compareId ? bundles[compareId]?.detail?.asset_path || '' : '';
  useEffect(() => {
    if (streamStatus !== 'connected') return;
    if (compareId && !compareAssetPath) return;
    sendUe5Command({
      action: 'setCompare',
      effectId: compareId || '',
      assetPath: compareAssetPath,
    });
  }, [streamStatus, compareId, compareAssetPath, sendUe5Command]);

  const handleUpdateUserParam = useCallback(
    (instanceId: string, name: string, type: NiagaraParamType, value: number | boolean | number[]) => {
      setLiveUserParamsById((prev) => {
        const current = prev[instanceId] || [];
        return {
          ...prev,
          [instanceId]: current.map((p) => (p.name === name ? { ...p, value } : p)),
        };
      });
      sendUe5Command(buildUserParamCommand(instanceId, name, type, value));
    },
    [sendUe5Command]
  );

  const handleResetUserParams = useCallback(
    async (instanceId: string) => {
      try {
        const res = await sendLiveCommand({ action: 'resetUserParams', instanceId });
        if (Array.isArray(res.userParams)) {
          setLiveUserParamsById((prev) => ({ ...prev, [instanceId]: res.userParams! }));
        } else {
          applyStateUserParams(res.state);
        }
      } catch {
        // Ignore UE5 reset failure
      }
    },
    [applyStateUserParams]
  );

  const handleExportJson = () => {
    const preset: ScenePresetFile = {
      schemaVersion: '1.0-web-scene',
      exportedAt: new Date().toISOString(),
      instances,
    };
    const blob = new Blob([JSON.stringify(preset, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `vfx_scene_${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.vfxscene.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleImportJsonFile = async (file: File) => {
    setImportError(null);
    try {
      const text = await file.text();
      const imported = parseScenePresetJson(text);
      setSceneLoading(true);
      await Promise.all(Array.from(new Set(imported.map((i) => i.effectId))).map(ensureEffectBundle));
      loadPresetInstances(imported);
    } catch (err) {
      setImportError(err instanceof Error ? err.message : 'Không thể đọc file Scene JSON.');
    } finally {
      setSceneLoading(false);
    }
  };

  const rawSelectedInstance =
    instances.find((i) => i.instanceId === selectedInstanceId) || instances[0] || null;
  const selectedInstance = rawSelectedInstance
    ? {
        ...rawSelectedInstance,
        userParams:
          liveUserParamsById[rawSelectedInstance.instanceId] ?? rawSelectedInstance.userParams,
      }
    : null;
  const selectedBundle = selectedInstance ? bundles[selectedInstance.effectId] : undefined;
  const selectedDetail = selectedBundle?.detail || null;

  // Backdrop Stage removed per clean 3D studio spec (always off)

  const compareBundle = compareId ? bundles[compareId] : undefined;
  const peakA = computePeakMetrics(selectedDetail);
  const peakB = computePeakMetrics(compareBundle?.detail || null);

  return (
    <div className="flex h-full flex-col bg-[#f5f5f7] text-[#1d1d1f]">
      {/* 1. Global App Bar (44px Pure Black) */}
      <header className="relative z-30 flex h-[44px] shrink-0 items-center justify-between bg-black px-4 text-[#f5f5f7] lg:px-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-6 w-6 items-center justify-center rounded-[7px] bg-[#0066cc] text-white">
            <Sparkles className="h-3.5 w-3.5" />
          </div>
          <span className="v1-display text-[13px] font-semibold tracking-tight text-white">
            Niagara VFX Studio
          </span>
          <span className="hidden rounded-full bg-white/10 px-2 py-0.5 text-[10px] font-medium text-[#d2d2d7] sm:inline-block">
            UE5.8 Live
          </span>
        </div>

        <div className="relative flex items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setShowStatusPopover((s) => !s);
              setShowSceneMenu(false);
            }}
            className="flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-[11px] font-medium text-[#f5f5f7] transition hover:bg-white/15"
          >
            <span
              className={`h-2 w-2 rounded-full ${
                connected && streamStatus === 'connected'
                  ? 'bg-emerald-400'
                  : connected
                  ? 'bg-amber-400'
                  : 'bg-rose-400'
              }`}
            />
            <span className="hidden sm:inline">{healthText}</span>
            <span className="sm:hidden">{connected ? 'Sẵn sàng' : 'Mất kết nối'}</span>
            <span className="text-[#a1a1aa]">•</span>
            <span className="text-[#d2d2d7]">
              {streamStatus === 'connected' ? 'UE5 Live' : streamStatus}
            </span>
          </button>

          {showStatusPopover && (
            <div className="absolute right-0 top-9 z-50 w-72 rounded-[16px] border border-[#e0e0e0] bg-white p-3.5 text-[#1d1d1f] shadow-xl">
              <div className="mb-2.5 text-[12px] font-semibold text-[#1d1d1f]">
                Trạng thái kết nối hệ thống
              </div>
              <div className="space-y-2 text-[11px]">
                <div className="flex items-center justify-between rounded-[10px] bg-[#f5f5f7] px-2.5 py-2">
                  <span className="text-[#525252]">SearchBE (S+K)</span>
                  <span className={`font-semibold ${connected ? 'text-emerald-700' : 'text-rose-600'}`}>
                    {healthText}
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-[10px] bg-[#f5f5f7] px-2.5 py-2">
                  <span className="text-[#525252]">PixelStreaming2</span>
                  <span className="v1-tabular font-semibold text-[#1d1d1f]">
                    {streamStatus} {streamResolution ? `(${streamResolution})` : ''}
                  </span>
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  reconnectUe5Stream();
                  setShowStatusPopover(false);
                }}
                className="v1-btn mt-3 flex w-full items-center justify-center gap-1.5 rounded-full bg-[#0066cc] px-3 py-1.5 text-[11px] font-medium text-white hover:bg-[#0052a3]"
              >
                <RefreshCw className="h-3 w-3" />
                <span>Kết nối lại UE5 Live</span>
              </button>
            </div>
          )}
        </div>
      </header>

      {/* 2. Local Learning Lab Sub-Nav (52px Frosted Glass) */}
      <div className="v1-frosted relative z-20 flex h-[52px] shrink-0 items-center justify-between border-b border-[#e0e0e0] px-4 lg:px-5">
        <div className="flex items-baseline gap-3">
          <h1 className="v1-display text-[17px] font-semibold tracking-tight text-[#1d1d1f]">
            Learning Lab
          </h1>
          <span className="hidden text-[12px] text-[#7a7a7a] md:inline">
            Tìm kiếm · Xem 3D UE5 · Phân tích động học K
          </span>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={undo}
            disabled={!canUndo}
            title="Hoàn tác (Ctrl+Z)"
            className="v1-btn flex items-center gap-1 rounded-full border border-[#d6d6dc] bg-white px-2.5 py-1 text-[11px] font-medium text-[#1d1d1f] hover:bg-[#f5f5f7] disabled:opacity-40"
          >
            <Undo2 className="h-3 w-3" />
            <span className="hidden sm:inline">Hoàn tác</span>
          </button>
          <button
            type="button"
            onClick={redo}
            disabled={!canRedo}
            title="Làm lại (Ctrl+Y)"
            className="v1-btn flex items-center gap-1 rounded-full border border-[#d6d6dc] bg-white px-2.5 py-1 text-[11px] font-medium text-[#1d1d1f] hover:bg-[#f5f5f7] disabled:opacity-40"
          >
            <Redo2 className="h-3 w-3" />
            <span className="hidden sm:inline">Làm lại</span>
          </button>

          <div className="relative">
            <button
              type="button"
              onClick={() => {
                setShowSceneMenu((m) => !m);
                setShowStatusPopover(false);
              }}
              className="v1-btn flex items-center gap-1 rounded-full border border-[#d6d6dc] bg-white px-3 py-1 text-[11px] font-medium text-[#1d1d1f] hover:bg-[#f5f5f7]"
            >
              <span>Tệp Scene</span>
              <ChevronDown className="h-3 w-3 text-[#7a7a7a]" />
            </button>

            <input
              ref={sceneImportRef}
              type="file"
              accept=".json,application/json"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) void handleImportJsonFile(file);
                e.target.value = '';
                setShowSceneMenu(false);
              }}
            />

            {showSceneMenu && (
              <div className="absolute right-0 top-9 z-40 w-48 rounded-[14px] border border-[#e0e0e0] bg-white p-1.5 shadow-lg">
                <button
                  type="button"
                  onClick={() => sceneImportRef.current?.click()}
                  className="flex w-full items-center gap-2 rounded-[8px] px-2.5 py-1.5 text-left text-[12px] text-[#1d1d1f] hover:bg-[#f5f5f7]"
                >
                  <Upload className="h-3.5 w-3.5 text-[#7a7a7a]" />
                  <span>Nhập Scene JSON</span>
                </button>
                <button
                  type="button"
                  disabled={instances.length === 0}
                  onClick={() => {
                    handleExportJson();
                    setShowSceneMenu(false);
                  }}
                  className="flex w-full items-center gap-2 rounded-[8px] px-2.5 py-1.5 text-left text-[12px] text-[#1d1d1f] hover:bg-[#f5f5f7] disabled:opacity-40"
                >
                  <Download className="h-3.5 w-3.5 text-[#0066cc]" />
                  <span>Xuất Scene JSON</span>
                </button>
                <div className="my-1 h-px bg-[#ececef]" />
                <button
                  type="button"
                  disabled={instances.length === 0}
                  onClick={() => {
                    clearScene();
                    setShowSceneMenu(false);
                  }}
                  className="flex w-full items-center gap-2 rounded-[8px] px-2.5 py-1.5 text-left text-[12px] text-rose-600 hover:bg-rose-50 disabled:opacity-40"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  <span>Xóa toàn bộ Scene</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* 3. Main Responsive 3-Column Workspace */}
      <main className="min-h-0 flex-1 overflow-hidden p-3 lg:grid lg:grid-cols-12 lg:gap-4 lg:p-4">
        {/* Left: Search & K-Menu */}
        <section
          className={`${
            mobileTab === 'search' ? 'flex' : 'hidden'
          } h-full min-h-0 flex-col overflow-hidden lg:col-span-3 lg:flex`}
        >
          <SearchSidebar
            query={query}
            onQueryChange={handleQueryChange}
            searchMode={searchMode}
            onSearchModeChange={handleSearchModeChange}
            wK={wK}
            onWeightChange={handleWeightChange}
            kMenu={kMenu}
            onKMenuChange={handleKMenuChange}
            options={kOptions}
            selectedPack={selectedPack}
            onPackChange={handlePackChange}
            results={results}
            selectedEffectId={selectedInstance?.effectId || null}
            compareId={compareId}
            loading={searchLoading}
            onSearch={() => runSearchNow(query, wK, kMenu, selectedPack)}
            onSuggestK={handleSuggestK}
            onSelectEffect={handleSelectEffect}
            onSpawnToScene={(item) => void handleSpawnToScene(item)}
            onCompareEffect={handleCompareEffect}
          />
        </section>

        {/* Center: Active Effect Header + UE5 Live Viewport + Playback Controls */}
        <section
          className={`${
            mobileTab === 'scene' ? 'flex' : 'hidden'
          } h-full min-h-0 flex-col gap-3 lg:col-span-6 lg:flex`}
        >
          {/* Active Effect Header Card */}
          <div className="relative flex shrink-0 items-center justify-between gap-3 rounded-[18px] border border-[#e0e0e0] bg-white px-4 py-2.5">
            <div className="min-w-0">
              <div className="truncate text-[14px] font-semibold tracking-tight text-[#1d1d1f]">
                {selectedDetail?.id || selectedInstance?.label || 'Chưa chọn hiệu ứng'}
              </div>
              <div className="v1-tabular truncate text-[11px] text-[#7a7a7a]">
                {selectedDetail
                  ? `${selectedDetail.emitters.length} emitters · Đỉnh ${peakA.peakCount} hạt · ${peakA.peakSpeed.toFixed(1)} m/s`
                  : 'Chọn từ thư viện hoặc kéo thả VFX vào sân khấu 3D'}
              </div>
            </div>

            <div className="relative shrink-0">
              <button
                type="button"
                onClick={() => setShowHelpPopover((h) => !h)}
                className="v1-btn flex items-center gap-1 rounded-full bg-[#f5f5f7] px-3 py-1 text-[11px] font-medium text-[#1d1d1f] hover:bg-[#e8e8ed]"
              >
                <HelpCircle className="h-3.5 w-3.5 text-[#0066cc]" />
                <span>Thao tác 3D</span>
              </button>

              {showHelpPopover && (
                <div className="absolute right-0 top-9 z-40 w-64 rounded-[14px] border border-[#e0e0e0] bg-white p-3 text-[11px] text-[#525252] shadow-xl">
                  <div className="mb-1.5 font-semibold text-[#1d1d1f]">Điều khiển góc nhìn 3D</div>
                  <ul className="space-y-1">
                    <li>• Kéo chuột trái: Xoay quanh hiệu ứng</li>
                    <li>• Chuột phải / Shift + kéo: Di chuyển ngang</li>
                    <li>• Cuộn chuột: Thu phóng camera</li>
                    <li>• Kéo thẻ từ cột trái thả vào khung: Spawn trực tiếp</li>
                  </ul>
                </div>
              )}
            </div>
          </div>

          <div className="min-h-0 flex-1">
            <Ue5LiveViewport
              videoRef={videoRef}
              streamStatus={streamStatus}
              resolution={streamResolution}
              theme={theme}
              gizmoMode={gizmoMode}
              autoOrbit={autoOrbit}
              showKOverlay={showKOverlay}
              loading={sceneLoading || compareLoading || ue5Preloading}
              selectedDetail={selectedDetail}
              compareId={compareId}
              currentStep={currentStep}
              frameCount={maxFrameCount}
              currentTime={currentTime}
              onGizmoModeChange={setGizmoMode}
              onCameraPresetSelect={(preset: CameraPreset) =>
                sendUe5Command({ action: 'cameraPreset', preset })
              }
              onToggleAutoOrbit={() => setAutoOrbit((o) => !o)}
              onSendCommand={sendUe5Command}
              onReconnect={reconnectUe5Stream}
              onDropEffectOnFloor={(eid, pos) => void handleDropEffectOnFloor(eid, pos)}
            />
          </div>

          {compareId && selectedDetail && compareBundle?.detail && (
            <div className="grid grid-cols-2 gap-3 rounded-[14px] border border-[#0066cc]/30 bg-white px-3.5 py-2 text-[11px]">
              <div className="truncate">
                <span className="font-semibold text-[#0066cc]">{selectedDetail.id}</span>
                <span className="v1-tabular ml-2 text-[#7a7a7a]">
                  {selectedDetail.emitters.length} emitters · {peakA.peakCount} hạt · {peakA.peakSpeed.toFixed(1)} m/s
                </span>
              </div>
              <div className="truncate">
                <span className="font-semibold text-amber-600">{compareBundle.detail.id}</span>
                <span className="v1-tabular ml-2 text-[#7a7a7a]">
                  {compareBundle.detail.emitters.length} emitters · {peakB.peakCount} hạt · {peakB.peakSpeed.toFixed(1)} m/s
                </span>
              </div>
            </div>
          )}

          <PlaybackControlsBar
            isPlaying={isPlaying}
            onTogglePlay={() => {
              setUe5Preloading(false);
              setIsPlaying((p) => !p);
            }}
            onRestart={handleRestart}
            currentTime={currentTime}
            duration={maxSceneDuration}
            currentStep={currentStep}
            frameCount={maxFrameCount}
            onScrubStep={handleScrubStep}
            speed={speed}
            onSpeedChange={setSpeed}
            showGrid={showGrid}
            onToggleGrid={() => setShowGrid((g) => !g)}
            showHitbox={showHitbox}
            onToggleHitbox={() => setShowHitbox((h) => !h)}
            showRefractionProp={showRefractionProp}
            onToggleRefractionProp={() => setShowRefractionProp((r) => !r)}
            showKOverlay={showKOverlay}
            onToggleKOverlay={() => setShowKOverlay((k) => !k)}
            theme={theme}
            onCycleTheme={handleCycleTheme}
            onResetCamera={() => sendUe5Command({ action: 'cameraPreset', preset: 'reset' })}
            compareId={compareId}
            onClearCompare={() => setCompareId(null)}
          />
        </section>

        {/* Right: 3-Tab Studio Inspector (Tham chiếu | Phân tích K | Scene) */}
        <section
          className={`${
            mobileTab === 'reference' ? 'flex' : 'hidden'
          } h-full min-h-0 flex-col overflow-hidden lg:col-span-3 lg:flex`}
        >
          <ReferencePreviewPanel
            activeTab={rightTab}
            onTabChange={setRightTab}
            instances={instances}
            selectedInstance={selectedInstance}
            detail={selectedDetail}
            currentStep={currentStep}
            selectedView={selectedView}
            onSelectView={setSelectedView}
            canUndo={canUndo}
            canRedo={canRedo}
            onSelectInstance={setSelectedInstanceId}
            onFocusInstance={(id) =>
              sendUe5Command({ action: 'cameraPreset', focusInstanceId: id })
            }
            onDuplicateInstance={duplicateInstance}
            onRemoveInstance={removeInstance}
            onUpdateInstance={updateInstance}
            onUpdateUserParam={handleUpdateUserParam}
            onResetUserParams={(id) => void handleResetUserParams(id)}
            onBeginDragCheckpoint={beginDragCheckpoint}
            onEndDragCheckpoint={endDragCheckpoint}
            onUndo={undo}
            onRedo={redo}
            onClearScene={clearScene}
            onExportJson={handleExportJson}
            onImportJsonFile={(file) => void handleImportJsonFile(file)}
            importError={importError}
          />
        </section>
      </main>

      {/* Mobile Bottom Navigation */}
      <nav className="grid shrink-0 grid-cols-3 border-t border-[#e0e0e0] bg-white lg:hidden">
        <button
          type="button"
          onClick={() => setMobileTab('search')}
          className={`flex flex-col items-center py-2 text-[11px] font-medium ${
            mobileTab === 'search' ? 'text-[#0066cc]' : 'text-[#7a7a7a]'
          }`}
        >
          <Search className="mb-0.5 h-4 w-4" />
          Tìm kiếm
        </button>
        <button
          type="button"
          onClick={() => setMobileTab('scene')}
          className={`flex flex-col items-center py-2 text-[11px] font-medium ${
            mobileTab === 'scene' ? 'text-[#0066cc]' : 'text-[#7a7a7a]'
          }`}
        >
          <Box className="mb-0.5 h-4 w-4" />
          3D Scene
        </button>
        <button
          type="button"
          onClick={() => setMobileTab('reference')}
          className={`flex flex-col items-center py-2 text-[11px] font-medium ${
            mobileTab === 'reference' ? 'text-[#0066cc]' : 'text-[#7a7a7a]'
          }`}
        >
          <Eye className="mb-0.5 h-4 w-4" />
          Kiểm tra
        </button>
      </nav>
    </div>
  );
}
