import {
  useRef,
  useState,
  type DragEvent,
  type PointerEvent,
  type RefObject,
  type WheelEvent,
} from 'react';
import {
  Camera,
  Loader2,
  Maximize2,
  Move,
  Orbit,
  RefreshCw,
  RotateCw,
  Video,
  WifiOff,
} from 'lucide-react';
import type { PixelStreamStatus } from '../hooks/usePixelStreaming';
import type { CameraPreset, EffectDetail, GizmoMode, SceneTheme } from '../types/vfx';

interface Ue5LiveViewportProps {
  videoRef: RefObject<HTMLVideoElement>;
  streamStatus: PixelStreamStatus;
  resolution: { w: number; h: number };
  theme: SceneTheme;
  gizmoMode: GizmoMode;
  autoOrbit: boolean;
  showKOverlay: boolean;
  loading: boolean;
  selectedDetail: EffectDetail | null;
  compareId: string | null;
  currentStep?: number;
  frameCount?: number;
  currentTime?: number;
  onGizmoModeChange: (mode: GizmoMode) => void;
  onCameraPresetSelect: (preset: CameraPreset) => void;
  onToggleAutoOrbit: () => void;
  onSendCommand: (cmd: Record<string, unknown>) => void;
  onReconnect: () => void;
  onDropEffectOnFloor?: (effectId: string, pos: [number, number, number]) => void;
}

const PRESET_LABELS: Array<{ id: CameraPreset; label: string }> = [
  { id: 'persp', label: 'Persp' },
  { id: 'front', label: 'Front' },
  { id: 'top', label: 'Top' },
  { id: 'side', label: 'Side' },
];

