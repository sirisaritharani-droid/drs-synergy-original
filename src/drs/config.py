"""All paths in one place. Override the project root with DRS_ROOT (used by the tests and Docker)."""
import os
from pathlib import Path

ROOT = Path(os.environ.get("DRS_ROOT", Path(__file__).resolve().parents[2])).resolve()
RAW, PROC, EXT = ROOT / "data/raw", ROOT / "data/processed", ROOT / "data/external"
MODELS, RESULTS, REPORTS = ROOT / "models", ROOT / "results", ROOT / "reports"
FIGS = RESULTS / "figures"
for _d in (PROC, EXT, MODELS, RESULTS, REPORTS, FIGS):
    _d.mkdir(parents=True, exist_ok=True)

# Input files (names match the files already in your project)
F_SIG_INFO = RAW / "lincs/GSE92742_Broad_LINCS_sig_info.txt"
F_PERT_INFO = RAW / "lincs/GSE92742_Broad_LINCS_pert_info.txt"
F_GENE_INFO = RAW / "lincs/GSE92742_Broad_LINCS_gene_info.txt"
F_GDSC_LONG = PROC / "gdsc2_ic50_long.csv"                 # written by src/13_select_lincs_signatures.py
F_SEL_SIGS = PROC / "lincs_selected_signatures.csv"          # written by step 13
F_L5_EXPR = PROC / "lincs_level5_expression.csv"             # written by step 14 (needs Level 5 GCTX)
F_DRUGCOMB = PROC / "drugcomb_combinations.csv"
F_CELL_EXPR = EXT / "cell_expression.csv"                    # optional (see data/external/README.md)
F_GMT = EXT / "gene_sets.gmt"                                # optional pathway library

# Outputs
F_DS, F_DRS, F_DRS_MEDIAN, F_DRS_META = (PROC / n for n in
    ("ds_signatures.csv", "drs_signatures.csv", "drs_median_signatures.csv", "drs_meta.csv"))
F_CHEM, F_PAIRS, F_INTEG = PROC / "drug_chem_features.csv", PROC / "synergy_pairs.csv", PROC / "integration_stats.json"
F_STATUS = RESULTS / "pipeline_status.json"
F_REGISTRY = MODELS / "registry.json"
F_CV = RESULTS / "cv_metrics.csv"
F_OOF = RESULTS / "oof_predictions.csv"

PAPER_THRESHOLD = 10.0   # synergy threshold used by the reference paper (Mozaffarilegha & Gharaghani 2025)
