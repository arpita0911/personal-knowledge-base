// Pure-logic tests, run with Node's built-in runner (no dependencies): `npm test`
import assert from 'node:assert/strict'
import { test } from 'node:test'

import type { ArmResult, Citation } from '../api/types.ts'
import { groupByDocument, highlightParts, splitAnswer } from './citations.ts'
import { describePassage, fileTypeOf, formatBytes, formatDate, formatDuration, formatRelative, percent, pluralize, stripExtension } from './format.ts'
import { ARM_ORDER, barFraction, bestArms, formatMetricValue, heatLevel, improvement, METRICS, metricsInGroup, GROUPS } from './metrics.ts'
import { answerTone, docBadge, isBusy, sortDocuments, statusHeadline, verdictLabel } from './status.ts'

const cite = (n: number, doc = 'd1', name = 'a.pdf'): Citation => ({
  n, chunk_id: `${doc}:v1:000${n}`, document_id: doc, document_name: name, version: 1, page: n, heading: '', excerpt: 'x', highlight: 'x', sentences: [0], doc_date: null,
})

test('formatBytes', () => {
  assert.equal(formatBytes(0), '0 B')
  assert.equal(formatBytes(1023), '1023 B')
  assert.equal(formatBytes(1536), '1.5 KB')
  assert.equal(formatBytes(10 * 1024 * 1024), '10 MB')
  assert.equal(formatBytes(null), '')
  assert.equal(formatBytes(-1), '')
})

test('formatDuration', () => {
  assert.equal(formatDuration(0.2), '<1 ms')
  assert.equal(formatDuration(250), '250 ms')
  assert.equal(formatDuration(2500), '2.5 s')
  assert.equal(formatDuration(42000), '42 s')
  assert.equal(formatDuration(125000), '2 min 5 s')
  assert.equal(formatDuration(null), '-')
})

test('formatDate and formatRelative', () => {
  assert.equal(formatDate('2025-03-12'), '12 Mar 2025')
  assert.equal(formatDate('2025-03-12T23:30:00+00:00'), '12 Mar 2025')
  assert.equal(formatDate('nonsense'), '')
  assert.equal(formatDate(null), '')
  const now = new Date('2025-03-12T12:00:00Z')
  assert.equal(formatRelative('2025-03-12T11:59:40Z', now), 'just now')
  assert.equal(formatRelative('2025-03-12T11:30:00Z', now), '30 min ago')
  assert.equal(formatRelative('2025-03-12T08:00:00Z', now), '4 h ago')
  assert.equal(formatRelative('2025-03-10T12:00:00Z', now), '2 d ago')
  assert.equal(formatRelative('2024-01-02T00:00:00Z', now), '2 Jan 2024')
})

test('small formatters', () => {
  assert.equal(pluralize(1, 'document'), '1 document')
  assert.equal(pluralize(3, 'document'), '3 documents')
  assert.equal(pluralize(2, 'library', 'libraries'), '2 libraries')
  assert.equal(percent(0.456, 1), '45.6%')
  assert.equal(percent(null), '-')
  assert.equal(fileTypeOf('Notes.PDF'), 'pdf')
  assert.equal(fileTypeOf('a.markdown'), 'md')
  assert.equal(fileTypeOf('photo.png'), null)
  assert.equal(stripExtension('my.notes.md'), 'my.notes')
  assert.equal(stripExtension('.hidden'), '.hidden')
  assert.equal(describePassage(3, 'Methods'), 'p. 3 · Methods')
  assert.equal(describePassage(null, 'Intro'), 'Intro')
  assert.equal(describePassage(null, ''), 'whole document')
})

test('splitAnswer groups adjacent markers and keeps unknown ones as text', () => {
  const segs = splitAnswer('Rate is 0.01. [1][2] Also see [9] and later [2].', [cite(1), cite(2)])
  assert.deepEqual(segs, [
    { kind: 'text', text: 'Rate is 0.01.' + ' ' },
    { kind: 'cite', numbers: [1, 2] },
    { kind: 'text', text: ' Also see [9] and later ' },
    { kind: 'cite', numbers: [2] },
    { kind: 'text', text: '.' },
  ])
  assert.deepEqual(splitAnswer('plain', []), [{ kind: 'text', text: 'plain' }])
  assert.deepEqual(splitAnswer('', [cite(1)]), [])
  assert.deepEqual(splitAnswer('[1] only', [cite(1)]), [{ kind: 'cite', numbers: [1] }, { kind: 'text', text: ' only' }])
})

test('highlightParts finds exact and whitespace-tolerant matches', () => {
  assert.deepEqual(highlightParts('One. Two three. Four.', 'Two three.'), { before: 'One. ', mark: 'Two three.', after: ' Four.' })
  assert.deepEqual(highlightParts('One.\nTwo   three. Four.', 'two three.'), { before: 'One.\n', mark: 'Two   three.', after: ' Four.' })
  assert.deepEqual(highlightParts('abc', 'zzz'), { before: 'abc', mark: '', after: '' })
  assert.deepEqual(highlightParts('abc', ''), { before: 'abc', mark: '', after: '' })
  assert.equal(highlightParts('cost (usd) [1]', 'cost (usd) [1]').mark, 'cost (usd) [1]') // regex metacharacters are escaped
})