export function Ue5LiveViewport({
  videoRef,
  streamStatus,
  resolution,
  theme,
  gizmoMode,
  autoOrbit,
  showKOverlay,
  loading,
  selectedDetail,
  compareId,
  currentStep = 0,
  frameCount = 40,
  currentTime = 0,
  onGizmoModeChange,
  onCameraPresetSelect,
  onToggleAutoOrbit,
  onSendCommand,
  onReconnect,
  onDropEffectOnFloor,
}: Ue5LiveViewportProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [isDragOver, setIsDragOver] = useState(false);
  const [transformOpen, setTransformOpen] = useState(false);

  const dragRef = useRef<{
    active: boolean;
    pointerId: number;
    mode: 'gizmo' | 'orbit' | 'pan';
    lastX: number;
    lastY: number;
  }>({ active: false, pointerId: -1, mode: 'orbit', lastX: 0, lastY: 0 });

  const computeUvAspect = (clientX: number, clientY: number) => {
    const el = videoRef.current || containerRef.current;
    if (!el) return { u: 0.5, v: 0.5, aspect: 16 / 9 };
    const rect = el.getBoundingClientRect();
    const w = Math.max(1, rect.width);
    const h = Math.max(1, rect.height);
    const u = Math.min(1, Math.max(0, (clientX - rect.left) / w));
    const v = Math.min(1, Math.max(0, (clientY - rect.top) / h));
    return { u, v, aspect: w / h };
  };

  const handlePointerDown = (e: PointerEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest('[data-hud-control="true"]')) return;
    e.currentTarget.setPointerCapture(e.pointerId);

    const isPan = e.button === 1 || e.button === 2 || e.shiftKey;
    const useGizmo = !isPan && e.button === 0 && gizmoMode !== 'off';
    const mode: 'gizmo' | 'orbit' | 'pan' = isPan ? 'pan' : useGizmo ? 'gizmo' : 'orbit';

    dragRef.current = {
      active: true,
      pointerId: e.pointerId,
      mode,
      lastX: e.clientX,
      lastY: e.clientY,
    };

    if (mode === 'gizmo') {
      const { u, v, aspect } = computeUvAspect(e.clientX, e.clientY);
      onSendCommand({ action: 'gizmoPointer', phase: 'down', u, v, aspect });
    }
  };

  const handlePointerMove = (e: PointerEvent<HTMLDivElement>) => {
    const d = dragRef.current;
    if (!d.active || d.pointerId !== e.pointerId) return;

    const dx = e.clientX - d.lastX;
    const dy = e.clientY - d.lastY;
    d.lastX = e.clientX;
    d.lastY = e.clientY;
    if (dx === 0 && dy === 0) return;

    if (d.mode === 'gizmo') {
      const { u, v, aspect } = computeUvAspect(e.clientX, e.clientY);
      onSendCommand({ action: 'gizmoPointer', phase: 'move', u, v, aspect, dx, dy });
    } else if (d.mode === 'pan') {
      onSendCommand({ action: 'orbitDrag', mode: 'pan', dx, dy });
    } else {
      onSendCommand({ action: 'orbitDrag', mode: 'orbit', dx, dy });
    }
  };

  const handlePointerUp = (e: PointerEvent<HTMLDivElement>) => {
    const d = dragRef.current;
    if (!d.active || d.pointerId !== e.pointerId) return;
    if (d.mode === 'gizmo') {
      const { u, v, aspect } = computeUvAspect(e.clientX, e.clientY);
      onSendCommand({ action: 'gizmoPointer', phase: 'up', u, v, aspect });
    }
    d.active = false;
    try {
      e.currentTarget.releasePointerCapture(e.pointerId);
    } catch {
      // ignore
    }
  };

  const handleWheel = (e: WheelEvent<HTMLDivElement>) => {
    onSendCommand({
      action: 'orbitDrag',
      mode: 'zoom',
      wheel: e.deltaY > 0 ? 1 : -1,
    });
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragOver(false);
    const effectId =
      e.dataTransfer.getData('application/x-vfx-effect-id') ||
      e.dataTransfer.getData('text/vfx-effect-id') ||
      e.dataTransfer.getData('text/plain');
    if (!effectId || !onDropEffectOnFloor) return;
    const { u, v } = computeUvAspect(e.clientX, e.clientY);
    // Approximate floor offset centered around camera look-at in Web meters
    const x = Number(((u - 0.5) * 4.0).toFixed(2));
    const z = Number(((v - 0.5) * 3.0).toFixed(2));
    onDropEffectOnFloor(effectId.trim(), [x, 0, z]);
  };

  const bgClass =
    theme === 'light'
      ? 'bg-[#b8c2cc]'
      : theme === 'slate'
      ? 'bg-slate-800'
      : 'bg-[#000000]';

  const maxStep = Math.max(0, frameCount - 1);
  const statusBadge =
    streamStatus === 'connected'
      ? {
          color: 'bg-black/75 text-white',
          dot: 'bg-emerald-400',
          text:
            resolution.w > 0
              ? `UE5 Live · ${resolution.w}×${resolution.h}`
              : 'UE5 Live',
        }
      : streamStatus === 'waiting-ue5'
      ? {
          color: 'bg-black/75 text-amber-200',
          dot: 'bg-amber-400 animate-pulse',
          text: 'Chờ UE5 PixelStreaming2...',
        }
      : streamStatus === 'connecting'
      ? {
          color: 'bg-black/75 text-sky-200',
          dot: 'bg-sky-400',
          text: 'Đang kết nối WebRTC...',
        }
      : {
          color: 'bg-black/80 text-rose-200',
          dot: 'bg-rose-400',
          text: 'Mất kết nối UE5 Live',
        };

  return (
    <div
      className={`flex h-full min-h-[280px] w-full flex-col overflow-hidden rounded-[18px] border bg-[#ffffff] select-none ${
        isDragOver ? 'border-[#0071e3] ring-2 ring-[#0071e3]/30' : 'border-[#e0e0e0]'
      }`}
    >
      {/* Top 44px Camera & Transform Disclosure Toolbar */}
      <div className="flex h-[44px] shrink-0 items-center justify-between gap-2 border-b border-[#e0e0e0] bg-[#fafafc] px-[12px]">
        <div className="flex flex-wrap items-center gap-[4px]">
          <span className="mr-[4px] hidden items-center gap-[4px] text-[12px] text-[#7a7a7a] sm:flex">
            <Camera className="h-3.5 w-3.5" />
            <span>Góc nhìn</span>
          </span>
          {PRESET_LABELS.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => onCameraPresetSelect(p.id)}
              className="v1-btn h-[30px] rounded-full px-[10px] text-[12px] font-normal text-[#333333] transition hover:bg-[#e8e8ed]"
            >
              {p.label}
            </button>
          ))}
          <div className="mx-[2px] h-[16px] w-[1px] bg-[#e0e0e0]" />
          <button
            type="button"
            onClick={onToggleAutoOrbit}
            title="Bật/tắt tự xoay camera"
            className={`v1-btn flex h-[30px] items-center gap-[4px] rounded-full px-[10px] text-[12px] transition ${
              autoOrbit ? 'bg-[#0066cc] text-white' : 'text-[#333333] hover:bg-[#e8e8ed]'
            }`}
          >
            <Orbit className="h-3.5 w-3.5" />
            <span>Tự xoay</span>
          </button>
        </div>

        {/* Gizmo Disclosure ("Biến đổi") */}
        <div className="flex items-center gap-[6px]">
          {(transformOpen || gizmoMode !== 'off') && (
            <div className="flex items-center gap-[4px]">
              {(
                [
                  { id: 'translate', label: 'W · Vị trí', title: 'Move Gizmo (W)', icon: Move },
                  { id: 'rotate', label: 'E · Xoay', title: 'Rotate Gizmo (E)', icon: RotateCw },
                  { id: 'scale', label: 'R · Tỷ lệ', title: 'Scale Gizmo (R)', icon: Maximize2 },
                ] as const
              ).map((g) => {
                const Icon = g.icon;
                const active = gizmoMode === g.id;
                return (
                  <button
                    key={g.id}
                    type="button"
                    title={g.title}
                    onClick={() => onGizmoModeChange(active ? 'off' : g.id)}
                    className={`v1-btn flex h-[30px] items-center gap-1 rounded-[8px] border px-[8px] text-[11px] font-medium transition ${
                      active
                        ? 'border-[#0066cc] bg-[#0066cc] text-white'
                        : 'border-[#e0e0e0] bg-[#ffffff] text-[#333333] hover:bg-[#f5f5f7]'
                    }`}
                  >
                    <Icon className="h-3 w-3" />
                    <span className="hidden sm:inline">{g.label}</span>
                    <span className="sm:hidden">{g.label[0]}</span>
                  </button>
                );
              })}
            </div>
          )}
          <button
            type="button"
            onClick={() => setTransformOpen((v) => !v)}
            className={`v1-btn flex h-[30px] items-center gap-[5px] rounded-[8px] border px-[10px] text-[12px] font-semibold transition ${
              transformOpen || gizmoMode !== 'off'
                ? 'border-[#0066cc] bg-[#0066cc]/10 text-[#0066cc]'
                : 'border-[#e0e0e0] bg-[#ffffff] text-[#0066cc] hover:bg-[#f5f5f7]'
            }`}
          >
            <Move className="h-3.5 w-3.5" />
            <span>Biến đổi</span>
          </button>
        </div>
      </div>

      {/* Live UE5 Video Area */}
      <div
        ref={containerRef}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={handlePointerUp}
        onWheel={handleWheel}
        onContextMenu={(e) => e.preventDefault()}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragOver(true);
        }}
        onDragLeave={() => setIsDragOver(false)}
        onDrop={handleDrop}
        className={`relative min-h-0 flex-1 w-full overflow-hidden ${bgClass}`}
      >
        <video
          ref={videoRef}
          id="ue5-live-video"
          autoPlay
          playsInline
          muted
          className="pointer-events-none h-full w-full object-contain"
        />

        {/* Connecting / Disconnected Overlay */}
        {streamStatus !== 'connected' && (
          <div
            data-hud-control="true"
            className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-black/75 p-4 text-center backdrop-blur-sm"
          >
            {streamStatus === 'disconnected' ? (
              <WifiOff className="h-9 w-9 text-rose-400" />
            ) : (
              <Loader2 className="h-9 w-9 animate-spin text-[#2997ff]" />
            )}
            <div>
              <p className="text-sm font-semibold text-white">{statusBadge.text}</p>
              <p className="mt-1 text-xs text-slate-300">
                UE 5.8.4 Headless PixelStreaming2 (:8089 WebRTC / :8009 Control)
              </p>
            </div>
            <button
              type="button"
              onClick={onReconnect}
              className="v1-btn flex items-center gap-1.5 rounded-full bg-[#0066cc] px-4 py-1.5 text-xs font-semibold text-white hover:bg-[#0071e3]"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              <span>Kết nối lại WebRTC</span>
            </button>
          </div>
        )}

        {/* Loading / Preloading Niagara Asset Pill */}
        {loading && streamStatus === 'connected' && (
          <div className="pointer-events-none absolute left-1/2 top-12 -translate-x-1/2 rounded-full border border-white/15 bg-black/80 px-3 py-1 text-[11px] font-medium text-white backdrop-blur">
            Đang tải Niagara System trong UE5...
          </div>
        )}

        {/* Top-Left Frame/Time & Status Signature Chip */}
        <div
          data-hud-control="true"
          className="pointer-events-none absolute left-[14px] top-[12px] flex flex-wrap items-center gap-2"
        >
          <div
            className={`v1-tabular flex items-center gap-[8px] rounded-full px-[12px] py-[5px] text-[12px] backdrop-blur ${statusBadge.color}`}
          >
            <span className={`h-[6px] w-[6px] rounded-full ${statusBadge.dot}`} />
            <Video className="h-3 w-3" />
            <span>{statusBadge.text}</span>
            <span className="text-white/40">·</span>
            <span className="font-semibold">
              F{currentStep}/{maxStep} · {currentTime.toFixed(2)}s
            </span>
          </div>

          {compareId && (
            <div className="rounded-full bg-black/80 px-[10px] py-[4px] text-[12px] font-medium text-amber-200 backdrop-blur">
              Đối chiếu: {selectedDetail?.id || 'A'} vs {compareId}
            </div>
          )}
        </div>

        {/* Optional K-Overlay Diagnostic Pill */}
        {showKOverlay && selectedDetail && (
          <div className="pointer-events-none absolute bottom-[12px] left-[14px] max-w-sm rounded-[11px] border border-[#2997ff]/50 bg-black/80 px-3 py-1.5 text-[11px] text-white backdrop-blur">
            <div className="font-semibold text-[#2997ff]">
              {selectedDetail.id} · {selectedDetail.emitters.length} emitters ·{' '}
              {selectedDetail.simulationDuration?.toFixed(2)}s
            </div>
            <div className="mt-0.5 truncate text-slate-300">{selectedDetail.summary}</div>
          </div>
        )}
      </div>
    </div>
  );
}
