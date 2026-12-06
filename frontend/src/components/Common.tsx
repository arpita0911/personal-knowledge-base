import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'

import { Icon, PixelArt } from '../pixel/PixelArt.tsx'
import type { Sprite } from '../pixel/sprites.ts'
import type { DocBadge, Tone } from '../lib/status.ts'

export function PageHead({ title, accent, sub, art, actions }: { title: string; accent?: string; sub?: string; art?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="page-head">
      <div>
        <div className="page-title">
          {art}
          <h1>
            {title}
            {accent ? <em> {accent}</em> : null}
          </h1>
        </div>
        {sub ? <p className="page-sub">{sub}</p> : null}
      </div>
      {actions}
    </header>
  )
}

export function Stamp({ badge }: { badge: DocBadge }) {
  return (
    <span className="stamp" data-tone={badge.tone} title={badge.detail}>
      {badge.label}
    </span>
  )
}

export function ToneStamp({ tone, children }: { tone: Tone; children: ReactNode }) {
  return (
    <span className="stamp" data-tone={tone}>
      {children}
    </span>
  )
}

export function EmptyState({ art, scale = 5, title, children, action }: { art: Sprite; scale?: number; title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <section className="empty">
      <PixelArt art={art} scale={scale} className="px" />
      <h2>{title}</h2>
      {children ? <p>{children}</p> : null}
      {action}
    </section>
  )
}

/** Native <dialog>: focus trap, Escape and backdrop handled by the browser; closes on a backdrop click as well. */
export function Modal({ open, onClose, title, children, actions }: { open: boolean; onClose: () => void; title: string; children: ReactNode; actions?: ReactNode }) {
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
      className="modal"
      aria-label={title}
      onClose={onClose}
      onClick={(e) => {
        if (e.target === ref.current) onClose()
      }}
    >
      {open ? (
        <>
          <div className="modal-head">
            <h2>{title}</h2>
            <button type="button" className="btn btn-icon" onClick={onClose} aria-label="Close">
              <Icon name="close" />
            </button>
          </div>
          <div className="modal-body">{children}</div>
          {actions ? <div className="modal-actions">{actions}</div> : null}
        </>
      ) : null}
    </dialog>
  )
}

export interface ToastItem {
  id: number
  tone: 'ok' | 'bad'
  text: string
}

export function Toasts({ items, onDismiss }: { items: ToastItem[]; onDismiss: (id: number) => void }) {
  return (
    <div className="toasts" aria-live="polite" aria-atomic="false">
      {items.map((t) => (
        <div key={t.id} className="toast" data-tone={t.tone} role={t.tone === 'bad' ? 'alert' : 'status'}>
          <Icon name={t.tone === 'ok' ? 'check' : 'warning'} />
          <p>{t.text}</p>
          <button type="button" className="btn btn-icon" onClick={() => onDismiss(t.id)} aria-label="Dismiss">
            <Icon name="close" scale={1} />
          </button>
        </div>
      ))}
    </div>
  )
}
