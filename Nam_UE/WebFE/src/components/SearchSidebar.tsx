import { useEffect, useState } from 'react';
import { ChevronDown, ChevronUp, Filter, GitCompare, Package, Plus, Search, Sparkles, X } from 'lucide-react';
import { resolveAssetUrl } from '../api/vfxApi';
import type { KMenuFilter, KMenuOptions, SearchMode, SearchResultItem } from '../types/vfx';

interface SearchSidebarProps {
  query: string;
  onQueryChange: (q: string) => void;
  searchMode: SearchMode;
  onSearchModeChange: (mode: SearchMode) => void;
  wK: number;
  onWeightChange: (nextWK: number) => void;
  kMenu: KMenuFilter;
  onKMenuChange: (next: KMenuFilter) => void;
  options: KMenuOptions | null;
  selectedPack: string;
  onPackChange: (nextPack: string) => void;
  results: SearchResultItem[];
  selectedEffectId: string | null;
  compareId: string | null;
  loading: boolean;
  onSearch: () => void;
  onSuggestK: () => void;
  onSelectEffect: (item: SearchResultItem) => void;
  onSpawnToScene: (item: SearchResultItem) => void;
  onCompareEffect: (item: SearchResultItem) => void;
}

const PAGE_SIZE = 24;

const DROPDOWN_FIELDS: Array<{
  key: keyof Omit<KMenuFilter, 'tags'>;
  label: string;
  optionKey: Exclude<keyof KMenuOptions, 'tags' | 'packs'>;
}> = [
  { key: 'shape', label: 'Shape', optionKey: 'shapes' },
  { key: 'role', label: 'Role', optionKey: 'roles' },
  { key: 'motion', label: 'Motion', optionKey: 'motions' },
  { key: 'color', label: 'Color', optionKey: 'colors' },
  { key: 'speed', label: 'Speed', optionKey: 'speeds' },
  { key: 'duration', label: 'Duration', optionKey: 'durations' },
];

const TAG_CATEGORIES = ['type', 'element', 'motion', 'color'];

function PreviewStripThumb({ url, alt }: { url: string; alt: string }) {
  const [hovered, setHovered] = useState(false);
  const [tile, setTile] = useState(0);

  useEffect(() => {
    if (!hovered) {
      setTile(0);
      return;
    }
    const timer = window.setInterval(() => {
      setTile((prev) => (prev + 1) % 16);
    }, 125);
    return () => window.clearInterval(timer);
  }, [hovered]);

  const col = tile % 4;
  const row = Math.floor(tile / 4);

  if (!url) {
    return (
      <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-xs text-slate-500">
        No Preview
      </div>
    );
  }

  return (
    <div
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      className="relative h-20 w-20 shrink-0 overflow-hidden rounded-lg border border-slate-700/70 bg-slate-950 shadow-inner"
    >
      <img
        src={resolveAssetUrl(url)}
        alt={alt}
        loading="lazy"
        decoding="async"
        className="pointer-events-none h-[400%] w-[400%] max-w-none select-none"
        style={{
          transform: `translate(-${col * 25}%, -${row * 25}%)`,
        }}
      />
    </div>
  );
}

