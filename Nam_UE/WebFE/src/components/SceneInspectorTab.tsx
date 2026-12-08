import { useRef } from 'react';
import {
  Copy,
  Crosshair,
  Download,
  Eye,
  EyeOff,
  Layers,
  Redo2,
  RotateCcw,
  Sliders,
  Trash2,
  Undo2,
  Upload,
} from 'lucide-react';
import type {
  EffectDetail,
  NiagaraParamType,
  NiagaraUserParam,
  SceneVfxInstance,
} from '../types/vfx';

interface SceneInspectorTabProps {
  instances: SceneVfxInstance[];
  selectedInstance: SceneVfxInstance | null;
  selectedDetail: EffectDetail | null;
  canUndo: boolean;
  canRedo: boolean;
  onSelectInstance: (instanceId: string) => void;
  onFocusInstance: (instanceId: string) => void;
  onDuplicateInstance: (instanceId: string) => void;
  onRemoveInstance: (instanceId: string) => void;
  onUpdateInstance: (instanceId: string, patch: Partial<SceneVfxInstance>, recordHistory?: boolean) => void;
  onUpdateUserParam?: (
    instanceId: string,
    name: string,
    type: NiagaraParamType,
    value: number | boolean | number[]
  ) => void;
  onResetUserParams?: (instanceId: string) => void;
  onBeginDragCheckpoint: () => void;
  onEndDragCheckpoint: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onClearScene: () => void;
  onExportJson: () => void;
  onImportJsonFile: (file: File) => void;
  importError: string | null;
}

const AXES = ['X', 'Y', 'Z'] as const;

function Vec3EditorRow({
  idPrefix,
  label,
  values,
  step,
  onChange,
}: {
  idPrefix: string;
  label: string;
  values: [number, number, number];
  step: number;
  onChange: (next: [number, number, number]) => void;
}) {
  return (
    <div>
      <div className="mb-1 text-[10px] font-medium text-[#7a7a7a]">{label}</div>
      <div className="grid grid-cols-3 gap-1.5">
        {AXES.map((axis, idx) => {
          const inputId = `${idPrefix}-${axis}`;
          return (
            <label
              key={axis}
              htmlFor={inputId}
              className="flex items-center gap-1 rounded-[8px] border border-[#d6d6dc] bg-white px-2 py-1 text-[11px]"
            >
              <span
                className={`font-bold ${
                  idx === 0 ? 'text-rose-600' : idx === 1 ? 'text-emerald-600' : 'text-[#0066cc]'
                }`}
              >
                {axis}
              </span>
              <input
                id={inputId}
                name={inputId}
                type="number"
                step={step}
                value={Number(values[idx].toFixed(2))}
                onChange={(e) => {
                  const num = parseFloat(e.target.value);
                  if (!Number.isFinite(num)) return;
                  const copy: [number, number, number] = [...values];
                  copy[idx] = num;
                  onChange(copy);
                }}
                className="v1-tabular w-full bg-transparent text-[11px] font-medium text-[#1d1d1f] focus:outline-none"
              />
            </label>
          );
        })}
      </div>
    </div>
  );
}

function linearToHexColor(rgba: number[]): string {
  const ch = (v: number) => {
    const srgb = Math.pow(Math.min(1, Math.max(0, v || 0)), 1 / 2.2);
    return Math.round(srgb * 255)
      .toString(16)
      .padStart(2, '0');
  };
  return `#${ch(rgba[0] ?? 1)}${ch(rgba[1] ?? 1)}${ch(rgba[2] ?? 1)}`;
}

function hexToLinearColor(hex: string, alpha = 1): [number, number, number, number] {
  const clean = hex.replace('#', '');
  if (clean.length !== 6) return [1, 1, 1, alpha];
  const srgb = (offset: number) => parseInt(clean.slice(offset, offset + 2), 16) / 255;
  const lin = (c: number) => Number(Math.pow(c, 2.2).toFixed(3));
  return [lin(srgb(0)), lin(srgb(2)), lin(srgb(4)), alpha];
}

