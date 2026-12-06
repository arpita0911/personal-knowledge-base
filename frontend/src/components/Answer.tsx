import { Fragment, useEffect, useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'

import type { Arm, Citation, HistoryItem, QueryResponse } from '../api/types.ts'
import { Dewey, Icon, PixelArt, PixelRule, Sparkle } from '../pixel/PixelArt.tsx'
import { MAGNIFIER, STAMP_CHECK } from '../pixel/sprites.ts'
import { groupByDocument, highlightParts, splitAnswer } from '../lib/citations.ts'
import { describePassage, formatDate, formatDuration, formatRelative } from '../lib/format.ts'
import { ARM_NAMES } from '../lib/arms.ts'
import { statusHeadline, verdictLabel } from '../lib/status.ts'
import { ToneStamp } from './Common.tsx'

// ---- welcome ---------------------------------------------------------------------------------------------------------------------------
export function Welcome({ hasDocuments, suggestions, onPick }: { hasDocuments: boolean; suggestions: string[]; onPick: (q: string) => void }) {
  return (
    <section className="welcome">
      <div className="welcome-row">
        <Dewey scale={6} label="Dewey the library cat" />
        <div className="welcome-bubble">
          {hasDocuments ? (
            <>
              Ask me anything about your documents. I will <em>show my sources</em>, and I will say so when they do not know.
            </>
          ) : (
            <>
              The shelves are empty. Add a document in the <em>Library</em> first, then come back with a question.
            </>
          )}
        </div>
      </div>
      {hasDocuments && suggestions.length ? (
        <div className="suggestions" role="list" aria-label="Question ideas">
          {suggestions.map((s) => (
            <button key={s} type="button" role="listitem" className="chip" onClick={() => onPick(s)}>
              {s}
            </button>
          ))}
        </div>
      ) : null}
    </section>
  )
}

// ---- a single citation slip -----------------------------------------------------------------------------------------------------------
function Slip({ c, open, onToggle, slipRef }: { c: Citation; open: boolean; onToggle: () => void; slipRef: (el: HTMLElement | null) => void }) {
  const parts = highlightParts(c.excerpt, c.highlight)
  return (
    <article className="slip" data-open={open} id={`slip-${c.n}`} ref={slipRef} aria-label={`Source ${c.n}: ${c.document_name}`}>
      <div className="slip-head">
        <span className="slip-n">{c.n}</span>
        <div className="slip-title">
          <strong>{c.document_name}</strong>
          <span className="slip-where">
            {describePassage(c.page, c.heading)}
            {c.doc_date ? ` · dated ${formatDate(c.doc_date)}` : ''}
            {c.version > 1 ? ` · version ${c.version}` : ''}
          </span>
        </div>
      </div>
      {open ? (
        <div className="excerpt" tabIndex={0} aria-label="Evidence passage">
          {parts.before}
          {parts.mark ? <mark>{parts.mark}</mark> : null}
          {parts.after}
        </div>
      ) : (
        <p className="slip-quote">{c.highlight || c.excerpt}</p>
      )}
      <div className="slip-actions">
        <button type="button" className="btn btn-quiet" onClick={onToggle} aria-expanded={open}>
          <Icon name={open ? 'down' : 'right'} scale={1} /> {open ? 'Hide passage' : 'Read the passage'}
        </button>
      </div>
    </article>
  )
}

// ---- how the system judged the evidence -------------------------------------------------------------------------------------------
function Meter({ label, value, low, high }: { label: string; value: number; low: number; high: number }) {
  const pct = Math.max(0, Math.min(1, value)) * 100
  return (
    <div>
      <div className="meter-label">
        <span>{label}</span>
        <span>{value.toFixed(2)}</span>
      </div>
      <div className="meter" role="img" aria-label={`${label} ${value.toFixed(2)}; lower threshold ${low.toFixed(2)}, upper threshold ${high.toFixed(2)}`}>
        <div className="meter-fill" style={{ width: `${pct}%` }} />
        <div className="meter-tick" style={{ left: `${Math.min(1, low) * 100}%` }} title={`lower threshold ${low.toFixed(2)}`} />
        <div className="meter-tick" style={{ left: `${Math.min(1, high) * 100}%` }} title={`upper threshold ${high.toFixed(2)}`} />
      </div>
    </div>
  )
}

function Inspector({ r }: { r: QueryResponse }) {
  const a = r.assessment
  const timings = Object.entries(r.timings_ms)
  return (
    <details className="inspector">
      <summary>
        <PixelArt art={MAGNIFIER} scale={2} />
        How this answer was built
      </summary>
      <div className="inspector-body">
        <p className="muted" style={{ margin: 0, fontSize: 14 }}>
          Configuration {r.arm}, {ARM_NAMES[r.arm]}.{r.models.llm ? ` Model ${r.models.llm}.` : ''}
          {r.verification
            ? r.verification.enforced
              ? ` Citation check: ${r.verification.supported} supported, ${r.verification.removed} removed.`
              : ' Citation check was not applied in this configuration.'
            : ''}
        </p>
        {a ? (
          <>
            <div>
              <strong>{verdictLabel(a.verdict)}</strong>
              {a.calibrated ? null : <span className="muted"> (default thresholds, not calibrated)</span>}
              {a.reasons.length ? (
                <ul className="reasons" style={{ margin: '6px 0 0', paddingLeft: 18, color: 'var(--ink-2)', fontSize: 14 }}>
                  {a.reasons.map((x) => (
                    <li key={x}>{x}</li>
                  ))}
                </ul>
              ) : null}
            </div>
            <div className="meter-grid">
              <Meter label="Relevance" value={a.relevance} low={a.thresholds.t_low} high={a.thresholds.t_high} />
              <Meter label="Coverage" value={a.coverage} low={a.thresholds.c_low} high={a.thresholds.c_high} />
            </div>
          </>
        ) : null}
        {r.retrieved.length ? (
          <div style={{ overflowX: 'auto' }}>
            <table className="passages">
              <thead>
                <tr>
                  <th scope="col">#</th>
                  <th scope="col">Passage</th>
                  <th scope="col">Used</th>
                </tr>
              </thead>
              <tbody>
                {r.retrieved.map((p) => (
                  <tr key={p.chunk_id}>
                    <td>{p.rank}</td>
                    <td className="excerpt-cell">
                      <strong>{p.document_name}</strong> <span className="muted">{describePassage(p.page, p.heading)}</span>
                      <div>{p.excerpt}</div>
                    </td>
                    <td>{p.cited ? 'cited' : ''}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
        {timings.length ? (
          <div className="timings" aria-label="Timings">
            {timings.map(([k, v]) => (
              <span key={k}>
                {k.replace(/_/g, ' ')} {formatDuration(v)}
              </span>
            ))}
          </div>
        ) : null}
      </div>
    </details>
  )
}

// ---- one answered question ---------------------------------------------------------------------------------------------------------------
export function AnswerView({ r }: { r: QueryResponse }) {
  const [openN, setOpenN] = useState<number | null>(null)
  const slipEls = useRef(new Map<number, HTMLElement>())

  const focusSlip = (n: number) => {
    setOpenN((cur) => (cur === n ? null : n))
    requestAnimationFrame(() => slipEls.current.get(n)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }))
  }

  const segments = splitAnswer(r.answer, r.citations)
  const groups = groupByDocument(r.citations)

  // Conflict: put the first two distinct documents side by side.
  const sides = r.status === 'conflict' ? groups.slice(0, 2).map((g) => r.citations.find((c) => c.n === g.numbers[0])!) : []

  const otherCitations = r.citations.filter((c) => !sides.some((s) => s.n === c.n))

  return (
    <div>
      {r.status === 'error' && r.error ? (
        <div className="banner" data-tone="bad" role="alert">
          <Dewey mood="asleep" scale={4} />
          <div>
            <h2>{statusHeadline('error')}</h2>
            <p>{r.error.message}</p>
            {r.error.hint ? <p>{r.error.hint}</p> : null}
          </div>
        </div>
      ) : null}

      {r.status === 'insufficient' ? (
        <div className="banner" data-tone="warn" role="status">
          <PixelArt art={MAGNIFIER} scale={5} />
          <div>
            <h2>{statusHeadline('insufficient')}</h2>
            <p>{r.answer || 'Your documents do not contain enough to answer this reliably, so I would rather not guess.'}</p>
            {r.assessment?.verdict === 'insufficient' && r.assessment.reasons.length ? (
              <ul className="reasons">
                {r.assessment.reasons.map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
            ) : null}
          </div>
        </div>
      ) : null}

      {r.status === 'conflict' ? (
        <div className="banner" data-tone="conflict" role="status">
          <Sparkle scale={4} />
          <div style={{ flex: 1, minWidth: 0 }}>
            <h2>{statusHeadline('conflict')}</h2>
            <p>{r.conflict_note || 'Two of your documents give different answers. Both are shown below.'}</p>
            {sides.length === 2 ? (
              <div className="versus">
                {sides.map((c, i) => (
                  <Fragment key={c.n}>
                    {i === 1 ? (
                      <span className="vs" aria-hidden="true">
                        <Sparkle scale={3} />
                      </span>
                    ) : null}
                    <Slip c={c} open={openN === c.n} onToggle={() => focusSlip(c.n)} slipRef={(el) => (el ? slipEls.current.set(c.n, el) : slipEls.current.delete(c.n))} />
                  </Fragment>
                ))}
              </div>
            ) : null}
          </div>
        </div>
      ) : null}

      {r.status === 'answered' || r.status === 'conflict' ? (
        <div className="answer-card" style={r.status === 'conflict' ? { marginTop: 16 } : undefined}>
          <p className="answer-text">
            {segments.map((s, i) =>
              s.kind === 'text' ? (
                <span key={i}>{s.text}</span>
              ) : (
                <span key={i}>
                  {s.numbers.map((n) => (
                    <button key={n} type="button" className="cite" aria-pressed={openN === n} aria-label={`Show source ${n}`} onClick={() => focusSlip(n)}>
                      {n}
                    </button>
                  ))}
                </span>
              ),
            )}
          </p>
          <div className="answer-foot">
            {r.status === 'answered' ? (
              <ToneStamp tone="ok">
                <PixelArt art={STAMP_CHECK} scale={1} /> {r.verification?.enforced ? 'Citations checked' : 'Answered'}
              </ToneStamp>
            ) : (
              <ToneStamp tone="conflict">Conflicting sources</ToneStamp>
            )}
            <span>{groups.length ? `${groups.length} ${groups.length === 1 ? 'document' : 'documents'}, ${r.citations.length} ${r.citations.length === 1 ? 'passage' : 'passages'}` : null}</span>
            <span>{formatDuration(r.timings_ms.total)}</span>
          </div>
        </div>
      ) : null}

      {r.warnings.length ? (
        <ul className="reasons" style={{ margin: '12px 0 0', paddingLeft: 18, color: 'var(--ink-2)', fontSize: 14 }}>
          {r.warnings.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      ) : null}

      {otherCitations.length ? (
        <>
          <h2 className="sources-title">
            <PixelArt art={STAMP_CHECK} scale={2} /> {sides.length ? 'More sources' : 'Sources'}
          </h2>
          <div className="slips">
            {otherCitations.map((c) => (
              <Slip key={c.n} c={c} open={openN === c.n} onToggle={() => focusSlip(c.n)} slipRef={(el) => (el ? slipEls.current.set(c.n, el) : slipEls.current.delete(c.n))} />
            ))}
          </div>
        </>
      ) : null}

      {r.status !== 'error' ? <Inspector r={r} /> : null}
    </div>
  )
}

// ---- waiting ------------------------------------------------------------------------------------------------------------------------------
const STEPS = ['Leafing through your documents...', 'Picking the best passages...', 'Weighing the evidence...', 'Writing it up and checking the citations...']

export function Thinking() {
  const [i, setI] = useState(0)
  useEffect(() => {
    const t = setInterval(() => setI((x) => Math.min(x + 1, STEPS.length - 1)), 4000)
    return () => clearInterval(t)
  }, [])
  return (
    <div className="thinking" role="status" aria-live="polite">
      <Dewey scale={4} />
      <span className="step">{STEPS[i]}</span>
      <Sparkle scale={2} className="sparkle" />
    </div>
  )
}

// ---- composer -----------------------------------------------------------------------------------------------------------------------------
interface ComposerProps {
  value: string
  onChange: (v: string) => void
  onSubmit: () => void
  busy: boolean
  arm: Arm
  onArm: (a: Arm) => void
  arms: Record<Arm, string>
  scopeLabel: string
}

export function Composer({ value, onChange, onSubmit, busy, arm, onArm, arms, scopeLabel }: ComposerProps) {
  const ta = useRef<HTMLTextAreaElement>(null)
  useEffect(() => {
    const el = ta.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 220) + 'px'
  }, [value])

  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      if (!busy && value.trim()) onSubmit()
    }
  }

  return (
    <div className="composer-wrap">
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault()
          if (!busy && value.trim()) onSubmit()
        }}
      >
        <textarea ref={ta} value={value} onChange={(e) => onChange(e.target.value)} onKeyDown={onKey} rows={1} placeholder="Ask your documents..." aria-label="Your question" maxLength={2000} />
        <div className="composer-bar">
          <label className="muted" style={{ fontSize: 13 }}>
            <span className="sr-only">Retrieval configuration</span>
            <select className="select" value={arm} onChange={(e) => onArm(e.target.value as Arm)} aria-label="Retrieval configuration">
              {(Object.keys(arms) as Arm[]).map((a) => (
                <option key={a} value={a}>
                  {a} - {ARM_NAMES[a]}
                </option>
              ))}
            </select>
          </label>
          <span className="muted" style={{ fontSize: 13 }}>
            Searching {scopeLabel}
          </span>
          <span className="hint">Enter to ask, Shift+Enter for a new line</span>
          <button type="submit" className="btn btn-primary" disabled={busy || !value.trim()}>
            <Icon name="ask" scale={1} /> {busy ? 'Thinking...' : 'Ask'}
          </button>
        </div>
      </form>
    </div>
  )
}

// ---- history ------------------------------------------------------------------------------------------------------------------------------
/** Earlier questions in a drawer on the right (native <dialog>: Escape, focus handling and a backdrop click all close it). */
export function HistoryDrawer({ open, items, onClose, onOpen, onClear }: { open: boolean; items: HistoryItem[]; onClose: () => void; onOpen: (id: string) => void; onClear: () => void }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const d = ref.current
    if (!d) return
    if (open && !d.open) d.showModal()
    if (!open && d.open) d.close()
  }, [open])
  return (
    <dialog
      ref={ref}
      className="drawer"
      aria-label="Earlier questions"
      onClose={onClose}
      onClick={(e) => {
        if (e.target === ref.current) onClose()
      }}
    >
      {open ? (
        <div className="history">
          <div className="drawer-head">
            <h2>Earlier questions</h2>
            <button type="button" className="btn btn-icon" onClick={onClose} aria-label="Close">
              <Icon name="close" />
            </button>
          </div>
          {items.length === 0 ? (
            <p className="muted" style={{ fontSize: 14 }}>
              Questions you ask will be kept here, on this computer only.
            </p>
          ) : (
            <>
              <PixelRule motif="heart" />
              <ul>
                {items.map((h) => (
                  <li key={h.id}>
                    <button type="button" onClick={() => onOpen(h.id)}>
                      <div className="hq">{h.question}</div>
                      <div className="hm">
                        {h.status === 'answered' ? 'answered' : h.status === 'insufficient' ? 'not enough evidence' : h.status} · {formatRelative(h.created_at)}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
              <button type="button" className="btn btn-quiet" style={{ marginTop: 10, width: 'auto' }} onClick={onClear}>
                <Icon name="trash" scale={1} /> Clear history
              </button>
            </>
          )}
        </div>
      ) : null}
    </dialog>
  )
}
