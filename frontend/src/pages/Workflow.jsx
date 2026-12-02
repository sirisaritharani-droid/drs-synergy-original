import { CheckCircle2, CircleDashed, Loader2, Lock, XCircle } from 'lucide-react'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { Async, Badge, Card, PageHeader, stateTone } from '../components/ui'

const ICON = { done: CheckCircle2, running: Loader2, pending: CircleDashed, blocked: Lock, failed: XCircle }
export default function Workflow() {
  const q = useApi(() => api.workflow(), [])
  return (
    <>
      <PageHeader title="Research Workflow" subtitle="Every stage of the pipeline with its real status, read from the files and logs on disk."><button className="btn-ghost" onClick={q.reload}>Refresh</button></PageHeader>
      <Async q={q}>{(w) => (<Card><ol className="relative space-y-1">{w.stages.map((s) => { const I = ICON[s.state] || CircleDashed; return (
        <li key={s.step} className="flex items-start gap-4 rounded-xl p-3 hover:bg-white/[0.03]">
          <I size={22} className={`mt-0.5 shrink-0 ${{ done: 'text-emerald-300', failed: 'text-rose-300', running: 'animate-spin text-accent', blocked: 'text-amber-300' }[s.state] || 'text-slate-500'}`} />
          <div className="min-w-0 flex-1"><div className="flex flex-wrap items-center gap-2"><span className="text-xs text-slate-500">{s.step}</span><span className="font-semibold text-white">{s.name}</span><Badge tone={stateTone[s.state]}>{s.state}</Badge></div>{s.detail && <p className="mt-0.5 text-sm text-slate-400">{s.detail}</p>}</div>
        </li>) })}</ol></Card>)}</Async>
    </>
  )
}
