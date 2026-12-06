import { useEffect, useState } from 'react'

import { api, ApiError } from '../api/client.ts'
import type { Arm, EvalRun, EvalRunSummary } from '../api/types.ts'
import { ArmLegend, CategoryTable, MetricGroups, RunFacts, RunNote, RunPicker } from '../components/Eval.tsx'
import { EmptyState, PageHead } from '../components/Common.tsx'
import { PixelArt } from '../pixel/PixelArt.tsx'
import { FLOWER, TWO_BOOKS } from '../pixel/sprites.ts'
import { ARM_ORDER } from '../lib/metrics.ts'

export function EvaluationView() {
  const [runs, setRuns] = useState<EvalRunSummary[] | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [run, setRun] = useState<EvalRun | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .evalRuns()
      .then((r) => {
        setRuns(r)
        if (r.length) setSelected(r[0].run_id)
      })
      .catch((e: unknown) => {
        setRuns([])
        setError(e instanceof ApiError ? e.message : 'Could not load the experiment runs.')
      })
  }, [])

  useEffect(() => {
    if (!selected) return
    let live = true
    setRun(null)
    api
      .evalRun(selected)
      .then((r) => live && setRun(r))
      .catch((e: unknown) => live && setError(e instanceof ApiError ? e.message : 'Could not load this run.'))
    return () => {
      live = false
    }
  }, [selected])

  const arms: Arm[] = run ? ARM_ORDER.filter((a) => run.arms[a]) : []

  return (
    <div className="page">
      <PageHead
        title="Experiment"
        accent="results"
        sub="Four retrieval configurations, measured on the same labelled questions. Runs come from the evaluation harness, never from the app itself."
        art={<PixelArt art={FLOWER} scale={4} />}
      />

      {error ? (
        <p className="banner" data-tone="bad" role="alert" style={{ marginBottom: 20 }}>
          {error}
        </p>
      ) : null}

      {runs === null ? (
        <p className="muted">Looking for experiment runs...</p>
      ) : runs.length === 0 ? (
        <EmptyState art={TWO_BOOKS} title="No experiment has been run yet">
          Run <code>python -m pkb eval run</code> on a machine with the models installed. The finished run will appear here with every metric and its configuration.
        </EmptyState>
      ) : (
        <>
          <RunPicker runs={runs} value={selected} onChange={setSelected} />
          {run ? (
            <>
              <RunNote run={run} />
              <ArmLegend arms={arms} />
              <MetricGroups results={run.arms} arms={arms} />
              <CategoryTable results={run.arms} arms={arms} />
              <RunFacts run={run} />
            </>
          ) : error ? null : (
            <p className="muted">Opening the run...</p>
          )}
        </>
      )}
    </div>
  )
}
