import type { Citation } from '../api/types.ts'

export type Segment = { kind: 'text'; text: string } | { kind: 'cite'; numbers: number[] }

const GROUP = /(?:\[\d+\]\s*)+/g

/** Split answer text into plain runs and citation groups. "[1][2]" and "[1] [2]" become one group. Numbers without a
 *  matching citation are kept as text so a stray "[7]" is never rendered as a clickable source. */
export function splitAnswer(text: string, citations: Pick<Citation, 'n'>[]): Segment[] {
  const known = new Set(citations.map((c) => c.n))
  const out: Segment[] = []
  let last = 0
  const push = (kind: 'text', t: string) => {
    if (!t) return
    const prev = out[out.length - 1]
    if (prev && prev.kind === 'text') prev.text += t
    else out.push({ kind, text: t })
  }
  for (const m of text.matchAll(GROUP)) {
    const start = m.index ?? 0
    const nums = [...m[0].matchAll(/\[(\d+)\]/g)].map((x) => Number(x[1]))
    if (!nums.every((n) => known.has(n))) continue // leave unknown markers as text
    push('text', text.slice(last, start))
    const trailingSpace = /\s$/.test(m[0]) ? ' ' : ''
    out.push({ kind: 'cite', numbers: [...new Set(nums)] })
    last = start + m[0].length
    if (trailingSpace) push('text', ' ')
  }
  push('text', text.slice(last))
  return out
}

/** Split an excerpt into text before / the highlighted sentence / text after (case-insensitive, whitespace-tolerant). */
export function highlightParts(excerpt: string, highlight: string): { before: string; mark: string; after: string } {
  const h = highlight.trim()
  if (!h) return { before: excerpt, mark: '', after: '' }
  const idx = excerpt.indexOf(h)
  if (idx >= 0) return { before: excerpt.slice(0, idx), mark: h, after: excerpt.slice(idx + h.length) }
  const pattern = h.split(/\s+/).map(escapeRegExp).join('\\s+')
  const m = new RegExp(pattern, 'i').exec(excerpt)
  if (!m) return { before: excerpt, mark: '', after: '' }
  return { before: excerpt.slice(0, m.index), mark: m[0], after: excerpt.slice(m.index + m[0].length) }
}

function escapeRegExp(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

/** Citations grouped by document (for the "sources" strip): document name -> citation numbers, in citation order. */
export function groupByDocument(citations: Citation[]): { documentId: string; name: string; numbers: number[] }[] {
  const map = new Map<string, { documentId: string; name: string; numbers: number[] }>()
  for (const c of citations) {
    const g = map.get(c.document_id) ?? { documentId: c.document_id, name: c.document_name, numbers: [] }
    g.numbers.push(c.n)
    map.set(c.document_id, g)
  }
  return [...map.values()]
}
