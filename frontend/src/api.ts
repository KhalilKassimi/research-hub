// Types mirror the backend contract in backend/app/schemas.py.
export type Lang = 'fr' | 'ar' | 'en'

export interface Paper {
  id: string
  title: string
  authors: string[]
  year: number | null
  source: string
  abstract: string | null
  doi: string | null
  url: string | null
  oa_pdf_url: string | null
  language: string | null
  also_in: string[]
}

export interface SearchResponse {
  query: string
  lang: Lang
  results: Paper[]
  sources_status: Record<string, 'ok' | 'failed'>
  sources_errors?: Record<string, string>
  cached: boolean
}

// Empty in dev (Vite proxies /api). Set VITE_API_URL at build time for production.
const API_BASE = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') ?? ''

export class ApiError extends Error {
  readonly kind: 'network' | 'http'
  constructor(kind: 'network' | 'http', message: string) {
    super(message)
    this.kind = kind
  }
}

export async function searchPapers(q: string, lang: Lang, signal?: AbortSignal): Promise<SearchResponse> {
  const params = new URLSearchParams({ q, lang })
  let resp: Response
  try {
    resp = await fetch(`${API_BASE}/api/v1/search?${params}`, { signal })
  } catch (err) {
    if ((err as Error).name === 'AbortError') throw err
    throw new ApiError('network', 'Backend unreachable')
  }
  // 502/503/504 come from a proxy or gateway when the backend itself is down.
  if ([502, 503, 504].includes(resp.status)) throw new ApiError('network', `HTTP ${resp.status}`)
  if (!resp.ok) throw new ApiError('http', `HTTP ${resp.status}`)
  return resp.json() as Promise<SearchResponse>
}
