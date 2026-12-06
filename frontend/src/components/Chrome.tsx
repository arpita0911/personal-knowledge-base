import { useState } from 'react'
import type { FormEvent } from 'react'

import type { Collection, Health } from '../api/types.ts'
import { Dewey, Icon } from '../pixel/PixelArt.tsx'
import type { Theme } from '../lib/theme.ts'

export type View = 'library' | 'ask' | 'evaluation'

const NAV: { view: View; label: string; icon: 'library' | 'ask' | 'chart' }[] = [
  { view: 'library', label: 'Library', icon: 'library' },
  { view: 'ask', label: 'Ask', icon: 'ask' },
  { view: 'evaluation', label: 'Experiments', icon: 'chart' },
]

interface SidebarProps {
  view: View
  onNavigate: (v: View) => void
  health: Health | null
  collections: Collection[]
  totalDocuments: number
  activeCollection: string | null
  onSelectCollection: (id: string | null) => void
  onCreateCollection: (name: string) => Promise<void> | void
  theme: Theme
  onToggleTheme: () => void
}

export function Sidebar(p: SidebarProps) {
  const [adding, setAdding] = useState(false)
  const [name, setName] = useState('')

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    const n = name.trim()
    if (!n) return
    await p.onCreateCollection(n)
    setName('')
    setAdding(false)
  }

  const h = p.health
  const ollamaOk = h ? h.ollama.reachable && h.ollama.model_present : null
  const indexOk = h ? h.embedding.library_installed && h.vector_store.library_installed : null

  return (
    <aside className="sidebar" aria-label="Main">
      <div className="brand">
        <div className="brand-mark">
          <Dewey scale={3} label="Dewey the library cat" />
        </div>
        <div>
          <div className="brand-name">Marginalia</div>
          <div className="brand-tag">your reading room</div>
        </div>
      </div>

      <nav className="nav" aria-label="Sections">
        {NAV.map((n) => (
          <button key={n.view} type="button" className="nav-item" aria-current={p.view === n.view ? 'page' : undefined} onClick={() => p.onNavigate(n.view)}>
            <Icon name={n.icon} className="nav-icon" />
            <span className="label">{n.label}</span>
            {n.view === 'library' && p.totalDocuments > 0 ? <span className="nav-count">{p.totalDocuments}</span> : null}
          </button>
        ))}
      </nav>

      <section className="side-section" aria-label="Shelves">
        <div className="side-heading">
          <span>Shelves</span>
          <button type="button" className="btn btn-icon" style={{ color: 'inherit', width: 28, height: 28 }} onClick={() => setAdding((v) => !v)} aria-label="New shelf" aria-expanded={adding}>
            <Icon name="plus" scale={1} />
          </button>
        </div>
        <button type="button" className="shelf-item" aria-pressed={p.activeCollection === null} onClick={() => { p.onSelectCollection(null); p.onNavigate('library') }}>
          <Icon name="shelf" scale={1} />
          <span className="name">All documents</span>
          <span className="count">{p.totalDocuments}</span>
        </button>
        {p.collections.map((c) => (
          <button key={c.id} type="button" className="shelf-item" aria-pressed={p.activeCollection === c.id} onClick={() => { p.onSelectCollection(c.id); p.onNavigate('library') }}>
            <Icon name="tag" scale={1} />
            <span className="name">{c.name}</span>
            <span className="count">{c.document_count}</span>
          </button>
        ))}
        {adding ? (
          <form className="shelf-add" onSubmit={submit}>
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Name the shelf" aria-label="Shelf name" maxLength={60} autoFocus />
            <button type="submit" className="btn btn-icon" style={{ color: 'inherit', width: 30, height: 30 }} aria-label="Add shelf">
              <Icon name="check" scale={1} />
            </button>
          </form>
        ) : null}
      </section>

      <div className="side-foot">
        <div className="health-row" title={h?.ollama.error ?? undefined}>
          <span className="dot" data-ok={ollamaOk === null ? undefined : String(ollamaOk)} />
          <span>{ollamaOk === null ? 'Checking the model...' : ollamaOk ? `Model ready (${h?.llm_model})` : h?.ollama.reachable ? 'Model not installed' : 'Ollama is not running'}</span>
        </div>
        <div className="health-row">
          <span className="dot" data-ok={indexOk === null ? undefined : String(indexOk)} />
          <span>{indexOk === null ? 'Checking the index...' : indexOk ? `${h?.library.chunks ?? 0} passages indexed` : 'Index libraries missing'}</span>
        </div>
        <button type="button" className="theme-toggle" onClick={p.onToggleTheme} aria-label={`Switch to ${p.theme === 'dark' ? 'light' : 'dark'} theme`}>
          <Icon name={p.theme === 'dark' ? 'sun' : 'moon'} scale={1} />
          {p.theme === 'dark' ? 'Daylight' : 'Lamplight'}
        </button>
      </div>
    </aside>
  )
}
