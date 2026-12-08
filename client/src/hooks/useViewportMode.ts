import { useEffect, useState } from 'react'

/** Phone / Fold cover / narrow: overlay drawers, bottom sheets */
export const BREAKPOINT_PHONE = 640
/** Fold main / small tablet: still overlay sidebar, more chart room */
export const BREAKPOINT_COMPACT = 900
/** Desktop: inline people sidebar OK */
export const BREAKPOINT_DESKTOP = 1100

export type ViewportMode = {
  width: number
  height: number
  /** < 640 — iPhone, Z Fold cover */
  isPhone: boolean
  /** < 900 — phone + fold unfolded portrait-ish */
  isCompact: boolean
  /** >= 1100 — side-by-side sidebar */
  isDesktop: boolean
  /** Tall narrow (cover / phone portrait) */
  isTallNarrow: boolean
}

function readMode(): ViewportMode {
  const width = typeof window !== 'undefined' ? window.innerWidth : BREAKPOINT_DESKTOP
  const height = typeof window !== 'undefined' ? window.innerHeight : 800
  const isPhone = width < BREAKPOINT_PHONE
  const isCompact = width < BREAKPOINT_COMPACT
  const isDesktop = width >= BREAKPOINT_DESKTOP
  const isTallNarrow = width < BREAKPOINT_PHONE && height / Math.max(width, 1) >= 1.6
  return { width, height, isPhone, isCompact, isDesktop, isTallNarrow }
}

export function useViewportMode(): ViewportMode {
  const [mode, setMode] = useState<ViewportMode>(() => readMode())

  useEffect(() => {
    let raf = 0
    const update = () => {
      cancelAnimationFrame(raf)
      raf = requestAnimationFrame(() => setMode(readMode()))
    }
    window.addEventListener('resize', update)
    window.addEventListener('orientationchange', update)
    // Foldables / browser chrome may fire visualViewport resize
    window.visualViewport?.addEventListener('resize', update)
    return () => {
      cancelAnimationFrame(raf)
      window.removeEventListener('resize', update)
      window.removeEventListener('orientationchange', update)
      window.visualViewport?.removeEventListener('resize', update)
    }
  }, [])

  return mode
}
