import { ChevronLeft, PanelRight, Users, X } from 'lucide-react'
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  api,
  resolveEmployeeJd,
  type Employee,
  type OrgNode,
  type SourceSchool,
} from '../api'
import { BREAKPOINT_PHONE } from '../hooks/useViewportMode'
import { useChartView } from './ChartViewContext'
import { TagPill } from './TagPill'

type Props = {
  node: OrgNode
  members: Employee[]
  highlightMemberId?: string | null
  highlightNonce?: number
  onOpenPanel: () => void
  onClose: () => void
}

function schoolLabel(m: Employee, schoolsById: Map<number, string>) {
  const names = (m.school_ids || [])
    .map((id) => schoolsById.get(id))
    .filter(Boolean) as string[]
  if (!names.length) return 'Chưa có'
  return names.join('/ ')
}

const CARD_W_DESKTOP = 380
const CARD_H_DESKTOP = 460
const GAP = 40

type Layout = {
  mode: 'dock' | 'sheet'
  top: number
  left: number
  width: number
  height: number
  below: boolean
  x1: number
  y1: number
  x2: number
  y2: number
}

function cardSize(vw: number, vh: number) {
  if (vw < BREAKPOINT_PHONE) {
    const width = Math.min(vw - 16, vw)
    const height = Math.min(Math.round(vh * 0.52), Math.max(320, vh - 120))
    return { width, height, sheet: true as const }
  }
  // Z Fold unfolded / large phone: slightly narrower floating card
  if (vw < 900) {
    const width = Math.min(CARD_W_DESKTOP, vw - 24)
    const height = Math.min(CARD_H_DESKTOP, Math.round(vh * 0.62))
    return { width, height, sheet: false as const }
  }
  return { width: CARD_W_DESKTOP, height: CARD_H_DESKTOP, sheet: false as const }
}

