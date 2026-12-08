import { ChevronLeft, ChevronRight, Filter, Search } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import type { Employee, OrgNode } from '../api'
import { EmployeeDetail } from './EmployeeDetail'
import { MultiSelect } from './MultiSelect'
import { TagPill } from './TagPill'
import { TreeTagPicker } from './TreeTagPicker'

type Props = {
  employees: Employee[]
  nodes: OrgNode[]
  tree: OrgNode[]
}

const PAGE_SIZE_OPTIONS = [10, 20, 50, 100]

export function EmployeeList({ employees, nodes, tree }: Props) {
  const [q, setQ] = useState('')
  const [filterTags, setFilterTags] = useState<string[]>([])
  const [filterClasses, setFilterClasses] = useState<string[]>([])
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [detail, setDetail] = useState<Employee | null>(null)

  const nodeById = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes])

  const classOptions = useMemo(() => {
    const set = new Set<string>()
    for (const e of employees) {
      if (e.main_class) set.add(e.main_class)
      for (const c of e.class_names || []) if (c) set.add(c)
    }
    return [...set]
      .sort((a, b) => a.localeCompare(b, 'vi'))
      .map((c) => ({ value: c, label: c }))
  }, [employees])

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase()
    return employees.filter((emp) => {
      if (needle) {
        const hay = [
          emp.name,
          emp.english_name,
          emp.email,
          emp.main_class,
          emp.role_code,
          emp.job_title,
          ...(emp.class_names || []),
          ...(emp.nodes || []).map((n) => n.name),
        ]
          .filter(Boolean)
          .join(' ')
          .toLowerCase()
        if (!hay.includes(needle)) return false
      }

      if (filterTags.length) {
        const empTagIds = new Set((emp.nodes || []).map((n) => n.id))
        const hit = filterTags.some((id) => empTagIds.has(id))
        if (!hit) return false
      }

      if (filterClasses.length) {
        const classes = new Set(
          [emp.main_class, ...(emp.class_names || [])].filter(Boolean) as string[],
        )
        const hit = filterClasses.some((c) => classes.has(c))
        if (!hit) return false
      }

      return true
    })
  }, [employees, q, filterTags, filterClasses])

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize))

  useEffect(() => {
    setPage(1)
  }, [q, filterTags, filterClasses, pageSize])

  useEffect(() => {
    if (page > totalPages) setPage(totalPages)
  }, [page, totalPages])

  const pageItems = useMemo(() => {
    const start = (page - 1) * pageSize
    return filtered.slice(start, start + pageSize)
  }, [filtered, page, pageSize])

  const activeFilterCount = filterTags.length + filterClasses.length

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Nhân sự</h2>
          <p className="text-sm text-slate-500">
            {filtered.length}/{employees.length} người
            {activeFilterCount > 0 ? ` · ${activeFilterCount} bộ lọc` : ''}
            <span className="text-slate-400"> · chỉ xem</span>
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-0 max-w-md flex-1 basis-[min(100%,16rem)]">
          <Search className="pointer-events-none absolute top-3 left-3 text-slate-400" size={18} />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Tìm tên, lớp, email, tag…"
            className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pr-3 pl-10 text-sm outline-none ring-sky-500 focus:ring-2"
          />
        </div>
        <button
          type="button"
          onClick={() => setShowAdvanced((v) => !v)}
          className={`inline-flex min-h-11 items-center gap-2 rounded-xl border px-3 py-2 text-sm font-medium transition ${
            showAdvanced || activeFilterCount
              ? 'border-sky-200 bg-sky-50 text-sky-700'
              : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
          }`}
        >
          <Filter size={16} />
          <span className="sm:hidden">Lọc</span>
          <span className="hidden sm:inline">Bộ lọc nâng cao</span>
          {activeFilterCount > 0 && (
            <span className="rounded-full bg-sky-600 px-1.5 py-0.5 text-[10px] text-white">
              {activeFilterCount}
            </span>
          )}
        </button>
      </div>

      {showAdvanced && (
        <div className="grid gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm md:grid-cols-2">
          <TreeTagPicker
            tree={tree}
            value={filterTags}
            onChange={setFilterTags}
            label="Lọc theo tag / phòng ban"
          />
          <MultiSelect
            label="Lọc theo lớp (multiple)"
            options={classOptions}
            value={filterClasses}
            onChange={setFilterClasses}
            placeholder="Chọn lớp…"
          />
        </div>
      )}

      {(filterTags.length > 0 || filterClasses.length > 0) && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold tracking-wide text-slate-400 uppercase">
            Đang lọc:
          </span>
          {filterTags.map((id) => {
            const n = nodeById.get(id)
            if (!n) return null
            return (
              <TagPill
                key={id}
                label={n.name}
                color={n.color}
                onRemove={() => setFilterTags((ids) => ids.filter((x) => x !== id))}
              />
            )
          })}
          {filterClasses.map((c) => (
            <span
              key={c}
              className="inline-flex items-center gap-1 rounded-full border border-teal-200 bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-700"
            >
              Lớp: {c}
              <button
                type="button"
                onClick={() => setFilterClasses((xs) => xs.filter((x) => x !== c))}
                aria-label={`Bỏ lớp ${c}`}
              >
                ×
              </button>
            </span>
          ))}
          <button
            type="button"
            onClick={() => {
              setFilterTags([])
              setFilterClasses([])
            }}
            className="text-xs font-medium text-rose-600 hover:underline"
          >
            Xóa bộ lọc
          </button>
        </div>
      )}

      {detail && <EmployeeDetail employee={detail} onClose={() => setDetail(null)} />}

      {/* Phone / Fold cover: card list. Wider: table. */}
      <div className="space-y-2 md:hidden">
        {pageItems.map((emp) => (
          <button
            key={emp.id}
            type="button"
            onClick={() => setDetail(emp)}
            className="w-full rounded-2xl border border-slate-200 bg-white p-3.5 text-left shadow-sm transition hover:border-sky-200 hover:bg-sky-50/40"
          >
            <p className="font-semibold text-slate-900">{emp.name}</p>
            {emp.english_name && <p className="text-xs text-slate-400">{emp.english_name}</p>}
            <p className="mt-1 text-xs text-slate-500">
              {emp.main_class || '—'}
              {emp.role_code ? ` · ${emp.role_code}` : ''}
            </p>
            {(emp.nodes || []).length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {(emp.nodes || []).map((n) => (
                  <TagPill key={n.id} label={n.name} color={n.color} size="sm" />
                ))}
              </div>
            )}
          </button>
        ))}
        {!pageItems.length && (
          <p className="rounded-2xl border border-dashed border-slate-200 bg-white px-4 py-10 text-center text-slate-500">
            Không có nhân sự khớp bộ lọc
          </p>
        )}
      </div>

      <div className="hidden overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm md:block">
        <div className="overflow-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs tracking-wide text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-3 font-semibold">Họ tên</th>
                <th className="px-4 py-3 font-semibold">Lớp</th>
                <th className="px-4 py-3 font-semibold">Phòng ban / tag</th>
                <th className="px-4 py-3 font-semibold">Vai trò</th>
              </tr>
            </thead>
            <tbody>
              {pageItems.map((emp) => (
                <tr key={emp.id} className="border-t border-slate-100 hover:bg-slate-50/80">
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => setDetail(emp)}
                      className="text-left font-semibold text-slate-800 hover:text-sky-700"
                    >
                      {emp.name}
                    </button>
                    {emp.english_name && (
                      <p className="text-xs text-slate-400">{emp.english_name}</p>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{emp.main_class || '—'}</td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1.5">
                      {(emp.nodes || []).map((n) => (
                        <TagPill key={n.id} label={n.name} color={n.color} />
                      ))}
                      {!emp.nodes?.length && <span className="text-slate-400">—</span>}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{emp.role_code || '—'}</td>
                </tr>
              ))}
              {!pageItems.length && (
                <tr>
                  <td colSpan={4} className="px-4 py-10 text-center text-slate-500">
                    Không có nhân sự khớp bộ lọc
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-3 py-3 shadow-sm sm:px-4">
        <div className="flex items-center gap-2 text-sm text-slate-600">
          <span>
            {(page - 1) * pageSize + (pageItems.length ? 1 : 0)}–
            {Math.min(page * pageSize, filtered.length)} / {filtered.length}
          </span>
          <select
            value={pageSize}
            onChange={(e) => setPageSize(Number(e.target.value))}
            className="min-h-10 rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm outline-none focus:ring-2 focus:ring-sky-500 sm:min-h-0"
          >
            {PAGE_SIZE_OPTIONS.map((n) => (
              <option key={n} value={n}>
                {n}/trang
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40 sm:min-h-0"
          >
            <ChevronLeft size={16} /> <span className="hidden sm:inline">Trước</span>
          </button>
          <span className="min-w-16 px-2 text-center text-sm font-semibold text-slate-700 sm:min-w-20">
            {page} / {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40 sm:min-h-0"
          >
            <span className="hidden sm:inline">Sau</span> <ChevronRight size={16} />
          </button>
        </div>
      </div>
    </section>
  )
}
