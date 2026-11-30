import { Briefcase, X } from 'lucide-react'
import type { Employee } from '../api'
import { TagPill } from './TagPill'

type Props = {
  employee: Employee
  onClose: () => void
  /** inline card (list) vs overlay panel */
  variant?: 'card' | 'panel'
}

function formatJobTitle(title?: string | null) {
  if (!title) return null
  return title
    .replace(/^IQ SCHOOL\s*\|\s*/i, '')
    .replace(/\s*—\s*Nhân sự:.*/i, '')
    .replace(/\s*\|\s*/g, ' · ')
    .trim()
}

export function EmployeeDetail({ employee, onClose, variant = 'card' }: Props) {
  const title = formatJobTitle(employee.job_title)
  const jd = (employee.job_description || '').trim()
  const shell =
    variant === 'panel'
      ? 'flex h-full min-h-0 flex-col overflow-hidden bg-white'
      : 'rounded-2xl border border-sky-100 bg-sky-50/60 p-4'

  return (
    <div className={shell} role="dialog" aria-label={`Chi tiết ${employee.name}`}>
      <div
        className={`flex shrink-0 items-start justify-between gap-3 ${
          variant === 'panel' ? 'border-b border-slate-100 px-5 py-4' : 'mb-3'
        }`}
      >
        <div className="min-w-0">
          {variant === 'panel' && (
            <p className="text-xs font-semibold tracking-wide text-slate-400 uppercase">
              Chi tiết nhân sự
            </p>
          )}
          <h3 className="truncate text-base font-semibold text-slate-900 sm:text-lg">
            {employee.name}
          </h3>
          {employee.english_name && (
            <p className="text-xs text-slate-500">{employee.english_name}</p>
          )}
          {title && (
            <p className="mt-1 flex items-start gap-1.5 text-sm text-sky-800">
              <Briefcase size={14} className="mt-0.5 shrink-0" aria-hidden />
              <span>{title}</span>
            </p>
          )}
        </div>
        <button
          type="button"
          onClick={onClose}
          className="shrink-0 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          aria-label="Đóng"
        >
          {variant === 'panel' ? <X size={16} /> : 'Đóng'}
        </button>
      </div>

      <div
        className={`min-h-0 flex-1 space-y-4 overflow-y-auto overscroll-contain ${
          variant === 'panel' ? 'px-5 py-4' : ''
        }`}
      >
        <dl className="grid gap-2 text-sm md:grid-cols-2">
          <div>
            <dt className="text-xs text-slate-500">Email</dt>
            <dd className="text-slate-800">{employee.email || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">SĐT</dt>
            <dd className="text-slate-800">{employee.phone || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Lớp chính</dt>
            <dd className="text-slate-800">{employee.main_class || '—'}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500">Vai trò</dt>
            <dd className="text-slate-800">{employee.role_code || '—'}</dd>
          </div>
        </dl>

        {(employee.nodes || []).length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {(employee.nodes || []).map((n) => (
              <TagPill key={n.id} label={n.name} color={n.color} />
            ))}
          </div>
        )}

        <div className="rounded-xl border border-amber-100 bg-amber-50/70 p-3">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <h4 className="text-xs font-semibold tracking-wide text-amber-900/80 uppercase">
              Mô tả công việc
            </h4>
            {employee.jd_shared != null && (
              <span
                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                  employee.jd_shared
                    ? 'bg-slate-200/80 text-slate-700'
                    : 'bg-sky-200/80 text-sky-900'
                }`}
              >
                {employee.jd_shared ? 'JD chung theo vị trí' : 'JD riêng'}
              </span>
            )}
          </div>
          {jd ? (
            <div className="space-y-1.5 text-sm leading-relaxed whitespace-pre-wrap text-slate-800">
              {jd}
            </div>
          ) : (
            <p className="text-sm text-slate-500">Chưa có mô tả công việc.</p>
          )}
        </div>
      </div>
    </div>
  )
}
