import { useEffect, useRef, useState } from 'react'

import { api, ApiError } from '../api/client.ts'
import type { AppSettings, Arm, Collection, DocumentInfo, HistoryItem, QueryResponse } from '../api/types.ts'
import { AnswerView, Composer, HistoryDrawer, Thinking, Welcome } from '../components/Answer.tsx'
import { PageHead } from '../components/Common.tsx'
import { Icon, PixelArt } from '../pixel/PixelArt.tsx'
import { BOOK } from '../pixel/sprites.ts'

export interface Turn {
  key: number
  question: string
  response: QueryResponse | null // null while pending
}

// Concrete questions that a passage can answer. (Vague ones such as "summarise my newest document" name no content to search for.)
const SUGGESTIONS = ['What skills or topics are mentioned in my documents?', 'What numbers, dates or deadlines appear in my documents?', 'Do any of my documents give different values for the same thing?']

function errorResponse(question: string, arm: Arm, e: unknown): QueryResponse {
  const err = e instanceof ApiError ? e : null
  return {
    question, arm, status: 'error', answer: '', conflict_note: null, citations: [], retrieved: [], assessment: null, verification: null,
    warnings: [], timings_ms: {}, models: {},
    error: { code: err?.code ?? 'unknown', message: err?.message ?? 'Something unexpected went wrong.', hint: err?.hint ?? '' },
  }
}

interface Props {
  docs: DocumentInfo[]
  collections: Collection[]
  activeCollection: string | null
  settings: AppSettings | null
}

export function AskView({ docs, collections, activeCollection, settings }: Props) {
  const [turns, setTurns] = useState<Turn[]>([])
  const [text, setText] = useState('')
  const [arm, setArm] = useState<Arm>('A3')
  const [history, setHistory] = useState<HistoryItem[]>([])
  const [historyOpen, setHistoryOpen] = useState(false)
  const nextKey = useRef(1)
  const endRef = useRef<HTMLDivElement>(null)
  const busy = turns.some((t) => t.response === null)
  const searchable = docs.filter((d) => d.chunk_count > 0)

  useEffect(() => {
    if (settings) setArm(settings.default_arm)
  }, [settings])
  const refreshHistory = () => api.history().then(setHistory).catch(() => setHistory([]))
  useEffect(() => {
    void refreshHistory()
  }, [])

  const scope = collections.find((c) => c.id === activeCollection)
  const scopeLabel = scope ? `shelf "${scope.name}"` : 'all documents'

  const ask = async (question: string) => {
    const q = question.trim()
    if (!q || busy) return
    const key = nextKey.current++
    setTurns((t) => [...t, { key, question: q, response: null }])
    setText('')
    let response: QueryResponse
    try {
      response = await api.query({ question: q, arm, collection_ids: activeCollection ? [activeCollection] : undefined })
    } catch (e) {
      response = errorResponse(q, arm, e)
    }
    setTurns((t) => t.map((x) => (x.key === key ? { ...x, response } : x)))
    void refreshHistory()
    requestAnimationFrame(() => endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }))
  }

  const openHistory = async (id: string) => {
    try {
      const { response } = await api.historyItem(id)
      setHistoryOpen(false)
      setTurns((t) => [...t, { key: nextKey.current++, question: response.question, response }])
    } catch (e) {
      setTurns((t) => [...t, { key: nextKey.current++, question: 'Earlier question', response: errorResponse('Earlier question', arm, e) }])
    }
  }

  return (
    <div className="page">
      <PageHead
        title="Ask your"
        accent="documents"
        sub="Answers come only from what you have shelved, with the passage behind every claim."
        art={<PixelArt art={BOOK} scale={4} />}
        actions={
          <button
            type="button"
            className="btn"
            onClick={() => {
              void refreshHistory()
              setHistoryOpen(true)
            }}
            aria-haspopup="dialog"
          >
            <Icon name="file" scale={1} /> Earlier questions{history.length ? ` (${history.length})` : ''}
          </button>
        }
      />
      <div className="ask-layout">
        <div className="ask-main">
          {turns.length === 0 ? <Welcome hasDocuments={searchable.length > 0} suggestions={SUGGESTIONS} onPick={(q) => setText(q)} /> : null}
          <div className="turns" aria-live="polite">
            {turns.map((t) => (
              <section key={t.key} aria-label={`Question: ${t.question}`}>
                <div className="q-wrap">
                  <h2 className="q-line">{t.question}</h2>
                </div>
                {t.response ? <AnswerView r={t.response} /> : <Thinking />}
              </section>
            ))}
          </div>
          <div ref={endRef} />
          <Composer
            value={text}
            onChange={setText}
            onSubmit={() => void ask(text)}
            busy={busy}
            arm={arm}
            onArm={setArm}
            arms={settings?.arms ?? { A0: '', A1: '', A2: '', A3: '' }}
            scopeLabel={scopeLabel}
          />
        </div>
        <HistoryDrawer
          open={historyOpen}
          items={history}
          onClose={() => setHistoryOpen(false)}
          onOpen={(id) => void openHistory(id)}
          onClear={() => {
            void api.clearHistory().then(refreshHistory)
          }}
        />
      </div>
    </div>
  )
}
