import type { Arm, ArmResult, MetricValue } from '../api/types.ts'

export type MetricGroup = 'Retrieval' | 'Generation' | 'Reliability' | 'Operations'
export type MetricKind = 'unit' | 'ms' | 'seconds'

export interface MetricSpec {
  key: string
  label: string
  group: MetricGroup
  /** Plain-language definition shown under the label. */
  hint: string
  higherIsBetter: boolean
  kind: MetricKind
}

export const METRICS: MetricSpec[] = [
  { key: 'recall@5', label: 'Recall at 5', group: 'Retrieval', hint: 'Share of gold passages found in the top 5 results', higherIsBetter: true, kind: 'unit' },
  { key: 'recall@10', label: 'Recall at 10', group: 'Retrieval', hint: 'Share of gold passages found in the top 10 results', higherIsBetter: true, kind: 'unit' },
  { key: 'mrr', label: 'Mean reciprocal rank', group: 'Retrieval', hint: 'How early the first relevant passage appears', higherIsBetter: true, kind: 'unit' },
  { key: 'ndcg@10', label: 'nDCG at 10', group: 'Retrieval', hint: 'Ranking quality over the top 10 results', higherIsBetter: true, kind: 'unit' },
  { key: 'correctness', label: 'Answer correctness', group: 'Generation', hint: 'Answerable questions whose answer contains every key fact', higherIsBetter: true, kind: 'unit' },
  { key: 'faithfulness', label: 'Faithfulness', group: 'Generation', hint: 'Claims supported by the retrieved passages (deterministic proxy)', higherIsBetter: true, kind: 'unit' },
  { key: 'citation_precision', label: 'Citation precision', group: 'Generation', hint: 'Displayed citations that point at a gold passage', higherIsBetter: true, kind: 'unit' },
  { key: 'unsupported_rate', label: 'Unsupported claims', group: 'Generation', hint: 'Claim sentences not supported by the retrieved passages', higherIsBetter: false, kind: 'unit' },
  { key: 'abstention_recall', label: 'Refuses unanswerable', group: 'Reliability', hint: 'Unanswerable questions the system declined to answer', higherIsBetter: true, kind: 'unit' },
  { key: 'abstention_precision', label: 'Refusals that were right', group: 'Reliability', hint: 'Refusals that were on genuinely unanswerable questions', higherIsBetter: true, kind: 'unit' },
  { key: 'false_abstention', label: 'Refuses answerable', group: 'Reliability', hint: 'Answerable questions it wrongly declined', higherIsBetter: false, kind: 'unit' },
  { key: 'conflict_handled', label: 'Conflicts exposed', group: 'Reliability', hint: 'Conflicting-source questions answered as a conflict with both documents cited', higherIsBetter: true, kind: 'unit' },
  { key: 'latency_total_p50_ms', label: 'Response time (median)', group: 'Operations', hint: 'Median time from question to answer', higherIsBetter: false, kind: 'ms' },
  { key: 'latency_total_p95_ms', label: 'Response time (95th)', group: 'Operations', hint: 'Slowest 5% of questions', higherIsBetter: false, kind: 'ms' },
  { key: 'latency_generate_p50_ms', label: 'Generation time (median)', group: 'Operations', hint: 'Time spent in the language model', higherIsBetter: false, kind: 'ms' },
  { key: 'failure_rate', label: 'Failed runs', group: 'Operations', hint: 'Questions that ended in an error', higherIsBetter: false, kind: 'unit' },
]

export const GROUPS: MetricGroup[] = ['Retrieval', 'Generation', 'Reliability', 'Operations']
export const ARM_ORDER: Arm[] = ['A0', 'A1', 'A2', 'A3']

export const ARM_NAMES: Record<Arm, string> = {
  A0: 'Dense',
  A1: 'Hybrid',
  A2: 'Hybrid + rerank',
  A3: 'Evidence-aware',
}

export function metricsInGroup(group: MetricGroup): MetricSpec[] {
  return METRICS.filter((m) => m.group === group)
}

export function formatMetricValue(spec: MetricSpec, m: MetricValue | undefined): string {
  if (!m || m.value == null) return 'n/a'
  if (spec.kind === 'ms') return m.value >= 1000 ? `${(m.value / 1000).toFixed(1)} s` : `${Math.round(m.value)} ms`
  if (spec.kind === 'seconds') return `${m.value.toFixed(1)} s`
  return m.value.toFixed(2)
}

/** Arms ranked best-first on one metric; arms without a value are left out. Ties share the best marker. */
export function bestArms(spec: MetricSpec, results: Partial<Record<Arm, ArmResult>>): Arm[] {
  const vals = ARM_ORDER.flatMap((arm) => {
    const v = results[arm]?.metrics[spec.key]?.value
    return v == null ? [] : [{ arm, v }]
  })
  if (vals.length < 2) return []
  const best = spec.higherIsBetter ? Math.max(...vals.map((x) => x.v)) : Math.min(...vals.map((x) => x.v))
  return vals.filter((x) => Math.abs(x.v - best) < 1e-9).map((x) => x.arm)
}

/** Largest value over all arms, used to scale bars of one row to the same axis. */
export function axisMax(spec: MetricSpec, results: Partial<Record<Arm, ArmResult>>): number {
  const vals = ARM_ORDER.map((a) => results[a]?.metrics[spec.key]?.value).filter((v): v is number => v != null)
  if (spec.kind === 'unit') return 1
  return vals.length ? Math.max(...vals) * 1.05 || 1 : 1
}

/** Fractional bar length in [0, 1]. */
export function barFraction(value: number | null | undefined, max: number): number {
  if (value == null || !Number.isFinite(value) || max <= 0) return 0
  return Math.min(1, Math.max(0, value / max))
}

/** Signed difference between two arms on one metric, phrased so that positive always means "better". */
export function improvement(spec: MetricSpec, from: MetricValue | undefined, to: MetricValue | undefined): number | null {
  if (!from || !to || from.value == null || to.value == null) return null
  const d = to.value - from.value
  return spec.higherIsBetter ? d : -d
}

/** Heat level 0-4 for a correctness cell (used for the category table shading). */
export function heatLevel(value: number | null | undefined): 0 | 1 | 2 | 3 | 4 {
  if (value == null) return 0
  if (value < 0.25) return 1
  if (value < 0.5) return 2
  if (value < 0.8) return 3
  return 4
}

export const CATEGORY_LABELS: Record<string, string> = {
  single_fact: 'Single fact',
  terminology: 'Terminology',
  multi_section: 'Multi-section',
  cross_document: 'Cross-document',
  comparison: 'Comparison',
  unanswerable: 'Unanswerable',
  conflict: 'Conflicting',
}
