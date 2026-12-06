import { useState } from 'react'
import { NavLink, Outlet, Link } from 'react-router-dom'
import { LayoutDashboard, Database, FlaskConical, Brain, BarChart3, Dna, GitBranch, FileDown, BookOpen, Menu, X, Home, Activity } from 'lucide-react'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'

export const NAV = [
  { to: '/app/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/app/datasets', label: 'Dataset Explorer', icon: Database },
  { to: '/app/lab', label: 'Prediction Lab', icon: FlaskConical, hot: true },
  { to: '/app/explain', label: 'Explainable AI', icon: Brain },
  { to: '/app/models', label: 'Model Comparison', icon: BarChart3 },
  { to: '/app/biology', label: 'Biological Insights', icon: Dna },
  { to: '/app/workflow', label: 'Research Pipeline', icon: GitBranch },
  { to: '/app/reports', label: 'Reports & Downloads', icon: FileDown },
  { to: '/app/about', label: 'About the Research', icon: BookOpen },
]

export function Logo() {
  return (<span className="flex items-center gap-2.5"><svg viewBox="0 0 32 32" className="h-8 w-8"><rect width="32" height="32" rx="9" fill="#0d1d3d" /><circle cx="12" cy="16" r="6" fill="none" stroke="#22d3ee" strokeWidth="2.5" /><circle cx="20" cy="16" r="6" fill="none" stroke="#67e8f9" strokeWidth="2.5" /></svg>
    <span className="leading-tight"><span className="block text-sm font-bold text-white">DRS-Synergy AI</span><span className="block text-[10px] uppercase tracking-widest text-slate-500">Drug combination discovery</span></span></span>)
}

function Sidebar({ onNavigate }) {
  const h = useApi(() => api.health(), [])
  return (
    <div className="flex h-full flex-col">
      <Link to="/" onClick={onNavigate} className="px-5 py-5"><Logo /></Link>
      <nav className="flex-1 space-y-1 overflow-y-auto px-3" aria-label="Main">
        {NAV.map(({ to, label, icon: Icon, hot }) => (
          <NavLink key={to} to={to} onClick={onNavigate} className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? 'bg-accent/10 text-accent shadow-glow' : 'text-slate-400 hover:bg-white/5 hover:text-white'}`}>
            <Icon size={18} />{label}{hot && <span className="ml-auto rounded-full bg-accent/15 px-2 text-[10px] font-bold text-accent">LIVE</span>}
          </NavLink>))}
      </nav>
      <div className="m-3 rounded-xl border border-white/[0.07] bg-white/[0.03] p-3 text-xs">
        <div className="flex items-center gap-2 font-semibold text-slate-300"><Activity size={14} className="text-accent" />API status</div>
        {h.loading ? <div className="mt-1 text-slate-500">checking…</div> : h.error ? <div className="mt-1 text-rose-300">offline</div> :
          <div className="mt-1 text-slate-400"><span className="text-emerald-300">online</span> · {h.data.models_trained} model(s) trained</div>}
      </div>
      <Link to="/" onClick={onNavigate} className="mx-3 mb-4 flex items-center gap-2 rounded-xl px-3 py-2 text-xs text-slate-500 hover:text-white"><Home size={14} />Landing page</Link>
    </div>
  )
}

export default function AppLayout() {
  const [open, setOpen] = useState(false)
  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 border-r border-white/[0.06] bg-navy-950/80 backdrop-blur lg:block"><Sidebar /></aside>
      {open && <div className="fixed inset-0 z-40 lg:hidden"><div className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} /><aside className="absolute inset-y-0 left-0 w-72 bg-navy-950 shadow-2xl"><button aria-label="Close menu" className="absolute right-3 top-4 text-slate-400" onClick={() => setOpen(false)}><X /></button><Sidebar onNavigate={() => setOpen(false)} /></aside></div>}
      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-30 flex items-center gap-3 border-b border-white/[0.06] bg-navy-950/80 px-4 py-3 backdrop-blur lg:hidden"><button aria-label="Open menu" onClick={() => setOpen(true)} className="text-slate-300"><Menu /></button><Logo /></header>
        <main className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8"><Outlet /></main>
      </div>
    </div>
  )
}
