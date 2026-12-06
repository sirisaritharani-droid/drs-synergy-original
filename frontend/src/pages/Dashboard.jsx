import { Link } from 'react-router-dom'
import { Pill, Dna, Layers, Activity, Cpu, Trophy, ArrowRight } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { Async, Badge, Card, CHART, EmptyState, fmt, fmtInt, Note, PageHeader, Stat, stateTone } from '../components/ui'

const STEPS = [
  ['Landing page', '/', 'Purpose and scientific motivation'], ['Dashboard', '/app/dashboard', 'Real dataset and model statistics'], ['Dataset Explorer', '/app/datasets', 'DrugComb, GDSC and LINCS'],
  ['Prediction Lab', '/app/lab', 'Pick two drugs + a cell line, predict'], ['Result', '/app/lab', 'Score, interval and interpretation'], ['Explainable AI', '/app/explain', 'Which genes and features mattered'],
  ['Model Comparison', '/app/models', 'Benchmarks, ablation, leakage-aware splits'], ['Biological Insights', '/app/biology', 'Signatures, heatmaps, pathways'], ['Reports', '/app/reports', 'Download the prediction report'],
]

const ChartBox = ({ title, subtitle, children, h = 260 }) => (<Card title={title} subtitle={subtitle}><div style={{ height: h }}>{children}</div></Card>)

