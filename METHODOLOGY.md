# Methodology, limitations and claims

## Data
* **DrugComb**: pair x cell-line synergy experiments. Target = **S score** (mean over replicate blocks of the same unordered pair and cell line).
* **GDSC2**: `LN_IC50` per drug and cell line. **LINCS L1000 (GSE92742)**: Level 5 moderated z-scores, 978 landmark genes (`pr_is_lm == 1`). Level 2 files are *not* usable (columns are instance ids, not signature ids).
* **Cell context**: DepMap baseline expression if `data/external/cell_expression.csv` exists (top 200 variable landmark genes), else a GDSC IC50 profile. The source in use is stored and displayed.

## Features
* **DS** = mean Level 5 z-score across cell lines (24 h, 10 µM, the paper's condition).
* **DRS** = per-gene association (regression t-statistic) between expression and GDSC LN_IC50 across the drug's cell lines; needs at least 6 cell lines with both LINCS and IC50. A median-split version (`drs_paper`) following the paper is also built.
* **Structure**: Morgan fingerprint (1024 bits) + MolWt, LogP, TPSA, HBD, HBA, rotatable bonds (RDKit, from LINCS pert_info SMILES).
* **Pair encoding** is order-invariant: [f(A)+f(B), |f(A)−f(B)|]. Resistance-score interaction: cosine between a drug's DRS and the cell line's expression.
* **Never used as features**: DrugComb `ic50_row/col`, `css_row/col`, `ri_*` (computed in the same experiment as the target, so they would leak).

## Validation
Four splits: `random` (optimistic; same pair can be in train and test), **`pair_group` (headline)**, `cell_blind`, `drug_blind`. Ablation across feature sets including a **shuffled-DRS null control**. Final models are refit with a 15% pair-group calibration set for **split-conformal 90% intervals**. SHAP: TreeExplainer (XGBoost; ensemble explains its XGBoost member) or coefficient x value (linear). Pathway enrichment: hypergeometric test + BH-FDR against a user-supplied GMT.

## Thresholds
The synergy threshold **S ≥ 10** is the convention used by the reference paper for the DrugComb S score. It is not a clinical cut-off and is not invented here. AUC/precision use it.

## Limitations (say these out loud)
1. Cell-line experiments only: **no claim of clinical effectiveness**.
2. DRS rests on ≤ ~9 cell lines per drug and exists for roughly half of the drugs at the paper's condition, so it is statistically weak and exploratory; the shuffled-DRS control shows whether it adds anything.
3. Hyperparameters are defaults, not tuned.
4. The "multimodal" model is a fusion ensemble (XGBoost + ExtraTrees + MLP) over concatenated feature blocks, not a new deep architecture. PyTorch models and the paper's SynergyX are not reproduced.
5. No independent external dataset (ALMANAC, O'Neil) is evaluated unless you add `results/external_validation.csv`.
6. SHAP and gene lists are associations, not causal mechanisms.
7. Whether the multimodal approach beats the baselines is an **empirical result of your run**; do not state improvements before reading the Model Comparison page (look at the ± across folds).

## What was tested when this package was built
Backend: 13 pytest tests (fixture project, real pipeline, every endpoint, error and empty states) passed. Frontend: 15 vitest tests and a production build passed. **Not tested here**: Docker, a real browser or phone layout, the real 20 GB Level 5 file, real DepMap files. Results on synthetic fixtures are meaningless scientifically and are not shipped.
