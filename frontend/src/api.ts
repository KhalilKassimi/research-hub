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

export interface Reference {
  n: number
  paper_id: string
  title: string
  url: string | null
  year: number | null
  authors: string[]
}

export interface PaperSummary {
  paper_id: string
  summary: string | null
  language: string
  status: 'ok' | 'no_abstract' | 'not_found' | 'failed'
  references: Reference[]
  cached: boolean
  error: 'quota' | 'ai_error' | 'not_configured' | null
}

export interface SynthesizeResponse {
  synthesis: string
  citations: Reference[]
  language: string
  excluded: string[]
}

/** Error codes the UI knows how to explain. */
export type AiErrorCode = 'quota' | 'ai_error' | 'not_configured' | 'not_enough_sources' | 'network'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let resp: Response
  try {
    resp = await fetch(`${API_BASE}/api/v1${path}`, init)
  } catch (err) {
    if ((err as Error).name === 'AbortError') throw err
    throw new ApiError('network', 'Backend unreachable')
  }
  if (resp.ok) return resp.json() as Promise<T>
  // FastAPI error bodies look like {"detail": "quota"}.
  let detail = ''
  try {
    detail = ((await resp.json()) as { detail?: unknown }).detail as string
  } catch {
    /* non-JSON body, e.g. from a proxy */
  }
  if (typeof detail === 'string' && detail && resp.status !== 502) throw new ApiError('http', detail)
  // 502/503/504 without a known detail come from a proxy or gateway when the backend itself is down.
  if ([502, 503, 504].includes(resp.status) && !detail) throw new ApiError('network', `HTTP ${resp.status}`)
  throw new ApiError('http', typeof detail === 'string' && detail ? detail : `HTTP ${resp.status}`)
}

const postJson = (body: unknown): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

export function searchPapers(q: string, lang: Lang, signal?: AbortSignal): Promise<SearchResponse> {
  return request<SearchResponse>(`/search?${new URLSearchParams({ q, lang })}`, { signal })
}

export async function summarizePaper(paperId: string, lang: Lang): Promise<PaperSummary> {
  const data = await request<{ summaries: PaperSummary[] }>('/summarize', postJson({ paper_ids: [paperId], lang }))
  return data.summaries[0]
}

export function synthesize(paperIds: string[], lang: Lang, query: string): Promise<SynthesizeResponse> {
  return request<SynthesizeResponse>('/synthesize', postJson({ paper_ids: paperIds, lang, query }))
}

export function aiErrorCode(err: unknown): AiErrorCode {
  if (err instanceof ApiError) {
    if (err.kind === 'network') return 'network'
    if (['quota', 'not_configured', 'not_enough_sources'].includes(err.message)) return err.message as AiErrorCode
  }
  return 'ai_error'
}
