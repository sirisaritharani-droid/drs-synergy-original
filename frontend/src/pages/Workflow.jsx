import { Card, PageHeader } from '../components/ui'

const STAGES = [
  ['Raw Dataset Collection', 'Gathers the source data: DrugComb combination screens, GDSC drug-sensitivity (IC50) measurements and LINCS L1000 gene-expression signatures.'],
  ['Data Preprocessing', 'Cleans and standardises drug names, cell-line identifiers and synergy scores so the sources can be combined consistently.'],
  ['Drug and Cell-Line Matching', 'Links drugs and cell lines across DrugComb, GDSC and LINCS, keeping only entities with the information every model needs.'],
  ['GDSC IC50 Analysis', 'Summarises how strongly each cell line responds to each drug, using ln(IC50) values from GDSC.'],
  ['Sensitive / Resistant Classification', 'Separates sensitive from resistant cell lines for every drug, providing the groups that the expression signatures compare.'],
  ['LINCS Gene-Expression Processing', 'Extracts Level 5 expression signatures for the selected drugs and verifies them before they are used.'],
  ['DS and DRS Construction', 'Builds the Drug Signature (DS) and the Drug Resistance Signature (DRS): gene-level profiles of drug response and resistance.'],
  ['Chemical Feature Extraction', 'Converts each drug structure (SMILES) into numerical molecular descriptors and fingerprints.'],
  ['Multimodal Feature Integration', 'Combines chemical features, DS, DRS and cell-line context into a single modelling table of drug-pair by cell-line records.'],
  ['Machine-Learning Model Training', 'Trains and cross-validates the regression models that predict the synergy score of a drug combination.'],
]

export default function Workflow() {
  return (
    <>
      <PageHeader title="Research Pipeline" subtitle="The sequence of stages that turns raw drug-combination, drug-response and gene-expression data into synergy predictions." />
      <Card><ol className="space-y-1">{STAGES.map(([name, text], i) => (
        <li key={name} className="flex items-start gap-4 rounded-xl p-3 hover:bg-white/[0.03]">
          <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-accent/40 bg-accent/10 text-sm font-semibold text-accent">{i + 1}</span>
          <div className="min-w-0 flex-1"><div className="font-semibold text-white">{name}</div><p className="mt-0.5 text-sm text-slate-400">{text}</p></div>
        </li>))}</ol></Card>
    </>
  )
}
