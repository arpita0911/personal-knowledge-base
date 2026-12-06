// Shapes returned by the backend (see docs/api.md). Kept in one place so the UI and the tests share them.

export type FileType = 'pdf' | 'docx' | 'txt' | 'md'
export type DocStatus = 'queued' | 'processing' | 'indexed' | 'failed'

export interface DocumentInfo {
  id: string
  name: string
  file_type: FileType
  status: DocStatus
  collection_id: string | null
  collection_name: string | null
  tags: string[]
  doc_date: string | null
  active_version: number | null
  latest_version: number | null
  page_count: number | null
  chunk_count: number
  size_bytes: number | null
  last_error: string | null
  created_at: string
  updated_at: string
  stale: boolean
  processing: boolean
}

export interface Collection {
  id: string
  name: string
  created_at: string
  document_count: number
}

export interface ChunkInfo {
  chunk_id: string
  idx: number
  page: number | null
  heading: string
  text: string
  version: number
}

export interface Citation {
  n: number
  chunk_id: string
  document_id: string
  document_name: string
  version: number
  page: number | null
  heading: string
  excerpt: string
  highlight: string
  sentences: number[]
  doc_date: string | null
}

export interface RetrievedPassage {
  rank: number
  chunk_id: string
  document_id: string
  document_name: string
  version: number
  page: number | null
  heading: string
  excerpt: string
  scores: Record<string, number>
  cited: boolean
  doc_date: string | null
}

export type Verdict = 'sufficient' | 'weak' | 'insufficient'

export interface Assessment {
  verdict: Verdict
  relevance: number
  coverage: number
  margin: number
  reasons: string[]
  thresholds: { t_low: number; t_high: number; c_low: number; c_high: number }
  calibrated: boolean
}

export type AnswerStatus = 'answered' | 'insufficient' | 'conflict' | 'error'
export type Arm = 'A0' | 'A1' | 'A2' | 'A3'

export interface QueryError {
  code: string
  message: string
  hint: string
}

export interface QueryResponse {
  id?: string
  question: string
  arm: Arm
  status: AnswerStatus
  answer: string
  conflict_note: string | null
  citations: Citation[]
  retrieved: RetrievedPassage[]
  assessment: Assessment | null
  verification: { supported: number; removed: number; invalid_markers: number; enforced: boolean } | null
  warnings: string[]
  error: QueryError | null
  timings_ms: Record<string, number>
  models: { llm?: string; embedder?: string; reranker?: string | null }
}

export interface HistoryItem {
  id: string
  created_at: string
  question: string
  arm: Arm
  status: AnswerStatus
  answer: string
  total_ms: number
}

export interface Health {
  status: string
  version: string
  ollama: { reachable: boolean; model_present: boolean; version: string | null; error: string | null }
  llm_model: string
  embedding: { backend: string; model: string; library_installed: boolean }
  reranker: { backend: string; model: string | null }
  vector_store: { backend: string; library_installed: boolean }
  library: { documents: number; indexed: number; failed: number; processing: number; chunks: number; collections: number; queries: number }
  calibration: { calibrated: boolean; info: Record<string, unknown> }
  default_arm: Arm
}

export interface AppSettings {
  llm_model: string
  embedding_model: string
  reranker_model: string
  reranker_backend: string
  chunk_chars: number
  final_top_k: number
  max_upload_mb: number
  default_arm: Arm
  arms: Record<Arm, string>
  fingerprint: string
}

// ---- evaluation -------------------------------------------------------------------------------------------------
export interface MetricValue {
  value: number | null
  n: number
  k?: number
  lo?: number | null
  hi?: number | null
}

export interface ArmResult {
  metrics: Record<string, MetricValue>
  by_category: Record<string, { correctness: MetricValue; 'recall@5': MetricValue }>
  n_records: number
}

export interface EvalRunSummary {
  run_id: string
  created_utc: string | null
  label: string | null
  split: string | null
  n_questions: number | null
  repeats: number | null
  arms: Arm[]
  llm: string | null
  complete: boolean
}

export interface EvalRun {
  run_id: string
  label: string | null
  created_utc: string
  split: string
  repeats: number
  n_questions: number
  duration_seconds?: number
  arms: Partial<Record<Arm, ArmResult>>
  config: {
    llm?: { model?: string; model_digest?: string | null; ollama_version?: string | null }
    embedder?: string
    reranker?: string | null
    thresholds?: { calibrated: boolean; values: Record<string, number> }
    versions?: Record<string, string>
    generation_options?: Record<string, number>
  }
  environment?: { corpus_fingerprint?: string; index_fingerprint?: string; platform?: string }
  ingestion?: { total_seconds: number; mean_seconds_per_document: number | null; failed: number } | null
  resources?: Record<string, unknown>
  mlflow?: { available: boolean; uri: string | null }
}
