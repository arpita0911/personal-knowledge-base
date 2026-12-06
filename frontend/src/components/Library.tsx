import { useEffect, useRef, useState } from 'react'
import type { DragEvent, KeyboardEvent } from 'react'

import type { ChunkInfo, Collection, DocumentInfo } from '../api/types.ts'
import { Dewey, Icon, PixelArt } from '../pixel/PixelArt.tsx'
import { BOOK_OPEN, SHELF } from '../pixel/sprites.ts'
import { ACCEPTED_EXTENSIONS, describePassage, formatBytes, formatRelative, pluralize } from '../lib/format.ts'
import { docBadge } from '../lib/status.ts'
import { EmptyState, Modal, Stamp } from './Common.tsx'

// ---- upload area ---------------------------------------------------------------------------------------------------------------------
export function Dropzone({ onFiles, maxMb }: { onFiles: (files: File[]) => void; maxMb: number }) {
  const input = useRef<HTMLInputElement>(null)
  const [over, setOver] = useState(false)

  const onDrop = (e: DragEvent) => {
    e.preventDefault()
    setOver(false)
    const files = Array.from(e.dataTransfer.files)
    if (files.length) onFiles(files)
  }
  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      input.current?.click()
    }
  }

  return (
    <div
      className="dropzone"
      data-over={over}
      role="button"
      tabIndex={0}
      aria-label="Add documents: drop files here or press Enter to choose files"
      onClick={() => input.current?.click()}
      onKeyDown={onKey}
      onDragOver={(e) => {
        e.preventDefault()
        setOver(true)
      }}
      onDragLeave={() => setOver(false)}
      onDrop={onDrop}
    >
      <div className="dz-art">
        <PixelArt art={BOOK_OPEN} scale={5} />
      </div>
      <div>
        <h2>{over ? 'Let go to shelve it' : 'Slide a document onto the shelf'}</h2>
        <p>Drop files here, or click to browse. Each one is read, split into passages and indexed on this computer.</p>
        <div className="formats">
          {['PDF', 'DOCX', 'TXT', 'MD'].map((f) => (
            <span key={f} className="tag">
              {f}
            </span>
          ))}
          <span className="muted" style={{ fontSize: 13 }}>
            up to {maxMb} MB each
          </span>
        </div>
      </div>
      <input
        ref={input}
        type="file"
        multiple
        hidden
        accept={ACCEPTED_EXTENSIONS.join(',')}
        onChange={(e) => {
          const files = Array.from(e.target.files ?? [])
          if (files.length) onFiles(files)
          e.target.value = ''
        }}
      />
    </div>
  )
}

// ---- one document ---------------------------------------------------------------------------------------------------------------------
interface CardProps {
  doc: DocumentInfo
  downloadHref: string
  onRename: (name: string) => void
  onReplace: (file: File) => void
  onReindex: () => void
  onRetry: () => void
  onDelete: () => void
  onInspect: () => void
  onEdit: () => void
}

export function DocumentCard({ doc, downloadHref, onRename, onReplace, onReindex, onRetry, onDelete, onInspect, onEdit }: CardProps) {
  const [renaming, setRenaming] = useState(false)
  const [name, setName] = useState(doc.name)
  const replace = useRef<HTMLInputElement>(null)
  const badge = docBadge(doc)
  const busy = doc.processing

  const commit = () => {
    const n = name.trim()
    setRenaming(false)
    if (n && n !== doc.name) onRename(n)
    else setName(doc.name)
  }

  return (
    <article className="doc-card" data-busy={busy} data-status={doc.status}>
      <div className="doc-spine" data-type={doc.file_type} aria-hidden="true">
        <span>{doc.file_type}</span>
      </div>
      <div className="doc-main">
        <div className="doc-top">
          {renaming ? (
            <form
              className="doc-rename"
              onSubmit={(e) => {
                e.preventDefault()
                commit()
              }}
            >
              <input className="input" value={name} onChange={(e) => setName(e.target.value)} aria-label="Document name" autoFocus onBlur={commit} maxLength={200} />
            </form>
          ) : (
            <h3 className="doc-name">{doc.name}</h3>
          )}
          <Stamp badge={badge} />
        </div>
        <p className="doc-meta">
          {doc.page_count ? <span>{pluralize(doc.page_count, 'page')}</span> : null}
          <span>{pluralize(doc.chunk_count, 'passage')}</span>
          {doc.size_bytes ? <span>{formatBytes(doc.size_bytes)}</span> : null}
          {doc.active_version && doc.active_version > 1 ? <span>version {doc.active_version}</span> : null}
          <span>{formatRelative(doc.updated_at)}</span>
        </p>
        {doc.collection_name || doc.tags.length || doc.doc_date ? (
          <div className="doc-tags">
            {doc.collection_name ? <span className="tag">shelf: {doc.collection_name}</span> : null}
            {doc.doc_date ? <span className="tag">{doc.doc_date}</span> : null}
            {doc.tags.map((t) => (
              <span key={t} className="tag">
                #{t}
              </span>
            ))}
          </div>
        ) : null}
        {doc.last_error ? (
          <p className="doc-note" data-tone={doc.status === 'failed' ? 'bad' : 'warn'} role="note">
            {doc.last_error}
          </p>
        ) : null}
        <div className="doc-actions">
          {doc.status === 'failed' ? (
            <button type="button" className="btn btn-quiet" onClick={onRetry}>
              <Icon name="refresh" scale={1} /> Try again
            </button>
          ) : null}
          <button type="button" className="btn btn-icon" onClick={() => setRenaming(true)} aria-label={`Rename ${doc.name}`} title="Rename" disabled={busy}>
            <Icon name="pencil" scale={1} />
          </button>
          <button type="button" className="btn btn-icon" onClick={onEdit} aria-label={`Edit date, tags and shelf of ${doc.name}`} title="Date, tags and shelf" disabled={busy}>
            <Icon name="tag" scale={1} />
          </button>
          <button type="button" className="btn btn-icon" onClick={() => replace.current?.click()} aria-label={`Replace ${doc.name} with a newer file`} title="Replace with a newer version" disabled={busy}>
            <Icon name="upload" scale={1} />
          </button>
          <input
            ref={replace}
            type="file"
            hidden
            accept={ACCEPTED_EXTENSIONS.join(',')}
            onChange={(e) => {
              const f = e.target.files?.[0]
              if (f) onReplace(f)
              e.target.value = ''
            }}
          />
          <button type="button" className="btn btn-icon" onClick={onReindex} aria-label={`Re-index ${doc.name}`} title={doc.stale ? 'Re-index (settings changed)' : 'Re-index'} disabled={busy || doc.status === 'failed'}>
            <Icon name="refresh" scale={1} />
          </button>
          <button type="button" className="btn btn-icon" onClick={onInspect} aria-label={`Inspect passages of ${doc.name}`} title="Inspect passages" disabled={doc.chunk_count === 0}>
            <Icon name="file" scale={1} />
          </button>
          <a className="btn btn-icon" href={downloadHref} aria-label={`Download ${doc.name}`} title="Download original">
            <Icon name="download" scale={1} />
          </a>
          <span className="spacer" />
          <button type="button" className="btn btn-icon danger" onClick={onDelete} aria-label={`Delete ${doc.name}`} title="Delete" disabled={busy}>
            <Icon name="trash" scale={1} />
          </button>
        </div>
      </div>
    </article>
  )
}

