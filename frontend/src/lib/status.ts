import type { AnswerStatus, DocumentInfo, DocStatus, Verdict } from '../api/types.ts'

export type Tone = 'ok' | 'busy' | 'warn' | 'bad' | 'plain' | 'conflict'

export interface DocBadge {
  label: string
  tone: Tone
  detail?: string
}

export function docBadge(doc: Pick<DocumentInfo, 'status' | 'stale' | 'active_version' | 'last_error'>): DocBadge {
  const labels: Record<DocStatus, string> = { queued: 'Waiting', processing: 'Reading', indexed: 'Shelved', failed: 'Failed' }
  switch (doc.status) {
    case 'queued':
    case 'processing':
      return { label: labels[doc.status], tone: 'busy', detail: doc.active_version != null ? 'Updating - the previous version stays searchable' : undefined }
    case 'failed':
      return { label: labels.failed, tone: 'bad', detail: doc.last_error ?? undefined }
    case 'indexed':
      if (doc.stale) return { label: 'Needs reindex', tone: 'warn', detail: 'Indexed with different processing settings' }
      if (doc.last_error) return { label: 'Shelved', tone: 'warn', detail: doc.last_error }
      return { label: labels.indexed, tone: 'ok' }
  }
}

export const isBusy = (docs: Pick<DocumentInfo, 'processing'>[]): boolean => docs.some((d) => d.processing)

export function answerTone(status: AnswerStatus): Tone {
  return status === 'answered' ? 'ok' : status === 'conflict' ? 'conflict' : status === 'insufficient' ? 'warn' : 'bad'
}

export function verdictLabel(v: Verdict): string {
  return v === 'sufficient' ? 'Strong evidence' : v === 'weak' ? 'Partial evidence' : 'Not enough evidence'
}

export function statusHeadline(status: AnswerStatus): string {
  switch (status) {
    case 'answered':
      return 'Answer'
    case 'conflict':
      return 'The sources disagree'
    case 'insufficient':
      return 'Not enough evidence'
    case 'error':
      return 'Something went wrong'
  }
}

/** Sort: busy and failed documents first (they need attention), then newest first. */
export function sortDocuments<T extends Pick<DocumentInfo, 'status' | 'updated_at' | 'name'>>(docs: T[]): T[] {
  const rank = (d: T) => (d.status === 'failed' ? 0 : d.status === 'processing' || d.status === 'queued' ? 1 : 2)
  return [...docs].sort((a, b) => rank(a) - rank(b) || b.updated_at.localeCompare(a.updated_at) || a.name.localeCompare(b.name))
}
