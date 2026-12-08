import { useState } from 'react';
import { Focus, Pause, Play, RotateCcw, Sliders, X } from 'lucide-react';
import type { SceneTheme } from '../types/vfx';

interface PlaybackControlsBarProps {
  isPlaying: boolean;
  onTogglePlay: () => void;
  onRestart: () => void;
  currentTime: number;
  duration: number;
  currentStep: number;
  frameCount: number;
  onScrubStep: (step: number) => void;
  speed: number;
  onSpeedChange: (speed: number) => void;
  showGrid: boolean;
  onToggleGrid: () => void;
  showHitbox: boolean;
  onToggleHitbox: () => void;
  showRefractionProp: boolean;
  onToggleRefractionProp: () => void;
  showKOverlay: boolean;
  onToggleKOverlay: () => void;
  theme: SceneTheme;
  onCycleTheme: () => void;
  onResetCamera: () => void;
  compareId: string | null;
  onClearCompare: () => void;
}

const THEME_LABEL: Record<SceneTheme, string> = {
  dark: 'Nền Tối',
  slate: 'Nền Xám',
  light: 'Nền Sáng',
};

export function PlaybackControlsBar({
  isPlaying,
  onTogglePlay,
  onRestart,
  currentTime,
  duration,
  currentStep,
  frameCount,
  onScrubStep,
  speed,
  onSpeedChange,
  showGrid,
  onToggleGrid,
  showHitbox,
  onToggleHitbox,
  showRefractionProp,
  onToggleRefractionProp,
  showKOverlay,
  onToggleKOverlay,
  theme,
  onCycleTheme,
  onResetCamera,
  compareId,
  onClearCompare,
}: PlaybackControlsBarProps) {
  const [diagOpen, setDiagOpen] = useState(false);
  const maxStep = Math.max(0, frameCount - 1);

  return (
    <div className="relative flex shrink-0 flex-col justify-between gap-[10px] rounded-[18px] border border-[#e0e0e0] bg-[#ffffff] px-[17px] py-[12px]">
      {/* Row 1: Play/Pause + Restart + Scrubber + Frame/Time */}
      <div className="flex items-center gap-[10px]">
        <button
          type="button"
          onClick={onTogglePlay}
          className="v1-btn flex h-[40px] shrink-0 items-center gap-[8px] rounded-full bg-[#0066cc] px-[16px] text-[13px] font-medium text-white transition hover:bg-[#0071e3]"
        >
          {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
          <span>{isPlaying ? 'Tạm dừng' : 'Phát'}</span>
        </button>

        <button
          type="button"
          onClick={onRestart}
          title="Phát lại từ đầu"
          className="v1-btn flex h-[40px] shrink-0 items-center gap-[6px] rounded-[8px] border border-[#e0e0e0] bg-[#fafafc] px-[12px] text-[13px] text-[#333333] hover:bg-[#f0f0f0]"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Từ đầu</span>
        </button>

        <div className="flex min-w-0 flex-1 items-center gap-[10px] px-[4px]">
          <input
            aria-label="Thanh thời gian frame"
            type="range"
            min={0}
            max={maxStep}
            value={Math.min(maxStep, currentStep)}
            onChange={(e) => onScrubStep(Number(e.target.value))}
            className="v1-range w-full"
          />
          <span className="v1-tabular shrink-0 text-[12px] font-semibold text-[#1d1d1f]">
            F{currentStep}/{maxStep} · {currentTime.toFixed(2)}s / {duration.toFixed(1)}s
          </span>
        </div>
      </div>

      {/* Row 2: Speed + Reset Cam + Diagnostics Disclosure */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#f0f0f0] pt-[10px]">
        <div className="flex items-center gap-[8px]">
          <span className="text-[12px] text-[#7a7a7a]">Tốc độ phát</span>
          <input
            aria-label="Tốc độ phát"
            type="range"
            min={0.1}
            max={3}
            step={0.05}
            value={speed}
            onChange={(e) => onSpeedChange(Number(e.target.value))}
            className="v1-range w-[96px]"
          />
          <span className="v1-tabular w-[42px] text-[12px] font-semibold text-[#1d1d1f]">
            {speed.toFixed(2)}×
          </span>
          <button
            type="button"
            onClick={() => onSpeedChange(1)}
            className="v1-btn rounded-[6px] border border-[#e0e0e0] bg-[#fafafc] px-[8px] py-[2px] text-[11px] text-[#333333] hover:bg-[#f0f0f0]"
          >
            1×
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-[8px]">
          {compareId && (
            <button
              type="button"
              onClick={onClearCompare}
              className="v1-btn flex h-[32px] items-center gap-1 rounded-[8px] border border-amber-500/50 bg-amber-50 px-[10px] text-[12px] font-medium text-amber-800 hover:bg-amber-100"
            >
              <X className="h-3.5 w-3.5" />
              <span>Tắt So sánh</span>
            </button>
          )}

          <button
            type="button"
            onClick={onResetCamera}
            className="v1-btn flex h-[32px] items-center gap-[6px] rounded-[8px] border border-[#e0e0e0] bg-[#fafafc] px-[10px] text-[12px] text-[#333333] hover:bg-[#f0f0f0]"
          >
            <Focus className="h-3.5 w-3.5 text-[#7a7a7a]" />
            <span>Đặt lại góc nhìn</span>
          </button>

          <button
            type="button"
            onClick={() => setDiagOpen((o) => !o)}
            className={`v1-btn flex h-[32px] items-center gap-[6px] rounded-[8px] border px-[10px] text-[12px] font-semibold transition ${
              diagOpen || showHitbox || showRefractionProp || showKOverlay
                ? 'border-[#0066cc] bg-[#0066cc]/10 text-[#0066cc]'
                : 'border-[#e0e0e0] bg-[#ffffff] text-[#0066cc] hover:bg-[#f5f5f7]'
            }`}
          >
            <Sliders className="h-3.5 w-3.5" />
            <span>Chẩn đoán &amp; Nền</span>
          </button>
        </div>
      </div>

      {/* Diagnostics Popover */}
      {diagOpen && (
        <div className="absolute bottom-[54px] right-[17px] z-40 w-[280px] rounded-[11px] border border-[#e0e0e0] bg-[#ffffff] p-[16px] text-[13px] text-[#1d1d1f] shadow-lg">
          <div className="mb-[10px] flex items-center justify-between border-b border-[#f0f0f0] pb-[6px]">
            <span className="font-semibold">Lớp phủ chẩn đoán 3D</span>
            <button
              type="button"
              onClick={() => setDiagOpen(false)}
              className="rounded p-1 text-[#7a7a7a] hover:bg-[#f5f5f7] hover:text-[#1d1d1f]"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
          <div className="space-y-[8px]">
            <label className="flex cursor-pointer items-center justify-between py-[2px]">
              <span>Hộp bao &amp; Vector K (K-Overlay)</span>
              <input
                type="checkbox"
                checked={showKOverlay}
                onChange={onToggleKOverlay}
                className="h-[16px] w-[16px] accent-[#0066cc]"
              />
            </label>
            <label className="flex cursor-pointer items-center justify-between py-[2px]">
              <span>Lưới mặt sàn (Grid 1m)</span>
              <input
                type="checkbox"
                checked={showGrid}
                onChange={onToggleGrid}
                className="h-[16px] w-[16px] accent-[#0066cc]"
              />
            </label>
            <label className="flex cursor-pointer items-center justify-between py-[2px]">
              <span>Viền từng hạt (Hitbox)</span>
              <input
                type="checkbox"
                checked={showHitbox}
                onChange={onToggleHitbox}
                className="h-[16px] w-[16px] accent-[#0066cc]"
              />
            </label>
            <label className="flex cursor-pointer items-center justify-between py-[2px]">
              <span>Vật thể khúc xạ (Vật thử)</span>
              <input
                type="checkbox"
                checked={showRefractionProp}
                onChange={onToggleRefractionProp}
                className="h-[16px] w-[16px] accent-[#0066cc]"
              />
            </label>
            <div className="flex items-center justify-between border-t border-[#f0f0f0] pt-[8px]">
              <span className="text-[#7a7a7a]">Nền 3D View</span>
              <button
                type="button"
                onClick={onCycleTheme}
                className="rounded-[8px] border border-[#e0e0e0] bg-[#fafafc] px-[10px] py-[4px] text-[12px] font-medium text-[#0066cc] hover:bg-[#f0f0f0]"
              >
                {THEME_LABEL[theme]}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
