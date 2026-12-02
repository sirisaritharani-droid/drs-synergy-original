import { Link } from 'react-router-dom'
import { ArrowRight, Database, Brain, FlaskConical, ShieldCheck, Layers, Dna, GitBranch, Sparkles, Beaker } from 'lucide-react'
import HeroArt from '../components/HeroArt'
import { Logo } from '../layouts/AppLayout'
import { api } from '../services/api'
import { useApi } from '../hooks/useApi'
import { fmtInt } from '../components/ui'
import { TEAM } from '../config/team'

const Section = ({ id, kicker, title, children }) => (<section id={id} className="mx-auto max-w-6xl px-5 py-14"><div className="mb-8"><div className="text-xs font-bold uppercase tracking-[.2em] text-accent">{kicker}</div><h2 className="mt-2 text-2xl font-bold text-white sm:text-3xl">{title}</h2></div>{children}</section>)

const CAPS = [
  [FlaskConical, 'Interactive prediction lab', 'Choose two drugs and a cell line; a trained model returns a synergy score with a calibrated 90% interval.'],
  [Brain, 'Explainable AI', 'SHAP attributions show which genes, signatures and chemical features pushed a prediction up or down.'],
  [Dna, 'Resistance-aware features', 'Drug Resistance Signatures built from LINCS Level 5 and GDSC IC50 describe how resistant cells differ from sensitive ones.'],
  [ShieldCheck, 'Leakage-aware validation', 'Pair-, cell-line- and drug-held-out cross-validation plus a shuffled-signature control.'],
  [Database, 'Real public datasets', 'DrugComb, GDSC2 and LINCS L1000 integrated by a reproducible, verified pipeline.'],
  [Layers, 'Multimodal fusion', 'Structure, DS, DRS and cell-line context combined and ablated one block at a time.'],
]
const FLOW = ['Raw datasets', 'Matching & QC', 'IC50 sensitive / resistant', 'DS + DRS signatures', 'Chemical features', 'Model training', 'SHAP & evaluation', 'Prediction dashboard']

