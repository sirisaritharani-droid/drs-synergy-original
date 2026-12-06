import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from 'recharts'
import { api, errorInfo } from '../services/api'
import { useApi } from '../hooks/useApi'
import { Async, Card, CHART, EmptyState, ErrorState, fmt, Note, PageHeader, Spinner, Term } from '../components/ui'

export default function ExplainableAI() {
  const models = useApi(() => api.models(), [])
  const hist = useApi(() => api.history(30), [])
  const explainable = (models.data?.models || []).filter((m) => m.explain && m.has_global_shap !== false)
  const [mid, setMid] = useState('')
  const [pid, setPid] = useState('')
  const [feat, setFeat] = useState(0)
  useEffect(() => { if (explainable.length && !mid) setMid((explainable.find((m) => m.config === 'multimodal' && m.model === 'xgb') || explainable.find((m) => m.config === 'multimodal') || explainable[0]).id) }, [explainable, mid])
  const g = useApi(() => api.shapGlobal(mid), [mid], { enabled: !!mid })
  const loc = useApi(() => api.explain({ prediction_id: Number(pid), top: 15 }), [pid], { enabled: !!pid })
  const bars = (rows, k, name) => (<div style={{ height: Math.max(200, rows.length * 24) }}><ResponsiveContainer width="100%" height="100%"><BarChart data={rows.map((r) => ({ n: name(r), v: r[k] })).reverse()} layout="vertical"><CartesianGrid stroke={CHART.grid} horizontal={false} /><XAxis type="number" stroke={CHART.axis} fontSize={11} /><YAxis type="category" dataKey="n" width={150} stroke={CHART.axis} fontSize={10} /><Tooltip contentStyle={CHART.tip} /><Bar dataKey="v" fill={CHART.accent} radius={3} /></BarChart></ResponsiveContainer></div>)
  const sw = g.data?.beeswarm?.[feat]
  return (
    <>
      <PageHeader title="Explainable AI" subtitle="Which inputs does the model rely on? SHAP splits each prediction into per-feature contributions." />
      <div className="mb-5"><Note tone="amber">SHAP shows what the <b>model</b> used. These are statistical associations in the training data, not proven biological mechanisms or causal effects.</Note></div>
      {models.error && <ErrorState error={models.error} />}
      {models.data && explainable.length === 0 && <EmptyState title="No explainable models trained yet" message="Train XGBoost, the Fusion Ensemble or a linear model to see SHAP results." hint="PYTHONPATH=src python -m drs.cli train" />}
      {explainable.length > 0 && (<div className="space-y-5">
        <Card title="Global importance" subtitle="Average absolute SHAP over a sample of training records" action={<select aria-label="Model" className="input !w-auto" value={mid} onChange={(e) => { setMid(e.target.value); setFeat(0) }}>{explainable.map((m) => <option key={m.id} value={m.id}>{m.model_label} / {m.config_label}</option>)}</select>}>
          <Async q={g}>{(d) => (<div className="space-y-6">
            <p className="text-xs text-slate-400">{d.note} · {d.n_samples} records sampled</p>
            <div className="grid gap-6 lg:grid-cols-2">
              <div><div className="mb-2 text-sm font-semibold text-white">Top features</div>{bars(d.top_features.slice(0, 15), 'mean_abs_shap', (r) => r.feature)}</div>
              <div><div className="mb-2 text-sm font-semibold text-white">Importance by feature block</div>{bars(d.by_block, 'mean_abs_shap', (r) => r.block)}<p className="mt-2 text-xs text-slate-500">sum of mean |SHAP| over the block's features: compares chemistry, DS, DRS and cell context.</p></div>
            </div>
            <div><div className="mb-2 text-sm font-semibold text-white">Top genes / signature entries (gene-level, summed over sum and |difference| encodings)</div>{bars(d.top_genes.slice(0, 15), 'mean_abs_shap', (r) => `${r.block}: ${r.feature}`)}</div>
            {sw && <div><div className="mb-2 flex flex-wrap items-center gap-3 text-sm font-semibold text-white">Feature value vs SHAP value
              <select aria-label="Feature" className="input !w-auto !py-1.5 text-xs" value={feat} onChange={(e) => setFeat(Number(e.target.value))}>{d.beeswarm.map((b, i) => <option key={b.feature} value={i}>{b.feature}</option>)}</select></div>
              <div className="h-64"><ResponsiveContainer width="100%" height="100%"><ScatterChart><CartesianGrid stroke={CHART.grid} /><XAxis type="number" dataKey="value" name="feature value" stroke={CHART.axis} fontSize={11} /><YAxis type="number" dataKey="shap" name="SHAP" stroke={CHART.axis} fontSize={11} /><Tooltip contentStyle={CHART.tip} cursor={{ strokeDasharray: '3 3' }} /><Scatter data={sw.points} fill={CHART.violet} fillOpacity={0.6} /></ScatterChart></ResponsiveContainer></div>
              <p className="text-xs text-slate-500">Each dot is one training record. A clear slope means the model's output changes steadily with this feature.</p></div>}
          </div>)}</Async>
        </Card>
        <Card title="Explain a specific prediction" subtitle="Pick a prediction made in the Prediction Lab">
          <Async q={hist}>{(h) => h.items.length === 0 ? <EmptyState title="No predictions yet" message="Make a prediction in the Prediction Lab, then return here." /> : (<>
            <select aria-label="Prediction" className="input mb-4 max-w-xl" value={pid} onChange={(e) => setPid(e.target.value)}><option value="">Select a prediction…</option>{h.items.map((p) => <option key={p.id} value={p.id}>#{p.id} {p.drug_a_name} + {p.drug_b_name} · {p.cell_line} · {fmt(p.predicted)}</option>)}</select>
            {pid && <Async q={loc}>{(e) => !e.available ? <EmptyState title="Not available for this model" message={e.reason} /> : (<div className="grid gap-6 lg:grid-cols-2">
              <div><div className="mb-2 text-sm font-semibold text-white">Gene / signature contributions</div>{bars(e.gene_contributions, 'contribution', (r) => `${r.block}: ${r.feature}`)}</div>
              <div><div className="mb-2 text-sm font-semibold text-white">Chemistry &amp; <Term name="Drug Resistance Signature (DRS)">resistance-score</Term> contributions</div>{bars(e.drug_feature_contributions, 'contribution', (r) => `${r.block}: ${r.feature}`)}</div>
              <p className="text-xs text-slate-400 lg:col-span-2">Baseline {fmt(e.base_value)} + contributions = prediction {fmt(e.prediction)}. {e.warning}</p></div>)}</Async>}</>)}</Async>
        </Card>
      </div>)}
    </>
  )
}
