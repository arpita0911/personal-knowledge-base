import type {
  AppSettings, Arm, ChunkInfo, Collection, DocumentInfo, EvalRun, EvalRunSummary, Health, HistoryItem, QueryResponse,
} from './types.ts'

export class ApiError extends Error {
  code: string
  hint: string
  status: number
  existingId?: string

  constructor(status: number, code: string, message: string, hint = '', existingId?: string) {
    super(message)
    this.status = status
    this.code = code
    this.hint = hint
    this.existingId = existingId
  }
}

interface ErrorBody {
  error?: { code?: string; message?: string; hint?: string; existing_id?: string }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, init)
  } catch {
    throw new ApiError(0, 'network', 'Cannot reach the app server.', 'Is `python -m pkb serve` still running?')
  }
  if (!res.ok) {
    let body: ErrorBody = {}
    try {
      body = (await res.json()) as ErrorBody
    } catch {
      /* not JSON */
    }
    const e = body.error
    throw new ApiError(res.status, e?.code ?? 'http_' + res.status, e?.message ?? res.statusText, e?.hint ?? '', e?.existing_id)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

const json = (method: string, body?: unknown): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: body === undefined ? undefined : JSON.stringify(body),
})

export const api = {
  health: () => request<Health>('/api/health'),
  settings: () => request<AppSettings>('/api/settings'),

  collections: () => request<Collection[]>('/api/collections'),
  createCollection: (name: string) => request<Collection>('/api/collections', json('POST', { name })),
  deleteCollection: (id: string) => request<void>(`/api/collections/${id}`, { method: 'DELETE' }),

  documents: (p: { q?: string; collection_id?: string; status?: string } = {}) => {
    const qs = new URLSearchParams()
    for (const [k, v] of Object.entries(p)) if (v) qs.set(k, v)
    const s = qs.toString()
    return request<DocumentInfo[]>('/api/documents' + (s ? '?' + s : ''))
  },
  upload: (file: File, opts: { collectionId?: string; tags?: string; docDate?: string } = {}) => {
    const fd = new FormData()
    fd.append('file', file)
    if (opts.collectionId) fd.append('collection_id', opts.collectionId)
    if (opts.tags) fd.append('tags', opts.tags)
    if (opts.docDate) fd.append('doc_date', opts.docDate)
    return request<{ document: DocumentInfo; version: number }>('/api/documents', { method: 'POST', body: fd })
  },
  replaceFile: (id: string, file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return request<{ document: DocumentInfo; version: number }>(`/api/documents/${id}/file`, { method: 'PUT', body: fd })
  },
  patchDocument: (id: string, patch: { name?: string; collection_id?: string; clear_collection?: boolean; tags?: string[]; doc_date?: string }) =>
    request<DocumentInfo>(`/api/documents/${id}`, json('PATCH', patch)),
  reindex: (id: string) => request<{ document: DocumentInfo }>(`/api/documents/${id}/reindex`, { method: 'POST' }),
  retry: (id: string) => request<{ document: DocumentInfo }>(`/api/documents/${id}/retry`, { method: 'POST' }),
  deleteDocument: (id: string) => request<void>(`/api/documents/${id}`, { method: 'DELETE' }),
  chunks: (id: string) => request<ChunkInfo[]>(`/api/documents/${id}/chunks`),
  fileUrl: (id: string) => `/api/documents/${id}/file`,

  query: (body: { question: string; arm?: Arm; document_ids?: string[]; collection_ids?: string[] }) =>
    request<QueryResponse>('/api/query', json('POST', body)),
  history: (limit = 30) => request<HistoryItem[]>(`/api/history?limit=${limit}`),
  historyItem: (id: string) => request<{ id: string; response: QueryResponse }>(`/api/history/${id}`),
  deleteHistoryItem: (id: string) => request<void>(`/api/history/${id}`, { method: 'DELETE' }),
  clearHistory: () => request<void>('/api/history', { method: 'DELETE' }),

  evalRuns: () => request<EvalRunSummary[]>('/api/evaluation/runs'),
  evalRun: (id: string) => request<EvalRun>(`/api/evaluation/runs/${encodeURIComponent(id)}`),
}
