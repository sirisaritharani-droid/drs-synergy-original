import { useState } from 'react'
import { api } from '../services/api'
export default function Molecule({ drugKey, name }) {
  const [bad, setBad] = useState(false)
  if (!drugKey || bad) return <div className="flex h-40 items-center justify-center rounded-xl bg-white/[0.03] text-xs text-slate-500">No structure</div>
  return (<figure className="rounded-xl bg-white p-2"><img src={api.structureUrl(drugKey)} alt={`Chemical structure of ${name || drugKey}`} onError={() => setBad(true)} className="mx-auto h-40 w-full object-contain" /></figure>)
}
