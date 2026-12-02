import { Card, Note, PageHeader } from '../components/ui'
import { TEAM } from '../config/team'
import { GLOSSARY } from '../config/glossary'

const P = ({ children }) => <p className="text-sm leading-relaxed text-slate-300">{children}</p>
export default function About() {
  return (
    <>
      <PageHeader title="About the Project" subtitle={TEAM.project} />
      <div className="space-y-5">
        <Card title="Research objective"><P>Build and honestly evaluate an explainable, multimodal and resistance-aware model that predicts the synergy of anticancer drug pairs in cell lines, from gene-expression signatures and chemical structure, and explains each prediction.</P></Card>
        <Card title="Reference paper"><P>Mozaffarilegha M. &amp; Gharaghani S. (2025). Front. Pharmacol. 16:1614758, doi:10.3389/fphar.2025.1614758. The paper introduces Drug Resistance Signatures (DRS) built from LINCS L1000 expression and GDSC drug sensitivity, and shows they help predict synergy.</P></Card>
        <Card title="Research gap and improvements">
          <P>The paper reports results mainly with a deep model and limited explanation. This project adds: multimodal fusion with explicit ablation; stricter pair-, cell-line- and drug-held-out validation; a shuffled-DRS null control; a continuous DRS; SHAP explanations; conformal prediction intervals; verified LINCS Level 5 extraction; an interactive application. Whether each helps is shown by the benchmark, not assumed.</P></Card>
        <Card title="Methodology">
          <ul className="list-inside list-disc space-y-1.5 text-sm text-slate-300"><li>Targets: DrugComb S score. Threshold S ≥ 10 follows the reference paper and is a convention, not a clinical cut-off.</li><li>DS: mean LINCS Level 5 z-score across cell lines (24 h, 10 µM). DRS: per-gene association of expression with GDSC2 LN IC50 across cell lines, requiring at least 6 cell lines.</li><li>Chemical features: Morgan fingerprints and descriptors from SMILES (RDKit).</li><li>Pair features are order-invariant (sum and absolute difference of the two drugs).</li><li>DrugComb per-experiment IC50/RI/CSS columns are never used as features, because they come from the same experiment as the target.</li><li>Models: LASSO, Elastic Net, Random Forest, Extra Trees, AdaBoost, XGBoost, SVR and a fusion ensemble.</li></ul></Card>
        <Card title="Architecture"><P>React + Vite + Tailwind + Recharts frontend → FastAPI backend (Pydantic, SQLite history) → pipeline package (pandas, scikit-learn, XGBoost, SHAP, RDKit). Artefacts (models, metrics, figures) are files read by the API.</P></Card>
        <Card title="Limitations"><Note tone="amber"><ul className="list-inside list-disc space-y-1"><li>Cell-line experiments only; no clinical or in-vivo claims.</li><li>DRS rests on few cell lines per drug, so it is statistically weak and exploratory.</li><li>Models use default hyperparameters; no extensive tuning.</li><li>The “multimodal” model is a fusion ensemble, not a new deep architecture; PyTorch models are not included.</li><li>No independent external dataset has been evaluated unless results/external_validation.csv exists.</li></ul></Note></Card>
        <Card title="Team"><P><b>{TEAM.institution}</b> · Supervisor: {TEAM.supervisor}</P><ul className="mt-2 text-sm text-slate-300">{TEAM.members.map((m) => <li key={m.name}>{m.name}{m.role ? ` — ${m.role}` : ''}</li>)}</ul></Card>
        <Card title="Glossary"><dl className="grid gap-3 md:grid-cols-2">{Object.entries(GLOSSARY).map(([k, v]) => <div key={k}><dt className="text-sm font-semibold text-accent">{k}</dt><dd className="text-xs text-slate-400">{v}</dd></div>)}</dl></Card>
      </div>
    </>
  )
}
