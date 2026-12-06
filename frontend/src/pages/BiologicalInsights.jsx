import { useEffect, useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { Async, Card, CHART, EmptyState, ErrorState, fmt, Note, PageHeader, Term } from '../components/ui'
import Combobox from '../components/Combobox'
import Heatmap from '../components/Heatmap'
import Molecule from '../components/Molecule'

const GeneBars = ({ rows, color }) => (<div style={{ height: Math.max(180, rows.length * 22) }}><ResponsiveContainer width="100%" height="100%"><BarChart data={rows} layout="vertical"><CartesianGrid stroke={CHART.grid} horizontal={false} /><XAxis type="number" stroke={CHART.axis} fontSize={11} /><YAxis type="category" dataKey="gene" width={70} stroke={CHART.axis} fontSize={10} /><Tooltip contentStyle={CHART.tip} /><Bar dataKey="value" fill={color} radius={3} /></BarChart></ResponsiveContainer></div>)

export default function BiologicalInsights() {
  const drugs = useApi(() => api.drugs(), [])
  const [drug, setDrug] = useState(''); const [kind, setKind] = useState('drs'); const [multi, setMulti] = useState([])
  const opts = useMemo(() => (drugs.data || []).map((d) => ({ value: d.key, label: d.name, sub: d.n_cells_drs ? `${d.n_cells_drs} cell lines in DRS` : '' })), [drugs.data])
  useEffect(() => { if (opts.length && !drug) { setDrug(opts[0].value); setMulti(opts.slice(0, 6).map((o) => o.value)) } }, [opts, drug])
  const en = !!drug
  const genes = useApi(() => api.genes(drug, kind, 15), [drug, kind], { enabled: en })
  const cmp = useApi(() => api.compare(drug), [drug], { enabled: en })
  const resp = useApi(() => api.response(drug), [drug], { enabled: en })
  const enr = useApi(() => api.enrichment(drug, kind), [drug, kind], { enabled: en })
  const heat = useApi(() => api.heatmap(multi, kind), [multi.join(','), kind], { enabled: multi.length > 0 })
  const rec = useApi(() => api.recurrent(), [])
  const name = (opts.find((o) => o.value === drug) || {}).label
  const toggle = (k) => setMulti((m) => (m.includes(k) ? m.filter((x) => x !== k) : [...m, k].slice(-12)))
  return (
    <>
      <PageHeader title="Biological Insights" subtitle="Explore the gene-expression signatures behind the model: which genes characterise a drug's response and resistance." />
      <div className="mb-5"><Note tone="amber">Signatures come from few cell lines per drug (at least 6, often fewer than 10). Treat gene lists as exploratory associations, not validated biomarkers.</Note></div>
      {drugs.error && <ErrorState error={drugs.error} />}
      {drugs.data && opts.length === 0 && <EmptyState title="No drugs with signatures" message="Run the pipeline to build DS and DRS." hint="PYTHONPATH=src python -m drs.cli all" />}
      {opts.length > 0 && (<div className="space-y-5">
        <Card className="relative z-20"><div className="grid gap-4 md:grid-cols-3"><div className="md:col-span-2"><Combobox id="bio-drug" label="Drug" options={opts} value={drug} onChange={setDrug} /></div>
          <div><label className="label" htmlFor="kind">Signature</label><select id="kind" className="input" value={kind} onChange={(e) => setKind(e.target.value)}><option value="drs">DRS (resistance)</option><option value="drs_median">DRS (paper median-split)</option><option value="ds">DS (average response)</option></select></div></div></Card>
        <div className="grid gap-5 lg:grid-cols-3">
          <Card title="Structure"><Molecule drugKey={drug} name={name} /></Card>
          <Card title="Top genes" className="lg:col-span-2"><Async q={genes}>{(g) => (<div className="grid gap-4 sm:grid-cols-2"><div><div className="mb-1 text-sm font-semibold text-rose-300">Highest ({kind === 'ds' ? 'up after treatment' : 'higher in resistant cells'})</div><GeneBars rows={g.up} color={CHART.neg} /></div><div><div className="mb-1 text-sm font-semibold text-accent">Lowest</div><GeneBars rows={g.down} color={CHART.accent} /></div></div>)}</Async></Card>
        </div>
        <div className="grid gap-5 lg:grid-cols-2">
          <Card title="DS vs DRS" subtitle="Does resistance carry information beyond the average response?"><Async q={cmp}>{(c) => (<div className="space-y-2 text-sm text-slate-300"><p>Spearman correlation between DS and DRS gene values: <b className="text-white">{fmt(c.spearman)}</b></p><p className="text-xs text-slate-400">{c.note}</p>
            <div><b className="text-white">Shared top-up genes:</b> {c.overlap_up.join(', ') || 'none'}</div><div><b className="text-white">Shared top-down genes:</b> {c.overlap_down.join(', ') || 'none'}</div></div>)}</Async></Card>
          <Card title="Drug response distribution (GDSC LN IC50)"><Async q={resp}>{(r) => (<><div className="h-48"><ResponsiveContainer width="100%" height="100%"><BarChart data={r.hist}><CartesianGrid stroke={CHART.grid} vertical={false} /><XAxis dataKey="label" stroke={CHART.axis} fontSize={10} /><YAxis stroke={CHART.axis} fontSize={11} /><Tooltip contentStyle={CHART.tip} /><Bar dataKey="count" fill={CHART.blue} radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div>
            <p className="mt-2 text-xs text-slate-400">{r.n_cell_lines} cell lines · median {fmt(r.median_ln_ic50)} · most sensitive: {r.most_sensitive.map((x) => x.CELL_LINE_NAME).join(', ')} · most resistant: {r.most_resistant.map((x) => x.CELL_LINE_NAME).join(', ')}</p></>)}</Async></Card>
        </div>
        <Card title="Pathway enrichment" subtitle="Over-representation of the top 50 up / down genes"><Async q={enr}>{(e) => !e.available ? <EmptyState title="No pathway library installed" message={e.reason} /> : (<div className="grid gap-4 md:grid-cols-2">{['up', 'down'].map((k) => (<div key={k}><div className="mb-1 text-sm font-semibold text-white">{k === 'up' ? 'Top up genes' : 'Top down genes'}</div>{e.results[k].length === 0 ? <p className="text-sm text-slate-500">No terms enriched.</p> : <div className="table-wrap"><table className="min-w-full"><thead><tr><th className="th">Pathway</th><th className="th">Overlap</th><th className="th">FDR</th></tr></thead><tbody>{e.results[k].map((r) => <tr key={r.term}><td className="td">{r.term}</td><td className="td">{r.overlap}</td><td className="td">{Number(r.fdr).toExponential(1)}</td></tr>)}</tbody></table></div>}</div>))}<p className="text-xs text-slate-500 md:col-span-2">{e.method}. {e.note}</p></div>)}</Async></Card>
        <Card title="Signature heatmap" subtitle="Select up to 12 drugs; genes shown are those with the largest absolute values">
          <div className="mb-3 flex flex-wrap gap-1.5">{opts.slice(0, 40).map((o) => <button key={o.value} onClick={() => toggle(o.value)} className={`rounded-full border px-2.5 py-1 text-xs ${multi.includes(o.value) ? 'border-accent/50 bg-accent/10 text-accent' : 'border-white/10 text-slate-400 hover:bg-white/5'}`}>{o.label}</button>)}</div>
          {multi.length === 0 ? <EmptyState title="Select drugs" message="Pick at least one drug above." /> : <Async q={heat}>{(h) => <Heatmap rows={h.drugs} cols={h.genes} values={h.values} rowLabel={(k) => (opts.find((o) => o.value === k) || {}).label || k} />}</Async>}
        </Card>
        <Card title="Recurrent genes across drugs" subtitle="Genes with a large DRS in many drugs"><Async q={rec}>{(r) => (<><div className="h-72"><ResponsiveContainer width="100%" height="100%"><BarChart data={r.genes}><CartesianGrid stroke={CHART.grid} vertical={false} /><XAxis dataKey="gene" stroke={CHART.axis} fontSize={10} interval={0} angle={-45} textAnchor="end" height={60} /><YAxis stroke={CHART.axis} fontSize={11} allowDecimals={false} /><Tooltip contentStyle={CHART.tip} /><Bar dataKey="up" stackId="a" fill={CHART.neg} name="drugs: higher in resistant" /><Bar dataKey="down" stackId="a" fill={CHART.accent} name="drugs: lower in resistant" /></BarChart></ResponsiveContainer></div><p className="text-xs text-slate-500">{r.note} Drugs analysed: {r.n_drugs}; |t| ≥ {r.threshold}.</p></>)}</Async></Card>
      </div>)}
    </>
  )
}
