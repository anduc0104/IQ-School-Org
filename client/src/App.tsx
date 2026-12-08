import { PanelRightOpen, RefreshCw, Sparkles } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { api, clearDataCache, type Employee, type OrgNode } from './api'
import { ChartViewport, type ChartMode, type ChartViewportHandle } from './components/ChartViewport'
import { EmployeeList } from './components/EmployeeList'
import { NodePanel } from './components/NodePanel'
import { OrgChart } from './components/OrgChart'
import { PeopleSidebar } from './components/PeopleSidebar'
import { BREAKPOINT_DESKTOP, useViewportMode } from './hooks/useViewportMode'

type View = 'tree' | 'people'

export default function App() {
  const viewport = useViewportMode()
  const [view, setView] = useState<View>('tree')
  const [showCounts, setShowCounts] = useState(true)
  const [tree, setTree] = useState<OrgNode[]>([])
  const [flat, setFlat] = useState<OrgNode[]>([])
  const [employees, setEmployees] = useState<Employee[]>([])
  const [focused, setFocused] = useState<OrgNode | null>(null)
  const [focusMembers, setFocusMembers] = useState<Employee[]>([])
  const [highlightMemberId, setHighlightMemberId] = useState<string | null>(null)
  const [highlightNonce, setHighlightNonce] = useState(0)
  const [panelOpen, setPanelOpen] = useState(false)
  const [peopleSidebarOpen, setPeopleSidebarOpen] = useState(
    () => typeof window !== 'undefined' && window.innerWidth >= BREAKPOINT_DESKTOP,
  )
  const [toast, setToast] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [chartMode] = useState<ChartMode>('select')
  const [chartFullscreen, setChartFullscreen] = useState(false)
  const viewportRef = useRef<ChartViewportHandle>(null)

  const notify = (msg: string) => {
    setToast(msg)
    setTimeout(() => setToast(null), 3200)
  }

  const clearFocus = useCallback(() => {
    setFocused(null)
    setFocusMembers([])
    setHighlightMemberId(null)
    setPanelOpen(false)
    viewportRef.current?.resetView()
  }, [])

  const loadAll = useCallback(async () => {
    setLoading(true)
    clearDataCache()
    try {
      const [nodes, people] = await Promise.all([api.getNodes(), api.getEmployees()])
      setTree(nodes.tree)
      setFlat(nodes.flat)
      setEmployees(people)
      setFocused((prev) => {
        if (!prev) return null
        return nodes.flat.find((n) => n.id === prev.id) || null
      })
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadAll().catch((err) => notify(err.message))
  }, [loadAll])

  useEffect(() => {
    if (view !== 'tree') setChartFullscreen(false)
  }, [view])

  // Fold / phone: sidebar luôn overlay; desktop mới gắn cạnh
  const sidebarInline = viewport.isDesktop && !chartFullscreen
  const useOverlaySidebar = !sidebarInline

  useEffect(() => {
    // Khi thu nhỏ / gập cover: đóng sidebar để trả chỗ cho sơ đồ
    if (!viewport.isDesktop) setPeopleSidebarOpen(false)
  }, [viewport.isDesktop])

  const enrichMembers = useCallback(
    (members: Employee[]) => {
      const byId = new Map(employees.map((e) => [e.id, e]))
      return members.map((m) => {
        const full = byId.get(m.id)
        if (!full) return m
        return {
          ...m,
          nodes: m.nodes?.length ? m.nodes : full.nodes,
          school_ids: m.school_ids?.length ? m.school_ids : full.school_ids,
        }
      })
    },
    [employees],
  )

  const onSelectNode = useCallback(
    (node: OrgNode, memberId?: string | null) => {
      setFocused(node)
      setPanelOpen(false)
      setHighlightMemberId(memberId ?? null)
      if (memberId) setHighlightNonce((n) => n + 1)
      if (useOverlaySidebar) setPeopleSidebarOpen(false)
      // Card hiện ngay từ cache — không chờ API
      setFocusMembers(employees.filter((e) => (e.nodes || []).some((n) => n.id === node.id)))
      requestAnimationFrame(() => {
        viewportRef.current?.focusNode(node.id)
      })
      api
        .getNodeMembers(node.id)
        .then((members) => setFocusMembers(enrichMembers(members)))
        .catch(() => {})
    },
    [employees, enrichMembers, useOverlaySidebar],
  )

  const onSelectEmployee = useCallback(
    (emp: Employee, node: OrgNode) => {
      onSelectNode(node, emp.id)
    },
    [onSelectNode],
  )

  useEffect(() => {
    if (!focused) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        clearFocus()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [focused, clearFocus])

  const compactChrome = chartFullscreen && view === 'tree'
  const legend = [
    { label: 'Cấp lãnh đạo', short: 'LĐ', color: '#0EA5E9' },
    { label: 'Luồng 1', short: 'L1', color: '#3B82F6' },
    { label: 'Luồng 2', short: 'L2', color: '#10B981' },
    { label: 'Luồng 3', short: 'L3', color: '#F59E0B' },
    { label: 'Luồng 4', short: 'L4', color: '#8B5CF6' },
  ]

  const peopleSidebar = (
    <PeopleSidebar
      open={peopleSidebarOpen}
      onClose={() => setPeopleSidebarOpen(false)}
      tree={tree}
      flat={flat}
      employees={employees}
      onSelectNode={(node) => onSelectNode(node)}
      onSelectEmployee={onSelectEmployee}
      overlay={useOverlaySidebar}
    />
  )

  return (
    <div className="flex h-[100dvh] flex-col overflow-hidden bg-slate-50">
      {!compactChrome && (
        <header
          className="z-40 shrink-0 border-b border-slate-200/80 bg-white/90 backdrop-blur-md"
          style={{ paddingTop: 'var(--safe-top)' }}
        >
          <div className="mx-auto flex max-w-[1600px] items-center justify-between gap-2 px-2 py-2 sm:gap-3 sm:px-4">
            <div className="flex min-w-0 items-center gap-2">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-sky-600 text-white shadow-sm sm:h-8 sm:w-8">
                <Sparkles size={14} />
              </div>
              <div className="min-w-0">
                <h1 className="truncate text-sm font-bold text-slate-900 sm:text-base">IQ School Org</h1>
                <p className="hidden text-[11px] text-slate-500 sm:block">
                  Sơ đồ tĩnh · đọc từ JSON
                </p>
              </div>
            </div>
            <nav className="flex items-center gap-0.5 rounded-xl border border-slate-200 bg-slate-50 p-0.5">
              {(
                [
                  { id: 'tree', label: 'Sơ đồ' },
                  { id: 'people', label: 'Nhân sự' },
                ] as const
              ).map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setView(item.id)}
                  className={`min-h-10 rounded-lg px-3 py-2 text-xs font-semibold transition sm:min-h-0 sm:py-1.5 sm:text-sm ${
                    view === item.id
                      ? 'bg-white text-sky-700 shadow-sm'
                      : 'text-slate-500 hover:text-slate-800'
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </nav>
            <button
              type="button"
              onClick={() => loadAll().catch((err) => notify(err.message))}
              className="inline-flex min-h-10 min-w-10 items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 sm:min-h-0 sm:text-sm"
              aria-label="Làm mới"
            >
              <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
              <span className="hidden sm:inline">Làm mới</span>
            </button>
          </div>
        </header>
      )}

      <main
        className={`flex min-h-0 w-full flex-1 flex-col overflow-hidden ${
          compactChrome ? 'max-w-none p-0' : 'mx-auto max-w-[1600px] px-2 py-2 sm:px-4'
        }`}
      >
        {view === 'tree' ? (
          <div className="relative flex min-h-0 flex-1 items-stretch">
            <div className="flex min-h-0 min-w-0 flex-1 flex-col">
              {!compactChrome && (
                <div className="mb-2 flex shrink-0 items-center gap-2">
                  <div className="scrollbar-thin flex min-w-0 flex-1 items-center gap-1.5 overflow-x-auto overscroll-x-contain pb-0.5 [-ms-overflow-style:none] [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
                    <span className="hidden shrink-0 text-[11px] font-medium text-slate-500 sm:inline">
                      Theo cấp / luồng:
                    </span>
                    {legend.map((c) => (
                      <span
                        key={c.label}
                        className="inline-flex shrink-0 items-center gap-1 rounded-full border bg-white px-2 py-1 text-[11px] font-semibold"
                        style={{ borderColor: `${c.color}55`, color: c.color }}
                        title={c.label}
                      >
                        <span className="h-2 w-2 rounded-full" style={{ background: c.color }} />
                        <span className="sm:hidden">{c.short}</span>
                        <span className="hidden sm:inline">{c.label}</span>
                      </span>
                    ))}
                    <span
                      className="ml-1 hidden shrink-0 items-center gap-1 rounded-full border border-slate-200 bg-white px-2.5 py-0.5 text-[11px] text-slate-500 lg:inline-flex"
                      title="Giữ Ctrl khi zoom hoặc kéo nền sơ đồ"
                    >
                      <kbd className="rounded border border-slate-200 bg-slate-50 px-1 py-px font-mono text-[10px] font-semibold text-slate-700">
                        Ctrl
                      </kbd>
                      + lăn = zoom · + kéo = di chuyển
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setPeopleSidebarOpen((v) => !v)}
                    className={`inline-flex min-h-10 shrink-0 items-center gap-1.5 rounded-lg border px-2.5 py-2 text-xs font-semibold transition sm:min-h-0 sm:py-1 ${
                      peopleSidebarOpen
                        ? 'border-sky-200 bg-sky-50 text-sky-700'
                        : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                    }`}
                    title={peopleSidebarOpen ? 'Đóng danh sách nhân sự' : 'Mở danh sách nhân sự'}
                  >
                    <PanelRightOpen size={14} />
                    <span>{peopleSidebarOpen ? 'Ẩn' : 'NS'}</span>
                  </button>
                </div>
              )}

              <div className="relative flex min-h-0 flex-1 flex-col overflow-hidden">
                {loading && !tree.length ? (
                  <div className="flex flex-1 items-center justify-center rounded-xl border border-dashed border-slate-200 bg-white text-sm text-slate-500">
                    Đang tải sơ đồ…
                  </div>
                ) : (
                  <ChartViewport
                    ref={viewportRef}
                    mode={chartMode}
                    onModeChange={() => {}}
                    fullscreen={chartFullscreen}
                    onFullscreenChange={setChartFullscreen}
                    showCounts={showCounts}
                    onShowCountsChange={setShowCounts}
                    onRefresh={() => loadAll()}
                    loading={loading}
                    focusActive={Boolean(focused)}
                  >
                    <OrgChart
                      tree={tree}
                      flat={flat}
                      showCounts={showCounts}
                      selectedId={focused?.id}
                      focusedId={focused?.id}
                      focusOverlay={
                        focused
                          ? {
                              members: focusMembers,
                              highlightMemberId,
                              highlightNonce,
                              hidden: panelOpen,
                              onOpenPanel: () => setPanelOpen(true),
                              onClose: clearFocus,
                            }
                          : null
                      }
                      mode={chartMode}
                      onSelectNode={(node) => onSelectNode(node)}
                    />
                  </ChartViewport>
                )}

                {compactChrome && !peopleSidebarOpen && (
                  <button
                    type="button"
                    onClick={() => setPeopleSidebarOpen(true)}
                    className="absolute top-14 right-3 z-30 inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-slate-200 bg-white/95 px-3 py-2 text-xs font-semibold text-slate-700 shadow-md backdrop-blur hover:bg-white"
                    style={{ top: 'max(3.5rem, calc(0.75rem + var(--safe-top)))' }}
                    title="Mở danh sách nhân sự"
                  >
                    <PanelRightOpen size={14} />
                    Nhân sự
                  </button>
                )}
              </div>
            </div>

            {sidebarInline && peopleSidebar}

            {useOverlaySidebar && peopleSidebarOpen && (
              <>
                <button
                  type="button"
                  aria-label="Đóng sidebar nhân sự"
                  className="fixed inset-0 z-[48] bg-slate-900/40"
                  onClick={() => setPeopleSidebarOpen(false)}
                />
                <div
                  className={`fixed z-[49] flex animate-[panel-in_0.28s_ease-out] ${
                    viewport.isPhone
                      ? 'inset-x-0 bottom-0 top-[12%] max-h-[88dvh] flex-col'
                      : 'inset-y-0 right-0 h-[100dvh]'
                  }`}
                  style={
                    viewport.isPhone
                      ? { paddingBottom: 'var(--safe-bottom)' }
                      : { paddingTop: 'var(--safe-top)', paddingBottom: 'var(--safe-bottom)' }
                  }
                >
                  {peopleSidebar}
                </div>
              </>
            )}

            {panelOpen && focused && (
              <>
                <button
                  type="button"
                  aria-label="Đóng panel"
                  className="fixed inset-0 z-[48] bg-slate-900/55 backdrop-blur-[2px] transition-opacity duration-200"
                  onClick={clearFocus}
                />
                <div
                  className={`fixed z-[50] flex min-w-0 flex-col overflow-hidden bg-white shadow-2xl ${
                    viewport.isPhone
                      ? 'inset-x-0 bottom-0 top-[8%] max-h-[92dvh] rounded-t-2xl animate-[sheet-up_0.28s_ease-out]'
                      : 'inset-y-0 right-0 h-[100dvh] w-full max-w-sm animate-[panel-in_0.28s_ease-out]'
                  }`}
                  style={{
                    paddingTop: viewport.isPhone ? undefined : 'var(--safe-top)',
                    paddingBottom: 'var(--safe-bottom)',
                  }}
                >
                  <NodePanel
                    node={focused}
                    employees={employees}
                    members={focusMembers}
                    onClose={clearFocus}
                  />
                </div>
              </>
            )}
          </div>
        ) : (
          <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain pb-4 safe-pb">
            <EmployeeList employees={employees} nodes={flat} tree={tree} />
          </div>
        )}
      </main>

      {toast && (
        <div
          className="fixed left-1/2 z-[60] w-[min(92vw,24rem)] -translate-x-1/2 rounded-2xl bg-slate-900 px-4 py-2.5 text-center text-sm font-medium text-white shadow-lg"
          style={{ bottom: 'max(1.25rem, calc(0.75rem + var(--safe-bottom)))' }}
        >
          {toast}
        </div>
      )}

      <style>{`
        @keyframes panel-in {
          from { transform: translateX(100%); opacity: 0.6; }
          to { transform: translateX(0); opacity: 1; }
        }
        @keyframes sheet-up {
          from { transform: translateY(100%); opacity: 0.7; }
          to { transform: translateY(0); opacity: 1; }
        }
        @media (prefers-reduced-motion: reduce) {
          .animate-\\[panel-in_0\\.28s_ease-out\\],
          .animate-\\[sheet-up_0\\.28s_ease-out\\] { animation: none !important; }
        }
      `}</style>
    </div>
  )
}
