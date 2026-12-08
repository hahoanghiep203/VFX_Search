import type {
  EffectDetail,
  KMenuFilter,
  KMenuOptions,
  MaterialAssetData,
  MeshAssetData,
  SearchMode,
  SearchResultItem,
  SimCache3DData,
} from '../types/vfx';

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) || '/api';

export function resolveAssetUrl(pathOrUrl: string): string {
  if (!pathOrUrl) return '';
  if (/^https?:\/\//i.test(pathOrUrl)) return pathOrUrl;
  const mediaBase = (import.meta.env.VITE_MEDIA_BASE as string | undefined) || '';
  if (mediaBase) {
    return `${mediaBase.replace(/\/$/, '')}/${pathOrUrl.replace(/^\//, '')}`;
  }
  return pathOrUrl;
}

export async function fetchHealth(): Promise<{ status: string; records: number; llm_model: string }> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

export async function fetchKMenuOptions(): Promise<KMenuOptions> {
  const res = await fetch(`${API_BASE}/k-menu-options`);
  if (!res.ok) throw new Error(`Failed to fetch K-Menu options (${res.status})`);
  const data = await res.json();
  return data.options as KMenuOptions;
}

export async function inferKMenu(query: string): Promise<KMenuFilter> {
  const res = await fetch(`${API_BASE}/infer-k`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, mode: 'heuristic' }),
  });
  if (!res.ok) throw new Error(`Failed to infer K filters (${res.status})`);
  const data = await res.json();
  return (data.k_menu || { tags: {} }) as KMenuFilter;
}

export async function searchVfx(params: {
  query: string;
  wS: number;
  wK: number;
  topK?: number;
  kMenu?: KMenuFilter;
  pack?: string;
  searchMode?: SearchMode;
}): Promise<SearchResultItem[]> {
  const res = await fetch(`${API_BASE}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query: params.query,
      w_s: params.wS,
      w_k: params.wK,
      top_k: params.topK ?? 1000,
      query_k_menu: params.kMenu,
      pack: params.pack && params.pack !== 'all' ? params.pack : undefined,
      search_mode: params.searchMode ?? 'description',
    }),
  });
  if (!res.ok) throw new Error(`Search failed (${res.status})`);
  const data = await res.json();
  return (data.results || []) as SearchResultItem[];
}

export async function fetchEffectDetail(id: string): Promise<EffectDetail> {
  const res = await fetch(`${API_BASE}/effect/${encodeURIComponent(id)}`);
  if (!res.ok) throw new Error(`Effect detail failed (${res.status})`);
  return res.json();
}

export async function fetchSimCache3D(url: string): Promise<SimCache3DData> {
  const res = await fetch(resolveAssetUrl(url));
  if (!res.ok) throw new Error(`SimCache3D load failed (${res.status})`);
  return res.json();
}

const meshCache = new Map<string, Promise<MeshAssetData | null>>();
const materialCache = new Map<string, Promise<MaterialAssetData | null>>();

export function fetchMeshAsset(meshAssetId: string): Promise<MeshAssetData | null> {
  if (!meshAssetId) return Promise.resolve(null);
  const existing = meshCache.get(meshAssetId);
  if (existing) return existing;
  const req = fetch(resolveAssetUrl(`/vfxdata/Meshes/${encodeURIComponent(meshAssetId)}.mesh.json`))
    .then((res) => (res.ok ? (res.json() as Promise<MeshAssetData>) : null))
    .catch(() => null);
  meshCache.set(meshAssetId, req);
  return req;
}

export function fetchMaterialAsset(materialAssetId: string): Promise<MaterialAssetData | null> {
  if (!materialAssetId) return Promise.resolve(null);
  const existing = materialCache.get(materialAssetId);
  if (existing) return existing;
  const req = fetch(resolveAssetUrl(`/vfxdata/Materials/${encodeURIComponent(materialAssetId)}.mat.json`))
    .then((res) => (res.ok ? (res.json() as Promise<MaterialAssetData>) : null))
    .catch(() => null);
  materialCache.set(materialAssetId, req);
  return req;
}
