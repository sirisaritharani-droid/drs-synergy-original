import { useEffect, useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { FileDown, FlaskConical, Play, Sparkles } from 'lucide-react'
import { api, errorInfo } from '../services/api'
import { useApi } from '../hooks/useApi'
import { Async, Badge, Card, CHART, EmptyState, ErrorState, fmt, Note, PageHeader, Spinner, Term } from '../components/ui'
import Combobox from '../components/Combobox'
import Molecule from '../components/Molecule'
import { useToast } from '../components/Toast'

const Contribs = ({ rows, label }) => !rows?.length ? <p className="text-sm text-slate-500">None</p> : (
  <div style={{ height: Math.max(160, rows.length * 26) }}><ResponsiveContainer width="100%" height="100%"><BarChart data={rows.map((r) => ({ name: `${r.block}: ${r.feature}`, v: r.contribution }))} layout="vertical" margin={{ left: 10 }}>
    <CartesianGrid stroke={CHART.grid} horizontal={false} /><XAxis type="number" stroke={CHART.axis} fontSize={11} /><YAxis type="category" dataKey="name" width={150} stroke={CHART.axis} fontSize={10} />
    <Tooltip contentStyle={CHART.tip} formatter={(v) => [Number(v).toFixed(3), label]} /><Bar dataKey="v" radius={3}>{rows.map((r, i) => <Cell key={i} fill={r.contribution >= 0 ? CHART.pos : CHART.neg} />)}</Bar></BarChart></ResponsiveContainer></div>)

export default function PredictionLab() {
  const { toast } = useToast()
  const drugs = useApi(() => api.drugs(), [])
  const cells = useApi(() => api.cellLines(), [])
  const models = useApi(() => api.models(), [])
  const hist = useApi(() => api.history(10), [])
  const [a, setA] = useState(''); const [b, setB] = useState(''); const [cell, setCell] = useState('')
  const [config, setConfig] = useState(''); const [model, setModel] = useState('')
  const [busy, setBusy] = useState(false); const [res, setRes] = useState(null); const [err, setErr] = useState(null)
  const av = models.data?.availability || []
  useEffect(() => { if (av.length && !config) { const c = av.find((x) => x.config === 'multimodal') || av[0]; setConfig(c.config); setModel((c.models.find((m) => m.model === 'xgb') || c.models[0]).model) } }, [av, config])
  const cfg = av.find((x) => x.config === config)
  const dOpts = useMemo(() => (drugs.data || []).map((d) => ({ value: d.key, label: d.name, sub: `${d.n_records} records` })), [drugs.data])
  const cOpts = useMemo(() => (cells.data || []).map((c) => ({ value: c.key, label: c.name, sub: `${c.n_records} records` })), [cells.data])
  const ready = a && b && cell && config && model && !busy
  const setupErr = drugs.error || cells.error || models.error

  const run = async (body) => {
    setBusy(true); setErr(null); setRes(null)
    try { const r = await api.predict(body); setRes(r); hist.reload(); toast('Prediction complete', 'success') }
    catch (e) { const i = errorInfo(e); setErr(i); toast(i.message, 'error') }
    finally { setBusy(false) }
  }
  const predict = () => run({ drug_a: a, drug_b: b, cell_line: cell, config, model, explain: true })
  const walk = async () => {
    try {
      const w = await api.walkthrough()
      if (!w.available) { toast(w.reason, 'error'); setErr({ message: w.reason, code: 'data_not_available' }); return }
      setA(w.drug_a); setB(w.drug_b); setCell(w.cell_line); setConfig(w.config); setModel(w.model)
      run({ drug_a: w.drug_a, drug_b: w.drug_b, cell_line: w.cell_line, config: w.config, model: w.model, explain: true })
    } catch (e) { toast(errorInfo(e).message, 'error') }
  }
  const pdf = async () => { try { await api.download('prediction', { prediction_id: res.id }); toast('PDF downloaded', 'success') } catch (e) { toast(errorInfo(e).message, 'error') } }
  const r = res; const it = r?.interpretation; const ex = r?.explanation

  return (
    <>
      <PageHeader title="Prediction Lab" subtitle="Choose two drugs and a cancer cell line. A trained model estimates the DrugComb synergy score and explains which genes and chemistry drove it.">
        <button className="btn-ghost" onClick={walk} disabled={busy}><Sparkles size={15} />Sample walkthrough</button>
      </PageHeader>
      {setupErr && <ErrorState error={setupErr} />}
      {!setupErr && models.data && av.length === 0 && <EmptyState title="No trained models yet" message="Predictions need trained models. Run the pipeline first." hint="PYTHONPATH=src python -m drs.cli all" />}
      {!setupErr && av.length > 0 && (
        <div className="grid gap-5 xl:grid-cols-5">
          <Card title="1. Select inputs" className="xl:col-span-2">
            <div className="space-y-4">
              <Combobox id="drugA" label="Drug A" options={dOpts} value={a} onChange={setA} placeholder="Search drugs…" disabled={drugs.loading} />
              <Combobox id="drugB" label="Drug B" options={dOpts} value={b} onChange={setB} placeholder="Search drugs…" disabled={drugs.loading} />
              <Combobox id="cell" label="Cancer cell line" options={cOpts} value={cell} onChange={setCell} placeholder="Search cell lines…" disabled={cells.loading} />
              <div className="grid grid-cols-2 gap-3">
                <div><label className="label" htmlFor="cfg">Feature set</label><select id="cfg" className="input" value={config} onChange={(e) => { setConfig(e.target.value); const c = av.find((x) => x.config === e.target.value); setModel(c.models[0].model) }}>{av.map((c) => <option key={c.config} value={c.config}>{c.label}</option>)}</select></div>
                <div><label className="label" htmlFor="mdl">Model</label><select id="mdl" className="input" value={model} onChange={(e) => setModel(e.target.value)}>{cfg?.models.map((m) => <option key={m.model} value={m.model}>{m.label}{m.explain ? '' : ' (no SHAP)'}</option>)}</select></div>
              </div>
              {a && a === b && <p className="text-xs text-amber-300">Drug A and Drug B must be different.</p>}
              <button className="btn-primary w-full" disabled={!ready || a === b} onClick={predict}>{busy ? <Spinner label="Predicting" /> : <><Play size={16} />Predict synergy</>}</button>
              <Note>Only drugs with structure, DS and DRS features, and cell lines with context features, can be scored. Unsupported inputs return a clear message instead of a guess.</Note>
            </div>
          </Card>

          <div className="space-y-5 xl:col-span-3">
            {err && <ErrorState error={err} />}
            {!r && !err && !busy && <Card><EmptyState icon={FlaskConical} title="No prediction yet" message="Select two drugs and a cell line, or click “Sample walkthrough” to load a real held-out record from the dataset." /></Card>}
            {busy && <Card><Spinner label="Running the model and computing SHAP" /></Card>}
            {r && (<>
              <Card title="2. Result" subtitle={`${r.drug_a_name} + ${r.drug_b_name} in ${r.cell_line} · ${r.model_label} · ${r.config_label}`} action={<button className="btn-ghost !py-2" onClick={pdf}><FileDown size={15} />PDF report</button>}>
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="rounded-xl bg-accent/5 p-4"><div className="text-xs uppercase tracking-wider text-slate-400"><Term name="Drug synergy">Predicted synergy (S)</Term></div><div className="mt-1 text-4xl font-extrabold text-accent">{fmt(r.predicted)}</div></div>
                  <div className="rounded-xl bg-white/[0.03] p-4"><div className="text-xs uppercase tracking-wider text-slate-400"><Term name="Conformal interval">90% interval</Term></div><div className="mt-1 text-xl font-bold text-white">{r.lower === null ? 'n/a' : `${fmt(r.lower)} to ${fmt(r.upper)}`}</div></div>
                  <div className="rounded-xl bg-white/[0.03] p-4"><div className="text-xs uppercase tracking-wider text-slate-400">Reference threshold</div><div className="mt-1 text-xl font-bold text-white">S ≥ {it.threshold}</div><Badge tone={it.at_or_above_threshold ? 'green' : 'slate'}>{it.at_or_above_threshold ? 'at/above' : 'below'}</Badge></div>
                </div>
                <p className="mt-4 text-sm text-slate-200">{it.summary}{it.percentile_in_training_scores !== undefined && ` Higher than about ${Math.round(it.percentile_in_training_scores)}% of training scores.`}</p>
                <p className="mt-1 text-xs text-slate-500">{it.threshold_source}</p>
                {r.in_training_data && <div className="mt-3"><Note tone="amber">{r.observed_note} Observed S in dataset: <b>{fmt(r.observed.synergy)}</b> (from {r.observed.n_blocks} dose-response block(s)). Predicted − observed = {fmt(r.predicted - r.observed.synergy)}.</Note></div>}
                {!r.in_training_data && <p className="mt-3 text-xs text-slate-400">This combination is not in the dataset, so there is no measured value to compare against.</p>}
                <p className="mt-3 text-xs text-slate-500">Model quality (pair-held-out CV): RMSE {fmt(r.cv?.pair_group?.RMSE)}, R² {fmt(r.cv?.pair_group?.R2)}, Pearson {fmt(r.cv?.pair_group?.Pearson)}. {r.uncertainty.caveat}</p>
                <p className="mt-2 text-xs font-semibold text-amber-200/80">{it.disclaimer}</p>
              </Card>
              <Card title="Chemical structures"><div className="grid grid-cols-2 gap-4"><div><div className="mb-1 text-center text-sm text-slate-300">{r.drug_a_name}</div><Molecule drugKey={r.drug_a} name={r.drug_a_name} /></div><div><div className="mb-1 text-center text-sm text-slate-300">{r.drug_b_name}</div><Molecule drugKey={r.drug_b} name={r.drug_b_name} /></div></div></Card>
              <Card title="3. Why this prediction? (SHAP)" subtitle={ex?.available ? ex.note : undefined}>
                {!ex?.available ? <EmptyState title="No explanation for this model" message={ex?.reason} /> : (<>
                  <div className="grid gap-5 lg:grid-cols-2">
                    <div><div className="mb-2 text-sm font-semibold text-white">Gene / signature contributions</div><Contribs rows={ex.gene_contributions} label="SHAP" /></div>
                    <div><div className="mb-2 text-sm font-semibold text-white">Chemistry &amp; interaction contributions</div><Contribs rows={ex.drug_feature_contributions} label="SHAP" /></div>
                  </div>
                  <p className="mt-3 text-xs text-slate-400">Green raises the predicted score, red lowers it. Baseline {fmt(ex.base_value)} → prediction {fmt(ex.prediction)}.</p>
                  <div className="mt-3"><Note tone="amber">{ex.warning}</Note></div></>)}
              </Card>
            </>)}
            <Card title="Recent predictions"><Async q={hist}>{(h) => h.items.length === 0 ? <p className="text-sm text-slate-500">None yet.</p> : (
              <ul className="divide-y divide-white/5 text-sm">{h.items.map((p) => <li key={p.id} className="flex flex-wrap justify-between gap-2 py-2"><span className="text-slate-200">{p.drug_a_name} + {p.drug_b_name} · {p.cell_line}</span><span className="text-slate-400">{p.model_label} · <b className="text-accent">{fmt(p.predicted)}</b></span></li>)}</ul>)}</Async></Card>
          </div>
        </div>)}
    </>
  )
}
