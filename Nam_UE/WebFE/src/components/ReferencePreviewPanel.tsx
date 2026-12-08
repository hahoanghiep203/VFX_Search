import { useEffect, useRef } from 'react';
import { ChevronLeft, ChevronRight, Eye, EyeOff, Layers } from 'lucide-react';
import { resolveAssetUrl } from '../api/vfxApi';
import type {
  EffectDetail,
  NiagaraParamType,
  SceneVfxInstance,
} from '../types/vfx';
import { KAnalyticsPanel } from './KAnalyticsPanel';
import { SceneInspectorTab } from './SceneInspectorTab';

export type RightInspectorTab = 'scene' | 'reference' | 'analytics';

interface ReferencePreviewPanelProps {
  activeTab: RightInspectorTab;
  onTabChange: (tab: RightInspectorTab) => void;
  instances: SceneVfxInstance[];
  selectedInstance: SceneVfxInstance | null;
  detail: EffectDetail | null;
  currentStep: number;
  selectedView: number;
  onSelectView: (viewIdx: number) => void;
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

export function ReferencePreviewPanel({
  activeTab,
  onTabChange,
  instances,
  selectedInstance,
  detail,
  currentStep,
  selectedView,
  onSelectView,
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
}: ReferencePreviewPanelProps) {
  const preloadedUrlsRef = useRef<Set<string>>(new Set());
  const hiddenSet = new Set(selectedInstance?.hiddenEmitterIds || []);

  useEffect(() => {
    if (!detail?.referenceFrames || detail.referenceFrames.length === 0) return;
    // Window preload around currentStep (max ~7 images) to prevent Chrome ERR_INSUFFICIENT_RESOURCES
    const len = detail.referenceFrames.length;
    const start = Math.max(0, currentStep - 2);
    const end = Math.min(len - 1, currentStep + 4);
    for (let i = start; i <= end; i++) {
      const viewUrl = detail.referenceFrames[i]?.views?.[selectedView];
      if (!viewUrl) continue;
      const absUrl = resolveAssetUrl(viewUrl);
      if (preloadedUrlsRef.current.has(absUrl)) continue;
      preloadedUrlsRef.current.add(absUrl);
      const img = new window.Image();
      img.src = absUrl;
    }
  }, [detail, selectedView, currentStep]);

  const toggleEmitter = (emitterId: string) => {
    if (!selectedInstance) return;
    const prev = selectedInstance.hiddenEmitterIds || [];
    const exists = prev.includes(emitterId);
    const next = exists ? prev.filter((x) => x !== emitterId) : [...prev, emitterId];
    onUpdateInstance(selectedInstance.instanceId, { hiddenEmitterIds: next }, true);
  };

  const refFrames = detail?.referenceFrames || [];
  const activeStepObj = refFrames[Math.min(currentStep, Math.max(0, refFrames.length - 1))];
  const viewUrls = activeStepObj?.views || [];
  const safeViewIdx = Math.min(selectedView, Math.max(0, viewUrls.length - 1));
  const activeImageUrl = viewUrls[safeViewIdx] ? resolveAssetUrl(viewUrls[safeViewIdx]) : '';

  const cycleView = (delta: number) => {
    const count = Math.max(1, viewUrls.length);
    onSelectView((safeViewIdx + delta + count) % count);
  };

  return (
    <aside className="v1-scroll flex h-full min-w-0 flex-col gap-3 overflow-y-auto overflow-x-hidden rounded-[18px] border border-[#e0e0e0] bg-[#ffffff] p-[16px] text-[#1d1d1f]">
      {/* Apple Segmented Tabs */}
      <div className="shrink-0 rounded-[8px] bg-[#f5f5f7] p-[3px]">
        <div className="grid grid-cols-3 gap-1">
          <button
            type="button"
            onClick={() => onTabChange('reference')}
            className={`v1-btn h-[30px] rounded-[6px] text-[12px] transition ${
              activeTab === 'reference'
                ? 'bg-[#ffffff] font-semibold text-[#1d1d1f] shadow-sm'
                : 'font-normal text-[#7a7a7a] hover:text-[#1d1d1f]'
            }`}
          >
            Tham chiếu
          </button>
          <button
            type="button"
            onClick={() => onTabChange('analytics')}
            className={`v1-btn h-[30px] rounded-[6px] text-[12px] transition ${
              activeTab === 'analytics'
                ? 'bg-[#ffffff] font-semibold text-[#1d1d1f] shadow-sm'
                : 'font-normal text-[#7a7a7a] hover:text-[#1d1d1f]'
            }`}
          >
            Phân tích K
          </button>
          <button
            type="button"
            onClick={() => onTabChange('scene')}
            className={`v1-btn h-[30px] rounded-[6px] text-[12px] transition ${
              activeTab === 'scene'
                ? 'bg-[#ffffff] font-semibold text-[#1d1d1f] shadow-sm'
                : 'font-normal text-[#7a7a7a] hover:text-[#1d1d1f]'
            }`}
          >
            Scene
          </button>
        </div>
      </div>

      {activeTab === 'scene' && (
        <SceneInspectorTab
          instances={instances}
          selectedInstance={selectedInstance}
          selectedDetail={detail}
          canUndo={canUndo}
          canRedo={canRedo}
          onSelectInstance={onSelectInstance}
          onFocusInstance={onFocusInstance}
          onDuplicateInstance={onDuplicateInstance}
          onRemoveInstance={onRemoveInstance}
          onUpdateInstance={onUpdateInstance}
          onUpdateUserParam={onUpdateUserParam}
          onResetUserParams={onResetUserParams}
          onBeginDragCheckpoint={onBeginDragCheckpoint}
          onEndDragCheckpoint={onEndDragCheckpoint}
          onUndo={onUndo}
          onRedo={onRedo}
          onClearScene={onClearScene}
          onExportJson={onExportJson}
          onImportJsonFile={onImportJsonFile}
          importError={importError}
        />
      )}

      {activeTab === 'analytics' &&
        (detail ? (
          <KAnalyticsPanel detail={detail} currentStep={currentStep} hiddenEmitterIds={hiddenSet} />
        ) : (
          <div className="py-8 text-center text-xs text-[#7a7a7a]">
            Chọn một hiệu ứng trong Scene để xem phân tích hành vi K &amp; hướng dẫn Niagara.
          </div>
        ))}

      {activeTab === 'reference' &&
        (detail ? (
          <>
            <div>
              <div className="mb-[8px] flex items-center justify-between">
                <h3 className="text-[14px] font-semibold text-[#1d1d1f]">
                  Ảnh tham chiếu UE5
                </h3>
                <span className="v1-tabular text-[12px] font-semibold text-[#0066cc]">
                  Góc {safeViewIdx + 1}/{Math.max(1, viewUrls.length)} · Frame {currentStep}
                </span>
              </div>

              <div className="relative flex h-[220px] w-full items-center justify-center overflow-hidden rounded-[10px] border border-[#e0e0e0] bg-[#000000]">
                {activeImageUrl ? (
                  <img
                    src={activeImageUrl}
                    alt={`${detail.id} view ${safeViewIdx}`}
                    className="h-full w-full object-contain"
                  />
                ) : (
                  <div className="text-xs text-[#7a7a7a]">
                    Không có ảnh Reference
                  </div>
                )}

                {viewUrls.length > 1 && (
                  <>
                    <button
                      type="button"
                      onClick={() => cycleView(-1)}
                      title="Góc trước"
                      className="v1-btn absolute left-2 top-1/2 -translate-y-1/2 rounded-full border border-[#e0e0e0] bg-[#fafafc]/90 p-1.5 text-[#1d1d1f] hover:bg-[#ffffff]"
                    >
                      <ChevronLeft className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => cycleView(1)}
                      title="Góc tiếp theo"
                      className="v1-btn absolute right-2 top-1/2 -translate-y-1/2 rounded-full border border-[#e0e0e0] bg-[#fafafc]/90 p-1.5 text-[#1d1d1f] hover:bg-[#ffffff]"
                    >
                      <ChevronRight className="h-4 w-4" />
                    </button>
                  </>
                )}
              </div>

              {viewUrls.length > 0 && (
                <div className="mt-[8px] flex items-center justify-between gap-1">
                  <div className="flex items-center gap-[5px]">
                    {viewUrls.map((_, idx) => (
                      <button
                        key={idx}
                        type="button"
                        onClick={() => onSelectView(idx)}
                        title={`Góc V${idx}`}
                        className={`rounded-full px-2 py-0.5 text-[11px] font-medium transition ${
                          idx === safeViewIdx
                            ? 'bg-[#0066cc] text-white'
                            : 'bg-[#f5f5f7] text-[#333333] hover:bg-[#e5e5ea]'
                        }`}
                      >
                        V{idx}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="mt-1 border-t border-[#e0e0e0] pt-[12px]">
              <div className="mb-[8px] flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-[14px] font-semibold text-[#1d1d1f]">
                  <Layers className="h-4 w-4 text-[#0066cc]" />
                  <span>Cấu trúc Emitter ({detail.emitters.length})</span>
                </div>
                <span className="v1-tabular text-[12px] text-[#7a7a7a]">
                  {Math.max(0, detail.emitters.length - hiddenSet.size)}/{detail.emitters.length} hiển thị
                </span>
              </div>

              <div className="divide-y divide-[#f0f0f0]">
                {detail.emitters.map((em) => {
                  const isHidden = hiddenSet.has(em.id);
                  return (
                    <div
                      key={em.id}
                      className="flex items-center justify-between gap-2 py-[7px]"
                    >
                      <div className="min-w-0">
                        <div
                          className={`truncate text-[13px] font-semibold ${
                            isHidden ? 'text-[#7a7a7a] line-through' : 'text-[#1d1d1f]'
                          }`}
                        >
                          {em.id}
                        </div>
                        <div className="mt-0.5 flex flex-wrap items-center gap-1 text-[11px] text-[#7a7a7a]">
                          <span className="rounded bg-[#f5f5f7] px-1.5 py-0.2 font-medium text-[#333333]">
                            {em.role}
                          </span>
                          <span>{em.simTarget}</span>
                          {em.rendererTypes?.length > 0 && <span>· {em.rendererTypes.join(', ')}</span>}
                          {em.static?.materialFlags?.blendMode && (
                            <span>· {em.static.materialFlags.blendMode}</span>
                          )}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => toggleEmitter(em.id)}
                        title={isHidden ? 'Hiện emitter trong 3D' : 'Ẩn emitter trong 3D'}
                        className={`v1-btn flex h-[32px] w-[32px] shrink-0 items-center justify-center rounded-[8px] transition ${
                          isHidden
                            ? 'bg-[#f5f5f7] text-[#7a7a7a] hover:text-[#1d1d1f]'
                            : 'text-[#0066cc] hover:bg-[#f5f5f7]'
                        }`}
                      >
                        {isHidden ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="mt-1 border-t border-[#e0e0e0] pt-[12px]">
              <div className="mb-[6px] flex items-center justify-between gap-2">
                <h3 className="text-[14px] font-semibold text-[#1d1d1f]">
                  Mô tả hiệu ứng
                </h3>
                <span className="rounded-full bg-[#f5f5f7] px-[8px] py-[2px] text-[11px] text-[#7a7a7a]">
                  Gemma 4
                </span>
              </div>
              <p className="text-[13px] leading-[1.48] text-[#1d1d1f]">
                {detail.summary || 'Chưa có mô tả cho hiệu ứng này.'}
              </p>
              <div className="mt-2 truncate font-mono text-[11px] text-[#7a7a7a]" title={detail.asset_path}>
                UE Asset: {detail.asset_path}
              </div>
            </div>
          </>
        ) : (
          <div className="py-8 text-center text-xs text-[#7a7a7a]">
            Chọn một hiệu ứng trong Scene để xem ảnh UE5 Reference &amp; cấu trúc Emitter.
          </div>
        ))}
    </aside>
  );
}
