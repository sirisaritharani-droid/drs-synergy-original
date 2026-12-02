export const GLOSSARY = {
  'Drug synergy': 'Two drugs together kill cancer cells more than expected from each drug alone. Here it is measured by the DrugComb S score (higher = more synergistic).',
  IC50: 'The drug concentration that inhibits cell growth by 50%. GDSC reports its natural log (LN_IC50); lower means the cell line is more sensitive.',
  'Gene expression': 'How active each gene is in a cell, measured as the amount of RNA produced. LINCS L1000 measures 978 landmark genes.',
  'Drug Signature (DS)': 'The average change in gene expression caused by a drug (treated vs control) across the cell lines it was profiled in.',
  'Drug Resistance Signature (DRS)': 'Genes whose expression differs between cell lines that resist a drug and those sensitive to it. Here: a t-statistic of expression vs LN_IC50 across cell lines.',
  'Sensitive cell line': 'A cell line with low IC50 for a drug: it is killed at low concentration.',
  'Resistant cell line': 'A cell line with high IC50 for a drug: it tolerates it.',
  SHAP: 'A method that splits a prediction into contributions from each input feature. It shows what the model relied on (an association), not a biological cause.',
  MSE: 'Mean squared error: the average of squared prediction errors. Lower is better.',
  RMSE: 'Root mean squared error: the typical prediction error in S-score units. Lower is better.',
  'Pair-held-out CV': 'Cross-validation where every drug pair is entirely in the training or test set, so the model cannot memorise a pair.',
  'Conformal interval': 'A prediction interval calibrated on held-out data so that about 90% of true values are expected inside it for similar data.',
}