export function SceneInspectorTab({
  instances,
  selectedInstance,
  selectedDetail,
  canUndo,
  canRedo,
  onSelectInstance,
  onFocusInstance,
  onDuplicateInstance,
  onRemoveInstance,
  onUpdateInstance,
  onUpdateUserParam,
  onResetUserParams,
  onBeginDragCheckpoint,
  onEndDragCheckpoint,
  onUndo,
  onRedo,
  onClearScene,
  onExportJson,
  onImportJsonFile,
  importError,
}: SceneInspectorTabProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const avgScale = selectedInstance
    ? (selectedInstance.scale[0] + selectedInstance.scale[1] + selectedInstance.scale[2]) / 3
    : 1;

  const toggleEmitter = (emitterId: string) => {
    if (!selectedInstance) return;
    const prev = selectedInstance.hiddenEmitterIds || [];
    const exists = prev.includes(emitterId);
    const next = exists ? prev.filter((x) => x !== emitterId) : [...prev, emitterId];
    onUpdateInstance(selectedInstance.instanceId, { hiddenEmitterIds: next }, true);
  };

  return (
    <div className="flex min-w-0 flex-col gap-3 overflow-x-hidden">
      {/* Scene Actions Toolbar: Undo / Redo / Export / Import / Clear */}
      <div className="flex flex-wrap items-center gap-1.5 rounded-[12px] border border-[#e0e0e0] bg-[#fafafc] p-1.5">
        <button
          type="button"
          onClick={onUndo}
          disabled={!canUndo}
          title="Hoàn tác (Ctrl+Z)"
          className="v1-btn flex shrink-0 items-center gap-1 rounded-full border border-[#d6d6dc] bg-white px-2.5 py-1 text-[11px] font-medium text-[#1d1d1f] hover:bg-[#f5f5f7] disabled:opacity-40"
        >
          <Undo2 className="h-3 w-3" />
          <span>Hoàn tác</span>
        </button>
        <button
          type="button"
          onClick={onRedo}
          disabled={!canRedo}
          title="Làm lại (Ctrl+Y)"
          className="v1-btn flex shrink-0 items-center gap-1 rounded-full border border-[#d6d6dc] bg-white px-2 py-1 text-[11px] font-medium text-[#1d1d1f] hover:bg-[#f5f5f7] disabled:opacity-40"
        >
          <Redo2 className="h-3 w-3" />
        </button>

        <div className="mx-0.5 h-3.5 w-px shrink-0 bg-[#e0e0e0]" />

        <button
          type="button"
          onClick={onExportJson}
          disabled={instances.length === 0}
          title="Tải xuống Scene JSON"
          className="v1-btn flex shrink-0 items-center gap-1 rounded-full border border-[#d6d6dc] bg-white px-2.5 py-1 text-[11px] font-medium text-[#0066cc] hover:bg-[#f5f5f7] disabled:opacity-40"
        >
          <Download className="h-3 w-3" />
          <span>Xuất</span>
        </button>
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          title="Nạp Scene JSON"
          className="v1-btn flex shrink-0 items-center gap-1 rounded-full border border-[#d6d6dc] bg-white px-2.5 py-1 text-[11px] font-medium text-[#1d1d1f] hover:bg-[#f5f5f7]"
        >
          <Upload className="h-3 w-3" />
          <span>Nhập</span>
        </button>
        <input
          ref={fileInputRef}
          id="scene-import-file"
          name="sceneImportFile"
          type="file"
          accept=".json,application/json"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) onImportJsonFile(file);
            e.target.value = '';
          }}
        />

        <button
          type="button"
          onClick={onClearScene}
          disabled={instances.length === 0}
          title="Xóa toàn bộ Scene"
          className="v1-btn ml-auto shrink-0 rounded-full border border-rose-200 bg-rose-50 px-2.5 py-1 text-[11px] font-medium text-rose-700 hover:bg-rose-100 disabled:opacity-40"
        >
          Xóa hết
        </button>
      </div>

      {importError && (
        <div className="rounded-[12px] border border-rose-200 bg-rose-50 px-3 py-2 text-[11px] text-rose-700">
          {importError}
        </div>
      )}

      {/* Scene VFX Outliner */}
      <div className="rounded-[14px] border border-[#e0e0e0] bg-[#fafafc] p-2.5">
        <div className="mb-2 flex items-center justify-between text-[11px] font-semibold text-[#1d1d1f]">
          <span>Scene Outliner ({instances.length})</span>
          <span className="text-[10px] font-normal text-[#7a7a7a]">Tự động lưu</span>
        </div>

        {instances.length === 0 ? (
          <div className="py-3 text-center text-[11px] text-[#7a7a7a]">
            Chưa có VFX nào. Bấm <strong>Thêm vào scene</strong> ở cột trái để thêm.
          </div>
        ) : (
          <div className="max-h-40 space-y-1.5 overflow-y-auto">
            {instances.map((inst) => {
              const isSel = selectedInstance?.instanceId === inst.instanceId;
              return (
                <div
                  key={inst.instanceId}
                  className={`flex items-center gap-1 rounded-[10px] border px-2.5 py-1.5 text-xs transition ${
                    isSel
                      ? 'border-[#0066cc] bg-white text-[#1d1d1f] ring-1 ring-[#0066cc]'
                      : 'border-[#e8e8ed] bg-white text-[#1d1d1f] hover:border-[#d0d0d6]'
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => onSelectInstance(inst.instanceId)}
                    className="min-w-0 flex-1 truncate text-left font-medium"
                    title={inst.effectId}
                  >
                    {inst.label}
                  </button>

                  <button
                    type="button"
                    onClick={() =>
                      onUpdateInstance(inst.instanceId, { visible: !inst.visible }, true)
                    }
                    title={inst.visible ? 'Ẩn hiệu ứng' : 'Hiện hiệu ứng'}
                    className={`rounded p-1 ${inst.visible ? 'text-[#0066cc]' : 'text-[#a1a1aa]'}`}
                  >
                    {inst.visible ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
                  </button>
                  <button
                    type="button"
                    onClick={() => onFocusInstance(inst.instanceId)}
                    title="Focus Camera tới đối tượng"
                    className="rounded p-1 text-[#7a7a7a] hover:text-[#1d1d1f]"
                  >
                    <Crosshair className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onDuplicateInstance(inst.instanceId)}
                    title="Nhân bản"
                    className="rounded p-1 text-[#7a7a7a] hover:text-[#1d1d1f]"
                  >
                    <Copy className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onRemoveInstance(inst.instanceId)}
                    title="Xóa khỏi Scene"
                    className="rounded p-1 text-rose-600 hover:bg-rose-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Selected Instance Properties */}
      {selectedInstance && (
        <div className="space-y-3 rounded-[14px] border border-[#e0e0e0] bg-[#fafafc] p-3">
          <div className="flex items-center justify-between gap-2 border-b border-[#e8e8ed] pb-2.5">
            <div className="min-w-0">
              <div className="truncate text-[13px] font-semibold text-[#1d1d1f]">{selectedInstance.label}</div>
              <div className="truncate text-[11px] text-[#7a7a7a]">{selectedInstance.effectId}</div>
            </div>
            <button
              type="button"
              onClick={() =>
                onUpdateInstance(
                  selectedInstance.instanceId,
                  {
                    position: [0, 0, 0],
                    rotationDeg: [0, 0, 0],
                    scale: [1, 1, 1],
                    tintColor: '#ffffff',
                    emissiveBoost: 1.0,
                    speed: 1.0,
                    delaySeconds: 0.0,
                  },
                  true
                )
              }
              title="Reset toàn bộ thông số đối tượng"
              className="v1-btn flex items-center gap-1 rounded-full border border-[#d6d6dc] bg-white px-2.5 py-1 text-[11px] font-medium text-[#1d1d1f] hover:bg-[#f5f5f7]"
            >
              <RotateCcw className="h-3 w-3" />
              <span>Đặt lại</span>
            </button>
          </div>

          {/* Transform Controls */}
          <div className="space-y-2.5">
            <Vec3EditorRow
              idPrefix="inst-loc"
              label="Vị trí (m)"
              values={selectedInstance.position}
              step={0.1}
              onChange={(pos) =>
                onUpdateInstance(selectedInstance.instanceId, { position: pos }, true)
              }
            />
            <Vec3EditorRow
              idPrefix="inst-rot"
              label="Góc xoay (độ)"
              values={selectedInstance.rotationDeg}
              step={5}
              onChange={(rot) =>
                onUpdateInstance(selectedInstance.instanceId, { rotationDeg: rot }, true)
              }
            />

            <div>
              <div className="mb-1 flex items-center justify-between text-[11px] text-[#7a7a7a]">
                <label htmlFor="inst-uniform-scale">Kích thước đồng nhất</label>
                <span className="v1-tabular font-semibold text-[#0066cc]">{avgScale.toFixed(2)}×</span>
              </div>
              <input
                id="inst-uniform-scale"
                name="instUniformScale"
                type="range"
                min={0.1}
                max={4.0}
                step={0.05}
                value={Math.min(4.0, Math.max(0.1, avgScale))}
                onPointerDown={onBeginDragCheckpoint}
                onPointerUp={onEndDragCheckpoint}
                onChange={(e) => {
                  const s = parseFloat(e.target.value);
                  onUpdateInstance(selectedInstance.instanceId, { scale: [s, s, s] }, false);
                }}
                className="v1-range"
              />
            </div>
          </div>

          {/* Look & Timing Overrides */}
          <div className="space-y-2.5 border-t border-[#e8e8ed] pt-2.5">
            <div className="flex items-center justify-between gap-2">
              <label htmlFor="inst-tint-color" className="text-[11px] font-medium text-[#1d1d1f]">
                Màu phủ (Tint)
              </label>
              <div className="flex items-center gap-1.5">
                <input
                  id="inst-tint-color"
                  name="instTintColor"
                  type="color"
                  value={selectedInstance.tintColor}
                  onFocus={onBeginDragCheckpoint}
                  onBlur={onEndDragCheckpoint}
                  onChange={(e) =>
                    onUpdateInstance(
                      selectedInstance.instanceId,
                      { tintColor: e.target.value },
                      false
                    )
                  }
                  className="h-6 w-10 cursor-pointer rounded-[6px] border border-[#d6d6dc] bg-white p-0.5"
                />
                <button
                  type="button"
                  onClick={() =>
                    onUpdateInstance(selectedInstance.instanceId, { tintColor: '#ffffff' }, true)
                  }
                  className="v1-btn rounded-full border border-[#d6d6dc] bg-white px-2 py-0.5 text-[10px] font-medium text-[#1d1d1f] hover:bg-[#f5f5f7]"
                >
                  Gốc
                </button>
              </div>
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between text-[11px] text-[#7a7a7a]">
                <label htmlFor="inst-emissive-boost">Cường độ phát sáng</label>
                <span className="v1-tabular font-semibold text-[#1d1d1f]">
                  {selectedInstance.emissiveBoost.toFixed(2)}×
                </span>
              </div>
              <input
                id="inst-emissive-boost"
                name="instEmissiveBoost"
                type="range"
                min={0.3}
                max={2.5}
                step={0.05}
                value={selectedInstance.emissiveBoost}
                onPointerDown={onBeginDragCheckpoint}
                onPointerUp={onEndDragCheckpoint}
                onChange={(e) =>
                  onUpdateInstance(
                    selectedInstance.instanceId,
                    { emissiveBoost: parseFloat(e.target.value) },
                    false
                  )
                }
                className="v1-range"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between text-[11px] text-[#7a7a7a]">
                <label htmlFor="inst-speed">Tốc độ instance</label>
                <span className="v1-tabular font-semibold text-[#1d1d1f]">
                  {selectedInstance.speed.toFixed(2)}×
                </span>
              </div>
              <input
                id="inst-speed"
                name="instSpeed"
                type="range"
                min={0.1}
                max={3.0}
                step={0.05}
                value={selectedInstance.speed}
                onPointerDown={onBeginDragCheckpoint}
                onPointerUp={onEndDragCheckpoint}
                onChange={(e) =>
                  onUpdateInstance(
                    selectedInstance.instanceId,
                    { speed: parseFloat(e.target.value) },
                    false
                  )
                }
                className="v1-range"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between text-[11px] text-[#7a7a7a]">
                <label htmlFor="inst-delay">Độ trễ khởi phát</label>
                <span className="v1-tabular font-semibold text-[#1d1d1f]">
                  +{selectedInstance.delaySeconds.toFixed(2)}s
                </span>
              </div>
              <input
                id="inst-delay"
                name="instDelay"
                type="range"
                min={0}
                max={5.0}
                step={0.1}
                value={selectedInstance.delaySeconds}
                onPointerDown={onBeginDragCheckpoint}
                onPointerUp={onEndDragCheckpoint}
                onChange={(e) =>
                  onUpdateInstance(
                    selectedInstance.instanceId,
                    { delaySeconds: parseFloat(e.target.value) },
                    false
                  )
                }
                className="v1-range"
              />
            </div>
          </div>

          {/* Live UE5 Niagara User Parameters */}
          {selectedInstance.userParams && selectedInstance.userParams.length > 0 && (
            <div className="space-y-2.5 border-t border-[#e8e8ed] pt-2.5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-[11px] font-semibold text-[#1d1d1f]">
                  <Sliders className="h-3.5 w-3.5 text-[#0066cc]" />
                  <span>Tham số Niagara ({selectedInstance.userParams.length})</span>
                </div>
                {onResetUserParams && (
                  <button
                    type="button"
                    onClick={() => onResetUserParams(selectedInstance.instanceId)}
                    className="v1-btn rounded-full border border-[#d6d6dc] bg-white px-2.5 py-0.5 text-[10px] font-medium text-[#1d1d1f] hover:bg-[#f5f5f7]"
                  >
                    Đặt lại
                  </button>
                )}
              </div>

              <div className="space-y-2.5">
                {selectedInstance.userParams.map((param: NiagaraUserParam) => {
                  const pid = `uparam-${selectedInstance.instanceId}-${param.name}`;
                  if (param.type === 'float' || param.type === 'int') {
                    const num = Number(param.value ?? 0);
                    const defNum = Math.abs(Number(param.defaultValue ?? num));
                    const baseMax = Math.max(10, Math.ceil(defNum * 4));
                    const maxRange = Math.max(baseMax, Math.ceil(Math.abs(num)));
                    const minRange = num < 0 || defNum < 0 ? -maxRange : 0;
                    const step = param.type === 'int' ? 1 : maxRange <= 10 ? 0.05 : 0.25;
                    return (
                      <div key={param.name} className="min-w-0 space-y-1">
                        <div className="flex min-w-0 items-center justify-between gap-2 text-[11px]">
                          <label htmlFor={pid} className="min-w-0 truncate font-medium text-[#1d1d1f]">
                            {param.displayName}
                          </label>
                          <input
                            id={`${pid}-num`}
                            type="number"
                            step={step}
                            value={param.type === 'int' ? Math.round(num) : Number(num.toFixed(3))}
                            onChange={(e) => {
                              const parsed = parseFloat(e.target.value);
                              if (!Number.isFinite(parsed)) return;
                              onUpdateUserParam?.(
                                selectedInstance.instanceId,
                                param.name,
                                param.type,
                                param.type === 'int' ? Math.round(parsed) : parsed
                              );
                            }}
                            className="v1-tabular w-16 shrink-0 rounded-[8px] border border-[#d6d6dc] bg-white px-1.5 py-0.5 text-right text-[11px] font-medium text-[#0066cc]"
                          />
                        </div>
                        <input
                          id={pid}
                          type="range"
                          min={minRange}
                          max={maxRange}
                          step={step}
                          value={Math.min(maxRange, Math.max(minRange, num))}
                          onChange={(e) => {
                            const parsed = parseFloat(e.target.value);
                            onUpdateUserParam?.(
                              selectedInstance.instanceId,
                              param.name,
                              param.type,
                              param.type === 'int' ? Math.round(parsed) : parsed
                            );
                          }}
                          className="v1-range"
                        />
                      </div>
                    );
                  }

                  if (param.type === 'bool') {
                    const checked = Boolean(param.value);
                    return (
                      <label
                        key={param.name}
                        htmlFor={pid}
                        className="flex cursor-pointer items-center justify-between rounded-[10px] border border-[#e8e8ed] bg-white px-2.5 py-1.5 text-[11px]"
                      >
                        <span className="truncate font-medium text-[#1d1d1f]">{param.displayName}</span>
                        <input
                          id={pid}
                          type="checkbox"
                          checked={checked}
                          onChange={(e) =>
                            onUpdateUserParam?.(
                              selectedInstance.instanceId,
                              param.name,
                              'bool',
                              e.target.checked
                            )
                          }
                          className="h-3.5 w-3.5 accent-[#0066cc]"
                        />
                      </label>
                    );
                  }

                  if (param.type === 'color') {
                    const arr = Array.isArray(param.value) ? param.value : [1, 1, 1, 1];
                    const hex = linearToHexColor(arr);
                    const alpha = typeof arr[3] === 'number' ? arr[3] : 1;
                    return (
                      <div key={param.name} className="flex items-center justify-between gap-2">
                        <label htmlFor={pid} className="truncate text-[11px] font-medium text-[#1d1d1f]">
                          {param.displayName}
                        </label>
                        <input
                          id={pid}
                          type="color"
                          value={hex}
                          onChange={(e) =>
                            onUpdateUserParam?.(
                              selectedInstance.instanceId,
                              param.name,
                              'color',
                              hexToLinearColor(e.target.value, alpha)
                            )
                          }
                          className="h-6 w-12 cursor-pointer rounded-[6px] border border-[#d6d6dc] bg-white p-0.5"
                        />
                      </div>
                    );
                  }

                  if (param.type === 'vec3' || param.type === 'position') {
                    const vec = Array.isArray(param.value) ? param.value : [0, 0, 0];
                    const tuple: [number, number, number] = [
                      Number(vec[0] ?? 0),
                      Number(vec[1] ?? 0),
                      Number(vec[2] ?? 0),
                    ];
                    return (
                      <Vec3EditorRow
                        key={param.name}
                        idPrefix={pid}
                        label={`${param.displayName} (${param.type})`}
                        values={tuple}
                        step={param.type === 'position' ? 5 : 0.1}
                        onChange={(nextVec) =>
                          onUpdateUserParam?.(
                            selectedInstance.instanceId,
                            param.name,
                            param.type,
                            nextVec
                          )
                        }
                      />
                    );
                  }

                  return null;
                })}
              </div>
            </div>
          )}

          {/* Emitter Layers for this Instance */}
          {selectedDetail && selectedDetail.emitters.length > 0 && (
            <div className="border-t border-[#e8e8ed] pt-2.5">
              <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold text-[#1d1d1f]">
                <Layers className="h-3.5 w-3.5 text-[#0066cc]" />
                <span>Cấu trúc Emitter ({selectedDetail.emitters.length})</span>
              </div>
              <div className="divide-y divide-[#ececef] rounded-[10px] border border-[#e8e8ed] bg-white">
                {selectedDetail.emitters.map((em) => {
                  const isHidden = (selectedInstance.hiddenEmitterIds || []).includes(em.id);
                  return (
                    <div
                      key={em.id}
                      className="flex items-center justify-between px-2.5 py-1.5 text-[11px]"
                    >
                      <div className="min-w-0 truncate">
                        <span className="font-medium text-[#1d1d1f]">{em.id}</span>
                        <span className="ml-1.5 text-[10px] text-[#7a7a7a]">({em.role})</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => toggleEmitter(em.id)}
                        className={`rounded p-1 ${isHidden ? 'text-[#a1a1aa]' : 'text-[#0066cc]'}`}
                      >
                        {isHidden ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
