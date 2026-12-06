export type Theme = 'light' | 'dark'
const KEY = 'marginalia-theme'

export function readTheme(): Theme {
  try {
    const stored = typeof localStorage === 'undefined' ? null : localStorage.getItem(KEY)
    if (stored === 'light' || stored === 'dark') return stored
  } catch {
    /* storage blocked: fall through */
  }
  if (typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-color-scheme: dark)').matches) return 'dark'
  return 'light'
}

export function applyTheme(theme: Theme): void {
  if (typeof document !== 'undefined') document.documentElement.setAttribute('data-theme', theme)
  try {
    if (typeof localStorage !== 'undefined') localStorage.setItem(KEY, theme)
  } catch {
    /* ignore */
  }
}

export const toggled = (t: Theme): Theme => (t === 'dark' ? 'light' : 'dark')
