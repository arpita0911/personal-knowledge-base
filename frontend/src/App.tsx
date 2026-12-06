import { useCallback, useEffect, useRef, useState } from 'react'

import { api, ApiError } from './api/client.ts'
import type { AppSettings, Collection, DocumentInfo, Health } from './api/types.ts'
import { Sidebar } from './components/Chrome.tsx'
import type { View } from './components/Chrome.tsx'
import { Toasts } from './components/Common.tsx'
import type { ToastItem } from './components/Common.tsx'
import { fileTypeOf } from './lib/format.ts'
import { isBusy } from './lib/status.ts'
import { applyTheme, readTheme, toggled } from './lib/theme.ts'
import type { Theme } from './lib/theme.ts'
import { AskView } from './views/AskView.tsx'
import { EvaluationView } from './views/EvaluationView.tsx'
import { LibraryView } from './views/LibraryView.tsx'

const POLL_MS = 1500

function describe(e: unknown): string {
  if (e instanceof ApiError) return e.hint ? `${e.message} ${e.hint}` : e.message
  return 'Something unexpected went wrong.'
}

export default function App() {
  const [view, setView] = useState<View>('library')
  const [theme, setTheme] = useState<Theme>(readTheme)
  const [docs, setDocs] = useState<DocumentInfo[]>([])
  const [loaded, setLoaded] = useState(false)
  const [collections, setCollections] = useState<Collection[]>([])
  const [activeCollection, setActiveCollection] = useState<string | null>(null)
  const [health, setHealth] = useState<Health | null>(null)
  const [settings, setSettings] = useState<AppSettings | null>(null)
  const [toasts, setToasts] = useState<ToastItem[]>([])
  const toastId = useRef(1)

  useEffect(() => applyTheme(theme), [theme])

  const toast = useCallback((tone: ToastItem['tone'], text: string) => {
    const id = toastId.current++
    // the same message is not stacked again (a failing poll would otherwise add one every 1.5 s)
    setToasts((t) => (t.some((x) => x.tone === tone && x.text === text) ? t : [...t.slice(-3), { id, tone, text }]))
    if (tone === 'ok') setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4500)
  }, [])

  const latest = useRef(0)
  const refresh = useCallback(async () => {
    const mine = ++latest.current
    try {
      const [d, c, h] = await Promise.all([api.documents(activeCollection ? { collection_id: activeCollection } : {}), api.collections(), api.health()])
      if (mine !== latest.current) return // a newer refresh (for example after switching shelf) owns the screen
      setDocs(d)
      setCollections(c)
      setHealth(h)
    } catch (e) {
      toast('bad', describe(e))
    } finally {
      setLoaded(true)
    }
  }, [activeCollection, toast])

  const refreshRef = useRef(refresh)
  refreshRef.current = refresh
  useEffect(() => {
    void refresh()
  }, [refresh])
  useEffect(() => {
    api.settings().then(setSettings).catch(() => undefined)
  }, [])

  // Poll while anything is being ingested; stops by itself once the library is quiet.
  const busy = isBusy(docs)
  useEffect(() => {
    if (!busy) return
    const t = setInterval(() => void refresh(), POLL_MS)
    return () => clearInterval(t)
  }, [busy, refresh])

  const act = useCallback(
    (label: string, run: () => Promise<unknown>) => {
      run()
        .then(() => {
          toast('ok', label)
          return refreshRef.current() // the current shelf, not the one that was open when the action started
        })
        .catch((e: unknown) => toast('bad', describe(e)))
    },
    [toast],
  )

  const maxMb = settings?.max_upload_mb ?? 50

  const upload = useCallback(
    (files: File[]) => {
      for (const f of files) {
        if (!fileTypeOf(f.name)) {
          toast('bad', `${f.name}: only PDF, DOCX, TXT and MD files can be added.`)
        } else if (f.size > maxMb * 1024 * 1024) {
          toast('bad', `${f.name} is larger than ${maxMb} MB.`)
        } else {
          act(`Added ${f.name}`, () => api.upload(f, { collectionId: activeCollection ?? undefined }))
        }
      }
    },
    [act, activeCollection, maxMb, toast],
  )

  const createCollection = async (name: string) => {
    try {
      await api.createCollection(name)
      await refresh()
    } catch (e) {
      toast('bad', describe(e))
    }
  }

  const collection = collections.find((c) => c.id === activeCollection) ?? null

  return (
    <div className="app">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <Sidebar
        view={view}
        onNavigate={setView}
        health={health}
        collections={collections}
        totalDocuments={health?.library.documents ?? docs.length}
        activeCollection={activeCollection}
        onSelectCollection={setActiveCollection}
        onCreateCollection={createCollection}
        theme={theme}
        onToggleTheme={() => setTheme(toggled)}
      />
      <main className="main" id="main" tabIndex={-1}>
        <div hidden={view !== 'library'}>
          <LibraryView docs={docs} loaded={loaded} collection={collection} collections={collections} maxMb={maxMb} onUpload={upload} onReplace={(d, f) => act(`Replaced ${d.name}`, () => api.replaceFile(d.id, f))} onAction={act} />
        </div>
        <div hidden={view !== 'ask'}>
          <AskView docs={docs} collections={collections} activeCollection={activeCollection} settings={settings} />
        </div>
        <div hidden={view !== 'evaluation'}>{view === 'evaluation' ? <EvaluationView /> : null}</div>
      </main>
      <Toasts items={toasts} onDismiss={(id) => setToasts((t) => t.filter((x) => x.id !== id))} />
    </div>
  )
}
