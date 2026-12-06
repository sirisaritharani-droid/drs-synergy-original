import { useEffect, useState } from 'react'
import { Download, Search, X } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { Async, Badge, Card, CHART, EmptyState, ErrorState, fmtInt, Note, PageHeader, Spinner, Stat } from '../components/ui'
import DataTable from '../components/DataTable'

const LABELS = { drugcomb: 'DrugComb', gdsc: 'GDSC', lincs: 'LINCS', lincs_signatures: 'LINCS metadata', drs: 'DRS', drs_median: 'DRS (paper)', ds: 'DS', pairs: 'Modelling table' }

export default function DatasetExplorer() {
  const sum = useApi(() => api.datasetsSummary(), [])
  const [sel, setKey] = useState('drugcomb')
  const shown = sum.data?.datasets.filter((d) => d.available) ?? []
  const key = shown.length && !shown.some((d) => d.key === sel) ? shown[0].key : sel
  const [page, setPage] = useState(1); const [search, setSearch] = useState(''); const [drug, setDrug] = useState(''); const [cell, setCell] = useState('')
  const [sort, setSort] = useState(null); const [desc, setDesc] = useState(false); const [dcol, setDcol] = useState(null)
  const meta = sum.data?.datasets.find((d) => d.key === key)
  const ok = !!meta?.available
  const rec = useApi(() => api.records({ dataset: key, page, page_size: 15, search: search || undefined, drug: drug || undefined, cell: cell || undefined, sort: sort || undefined, desc }), [key, page, search, drug, cell, sort, desc], { enabled: ok })
  const desc_ = useApi(() => api.datasetDescribe(key), [key], { enabled: ok })
  const dist = useApi(() => api.datasetDistribution(key, dcol), [key, dcol], { enabled: ok && !!dcol })
  useEffect(() => { setPage(1); setDcol(null); setSort(null) }, [key])
  useEffect(() => { setPage(1) }, [search, drug, cell])
  const hasDrugCol = rec.data?.columns.some((c) => /drug|pert_iname/i.test(c)); const hasCellCol = rec.data?.columns.some((c) => /cell/i.test(c))
  const integ = sum.data?.integration; const ver = sum.data?.lincs_verification

  return (
    <>
      <PageHeader title="Dataset Explorer" subtitle="Browse the integrated datasets exactly as the models see them. Statistics are computed from the files on disk." />
      <Async q={sum}>{(s) => (<>
        <div className="mb-5 flex flex-wrap gap-2">{(shown.length ? shown : s.datasets).map((d) => (<button key={d.key} onClick={() => setKey(d.key)} className={`rounded-xl border px-3.5 py-2 text-sm font-medium transition ${key === d.key ? 'border-accent/50 bg-accent/10 text-accent' : 'border-white/10 text-slate-300 hover:bg-white/5'}`}>{LABELS[d.key]}</button>))}</div>
        {!ok ? <EmptyState title={`${meta.label} is not available`} message={`${meta.file} has not been generated. ${meta.key === 'lincs' ? 'It is created by src/14_extract_level5_expression.py once the Level 5 GCTX has been downloaded.' : 'Run the pipeline steps in the README.'}`} hint="python -m drs.cli all" /> : (
          <div className="space-y-5">
            <Card title={meta.label} subtitle={meta.description} action={<a className="btn-ghost !py-2" href={api.downloadUrl(key)}><Download size={15} />Download CSV</a>}>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <Stat label="Rows" value={fmtInt(meta.rows)} /><Stat label="Columns" value={fmtInt(meta.columns)} /><Stat label="File size" value={`${meta.size_mb} MB`} /><Stat label="Missing cells" value={desc_.data ? fmtInt(desc_.data.total_missing) : '…'} />
              </div>
            </Card>
            <Card title="Records">
              <div className="mb-4 grid gap-3 sm:grid-cols-3">
                <div className="relative"><Search size={14} className="absolute left-3 top-3.5 text-slate-500" /><input className="input !pl-9" placeholder="Search text…" aria-label="Search records" value={search} onChange={(e) => setSearch(e.target.value)} /></div>
                <input className="input" placeholder="Filter by drug (exact name)" aria-label="Filter by drug" value={drug} onChange={(e) => setDrug(e.target.value)} disabled={rec.data && !hasDrugCol} />
                <input className="input" placeholder="Filter by cell line (exact name)" aria-label="Filter by cell line" value={cell} onChange={(e) => setCell(e.target.value)} disabled={rec.data && !hasCellCol} />
              </div>
              {(search || drug || cell) && <button className="mb-3 inline-flex items-center gap-1 text-xs text-accent" onClick={() => { setSearch(''); setDrug(''); setCell('') }}><X size={12} />Clear filters</button>}
              <Async q={rec}>{(r) => r.total === 0 ? <EmptyState title="No records match" message="Try removing a filter. Drug and cell filters need the exact name used in this table." /> : (<>
                <DataTable columns={r.columns} rows={r.rows} sort={sort} desc={desc} onSort={(c) => { if (sort === c) setDesc(!desc); else { setSort(c); setDesc(false) } }} />
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400"><span>{fmtInt(r.total)} records{r.hidden_columns > 0 && ` · showing first ${r.columns.length} columns (+${r.hidden_columns} more, see Columns below)`}</span>
                  <span className="flex items-center gap-2"><button className="btn-ghost !px-3 !py-1.5" disabled={page <= 1} onClick={() => setPage(page - 1)}>Prev</button>Page {page} of {Math.max(1, Math.ceil(r.total / r.page_size))}<button className="btn-ghost !px-3 !py-1.5" disabled={page * r.page_size >= r.total} onClick={() => setPage(page + 1)}>Next</button></span></div></>)}</Async>
            </Card>
            <Card title="Columns and missing values" subtitle="Click a column name to see its distribution">
              <Async q={desc_}>{(d) => (<>
                <div className="table-wrap max-h-80 overflow-y-auto"><table className="min-w-full"><thead><tr>{['Column', 'Type', 'Missing', '% missing', 'Unique'].map((h) => <th key={h} className="th sticky top-0">{h}</th>)}</tr></thead><tbody>{d.columns.slice(0, 300).map((c) => (<tr key={c.name} className="hover:bg-white/[0.03]"><td className="td"><button className={`font-mono text-xs ${dcol === c.name ? 'text-accent' : 'text-slate-200 hover:text-accent'}`} onClick={() => setDcol(c.name)}>{c.name}</button></td><td className="td text-slate-400">{c.dtype}</td><td className="td">{fmtInt(c.missing)}</td><td className="td">{c.missing_pct}</td><td className="td">{fmtInt(c.n_unique)}</td></tr>))}</tbody></table></div>
                {d.columns.length > 300 && <p className="mt-2 text-xs text-slate-500">Showing 300 of {d.columns.length} columns.</p>}</>)}</Async>
              {dcol && <div className="mt-5"><div className="mb-2 text-sm font-semibold text-white">Distribution of <span className="font-mono text-accent">{dcol}</span></div>
                <Async q={dist}>{(d) => (<div className="h-64"><ResponsiveContainer width="100%" height="100%"><BarChart data={d.bins}><CartesianGrid stroke={CHART.grid} vertical={false} /><XAxis dataKey="label" stroke={CHART.axis} fontSize={10} interval="preserveStartEnd" /><YAxis stroke={CHART.axis} fontSize={11} /><Tooltip contentStyle={CHART.tip} /><Bar dataKey="count" fill={CHART.accent} radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div>)}</Async></div>}
            </Card>
          </div>)}

        <Card title="Dataset integration" subtitle="How the raw data were matched and filtered (computed by the pipeline)" className="mt-5">
          {!integ ? <EmptyState title="Integration statistics not generated yet" message="They are written when the dataset stage of the pipeline finishes." hint="python -m drs.cli dataset" /> : (<div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <Stat label="Total DrugComb records" value={fmtInt(integ.drugcomb_rows_total)} hint="before filtering" /><Stat label="Records used" value={fmtInt(integ.rows_used)} hint={`${fmtInt(integ.pairs_used)} pair × cell records`} />
              <Stat label="Matched drugs" value={`${integ.drugs_used_in_models} / ${integ.drugs_in_drugcomb_subset}`} hint="have structure + DS + DRS" /><Stat label="Matched cell lines" value={`${integ.cells_used} / ${integ.cells_in_drugcomb_subset}`} hint={`context: ${integ.cell_context_source}`} />
              <Stat label="Unmatched records" value={fmtInt(integ.rows_unmatched)} hint="dropped by the filters below" /><Stat label="Drugs with DS" value={fmtInt(integ.drugs_with_DS)} /><Stat label="Drugs with DRS" value={fmtInt(integ.drugs_with_DRS)} hint="need >= 6 cell lines" /><Stat label="Drugs with structure" value={fmtInt(integ.drugs_with_structure)} />
            </div>
            <div><div className="label">Filtering applied</div><ul className="list-inside list-disc text-sm text-slate-300">{integ.filtering.map((f) => <li key={f}>{f}</li>)}</ul></div>
            {ver && <div className="flex flex-wrap items-center gap-3 rounded-xl border border-white/[0.07] p-3 text-sm"><Badge tone={ver.passed ? 'green' : 'red'}>LINCS Level 5 verification {ver.passed ? 'passed' : 'FAILED'}</Badge><span className="text-slate-400">{ver.found} of {ver.requested} requested signatures found in {ver.file}; {ver.landmark_genes_found} landmark genes.</span></div>}
          </div>)}
        </Card>
      </>)}</Async>
    </>
  )
}
