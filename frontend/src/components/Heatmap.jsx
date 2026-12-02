/** Real values only: diverging blue-white-red-ish colour scale computed from the data passed in. */
export default function Heatmap({ rows, cols, values, rowLabel = (x) => x, colLabel = (x) => x }) {
  const flat = values.flat(); const m = Math.max(...flat.map((v) => Math.abs(v)), 1e-9)
  const color = (v) => { const t = Math.min(1, Math.abs(v) / m); return v >= 0 ? `rgba(251,113,133,${0.12 + 0.88 * t})` : `rgba(34,211,238,${0.12 + 0.88 * t})` }
  return (
    <div className="overflow-x-auto">
      <div className="inline-block min-w-full">
        <div className="grid" style={{ gridTemplateColumns: `9rem repeat(${cols.length}, minmax(1.6rem, 1fr))` }}>
          <div />
          {cols.map((c) => <div key={c} className="h-20 -rotate-45 origin-bottom-left whitespace-nowrap pl-2 text-[10px] text-slate-400">{colLabel(c)}</div>)}
          {rows.map((r, i) => (<div key={r} className="contents"><div className="truncate pr-2 text-xs leading-7 text-slate-300">{rowLabel(r)}</div>
            {values[i].map((v, j) => <div key={j} title={`${rowLabel(r)} · ${cols[j]}: ${v.toFixed(3)}`} className="m-px h-7 rounded-sm" style={{ background: color(v) }} />)}</div>))}
        </div>
      </div>
      <div className="mt-3 flex items-center gap-2 text-[11px] text-slate-400"><span className="h-3 w-3 rounded-sm bg-accent/80" /> lower expression / negative<span className="ml-3 h-3 w-3 rounded-sm bg-rose-400/80" /> higher expression / positive · scale ±{m.toFixed(2)}</div>
    </div>
  )
}
