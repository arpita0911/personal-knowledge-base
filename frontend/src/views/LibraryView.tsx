import { useMemo, useState } from 'react'

import { api } from '../api/client.ts'
import type { ChunkInfo, Collection, DocumentInfo } from '../api/types.ts'
import { ChunkDialog, DetailsDialog, Dropzone, DocumentCard, LibraryEmpty } from '../components/Library.tsx'
import { Modal, PageHead } from '../components/Common.tsx'
import { Icon, PixelArt } from '../pixel/PixelArt.tsx'
import { TULIP } from '../pixel/sprites.ts'
import { pluralize } from '../lib/format.ts'
import { sortDocuments } from '../lib/status.ts'

type Filter = 'all' | 'indexed' | 'processing' | 'failed'
const FILTERS: { id: Filter; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'indexed', label: 'Shelved' },
  { id: 'processing', label: 'Being read' },
  { id: 'failed', label: 'Failed' },
]

const matches = (d: DocumentInfo, f: Filter) => f === 'all' || (f === 'processing' ? d.status === 'queued' || d.status === 'processing' : d.status === f)

interface Props {
  docs: DocumentInfo[]
  loaded: boolean
  collection: Collection | null
  collections: Collection[]
  maxMb: number
  onUpload: (files: File[]) => void
  onReplace: (doc: DocumentInfo, file: File) => void
  onAction: (label: string, run: () => Promise<unknown>) => void
}

export function LibraryView({ docs, loaded, collection, collections, maxMb, onUpload, onReplace, onAction }: Props) {
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<Filter>('all')
  const [inspect, setInspect] = useState<DocumentInfo | null>(null)
  const [chunks, setChunks] = useState<ChunkInfo[] | null>(null)
  const [confirm, setConfirm] = useState<DocumentInfo | null>(null)
  const [editing, setEditing] = useState<DocumentInfo | null>(null)

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase()
    return sortDocuments(docs.filter((d) => matches(d, filter) && (!q || d.name.toLowerCase().includes(q) || d.tags.some((t) => t.toLowerCase().includes(q)))))
  }, [docs, query, filter])

  const failed = docs.filter((d) => d.status === 'failed').length
  const chunksTotal = docs.reduce((n, d) => n + d.chunk_count, 0)
  const filtered = query.trim() !== '' || filter !== 'all'

  const openChunks = (d: DocumentInfo) => {
    setInspect(d)
    setChunks(null)
    api.chunks(d.id).then(setChunks).catch(() => setChunks([]))
  }

  return (
    <div className="page">
      <PageHead
        title="Your"
        accent="library"
        sub={collection ? `Shelf: ${collection.name}` : 'Everything you have shelved. Add, replace or remove documents, and the index follows.'}
        art={<PixelArt art={TULIP} scale={4} />}
      />

      <Dropzone onFiles={onUpload} maxMb={maxMb} />

      {docs.length > 0 ? (
        <>
          <p className="library-summary" aria-live="polite">
            {pluralize(docs.length, 'document')}, {pluralize(chunksTotal, 'searchable passage')}
            {failed ? `, ${failed} need attention` : ''}.
          </p>
          <div className="toolbar">
            <input className="input search" type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search by name or tag" aria-label="Search documents by name or tag" />
            <div className="chip-row" role="group" aria-label="Filter by status">
              {FILTERS.map((f) => (
                <button key={f.id} type="button" className="chip" aria-pressed={filter === f.id} onClick={() => setFilter(f.id)}>
                  {f.label}
                </button>
              ))}
            </div>
          </div>
        </>
      ) : null}

      {!loaded ? (
        <p className="muted" style={{ marginTop: 28 }}>
          Opening the shelves...
        </p>
      ) : visible.length === 0 ? (
        <LibraryEmpty
          filtered={docs.length > 0 && filtered}
          onClear={() => {
            setQuery('')
            setFilter('all')
          }}
        />
      ) : (
        <div className="doc-grid">
          {visible.map((d) => (
            <DocumentCard
              key={d.id}
              doc={d}
              downloadHref={api.fileUrl(d.id)}
              onRename={(name) => onAction(`Renamed to ${name}`, () => api.patchDocument(d.id, { name }))}
              onReplace={(f) => onReplace(d, f)}
              onReindex={() => onAction(`Re-indexing ${d.name}`, () => api.reindex(d.id))}
              onRetry={() => onAction(`Trying ${d.name} again`, () => api.retry(d.id))}
              onDelete={() => setConfirm(d)}
              onInspect={() => openChunks(d)}
              onEdit={() => setEditing(d)}
            />
          ))}
        </div>
      )}

      <DetailsDialog
        doc={editing}
        collections={collections}
        onClose={() => setEditing(null)}
        onSave={(patch) => {
          const d = editing
          setEditing(null)
          if (d) onAction(`Saved details of ${d.name}`, () => api.patchDocument(d.id, patch))
        }}
      />

      <ChunkDialog
        doc={inspect}
        chunks={chunks}
        onClose={() => {
          setInspect(null)
          setChunks(null)
        }}
      />

      <Modal
        open={confirm !== null}
        onClose={() => setConfirm(null)}
        title="Remove this document?"
        actions={
          <>
            <button type="button" className="btn" onClick={() => setConfirm(null)}>
              Keep it
            </button>
            <button
              type="button"
              className="btn btn-danger"
              onClick={() => {
                const d = confirm
                setConfirm(null)
                if (d) onAction(`Removed ${d.name}`, () => api.deleteDocument(d.id))
              }}
            >
              <Icon name="trash" scale={1} /> Remove
            </button>
          </>
        }
      >
        <p>
          <strong>{confirm?.name}</strong> and all of its passages will be removed from the index and the stored copy deleted. Earlier answers keep their saved citations. This cannot be undone.
        </p>
      </Modal>
    </div>
  )
}
