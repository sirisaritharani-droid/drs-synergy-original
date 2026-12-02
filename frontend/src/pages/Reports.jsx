import { useState } from 'react'
import { Download, FileText } from 'lucide-react'
import { api, errorInfo } from '../services/api'
import { useApi } from '../hooks/useApi'
import { Async, Badge, Card, EmptyState, fmt, Note, PageHeader } from '../components/ui'
import { useToast } from '../components/Toast'

export default function Reports() {
  const { toast } = useToast()
  const cat = useApi(() => api.reportCatalog(), [])
  const hist = useApi(() => api.history(50), [])
  const figs = useApi(() => api.figures(), [])
  const [busy, setBusy] = useState('')
  const get = async (type, params, key) => { setBusy(key || type); try { const n = await api.download(type, params); toast(`Downloaded ${n}`, 'success') } catch (e) { toast(errorInfo(e).message, 'error') } finally { setBusy('') } }
  return (
    <>
      <PageHeader title="Reports & Downloads" subtitle="Export what the application computed. Nothing here is pre-written: each file is generated from the current data and models." />
      <div className="space-y-5">
        <Card title="Available exports"><Async q={cat}>{(c) => (<div className="grid gap-3 md:grid-cols-2">{c.filter((x) => x.type !== 'prediction').map((x) => (
          <div key={x.type} className="flex items-center justify-between gap-3 rounded-xl border border-white/[0.07] p-4"><div><div className="font-semibold text-white">{x.label}</div><div className="mt-1 flex gap-1.5">{x.formats.map((f) => <Badge key={f} tone="cyan">{f.toUpperCase()}</Badge>)}{!x.available && <Badge tone="amber">not generated yet</Badge>}</div></div>
            <button className="btn-ghost" disabled={!x.available || busy === x.type} onClick={() => get(x.type)}><Download size={15} />{busy === x.type ? '…' : 'Download'}</button></div>))}</div>)}</Async></Card>
        <Card title="Prediction reports" subtitle="One PDF per prediction with scores, interval, SHAP and caveats"><Async q={hist}>{(h) => h.items.length === 0 ? <EmptyState title="No predictions yet" message="Make a prediction in the Prediction Lab to create a report." /> : (
          <ul className="divide-y divide-white/5 text-sm">{h.items.map((p) => <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5"><span className="text-slate-200">#{p.id} {p.drug_a_name} + {p.drug_b_name} · {p.cell_line} <span className="text-slate-500">· {p.model_label} · S = {fmt(p.predicted)}</span></span><button className="btn-ghost !py-1.5" disabled={busy === `p${p.id}`} onClick={() => get('prediction', { prediction_id: p.id }, `p${p.id}`)}><FileText size={14} />PDF</button></li>)}</ul>)}</Async></Card>
        <Card title="Figures"><Async q={figs}>{(f) => f.length === 0 ? <EmptyState title="No figures generated" message="Figures are produced after training." hint="PYTHONPATH=src python -m drs.cli figures" /> : (<div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{f.map((n) => <figure key={n} className="rounded-xl bg-white p-2"><img src={api.figureUrl(n)} alt={n} className="w-full" loading="lazy" /><figcaption className="mt-1 text-center text-[11px] text-slate-600">{n}</figcaption></figure>)}</div>)}</Async></Card>
        <Note>Reports state their limitations explicitly: predictions are computational and not evidence of clinical effectiveness.</Note>
      </div>
    </>
  )
}
