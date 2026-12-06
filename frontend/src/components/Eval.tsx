import type { Arm, ArmResult, EvalRun, EvalRunSummary } from '../api/types.ts'
import { Icon, PixelArt } from '../pixel/PixelArt.tsx'
import { STAR } from '../pixel/sprites.ts'
import { formatDate, formatDuration } from '../lib/format.ts'
import {
  ARM_NAMES, CATEGORY_LABELS, GROUPS, axisMax, barFraction, bestArms, formatMetricValue, heatLevel, metricsInGroup,
} from '../lib/metrics.ts'

export function RunPicker({ runs, value, onChange }: { runs: EvalRunSummary[]; value: string | null; onChange: (id: string) => void }) {
  return (
    <div className="run-picker">
      <label htmlFor="run-select" style={{ fontWeight: 600 }}>
        Experiment run
      </label>
      <select id="run-select" className="select" value={value ?? ''} onChange={(e) => onChange(e.target.value)}>
        {runs.map((r) => (
          <option key={r.run_id} value={r.run_id}>
            {(r.label || r.run_id) + (r.created_utc ? ` - ${formatDate(r.created_utc)}` : '') + (r.complete ? '' : ' (incomplete)')}
          </option>
        ))}
      </select>
    </div>
  )
}

export function ArmLegend({ arms }: { arms: Arm[] }) {
  return (
    <div className="arm-legend" aria-label="Configurations">
      {arms.map((a) => (
        <span key={a}>
          <i className="swatch" data-arm={a} />
          {a} {ARM_NAMES[a]}
        </span>
      ))}
    </div>
  )
}

export function MetricGroups({ results, arms }: { results: Partial<Record<Arm, ArmResult>>; arms: Arm[] }) {
  return (
    <>
      {GROUPS.map((g) => (
        <section key={g} className="metric-group" aria-label={g}>
          <h2>{g}</h2>
          {metricsInGroup(g).map((spec) => {
            const ranked = bestArms(spec, results)
            const best = ranked.length === arms.length ? [] : ranked // a tie between every arm is not a win
            const max = axisMax(spec, results)
            return (
              <div key={spec.key} className="metric-row">
                <div className="metric-name">
                  <strong>{spec.label}</strong>
                  <span>
                    {spec.hint}
                    {spec.higherIsBetter ? '' : ' (lower is better)'}
                  </span>
                </div>
                <div className="bars">
                  {arms.map((a) => {
                    const m = results[a]?.metrics[spec.key]
                    const isBest = best.includes(a)
                    const lo = m?.lo, hi = m?.hi
                    return (
                      <div key={a} className="bar-line" data-best={isBest}>
                        <span className="arm-name">{ARM_NAMES[a]}</span>
                        <div className="bar-track" role="img" aria-label={`${ARM_NAMES[a]} ${formatMetricValue(spec, m)}${m ? `, ${m.n} questions` : ''}`}>
                          <div className="bar-fill" data-arm={a} style={{ width: `${barFraction(m?.value, max) * 100}%` }} />
                          {lo != null && hi != null && barFraction(hi, max) - barFraction(lo, max) >= 0.03 ? <div className="ci" style={{ left: `${barFraction(lo, max) * 100}%`, width: `${Math.max(0, barFraction(hi, max) - barFraction(lo, max)) * 100}%` }} title={`95% interval ${lo.toFixed(2)} to ${hi.toFixed(2)}`} /> : null}
                        </div>
                        <span className="bar-value">{formatMetricValue(spec, m)}</span>
                        <span className="bar-best">{isBest ? <PixelArt art={STAR} scale={2} label="best" /> : null}</span>
                      </div>
                    )
                  })}
                </div>
              </div>
            )
          })}
        </section>
      ))}
    </>
  )
}

export function CategoryTable({ results, arms }: { results: Partial<Record<Arm, ArmResult>>; arms: Arm[] }) {
  const cats = [...new Set(arms.flatMap((a) => Object.keys(results[a]?.by_category ?? {})))]
  if (!cats.length) return null
  return (
    <section className="metric-group" aria-label="Correctness by question type">
      <h2>By question type</h2>
      <p className="muted" style={{ marginTop: 0, fontSize: 14 }}>
        Answer correctness per category. Darker means better; the number of questions is small, so read differences with care.
      </p>
      <div className="cat-wrap">
        <table className="cat-table">
          <thead>
            <tr>
              <th scope="col">Question type</th>
              {arms.map((a) => (
                <th key={a} scope="col">
                  {ARM_NAMES[a]}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {cats.map((c) => (
              <tr key={c}>
                <th scope="row">{CATEGORY_LABELS[c] ?? c}</th>
                {arms.map((a) => {
                  const m = results[a]?.by_category[c]?.correctness
                  return (
                    <td key={a} data-heat={heatLevel(m?.value)} title={m ? `${m.n} questions` : undefined}>
                      {m?.value == null ? 'n/a' : m.value.toFixed(2)}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

export function RunFacts({ run }: { run: EvalRun }) {
  const c = run.config
  const rows: [string, string | undefined][] = [
    ['Run', run.run_id],
    ['Date', formatDate(run.created_utc)],
    ['Questions', `${run.n_questions} (${run.split} split, ${run.repeats} ${run.repeats === 1 ? 'repeat' : 'repeats'})`],
    ['Language model', c.llm?.model ? `${c.llm.model}${c.llm.model_digest ? ` (${c.llm.model_digest.slice(0, 12)})` : ''}` : undefined],
    ['Embedding model', c.embedder],
    ['Reranker', c.reranker ?? 'none'],
    ['Thresholds', c.thresholds ? (c.thresholds.calibrated ? 'calibrated on the dev split' : 'defaults (not calibrated)') : undefined],
    ['Prompt / chunking', c.versions ? Object.entries(c.versions).map(([k, v]) => `${k} ${v}`).join(', ') : undefined],
    ['Index fingerprint', run.environment?.index_fingerprint],
    ['Duration', run.duration_seconds != null ? formatDuration(run.duration_seconds * 1000) : undefined],
    ['Ingestion', run.ingestion ? `${formatDuration(run.ingestion.total_seconds * 1000)} total, ${run.ingestion.failed} failed` : undefined],
    ['MLflow', run.mlflow?.available ? 'logged' : 'not logged (MLflow unavailable)'],
  ]
  return (
    <section className="metric-group" aria-label="Run details">
      <h2>How this run was configured</h2>
      <dl className="facts">
        {rows
          .filter(([, v]) => v)
          .map(([k, v]) => (
            <div key={k} style={{ display: 'contents' }}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
      </dl>
    </section>
  )
}

export function RunNote({ run }: { run: EvalRun }) {
  const small = run.n_questions < 100
  return (
    <p className="run-note" role="note">
      <Icon name="warning" scale={1} /> {run.n_questions} questions is a small benchmark. Bars with a whisker show the 95% Wilson interval; when two whiskers overlap the difference may be chance.
      {small ? ' These figures describe this document collection and this machine only.' : ''}
    </p>
  )
}