test('groupByDocument', () => {
  const g = groupByDocument([cite(1, 'a', 'A'), cite(2, 'b', 'B'), cite(3, 'a', 'A')])
  assert.deepEqual(g, [{ documentId: 'a', name: 'A', numbers: [1, 3] }, { documentId: 'b', name: 'B', numbers: [2] }])
})

test('document badges', () => {
  assert.deepEqual(docBadge({ status: 'indexed', stale: false, active_version: 1, last_error: null }), { label: 'Shelved', tone: 'ok' })
  assert.equal(docBadge({ status: 'indexed', stale: true, active_version: 1, last_error: null }).tone, 'warn')
  assert.equal(docBadge({ status: 'failed', stale: false, active_version: null, last_error: 'bad pdf' }).detail, 'bad pdf')
  assert.equal(docBadge({ status: 'processing', stale: false, active_version: 1, last_error: null }).detail?.includes('previous version'), true)
  assert.equal(docBadge({ status: 'queued', stale: false, active_version: null, last_error: null }).detail, undefined)
  assert.equal(docBadge({ status: 'indexed', stale: false, active_version: 1, last_error: 'Update failed' }).tone, 'warn')
})

test('status helpers and ordering', () => {
  assert.equal(isBusy([{ processing: false }, { processing: true }]), true)
  assert.equal(isBusy([]), false)
  assert.equal(answerTone('conflict'), 'conflict')
  assert.equal(answerTone('error'), 'bad')
  assert.equal(statusHeadline('insufficient'), 'Not enough evidence')
  assert.equal(verdictLabel('weak'), 'Partial evidence')
  const docs = [
    { name: 'b', status: 'indexed' as const, updated_at: '2025-01-02' },
    { name: 'a', status: 'indexed' as const, updated_at: '2025-01-03' },
    { name: 'c', status: 'failed' as const, updated_at: '2024-01-01' },
    { name: 'd', status: 'processing' as const, updated_at: '2024-06-01' },
  ]
  assert.deepEqual(sortDocuments(docs).map((d) => d.name), ['c', 'd', 'a', 'b'])
  assert.deepEqual(docs.map((d) => d.name), ['b', 'a', 'c', 'd']) // input is not mutated
})

const arm = (m: Record<string, number | null>): ArmResult => ({
  metrics: Object.fromEntries(Object.entries(m).map(([k, v]) => [k, { value: v, n: 10 }])), by_category: {}, n_records: 10,
})

test('metric catalogue is consistent', () => {
  const keys = METRICS.map((m) => m.key)
  assert.equal(new Set(keys).size, keys.length)
  for (const g of GROUPS) assert.ok(metricsInGroup(g).length > 0, g)
  assert.deepEqual(ARM_ORDER, ['A0', 'A1', 'A2', 'A3'])
})

test('best arms respect the direction of each metric and handle ties', () => {
  const recall = METRICS.find((m) => m.key === 'recall@5')!
  const unsupported = METRICS.find((m) => m.key === 'unsupported_rate')!
  const results = { A0: arm({ 'recall@5': 0.6, unsupported_rate: 0.3 }), A1: arm({ 'recall@5': 0.8, unsupported_rate: 0.2 }), A2: arm({ 'recall@5': 0.8, unsupported_rate: 0.2 }), A3: arm({ 'recall@5': 0.7, unsupported_rate: 0.05 }) }
  assert.deepEqual(bestArms(recall, results), ['A1', 'A2'])
  assert.deepEqual(bestArms(unsupported, results), ['A3'])
  assert.deepEqual(bestArms(recall, { A0: results.A0 }), []) // nothing to compare
  assert.deepEqual(bestArms(recall, { A0: arm({ 'recall@5': null }), A1: results.A1 }), [])
})

test('improvement is signed so that positive means better', () => {
  const recall = METRICS.find((m) => m.key === 'recall@5')!
  const failure = METRICS.find((m) => m.key === 'failure_rate')!
  assert.ok(Math.abs(improvement(recall, { value: 0.5, n: 1 }, { value: 0.7, n: 1 })! - 0.2) < 1e-9)
  assert.ok(Math.abs(improvement(failure, { value: 0.1, n: 1 }, { value: 0.04, n: 1 })! - 0.06) < 1e-9)
  assert.equal(improvement(recall, undefined, { value: 1, n: 1 }), null)
})

test('formatting and bars', () => {
  const lat = METRICS.find((m) => m.key === 'latency_total_p50_ms')!
  const rec = METRICS.find((m) => m.key === 'recall@5')!
  assert.equal(formatMetricValue(lat, { value: 850, n: 3 }), '850 ms')
  assert.equal(formatMetricValue(lat, { value: 12345, n: 3 }), '12.3 s')
  assert.equal(formatMetricValue(rec, { value: 0.8333, n: 3 }), '0.83')
  assert.equal(formatMetricValue(rec, undefined), 'n/a')
  assert.equal(formatMetricValue(rec, { value: null, n: 0 }), 'n/a')
  assert.equal(barFraction(0.5, 1), 0.5)
  assert.equal(barFraction(2, 1), 1)
  assert.equal(barFraction(null, 1), 0)
  assert.equal(barFraction(1, 0), 0)
  assert.equal(heatLevel(null), 0)
  assert.equal(heatLevel(0.1), 1)
  assert.equal(heatLevel(0.4), 2)
  assert.equal(heatLevel(0.6), 3)
  assert.equal(heatLevel(0.95), 4)
})
