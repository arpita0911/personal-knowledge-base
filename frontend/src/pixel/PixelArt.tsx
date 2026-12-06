import type { CSSProperties } from 'react'

import { CAT, CAT_SLEEP, FLOWER, HEART, ICONS, PALETTE, SPARKLE, STAR, TULIP, runs } from './sprites.ts'
import type { IconName, Sprite } from './sprites.ts'

interface PixelArtProps {
  art: Sprite
  /** CSS pixels per art pixel. */
  scale?: number
  /** Accessible name. Omit for purely decorative art (hidden from assistive tech). */
  label?: string
  className?: string
  style?: CSSProperties
}

/** Renders a sprite as an inline SVG of merged horizontal runs: crisp at any zoom, themeable through CSS variables, no image files. */
export function PixelArt({ art, scale = 4, label, className = '', style }: PixelArtProps) {
  return (
    <svg
      className={('px ' + className).trim()}
      width={art.width * scale}
      height={art.height * scale}
      viewBox={`0 0 ${art.width} ${art.height}`}
      shapeRendering="crispEdges"
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      focusable="false"
      style={style}
    >
      {runs(art).map((r, i) => (
        <rect key={i} x={r.x} y={r.y} width={r.w} height={1} fill={PALETTE[r.c] ?? 'currentColor'} />
      ))}
    </svg>
  )
}

export function Icon({ name, scale = 2, className = '' }: { name: IconName; scale?: number; className?: string }) {
  return <PixelArt art={ICONS[name]} scale={scale} className={('px-icon ' + className).trim()} />
}

/** Dewey, the library cat. */
export function Dewey({ mood = 'awake', scale = 4, label }: { mood?: 'awake' | 'asleep'; scale?: number; label?: string }) {
  return <PixelArt art={mood === 'asleep' ? CAT_SLEEP : CAT} scale={scale} label={label} />
}

/** A dashed rule with a small pixel flourish in the middle. */
export function PixelRule({ motif = 'flower' }: { motif?: 'flower' | 'heart' | 'star' | 'tulip' }) {
  const art = motif === 'heart' ? HEART : motif === 'star' ? STAR : motif === 'tulip' ? TULIP : FLOWER
  return (
    <div className="px-rule" aria-hidden="true">
      <PixelArt art={art} scale={2} />
    </div>
  )
}

export function Sparkle({ scale = 2, className = '' }: { scale?: number; className?: string }) {
  return <PixelArt art={SPARKLE} scale={scale} className={className} />
}

export function PixelLoader({ label = 'Working' }: { label?: string }) {
  return (
    <span className="px-loader" role="status" aria-label={label}>
      <i />
      <i />
      <i />
    </span>
  )
}
