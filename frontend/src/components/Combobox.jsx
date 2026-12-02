import { useEffect, useMemo, useRef, useState } from 'react'
import { ChevronDown, Search, X } from 'lucide-react'

/** Searchable dropdown. options: [{ value, label, sub? }] */
export default function Combobox({ label, options = [], value, onChange, placeholder = 'Search…', disabled, id }) {
  const [open, setOpen] = useState(false)
  const [q, setQ] = useState('')
  const ref = useRef(null)
  const sel = options.find((o) => o.value === value)
  const list = useMemo(() => {
    const s = q.trim().toLowerCase()
    return (s ? options.filter((o) => o.label.toLowerCase().includes(s) || (o.sub || '').toLowerCase().includes(s)) : options).slice(0, 200)
  }, [q, options])
  useEffect(() => { const h = (e) => ref.current && !ref.current.contains(e.target) && setOpen(false); document.addEventListener('mousedown', h); return () => document.removeEventListener('mousedown', h) }, [])
  return (
    <div ref={ref} className="relative">
      {label && <label htmlFor={id} className="label">{label}</label>}
      <button id={id} type="button" disabled={disabled} aria-haspopup="listbox" aria-expanded={open} onClick={() => setOpen((o) => !o)}
        className="input flex items-center justify-between text-left disabled:opacity-50">
        <span className={sel ? 'text-slate-100' : 'text-slate-500'}>{sel ? sel.label : placeholder}</span>
        <span className="flex items-center gap-1">{sel && <X size={14} className="text-slate-500 hover:text-white" onClick={(e) => { e.stopPropagation(); onChange(null) }} />}<ChevronDown size={16} className="text-slate-500" /></span>
      </button>
      {open && (
        <div className="absolute z-40 mt-1.5 w-full rounded-xl border border-white/10 bg-navy-800 p-2 shadow-2xl">
          <div className="relative mb-2"><Search size={14} className="absolute left-3 top-3 text-slate-500" /><input autoFocus className="input !pl-8" placeholder={placeholder} value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <ul role="listbox" className="max-h-60 overflow-auto">
            {list.length === 0 && <li className="px-3 py-2 text-sm text-slate-500">No match</li>}
            {list.map((o) => (
              <li key={o.value} role="option" aria-selected={o.value === value} onClick={() => { onChange(o.value); setOpen(false); setQ('') }}
                className={`cursor-pointer rounded-lg px-3 py-2 text-sm hover:bg-white/10 ${o.value === value ? 'bg-accent/10 text-accent' : 'text-slate-200'}`}>
                {o.label}{o.sub && <span className="ml-2 text-xs text-slate-500">{o.sub}</span>}
              </li>))}
          </ul>
        </div>
      )}
    </div>
  )
}