export default function Landing() {
  const s = useApi(() => api.dashboard(), [])
  const c = s.data?.cards
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5"><Logo />
        <nav className="hidden gap-7 text-sm text-slate-400 md:flex"><a href="#what" className="hover:text-white">What it does</a><a href="#workflow" className="hover:text-white">Workflow</a><a href="#data" className="hover:text-white">Data</a><a href="#models" className="hover:text-white">Models</a><a href="#contrib" className="hover:text-white">Contributions</a></nav>
        <Link to="/app/dashboard" className="btn-ghost !py-2">Open app</Link></header>

      <div className="mx-auto grid max-w-6xl items-center gap-8 px-5 pb-10 pt-8 lg:grid-cols-2 lg:pt-14">
        <div className="animate-fadeUp">
          <span className="inline-flex items-center gap-2 rounded-full border border-accent/25 bg-accent/5 px-3 py-1 text-xs font-semibold text-accent"><Sparkles size={13} />Explainable · Multimodal · Resistance-aware</span>
          <h1 className="mt-5 text-4xl font-extrabold leading-[1.1] tracking-tight text-white sm:text-5xl">Discovering Smarter Cancer Drug Combinations Through <span className="bg-gradient-to-r from-accent to-violet-400 bg-clip-text text-transparent">Explainable AI.</span></h1>
          <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-400">DRS-Synergy AI predicts which anticancer drug pairs may act synergistically, using gene-expression resistance signatures, drug chemistry and cell-line context, and explains each prediction gene by gene.</p>
          <div className="mt-7 flex flex-wrap gap-3"><Link to="/app/dashboard" className="btn-primary">Get Started <ArrowRight size={16} /></Link><Link to="/app/lab" className="btn-ghost"><FlaskConical size={16} />Open Prediction Lab</Link></div>
          <p className="mt-5 max-w-xl text-xs text-slate-500">Research prototype. Predictions are computational estimates from public cell-line data and are not evidence of clinical effectiveness.</p>
        </div>
        <div className="relative"><div className="absolute inset-0 -z-10 rounded-full bg-accent/10 blur-3xl" /><HeroArt /></div>
      </div>

      <Section id="what" kicker="Motivation" title="Why drug combinations, and why resistance?">
        <div className="grid gap-5 md:grid-cols-3">
          {[['The problem', 'Cancers often become resistant to single drugs. Combinations can overcome resistance and allow lower doses, but the number of possible pairs is far too large to test in the lab.'],
            ['The idea', 'The reference paper represents each drug by a Drug Resistance Signature: how gene expression differs between cell lines that resist the drug and those that respond.'],
            ['This project', 'We re-implement that idea on public data, add chemical and cell-line context, validate more strictly, and add SHAP explanations in an interactive application.']].map(([t, d]) => (<div key={t} className="card p-5"><h3 className="font-semibold text-white">{t}</h3><p className="mt-2 text-sm leading-relaxed text-slate-400">{d}</p></div>))}
        </div>
      </Section>

      <Section kicker="Key capabilities" title="What the system does"><div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{CAPS.map(([I, t, d]) => (<div key={t} className="card p-5 transition hover:shadow-glow"><I className="text-accent" size={22} /><h3 className="mt-3 font-semibold text-white">{t}</h3><p className="mt-1.5 text-sm leading-relaxed text-slate-400">{d}</p></div>))}</div></Section>

      <Section id="workflow" kicker="Scientific workflow" title="From raw data to an explained prediction">
        <div className="flex flex-wrap items-center gap-2">{FLOW.map((f, i) => (<div key={f} className="flex items-center gap-2"><div className="card flex items-center gap-2 px-3.5 py-2.5 text-sm text-slate-200"><span className="flex h-5 w-5 items-center justify-center rounded-full bg-accent/15 text-[11px] font-bold text-accent">{i + 1}</span>{f}</div>{i < FLOW.length - 1 && <ArrowRight size={14} className="text-slate-600" />}</div>))}</div>
        <Link to="/app/workflow" className="mt-5 inline-flex items-center gap-1 text-sm text-accent hover:underline"><GitBranch size={14} />See the live status of each stage <ArrowRight size={14} /></Link>
      </Section>

      <Section id="data" kicker="Dataset overview" title="Public datasets, integrated and verified">
        <div className="grid gap-4 md:grid-cols-3">
          {[['DrugComb', 'Experimental drug-pair synergy scores across cancer cell lines (S score is the modelling target).'], ['GDSC2', 'Drug sensitivity (IC50) of hundreds of cell lines; defines sensitive vs resistant.'], ['LINCS L1000', 'Gene-expression signatures (978 landmark genes) after drug treatment; Level 5 z-scores.']].map(([t, d]) => (<div key={t} className="card p-5"><Database size={18} className="text-accent" /><h3 className="mt-2 font-semibold text-white">{t}</h3><p className="mt-1 text-sm text-slate-400">{d}</p></div>))}
        </div>
        <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">{[['Drugs', c?.drugs], ['Cell lines', c?.cell_lines], ['Records', c?.combination_records], ['Trained models', c?.models]].map(([l, v]) => (<div key={l} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-4"><div className="text-xs uppercase tracking-wider text-slate-500">{l}</div><div className="mt-1 text-xl font-bold text-white">{s.loading ? '…' : v === undefined || v === null ? 'not generated yet' : fmtInt(v)}</div></div>))}</div>
        <p className="mt-2 text-xs text-slate-500">Live values from the running backend; shown as "not generated yet" until the pipeline has produced them.</p>
      </Section>

      <Section id="models" kicker="Model overview" title="Seven algorithms and a multimodal fusion ensemble">
        <div className="flex flex-wrap gap-2">{['LASSO', 'Elastic Net', 'Random Forest', 'Extra Trees', 'AdaBoost', 'XGBoost', 'SVR', 'Multimodal Fusion Ensemble'].map((m) => (<span key={m} className="rounded-full border border-white/10 bg-white/[0.03] px-3.5 py-1.5 text-sm text-slate-200">{m}</span>))}</div>
        <p className="mt-4 max-w-3xl text-sm text-slate-400">Each is trained on five feature configurations (structure, DS, DRS, DRS+DS, multimodal) and evaluated with four validation schemes. The deep model SynergyX from the reference paper is not reproduced here.</p>
      </Section>

      <Section id="contrib" kicker="Research contributions" title="What this project adds to the reference paper">
        <ul className="grid gap-3 md:grid-cols-2">{['Multimodal integration of structure, DS, DRS and cell-line context', 'Stricter validation: pair-, cell-line- and drug-held-out splits and a shuffled-signature null control', 'A continuous DRS that uses every cell line instead of a median split', 'SHAP gene- and feature-level explanations for each prediction', 'Conformal prediction intervals for uncertainty', 'A verified LINCS Level 5 extraction with automatic quality gates', 'Pathway over-representation analysis (when a gene-set library is supplied)', 'A complete interactive application with reports'].map((x) => (<li key={x} className="card flex items-start gap-3 p-4 text-sm text-slate-300"><Beaker size={16} className="mt-0.5 shrink-0 text-accent" />{x}</li>))}</ul>
        <p className="mt-4 text-xs text-slate-500">These are the project's proposed improvements. Whether each one helps is shown by the actual benchmark results on the Model Comparison page, not assumed here.</p>
        <div className="mt-8"><Link to="/app/dashboard" className="btn-primary">Get Started <ArrowRight size={16} /></Link></div>
      </Section>
      <footer className="border-t border-white/[0.06] py-8 text-center text-xs text-slate-500">{TEAM.institution} · Reference: Mozaffarilegha &amp; Gharaghani, Front. Pharmacol. 16:1614758 (2025), doi:10.3389/fphar.2025.1614758</footer>
    </div>
  )
}
