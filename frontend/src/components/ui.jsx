import { useState } from 'react'
import { AlertTriangle, Info, Loader2, DatabaseZap } from 'lucide-react'
import { GLOSSARY } from '../config/glossary'

export const cx = (...a) => a.filter(Boolean).join(' ')

export function Card({ title, subtitle, action, children, className = '' }) {
  return (
    <section className={cx('card p-5 animate-fadeUp', className)}>
      {(title || action) && (
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>{title && <h3 className="text-base font-semibold text-white">{title}</h3>}{subtitle && <p className="mt-0.5 text-xs text-slate-400">{subtitle}</p>}</div>
          {action}
        </div>
      )}
      {children}
    </section>
  )
}

export function Stat({ icon: Icon, label, value, hint, term }) {
  return (
    <div className="card p-4 animate-fadeUp">
      <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">{Icon && <Icon size={14} className="text-accent" />}{term ? <Term name={term}>{label}</Term> : label}</div>
      <div className="mt-2 text-2xl font-bold text-white">{value ?? <span className="text-slate-500">n/a</span>}</div>
      {hint && <div className="mt-1 text-xs text-slate-400">{hint}</div>}
    </div>
  )
}

export function Badge({ tone = 'slate', children }) {
  const t = { slate: 'bg-white/5 text-slate-300', green: 'bg-emerald-400/10 text-emerald-300', amber: 'bg-amber-400/10 text-amber-300', red: 'bg-rose-400/10 text-rose-300', cyan: 'bg-accent/10 text-accent' }[tone]
  return <span className={cx('inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold', t)}>{children}</span>
}

export const stateTone = { done: 'green', running: 'cyan', pending: 'slate', blocked: 'amber', failed: 'red' }

export function Spinner({ label = 'Loading' }) {
  return <div role="status" className="flex items-center gap-2 py-6 text-sm text-slate-400"><Loader2 className="animate-spin text-accent" size={18} />{label}…</div>
}

export function Skeleton({ h = 'h-24' }) { return <div className={cx('animate-pulse rounded-xl bg-white/5', h)} /> }

/** Data-not-ready / setup state. Used instead of ever showing invented numbers. */
export function EmptyState({ title = 'Nothing to show yet', message, hint, icon: Icon = DatabaseZap }) {
  return (
    <div className="flex flex-col items-center rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-6 py-10 text-center">
      <Icon className="mb-3 text-accent/70" size={28} />
      <div className="font-semibold text-white">{title}</div>
      {message && <p className="mt-1 max-w-xl text-sm text-slate-400">{message}</p>}
      {hint && <code className="mt-3 rounded-lg bg-navy-900 px-3 py-1.5 text-xs text-accent-soft">{hint}</code>}
    </div>
  )
}

export function ErrorState({ error, onRetry }) {
  if (!error) return null
  const setup = error.code === 'data_not_available'
  return setup ? <EmptyState title="Data not available yet" message={error.message} hint="python -m drs.cli all" /> : (
    <div role="alert" className="flex items-start gap-3 rounded-xl border border-rose-400/30 bg-rose-400/5 p-4 text-sm">
      <AlertTriangle className="mt-0.5 shrink-0 text-rose-300" size={18} />
      <div className="flex-1"><div className="font-semibold text-rose-200">{error.code === 'unsupported_input' ? 'This input is not supported' : 'Something went wrong'}</div><div className="mt-0.5 text-rose-100/80">{error.message}</div></div>
      {onRetry && <button className="btn-ghost !py-1.5" onClick={onRetry}>Retry</button>}
    </div>
  )
}

/** Wraps a useApi result: loading / error / data. */
export function Async({ q, children, empty, skeleton }) {
  if (q.loading) return skeleton || <Spinner />
  if (q.error) return <ErrorState error={q.error} onRetry={q.reload} />
  if (q.data === null || q.data === undefined) return null   // query disabled / not started
  if (empty && empty(q.data)) return null
  return children(q.data)
}

/** Hover/focus tooltip that explains a scientific term from the glossary. */
export function Term({ name, children }) {
  const [open, setOpen] = useState(false)
  const def = GLOSSARY[name]
  if (!def) return <>{children ?? name}</>
  return (
    <span className="relative inline-block" onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
      <button type="button" onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} className="cursor-help border-b border-dotted border-accent/60 text-inherit focus:outline-none">{children ?? name}</button>
      {open && <span role="tooltip" className="absolute left-0 top-full z-30 mt-1.5 w-64 rounded-xl border border-white/10 bg-navy-800 p-3 text-left text-xs font-normal normal-case leading-relaxed tracking-normal text-slate-200 shadow-xl"><b className="text-accent">{name}</b><br />{def}</span>}
    </span>
  )
}

export function Note({ children, tone = 'cyan' }) {
  const c = tone === 'amber' ? 'border-amber-400/25 bg-amber-400/5 text-amber-100/90' : 'border-accent/20 bg-accent/5 text-slate-300'
  return <div className={cx('flex gap-2.5 rounded-xl border p-3 text-xs leading-relaxed', c)}><Info size={15} className="mt-0.5 shrink-0 text-accent" /><div>{children}</div></div>
}

export function PageHeader({ title, subtitle, children }) {
  return (<div className="mb-6 flex flex-wrap items-end justify-between gap-3"><div><h1 className="h-page">{title}</h1>{subtitle && <p className="mt-1 max-w-3xl text-sm text-slate-400">{subtitle}</p>}</div>{children}</div>)
}

export const fmt = (v, d = 2) => (v === null || v === undefined || Number.isNaN(v) ? 'n/a' : Number(v).toFixed(d))
export const fmtInt = (v) => (v === null || v === undefined ? 'n/a' : Number(v).toLocaleString())
export const CHART = { grid: 'rgba(255,255,255,.07)', axis: '#94a3b8', accent: '#22d3ee', blue: '#3b82f6', violet: '#a78bfa', pos: '#34d399', neg: '#fb7185', tip: { background: '#0d1d3d', border: '1px solid rgba(255,255,255,.1)', borderRadius: 12, color: '#e2e8f0', fontSize: 12 } }
