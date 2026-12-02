import { useEffect, useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, Legend, Line, ComposedChart, ReferenceLine } from 'recharts'
import { Download } from 'lucide-react'
import { api, errorInfo } from '../services/api'
import { useApi } from '../hooks/useApi'
import { Async, Card, CHART, EmptyState, fmt, Note, PageHeader, Term } from '../components/ui'
import { useToast } from '../components/Toast'

const SPLITS = { pair_group: 'Pair-held-out (headline)', cell_blind: 'Cell-line-held-out', drug_blind: 'Drug-held-out', random: 'Random (optimistic, leakage-prone)' }
const METRICS = ['RMSE', 'MSE', 'MAE', 'R2', 'Pearson', 'Spearman', 'AUC', 'Precision@5%']
const LOWER_BETTER = new Set(['RMSE', 'MSE', 'MAE'])

export default function ModelComparison() {
  const { toast } = useToast()
  const q = useApi(() => api.metrics(), [])
  const [split, setSplit] = useState('pair_group'); const [metric, setMetric] = useState('RMSE'); const [config, setConfig] = useState('multimodal'); const [sel, setSel] = useState('')
  const rows = q.data?.rows || []
  const configs = useMemo(() => [...new Set(rows.map((r) => r.config))], [rows])
  useEffect(() => { if (configs.length && !configs.includes(config)) setConfig(configs[0]) }, [configs, config])
  const inSplit = rows.filter((r) => r.split === split)
  const byConfig = inSplit.filter((r) => r.config === config).sort((a, b) => (LOWER_BETTER.has(metric) ? a[metric] - b[metric] : b[metric] - a[metric]))
  const best = (c) => { const x = inSplit.filter((r) => r.config === c && r[metric] != null); return x.length ? x.reduce((m, r) => (LOWER_BETTER.has(metric) ? r[metric] < m[metric] : r[metric] > m[metric]) ? r : m) : null }
  const ablation = configs.map((c) => { const b = best(c); return b && { config: c, model: b.model_label, value: b[metric] } }).filter(Boolean)
  const opts = byConfig.map((r) => `${r.config}|${r.model}`)
  const cur = sel && opts.includes(sel) ? sel : (opts.includes(`${config}|xgb`) ? `${config}|xgb` : opts[0])
  const [cc, mm] = (cur || '|').split('|')
  const oof = useApi(() => api.oof(cc, mm), [cc, mm], { enabled: !!cur })
  const dl = async () => { try { await api.download('metrics'); toast('Metrics CSV downloaded', 'success') } catch (e) { toast(errorInfo(e).message, 'error') } }
  const pts = oof.data?.points || []
  const resid = useMemo(() => { if (!pts.length) return []; const r = pts.map((p) => p.predicted - p.actual); const lo = Math.min(...r), hi = Math.max(...r), n = 20, w = (hi - lo) / n || 1; const c = Array(n).fill(0); r.forEach((v) => { c[Math.min(n - 1, Math.floor((v - lo) / w))]++ }); return c.map((v, i) => ({ label: (lo + i * w).toFixed(1), count: v })) }, [pts])
  const lim = pts.length ? [Math.floor(Math.min(...pts.map((p) => Math.min(p.actual, p.predicted)))), Math.ceil(Math.max(...pts.map((p) => Math.max(p.actual, p.predicted))))] : [0, 1]

  return (
    <>
      <PageHeader title="Model Comparison" subtitle="Cross-validated results for every algorithm and feature set, under four validation schemes.">
        <button className="btn-ghost" onClick={dl} disabled={!rows.length}><Download size={15} />Metrics CSV</button>
      </PageHeader>
      <Async q={q}>{(d) => !d.available ? <EmptyState title="No benchmark results yet" message="The benchmark has not been run." hint="PYTHONPATH=src python -m drs.cli benchmark" /> : (<div className="space-y-5">
        <Card>
          <div className="grid gap-3 sm:grid-cols-3">
            <div><label className="label" htmlFor="split"><Term name="Pair-held-out CV">Validation scheme</Term></label><select id="split" className="input" value={split} onChange={(e) => setSplit(e.target.value)}>{Object.entries(SPLITS).filter(([k]) => rows.some((r) => r.split === k)).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
            <div><label className="label" htmlFor="metric">Metric</label><select id="metric" className="input" value={metric} onChange={(e) => setMetric(e.target.value)}>{METRICS.map((m) => <option key={m}>{m}</option>)}</select></div>
            <div><label className="label" htmlFor="config">Feature set</label><select id="config" className="input" value={config} onChange={(e) => setConfig(e.target.value)}>{configs.map((c) => <option key={c}>{c}</option>)}</select></div>
          </div>
          {split === 'random' && <div className="mt-3"><Note tone="amber">Random splits let the same drug pair appear in training and test, which inflates scores. Use pair-held-out results for honest comparisons.</Note></div>}
        </Card>
        <Card title={`Models on “${config}” · ${metric}`} subtitle={LOWER_BETTER.has(metric) ? 'Lower is better' : 'Higher is better'}>
          <div style={{ height: Math.max(220, byConfig.length * 34) }}><ResponsiveContainer width="100%" height="100%"><BarChart data={byConfig.map((r) => ({ name: r.model_label, v: r[metric] }))} layout="vertical" margin={{ left: 20 }}><CartesianGrid stroke={CHART.grid} horizontal={false} /><XAxis type="number" stroke={CHART.axis} fontSize={11} /><YAxis type="category" dataKey="name" width={130} stroke={CHART.axis} fontSize={11} /><Tooltip contentStyle={CHART.tip} /><Bar dataKey="v" fill={CHART.accent} radius={3} /></BarChart></ResponsiveContainer></div>
        </Card>
        <Card title="Full results table" subtitle="Mean ± SD over cross-validation folds">
          <div className="table-wrap"><table className="min-w-full"><thead><tr>{['Feature set', 'Model', 'Folds', 'RMSE', 'MAE', 'R²', 'Pearson', 'Spearman', 'AUC', 'Prec@5%'].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
            <tbody>{inSplit.sort((a, b) => a.RMSE - b.RMSE).map((r) => (<tr key={r.config + r.model} className="hover:bg-white/[0.03]"><td className="td">{r.config}</td><td className="td">{r.model_label}</td><td className="td">{r.n_folds}</td>
              <td className="td font-semibold text-white">{fmt(r.RMSE)} ± {fmt(r.RMSE_sd)}</td><td className="td">{fmt(r.MAE)}</td><td className="td">{fmt(r.R2)}</td><td className="td">{fmt(r.Pearson)}</td><td className="td">{fmt(r.Spearman)}</td><td className="td">{fmt(r.AUC)}</td><td className="td">{fmt(r['Precision@5%'])}</td></tr>))}</tbody></table></div>
          <p className="mt-2 text-xs text-slate-500">AUC and precision use the reference-paper threshold S ≥ 10 where both classes exist in a test fold; otherwise n/a. Hyperparameters are defaults, not tuned.</p>
        </Card>
        <Card title="Ablation: best model per feature set" subtitle={`${SPLITS[split]} · ${metric}`}>
          <div className="h-72"><ResponsiveContainer width="100%" height="100%"><BarChart data={ablation.map((a) => ({ name: a.config, v: a.value, m: a.model }))}><CartesianGrid stroke={CHART.grid} vertical={false} /><XAxis dataKey="name" stroke={CHART.axis} fontSize={11} /><YAxis stroke={CHART.axis} fontSize={11} /><Tooltip contentStyle={CHART.tip} formatter={(v, n, p) => [Number(v).toFixed(3), p.payload.m]} /><Bar dataKey="v" fill={CHART.blue} radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></div>
          <p className="mt-2 text-xs text-slate-400"><b>drs_shuffled</b> is a null control: DRS vectors are randomly reassigned between drugs. If real DRS does not beat it, the DRS contributes no drug-specific information. <b>drs_paper</b> uses the paper's median-split DRS; <b>drs</b> is our continuous version. Differences between nearby bars may be within fold-to-fold noise (see ± in the table).</p>
        </Card>
        <Card title="Actual vs predicted (out-of-fold)" subtitle="Each point is a record predicted by a model that never saw its drug pair" action={<select aria-label="Model for plot" className="input !w-auto !py-2" value={cur} onChange={(e) => setSel(e.target.value)}>{opts.map((o) => <option key={o} value={o}>{o.replace('|', ' / ')}</option>)}</select>}>
          <Async q={oof}>{() => pts.length === 0 ? <EmptyState title="No out-of-fold predictions" message="They are saved for the pair-held-out split of selected models." /> : (
            <div className="grid gap-6 lg:grid-cols-2">
              <div className="h-72"><ResponsiveContainer width="100%" height="100%"><ScatterChart margin={{ bottom: 16, left: 4 }}><CartesianGrid stroke={CHART.grid} /><XAxis type="number" dataKey="actual" name="actual" domain={lim} stroke={CHART.axis} fontSize={11} label={{ value: 'Observed S', position: 'insideBottom', offset: -8, fill: CHART.axis, fontSize: 11 }} /><YAxis type="number" dataKey="predicted" name="predicted" domain={lim} stroke={CHART.axis} fontSize={11} label={{ value: 'Predicted S', angle: -90, position: 'insideLeft', fill: CHART.axis, fontSize: 11 }} /><Tooltip contentStyle={CHART.tip} /><ReferenceLine segment={[{ x: lim[0], y: lim[0] }, { x: lim[1], y: lim[1] }]} stroke="#64748b" strokeDasharray="4 4" /><Scatter data={pts} fill={CHART.accent} fillOpacity={0.35} /></ScatterChart></ResponsiveContainer></div>
              <div className="h-72"><div className="mb-1 text-center text-xs text-slate-400">Residuals (predicted − observed)</div><ResponsiveContainer width="100%" height="90%"><BarChart data={resid}><CartesianGrid stroke={CHART.grid} vertical={false} /><XAxis dataKey="label" stroke={CHART.axis} fontSize={10} interval={3} /><YAxis stroke={CHART.axis} fontSize={11} /><Tooltip contentStyle={CHART.tip} /><Bar dataKey="count" fill={CHART.violet} radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div>
            </div>)}</Async>
        </Card>
        <Card title="External validation">
          {d.external_validation.available ? <p className="text-sm text-slate-300">results/external_validation.csv is present (shown in the downloadable metrics report).</p> : <EmptyState title="Not evaluated" message={d.external_validation.reason} />}
        </Card>
      </div>)}</Async>
    </>
  )
}