export function SearchSidebar({
  query,
  onQueryChange,
  searchMode,
  onSearchModeChange,
  wK,
  onWeightChange,
  kMenu,
  onKMenuChange,
  options,
  selectedPack,
  onPackChange,
  results,
  selectedEffectId,
  compareId,
  loading,
  onSearch,
  onSuggestK,
  onSelectEffect,
  onSpawnToScene,
  onCompareEffect,
}: SearchSidebarProps) {
  const [kMenuOpen, setKMenuOpen] = useState(false);
  const [visibleCount, setVisibleCount] = useState(PAGE_SIZE);
  const wS = Math.max(0, 1 - wK);

  useEffect(() => {
    setVisibleCount(PAGE_SIZE);
  }, [results]);

  const packs = options?.packs || [];
  const visibleResults = results.slice(0, visibleCount);
  const hasMoreResults = visibleResults.length < results.length;

  const activeFilterCount =
    DROPDOWN_FIELDS.reduce((acc, f) => acc + (kMenu[f.key] ? 1 : 0), 0) +
    Object.values(kMenu.tags || {}).reduce((acc, arr) => acc + arr.length, 0);

  const toggleTag = (category: string, value: string) => {
    const prev = kMenu.tags[category] || [];
    const exists = prev.includes(value);
    const nextList = exists ? prev.filter((x) => x !== value) : [...prev, value];
    onKMenuChange({
      ...kMenu,
      tags: { ...kMenu.tags, [category]: nextList },
    });
  };

  const clearFilters = () => {
    onKMenuChange({ tags: {} });
  };

  return (
    <aside className="flex h-full flex-col bg-[#ffffff] text-[#1d1d1f]">
      {/* Library Search & Filters Header */}
      <div className="shrink-0 border-b border-[#e0e0e0] p-[16px]">
        <div className="mb-[10px] flex items-center justify-between">
          <h2 className="v1-display text-[17px] font-semibold text-[#1d1d1f]">
            Thư viện hiệu ứng
          </h2>
          <button
            type="button"
            onClick={onSuggestK}
            title="Gợi ý bộ lọc K từ mô tả"
            className="v1-btn flex items-center gap-1 rounded-[8px] px-[8px] py-[4px] text-[12px] font-semibold text-[#0066cc] hover:bg-[#f5f5f7]"
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span>Gợi ý bộ lọc K</span>
          </button>
        </div>

        <div className="flex items-center gap-[8px]">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-[12px] top-[12px] h-4 w-4 text-[#7a7a7a]" />
            <input
              id="vfx-search-query"
              name="vfxSearchQuery"
              aria-label="Tìm kiếm hiệu ứng VFX"
              type="text"
              value={query}
              onChange={(e) => onQueryChange(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') onSearch();
              }}
              placeholder="Tìm hiệu ứng VFX..."
              className="h-[38px] w-full rounded-full border border-[#e0e0e0] bg-[#ffffff] pl-[34px] pr-[12px] text-[13px] text-[#1d1d1f] placeholder:text-[#7a7a7a] focus:border-[#0071e3] focus:outline-none"
            />
          </div>
          <button
            type="button"
            onClick={onSearch}
            className="v1-btn h-[38px] shrink-0 rounded-full bg-[#0066cc] px-[16px] text-[13px] font-medium text-white hover:bg-[#0071e3]"
          >
            Tìm
          </button>
        </div>

        {/* Search Mode Toggle: Description Only (default) vs Description + Name */}
        <div className="mt-[8px] flex items-center justify-between gap-[8px]">
          <span className="text-[11px] font-medium text-[#7a7a7a]">Chế độ tìm:</span>
          <div className="inline-flex rounded-full border border-[#e0e0e0] bg-[#f5f5f7] p-[2px]">
            <button
              type="button"
              onClick={() => onSearchModeChange('description')}
              className={`rounded-full px-[10px] py-[2px] text-[11px] font-medium transition ${
                searchMode === 'description'
                  ? 'bg-[#0066cc] text-white shadow-sm'
                  : 'text-[#1d1d1f] hover:bg-white/70'
              }`}
            >
              Chỉ mô tả
            </button>
            <button
              type="button"
              onClick={() => onSearchModeChange('description_and_name')}
              className={`rounded-full px-[10px] py-[2px] text-[11px] font-medium transition ${
                searchMode === 'description_and_name'
                  ? 'bg-[#0066cc] text-white shadow-sm'
                  : 'text-[#1d1d1f] hover:bg-white/70'
              }`}
            >
              Mô tả + Tên
            </button>
          </div>
        </div>

        {/* S/K Weight Fusion */}
        <div className="mt-[12px]">
          <div className="v1-tabular mb-[5px] flex items-center justify-between text-[12px]">
            <span className="text-[#7a7a7a]">
              Ngữ nghĩa (S: <strong className="font-semibold text-[#1d1d1f]">{wS.toFixed(2)}</strong>)
            </span>
            <label htmlFor="sk-weight-slider" className="sr-only">
              Trọng số S/K
            </label>
            <span className="text-[#7a7a7a]">
              Động học (K: <strong className="font-semibold text-[#0066cc]">{wK.toFixed(2)}</strong>)
            </span>
          </div>
          <input
            id="sk-weight-slider"
            name="skWeightSlider"
            type="range"
            min={0}
            max={1}
            step={0.05}
            value={wK}
            onChange={(e) => onWeightChange(parseFloat(e.target.value))}
            className="v1-range w-full"
          />
        </div>

        {/* Pack Selector + K-Menu Sheet Trigger */}
        <div className="mt-[12px] flex items-center gap-[8px]">
          {packs.length > 0 ? (
            <div className="relative flex min-w-0 flex-1 items-center">
              <Package className="pointer-events-none absolute left-[10px] h-3.5 w-3.5 text-[#7a7a7a]" />
              <select
                aria-label="Gói VFX"
                value={selectedPack}
                onChange={(e) => onPackChange(e.target.value)}
                className="h-[34px] w-full truncate rounded-[8px] border border-[#e0e0e0] bg-[#fafafc] pl-[28px] pr-[8px] text-[12px] text-[#1d1d1f] focus:border-[#0071e3] focus:outline-none"
              >
                <option value="all">Tất cả Pack</option>
                {packs.map((packName) => (
                  <option key={packName} value={packName}>
                    {packName}
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div className="flex-1" />
          )}

          <button
            type="button"
            onClick={() => setKMenuOpen((v) => !v)}
            className={`v1-btn flex h-[34px] shrink-0 items-center gap-[6px] rounded-[8px] border px-[10px] text-[12px] font-semibold transition ${
              kMenuOpen || activeFilterCount > 0
                ? 'border-[#0066cc] bg-[#0066cc]/10 text-[#0066cc]'
                : 'border-[#e0e0e0] bg-[#fafafc] text-[#0066cc] hover:bg-[#f0f0f0]'
            }`}
          >
            <Filter className="h-3.5 w-3.5" />
            <span>Bộ lọc K</span>
            {activeFilterCount > 0 && (
              <span className="v1-tabular rounded-full bg-[#0066cc] px-[6px] py-[1px] text-[10px] font-semibold text-white">
                {activeFilterCount}
              </span>
            )}
            {kMenuOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          </button>
        </div>

        {kMenuOpen && options && (
          <div className="v1-scroll mt-[12px] max-h-64 space-y-2.5 overflow-y-auto rounded-[12px] border border-[#e0e0e0] bg-[#fafafc] p-[12px]">
            <div className="flex items-center justify-between border-b border-[#e0e0e0] pb-1.5">
              <span className="text-[12px] font-semibold text-[#1d1d1f]">Bộ lọc hành vi K</span>
              {activeFilterCount > 0 && (
                <button
                  type="button"
                  onClick={clearFilters}
                  className="flex items-center gap-1 text-[11px] font-semibold text-[#0066cc] hover:underline"
                >
                  <X className="h-3 w-3" /> Xóa bộ lọc
                </button>
              )}
            </div>
            <div className="grid grid-cols-2 gap-2">
              {DROPDOWN_FIELDS.map(({ key, label, optionKey }) => {
                const choices = (options[optionKey] as string[]) || [];
                const selectId = `kmenu-${key}`;
                return (
                  <label key={key} htmlFor={selectId} className="block text-[11px] text-[#7a7a7a]">
                    {label}
                    <select
                      id={selectId}
                      name={selectId}
                      value={kMenu[key] || ''}
                      onChange={(e) => onKMenuChange({ ...kMenu, [key]: e.target.value || undefined })}
                      className="mt-0.5 h-[32px] w-full rounded-[8px] border border-[#e0e0e0] bg-[#ffffff] px-1.5 text-[12px] text-[#1d1d1f] focus:border-[#0071e3] focus:outline-none"
                    >
                      <option value="">Tất cả</option>
                      {choices.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </label>
                );
              })}
            </div>

            {TAG_CATEGORIES.map((cat) => {
              const vals = options.tags?.[cat] || [];
              if (vals.length === 0) return null;
              const picked = kMenu.tags[cat] || [];
              return (
                <div key={cat}>
                  <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-[#7a7a7a]">
                    {cat}
                  </div>
                  <div className="flex flex-wrap gap-1">
                    {vals.map((val) => {
                      const active = picked.includes(val);
                      return (
                        <button
                          key={val}
                          type="button"
                          onClick={() => toggleTag(cat, val)}
                          className={`rounded-full border px-2.5 py-0.5 text-[11px] transition ${
                            active
                              ? 'border-[#0071e3] bg-[#0066cc] text-white'
                              : 'border-[#e0e0e0] bg-[#ffffff] text-[#1d1d1f] hover:bg-[#f5f5f7]'
                          }`}
                        >
                          {val}
                        </button>
                      );
                    })}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Results Header */}
      <div className="flex h-[36px] shrink-0 items-center justify-between border-b border-[#f0f0f0] bg-[#fafafc] px-[16px] text-[12px]">
        <span className="v1-tabular font-semibold text-[#1d1d1f]">
          {loading ? 'Đang tìm kiếm...' : `${results.length} kết quả phù hợp`}
        </span>
        <span className="v1-tabular text-[#7a7a7a]">
          S {wS.toFixed(2)} · K {wK.toFixed(2)}
        </span>
      </div>

      {/* Results List (hairline separated, clean Apple rows) */}
      <div className="v1-scroll flex-1 divide-y divide-[#f0f0f0] overflow-y-auto">
        {visibleResults.map((item) => {
          const isSelected = item.id === selectedEffectId;
          const isCompared = item.id === compareId;
          const matchPct = Math.max(0, Math.min(100, Math.round((1 - item.distance) * 100)));

          return (
            <div
              key={item.id}
              draggable
              onDragStart={(e) => {
                e.dataTransfer.setData('application/x-vfx-effect-id', item.id);
                e.dataTransfer.effectAllowed = 'copy';
              }}
              className={`px-[16px] py-[10px] transition ${
                isSelected
                  ? 'bg-[#f5f5f7]'
                  : isCompared
                  ? 'bg-amber-50/60'
                  : 'bg-[#ffffff] hover:bg-[#fafafc]'
              }`}
            >
              <button
                type="button"
                onClick={() => onSelectEffect(item)}
                className="flex w-full min-w-0 items-start gap-[12px] text-left"
              >
                <div
                  className={`shrink-0 overflow-hidden rounded-[8px] ${
                    isSelected ? 'ring-2 ring-[#0071e3]' : 'border border-[#e0e0e0]'
                  }`}
                >
                  <PreviewStripThumb url={item.preview_strip_url} alt={item.id} />
                </div>

                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-[6px]">
                    <span
                      className={`truncate text-[13px] ${
                        isSelected ? 'font-semibold text-[#1d1d1f]' : 'font-medium text-[#1d1d1f]'
                      }`}
                    >
                      {item.id}
                    </span>
                    <span className="v1-tabular shrink-0 text-[11px] font-semibold text-[#0066cc]">
                      {isSelected ? 'Đang mở' : `${matchPct}%`}
                    </span>
                  </div>

                  <div className="mt-[2px] truncate text-[11px] text-[#7a7a7a]">
                    {item.pack || 'Niagara'} · {item.has_particles ? 'Sim3D' : 'Volume/Ref'}
                  </div>

                  <div className="v1-tabular mt-[4px] flex items-center gap-[10px] text-[11px] text-[#333333]">
                    <span>
                      d_sem <strong>{item.d_sem.toFixed(2)}</strong>
                    </span>
                    <span>
                      d_kin <strong>{item.d_kin.toFixed(2)}</strong>
                    </span>
                  </div>
                </div>
              </button>

              <div className="mt-[8px] flex items-center gap-[8px] pl-[92px]">
                <button
                  type="button"
                  onClick={() => onSpawnToScene(item)}
                  title={`Spawn thêm ${item.id} vào Scene 3D`}
                  className={`v1-btn flex h-[28px] shrink-0 items-center gap-[4px] rounded-[8px] px-[10px] text-[11px] font-medium transition ${
                    isSelected
                      ? 'bg-[#0066cc] text-white hover:bg-[#0071e3]'
                      : 'border border-[#e0e0e0] bg-[#fafafc] text-[#0066cc] hover:bg-[#f0f0f0]'
                  }`}
                >
                  <Plus className="h-3 w-3" />
                  <span>Thêm vào scene</span>
                </button>
                <button
                  type="button"
                  onClick={() => onCompareEffect(item)}
                  title={isCompared ? 'Đang so sánh' : 'So sánh cạnh hiệu ứng chính'}
                  className={`v1-btn flex h-[28px] shrink-0 items-center gap-[4px] rounded-[8px] border px-[10px] text-[11px] font-medium transition ${
                    isCompared
                      ? 'border-[#0066cc] bg-[#0066cc]/10 text-[#0066cc]'
                      : 'border-[#e0e0e0] bg-[#ffffff] text-[#0066cc] hover:bg-[#f5f5f7]'
                  }`}
                >
                  <GitCompare className="h-3 w-3" />
                  <span>So sánh</span>
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Library Footer */}
      {hasMoreResults && (
        <div className="flex h-[42px] shrink-0 items-center justify-between border-t border-[#e0e0e0] bg-[#fafafc] px-[16px]">
          <span className="v1-tabular text-[12px] text-[#7a7a7a]">
            Hiển thị {visibleResults.length} / {results.length}
          </span>
          <button
            type="button"
            onClick={() => setVisibleCount((prev) => prev + PAGE_SIZE)}
            className="v1-btn text-[12px] font-semibold text-[#0066cc] hover:underline"
          >
            Tải thêm kết quả
          </button>
        </div>
      )}
    </aside>
  );
}