export default function Dashboard() {
  const q = useApi(() => api.dashboard(), [])
  return (
    <>
      <PageHeader title="Dashboard" subtitle="Every figure on this page is read from processed datasets and trained-model artifacts. Missing items are shown as setup steps, never filled in." />
      <Async q={q}>{(d) => {
        const c = d.cards || {}; const bar = (data, key = 'name') => (
          <ResponsiveContainer width="100%" height="100%"><BarChart data={data} layout="vertical" margin={{ left: 10 }}><CartesianGrid stroke={CHART.grid} horizontal={false} /><XAxis type="number" stroke={CHART.axis} fontSize={11} /><YAxis type="category" dataKey={key} width={110} stroke={CHART.axis} fontSize={11} /><Tooltip contentStyle={CHART.tip} /><Bar dataKey="count" fill={CHART.accent} radius={[0, 6, 6, 0]} /></BarChart></ResponsiveContainer>)
        const sd = d.synergy_distribution
        return (<div className="space-y-6">
          {d.setup_needed.length > 0 && <Note tone="amber"><b>Setup needed.</b> {d.setup_needed.join(' ')} See the Research Pipeline page for the status of every stage.</Note>}
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
            <Stat icon={Pill} label="Drugs" value={fmtInt(c.drugs)} hint="with structure + DS + DRS" />
            <Stat icon={Dna} label="Cell lines" value={fmtInt(c.cell_lines)} hint="in modelling table" />
            <Stat icon={Layers} label="Combination records" value={fmtInt(c.combination_records)} hint="DrugComb rows used" />
            <Stat icon={Activity} label="Expression profiles" value={fmtInt(c.expression_profiles)} hint="LINCS Level 5 signatures" />
            <Stat icon={Cpu} label="Trained models" value={fmtInt(c.models)} />
            <Stat icon={Trophy} label="Best RMSE" value={d.latest_performance ? fmt(d.latest_performance.rmse) : null} hint={d.latest_performance ? `${d.latest_performance.label} · pair-held-out CV` : 'no benchmark yet'} term="RMSE" />
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <ChartBox title="Drug dataset distribution" subtitle="Records per drug (top 15)">{d.charts ? bar(d.charts.drug_records) : <EmptyState title="No modelling table yet" />}</ChartBox>
            <ChartBox title="Cell-line distribution" subtitle="Records per cell line (top 15)">{d.charts ? bar(d.charts.cell_records) : <EmptyState title="No modelling table yet" />}</ChartBox>
            <ChartBox title="Synergy score distribution" subtitle={sd ? `S score of ${fmtInt(sd.n)} records · dashed line = threshold ${sd.threshold} used by the reference paper` : ''}>
              {sd ? <ResponsiveContainer width="100%" height="100%"><BarChart data={sd.hist.map((b) => ({ x: (b.x0 + b.x1) / 2, count: b.count }))}><CartesianGrid stroke={CHART.grid} vertical={false} /><XAxis dataKey="x" type="number" domain={['dataMin', 'dataMax']} tickFormatter={(v) => v.toFixed(0)} stroke={CHART.axis} fontSize={11} /><YAxis stroke={CHART.axis} fontSize={11} /><Tooltip contentStyle={CHART.tip} labelFormatter={(v) => `S ≈ ${Number(v).toFixed(1)}`} /><Bar dataKey="count" fill={CHART.blue} radius={[3, 3, 0, 0]} /><ReferenceLine x={sd.threshold} stroke={CHART.accent} strokeDasharray="4 4" /></BarChart></ResponsiveContainer> : <EmptyState title="Not generated yet" />}
            </ChartBox>
            <ChartBox title="Model performance" subtitle="RMSE, pair-held-out cross-validation (lower is better)">
              {d.model_performance?.length ? <ResponsiveContainer width="100%" height="100%"><BarChart data={d.model_performance.map((m) => ({ name: `${m.model} · ${m.config}`, rmse: m.rmse }))} layout="vertical" margin={{ left: 20 }}><CartesianGrid stroke={CHART.grid} horizontal={false} /><XAxis type="number" stroke={CHART.axis} fontSize={11} /><YAxis type="category" dataKey="name" width={170} stroke={CHART.axis} fontSize={10} /><Tooltip contentStyle={CHART.tip} formatter={(v) => v.toFixed(3)} /><Bar dataKey="rmse" radius={[0, 6, 6, 0]}>{d.model_performance.map((_, i) => <Cell key={i} fill={i % 2 ? CHART.violet : CHART.accent} />)}</Bar></BarChart></ResponsiveContainer> : <EmptyState title="No benchmark yet" hint="python -m drs.cli benchmark" />}
            </ChartBox>
            <ChartBox title="Feature category distribution" subtitle="Input features of the multimodal model, by source">
              {d.feature_categories ? bar(d.feature_categories) : <EmptyState title="No multimodal model yet" />}
            </ChartBox>
            <Card title="Pipeline & model status">
              <ul className="space-y-2 text-sm">{Object.entries(d.pipeline || {}).map(([k, v]) => (<li key={k} className="flex items-center justify-between gap-3"><span className="capitalize text-slate-300">{k}</span><span className="flex items-center gap-2 text-xs text-slate-500">{v.updated}<Badge tone={stateTone[v.state]}>{v.state}</Badge></span></li>))}
                {!Object.keys(d.pipeline || {}).length && <li className="text-slate-500">No pipeline stage has run yet.</li>}</ul>
              <Link to="/app/workflow" className="mt-4 inline-flex items-center gap-1 text-sm text-accent hover:underline">Open workflow <ArrowRight size={14} /></Link>
            </Card>
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Recent activity" subtitle="Latest predictions made in this application">
              {d.recent_predictions.length ? <ul className="divide-y divide-white/5">{d.recent_predictions.map((p) => (<li key={p.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm"><span className="text-slate-200">{p.drug_a_name} + {p.drug_b_name} <span className="text-slate-500">in {p.cell_line}</span></span><span className="flex items-center gap-2"><Badge tone="cyan">S = {fmt(p.predicted)}</Badge><span className="text-xs text-slate-500">{p.created_at}</span></span></li>))}</ul> : <p className="text-sm text-slate-500">No predictions yet. Try the Prediction Lab.</p>}
            </Card>
            <Card title="Demonstration guide" subtitle="A suggested path for the live presentation">
              <ol className="space-y-1.5">{STEPS.map(([n, to, t], i) => (<li key={n}><Link to={to} className="group flex items-center gap-3 rounded-lg px-2 py-1.5 hover:bg-white/5"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-accent/10 text-xs font-bold text-accent">{i + 1}</span><span className="text-sm text-slate-200">{n}</span><span className="hidden text-xs text-slate-500 sm:inline">· {t}</span><ArrowRight size={14} className="ml-auto text-slate-600 group-hover:text-accent" /></Link></li>))}</ol>
            </Card>
          </div>
        </div>)
      }}</Async>
    </>
  )
}