function computeLayout(anchor: DOMRect): Layout {
  const vw = window.innerWidth
  const vh = window.innerHeight
  const { width, height, sheet } = cardSize(vw, vh)

  if (sheet) {
    const left = Math.max(8, (vw - width) / 2)
    const top = vh - height - Math.max(8, Number.parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--safe-bottom')) || 0)
    return {
      mode: 'sheet',
      top,
      left,
      width,
      height,
      below: true,
      x1: anchor.left + anchor.width / 2,
      y1: anchor.bottom,
      x2: left + width / 2,
      y2: top,
    }
  }

  const narrow = vw < 768
  if (narrow) {
    let top = anchor.bottom + GAP
    let left = Math.min(vw - width - 12, Math.max(12, anchor.left + anchor.width / 2 - width / 2))
    if (top + height > vh - 12) {
      top = Math.max(12, anchor.top - height - GAP)
    }
    return {
      mode: 'dock',
      top,
      left,
      width,
      height,
      below: true,
      x1: anchor.left + anchor.width / 2,
      y1: anchor.bottom,
      x2: left + width / 2,
      y2: top,
    }
  }

  let top = Math.min(vh - height - 12, Math.max(12, anchor.top + anchor.height / 2 - height / 2))
  let left = anchor.right + GAP
  if (left + width > vw - 12) {
    left = Math.max(12, anchor.left - width - GAP)
  }
  const toRight = left >= anchor.right - 4
  return {
    mode: 'dock',
    top,
    left,
    width,
    height,
    below: false,
    x1: toRight ? anchor.right : anchor.left,
    y1: anchor.top + anchor.height / 2,
    x2: toRight ? left : left + width,
    y2: top + Math.min(56, height / 2),
  }
}

function sameLayout(a: Layout | null, b: Layout) {
  if (!a) return false
  return (
    a.mode === b.mode &&
    Math.abs(a.top - b.top) < 0.5 &&
    Math.abs(a.left - b.left) < 0.5 &&
    Math.abs(a.width - b.width) < 0.5 &&
    Math.abs(a.height - b.height) < 0.5 &&
    Math.abs(a.x1 - b.x1) < 0.5 &&
    Math.abs(a.y1 - b.y1) < 0.5 &&
    Math.abs(a.x2 - b.x2) < 0.5 &&
    Math.abs(a.y2 - b.y2) < 0.5
  )
}

/** Portal fixed — layout bằng React state (ổn định UI). Sync nhẹ khi zoom/pan. */
export function FocusMembersCard({
  node,
  members,
  highlightMemberId,
  highlightNonce = 0,
  onOpenPanel,
  onClose,
}: Props) {
  const { zoom, offset } = useChartView()
  const [schools, setSchools] = useState<SourceSchool[]>([])
  const [layout, setLayout] = useState<Layout | null>(null)
  const [activeHighlight, setActiveHighlight] = useState<string | null>(null)
  const [detail, setDetail] = useState<Employee | null>(null)
  const listRef = useRef<HTMLUListElement>(null)
  const color = node.color || '#0284C7'
  const syncGen = useRef(0)

  useEffect(() => {
    setDetail(null)
  }, [node.id])

  useEffect(() => {
    let cancelled = false
    api
      .getSchools()
      .then((s) => {
        if (!cancelled) setSchools(s)
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [])

  const schoolsById = useMemo(
    () => new Map(schools.map((s) => [s.id, s.name])),
    [schools],
  )

  const sync = () => {
    const el = document.querySelector(
      `[data-node-id="${CSS.escape(node.id)}"]`,
    ) as HTMLElement | null
    if (!el) return
    const next = computeLayout(el.getBoundingClientRect())
    setLayout((prev) => (sameLayout(prev, next) ? prev : next))
  }

  useLayoutEffect(() => {
    sync()
  }, [node.id, zoom, offset.x, offset.y])

  // Trong lúc chart transition (~280ms), sync vài nhịp — không loop mỗi frame
  useEffect(() => {
    const gen = ++syncGen.current
    const times = [40, 120, 220, 320]
    const timers = times.map((ms) =>
      window.setTimeout(() => {
        if (syncGen.current === gen) sync()
      }, ms),
    )
    const onResize = () => sync()
    window.addEventListener('resize', onResize)
    window.visualViewport?.addEventListener('resize', onResize)
    return () => {
      timers.forEach(clearTimeout)
      window.removeEventListener('resize', onResize)
      window.visualViewport?.removeEventListener('resize', onResize)
    }
  }, [node.id, zoom, offset.x, offset.y])

  // Scroll tới nhân viên được chọn từ sidebar
  useEffect(() => {
    if (!highlightMemberId || !layout) return
    setActiveHighlight(highlightMemberId)
    const timers = [80, 200, 360, 520].map((ms) =>
      window.setTimeout(() => {
        const el = listRef.current?.querySelector(
          `[data-member-id="${CSS.escape(highlightMemberId)}"]`,
        ) as HTMLElement | null
        el?.scrollIntoView({ block: 'center', behavior: 'smooth' })
      }, ms),
    )
    const clear = window.setTimeout(() => setActiveHighlight(null), 2800)
    return () => {
      timers.forEach(clearTimeout)
      clearTimeout(clear)
    }
  }, [highlightMemberId, highlightNonce, node.id, members.length, layout])

  if (typeof document === 'undefined' || !layout) return null

  const { top, left, width, height, below, x1, y1, x2, y2, mode } = layout
  const isSheet = mode === 'sheet'
  const c1x = below ? x1 : (x1 + x2) / 2
  const c1y = below ? (y1 + y2) / 2 : y1
  const c2x = below ? x2 : (x1 + x2) / 2
  const c2y = below ? (y1 + y2) / 2 : y2
  const d = `M ${x1} ${y1} C ${c1x} ${c1y}, ${c2x} ${c2y}, ${x2} ${y2}`

  return createPortal(
    <>
      {!isSheet && (
        <svg
          className="pointer-events-none fixed inset-0 z-[46]"
          width="100%"
          height="100%"
          aria-hidden
        >
          <path d={d} fill="none" stroke="#ffffff" strokeWidth="6" strokeLinecap="round" />
          <path d={d} fill="none" stroke={color} strokeWidth="3" strokeLinecap="round" />
          <circle cx={x1} cy={y1} r={4} fill="#fff" />
          <circle cx={x1} cy={y1} r={3} fill={color} />
          <circle cx={x2} cy={y2} r={4} fill="#fff" />
          <circle cx={x2} cy={y2} r={3} fill={color} />
        </svg>
      )}

      <div
        data-no-pan
        data-focus-card
        className={`fixed z-[47] flex flex-col overflow-hidden border-2 bg-white shadow-2xl ${
          isSheet ? 'rounded-t-2xl border-b-0 animate-[sheet-up_0.28s_ease-out]' : 'rounded-2xl'
        }`}
        style={{
          top,
          left,
          width,
          height,
          backgroundColor: '#ffffff',
          borderColor: color,
          paddingBottom: isSheet ? 'var(--safe-bottom)' : undefined,
        }}
        role="dialog"
        aria-label={`Nhân sự ${node.name}`}
        onWheel={(e) => {
          if (!e.ctrlKey && !e.metaKey) e.stopPropagation()
        }}
        onPointerDown={(e) => e.stopPropagation()}
      >
        {isSheet && (
          <div className="flex shrink-0 justify-center pt-2" aria-hidden>
            <span className="h-1 w-10 rounded-full bg-slate-300" />
          </div>
        )}
        <div
          className="flex shrink-0 items-start gap-2 border-b border-slate-200 px-3.5 py-3"
          style={{ backgroundColor: '#ffffff' }}
        >
          {detail ? (
            <button
              type="button"
              onClick={() => setDetail(null)}
              className="mt-0.5 min-h-10 min-w-10 shrink-0 rounded-lg p-2 text-slate-500 hover:bg-slate-100 sm:min-h-0 sm:min-w-0 sm:p-1"
              aria-label="Quay lại danh sách"
            >
              <ChevronLeft size={18} />
            </button>
          ) : (
            <span className="mt-1 h-3 w-3 shrink-0 rounded-full" style={{ background: color }} />
          )}
          <div className="min-w-0 flex-1">
            <p className="truncate text-base font-semibold text-slate-900">
              {detail ? detail.name : node.name}
            </p>
            <p className="flex items-center gap-1 text-xs text-slate-500">
              {detail ? (
                resolveEmployeeJd(detail, node.name)
                  .job_title?.replace(/^IQ SCHOOL\s*\|\s*/i, '')
                  .split('—')[0]
                  .trim() || 'Mô tả công việc'
              ) : (
                <>
                  <Users size={12} aria-hidden />
                  {members.length} nhân sự · ấn tên xem JD
                </>
              )}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="min-h-10 min-w-10 shrink-0 rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-800 focus-visible:ring-2 focus-visible:ring-sky-400 sm:min-h-0 sm:min-w-0 sm:p-1.5"
            aria-label="Đóng"
          >
            <X size={18} />
          </button>
        </div>

        {detail ? (
          <div
            data-no-pan
            className="min-h-0 flex-1 space-y-3 overflow-y-auto overscroll-contain p-3"
            style={{ backgroundColor: '#ffffff' }}
            onWheel={(e) => {
              if (e.ctrlKey || e.metaKey) return
              e.stopPropagation()
            }}
          >
            <div className="flex flex-wrap gap-1">
              {(detail.nodes || []).map((n) => (
                <TagPill key={n.id} label={n.name} color={n.color} size="sm" />
              ))}
            </div>
            {(() => {
              const jd = resolveEmployeeJd(detail, node.name)
              return (
                <div className="rounded-xl border border-amber-100 bg-amber-50/80 p-3">
                  <div className="mb-1.5 flex flex-wrap items-center gap-2">
                    <p className="text-[11px] font-semibold tracking-wide text-amber-900/80 uppercase">
                      Mô tả công việc · {node.name}
                    </p>
                    {jd.jd_shared != null && (
                      <span className="rounded-full bg-white/80 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                        {jd.jd_shared ? 'JD chung' : 'JD riêng'}
                      </span>
                    )}
                    {jd.jd_status === 'pending' && (
                      <span className="rounded-full bg-orange-100 px-1.5 py-0.5 text-[10px] font-semibold text-orange-800">
                        Chờ phân vai
                      </span>
                    )}
                  </div>
                  <p className="text-xs leading-relaxed whitespace-pre-wrap text-slate-800">
                    {jd.job_description || 'Chưa có mô tả công việc.'}
                  </p>
                </div>
              )
            })()}
          </div>
        ) : (
          <ul
            ref={listRef}
            data-no-pan
            className="min-h-0 flex-1 space-y-1.5 overflow-y-auto overscroll-contain p-2.5"
            style={{ backgroundColor: '#ffffff' }}
            onWheel={(e) => {
              if (e.ctrlKey || e.metaKey) return
              e.stopPropagation()
            }}
          >
            {members.map((m) => {
              const highlighted = activeHighlight === m.id
              return (
                <li key={m.id} data-member-id={m.id}>
                  <button
                    type="button"
                    onClick={() => setDetail(m)}
                    className={`w-full rounded-xl border px-3 py-3 text-left transition sm:py-2.5 ${
                      highlighted
                        ? 'border-sky-400 bg-sky-50 ring-2 ring-sky-300/70'
                        : 'border-slate-200 hover:border-sky-200 hover:bg-sky-50/50'
                    }`}
                    style={{ backgroundColor: highlighted ? undefined : '#f8fafc' }}
                  >
                    <p className="text-sm text-slate-700">
                      <span className="font-semibold text-slate-900">{m.name}</span>
                      <span className="text-slate-500"> - [{schoolLabel(m, schoolsById)}]</span>
                    </p>
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {(m.nodes || []).length ? (
                        (m.nodes || []).map((n) => (
                          <TagPill key={n.id} label={n.name} color={n.color} size="sm" />
                        ))
                      ) : (
                        <span className="text-[11px] text-slate-400">Chưa gắn node</span>
                      )}
                    </div>
                  </button>
                </li>
              )
            })}
            {!members.length && (
              <li className="px-2 py-6 text-center text-sm text-slate-500">Chưa có nhân sự</li>
            )}
          </ul>
        )}

        <div className="flex shrink-0 border-t border-slate-200 p-2.5" style={{ backgroundColor: '#ffffff' }}>
          <button
            type="button"
            onClick={onOpenPanel}
            className="inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-xl bg-sky-600 px-3 py-3 text-sm font-semibold text-white transition hover:bg-sky-700 focus-visible:ring-2 focus-visible:ring-sky-400 focus-visible:ring-offset-2"
          >
            <PanelRight size={16} aria-hidden />
            Mở chi tiết
          </button>
        </div>
      </div>
      <style>{`
        @keyframes sheet-up {
          from { transform: translateY(12%); opacity: 0.7; }
          to { transform: translateY(0); opacity: 1; }
        }
        @media (prefers-reduced-motion: reduce) {
          .animate-\\[sheet-up_0\\.28s_ease-out\\] { animation: none !important; }
        }
      `}</style>
    </>,
    document.body,
  )
}