export function LibraryEmpty({ filtered, onClear }: { filtered: boolean; onClear: () => void }) {
  if (filtered) {
    return (
      <EmptyState art={SHELF} scale={4} title="Nothing on this shelf matches">
        Try a different search, or look at every document again.
        <br />
        <button type="button" className="btn" onClick={onClear} style={{ marginTop: 14 }}>
          Show all documents
        </button>
      </EmptyState>
    )
  }
  return (
    <section className="empty">
      <Dewey mood="asleep" scale={5} label="Dewey the cat, asleep on an empty shelf" />
      <h2>Your shelf is empty</h2>
      <p>Drop a paper, your lecture notes or a chapter into the box above. Once it is shelved you can ask questions about it.</p>
    </section>
  )
}

export interface DetailsPatch {
  doc_date?: string
  tags: string[]
  collection_id?: string
  clear_collection?: boolean
}

/** Date, tags and shelf. The date is what lets an answer say which of two disagreeing sources is newer. */
export function DetailsDialog({ doc, collections, onClose, onSave }: { doc: DocumentInfo | null; collections: Collection[]; onClose: () => void; onSave: (patch: DetailsPatch) => void }) {
  const [date, setDate] = useState('')
  const [tags, setTags] = useState('')
  const [shelf, setShelf] = useState('')
  useEffect(() => {
    if (!doc) return
    setDate(doc.doc_date ?? '')
    setTags(doc.tags.join(', '))
    setShelf(doc.collection_id ?? '')
  }, [doc])

  const save = () =>
    onSave({
      ...(date !== (doc?.doc_date ?? '') ? { doc_date: date } : {}), // untouched: a stored date in another format is not cleared by saving tags
      tags: tags.split(',').map((t) => t.trim()).filter(Boolean),
      ...(shelf ? { collection_id: shelf } : { clear_collection: true }),
    })

  return (
    <Modal
      open={doc !== null}
      onClose={onClose}
      title={doc ? `Details: ${doc.name}` : 'Details'}
      actions={
        <>
          <button type="button" className="btn" onClick={onClose}>
            Cancel
          </button>
          <button type="button" className="btn btn-primary" onClick={save}>
            Save
          </button>
        </>
      }
    >
      <form
        className="details-form"
        onSubmit={(e) => {
          e.preventDefault()
          save()
        }}
      >
        <label>
          Document date
          <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          <span className="muted">Optional. Helps answers say which of two disagreeing sources is newer.</span>
        </label>
        <label>
          Tags
          <input className="input" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="lectures, databases" maxLength={200} />
          <span className="muted">Separated by commas.</span>
        </label>
        <label>
          Shelf
          <select className="select" value={shelf} onChange={(e) => setShelf(e.target.value)}>
            <option value="">No shelf</option>
            {collections.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
      </form>
    </Modal>
  )
}

export function ChunkDialog({ doc, chunks, onClose }: { doc: DocumentInfo | null; chunks: ChunkInfo[] | null; onClose: () => void }) {
  return (
    <Modal open={doc !== null} onClose={onClose} title={doc ? `Passages in ${doc.name}` : 'Passages'}>
      {chunks === null ? (
        <p className="muted">Loading passages...</p>
      ) : chunks.length === 0 ? (
        <p className="muted">This document has no searchable passages yet.</p>
      ) : (
        <ol className="chunk-list">
          {chunks.map((c) => (
            <li key={c.chunk_id}>
              <div className="where">
                #{c.idx + 1} · {describePassage(c.page, c.heading)}
              </div>
              <p>{c.text}</p>
            </li>
          ))}
        </ol>
      )}
    </Modal>
  )
}
