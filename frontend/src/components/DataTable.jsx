export default function DataTable({ columns, rows, sort, desc, onSort }) {
  return (
    <div className="table-wrap">
      <table className="min-w-full">
        <thead><tr>{columns.map((c) => (
          <th key={c} className={`th ${onSort ? 'cursor-pointer select-none hover:text-white' : ''}`} onClick={() => onSort && onSort(c)}>{c}{sort === c ? (desc ? ' ↓' : ' ↑') : ''}</th>))}</tr></thead>
        <tbody>{rows.map((r, i) => (<tr key={i} className="hover:bg-white/[0.03]">{columns.map((c) => (
          <td key={c} className="td">{r[c] === null || r[c] === undefined ? <span className="text-slate-600">—</span> : typeof r[c] === 'number' ? (Number.isInteger(r[c]) ? r[c] : r[c].toFixed(3)) : String(r[c])}</td>))}</tr>))}</tbody>
      </table>
    </div>
  )
}
