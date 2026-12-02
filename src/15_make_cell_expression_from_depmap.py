"""STEP 15 (optional but recommended) - build data/external/cell_expression.csv from a DepMap download.

WHY: the models need each cancer cell line's own baseline gene expression. LINCS (drug-treated) data are not that.
DepMap (https://depmap.org/portal/download/all/) provides it for >1,000 cell lines.

Download these two files from the DepMap portal (current release, "DepMap Public ..."), put them in data/external/:
  * OmicsExpressionProteinCodingGenesTPMLogp1.csv   (expression; rows = models, columns like "TP53 (7157)")
  * Model.csv                                        (maps ModelID -> StrippedCellLineName / CellLineName)

Run from the project root:
  python src/15_make_cell_expression_from_depmap.py
Writes data/external/cell_expression.csv  (cell lines x the 978 L1000 landmark gene symbols), then reports how many of
YOUR DrugComb cell lines are covered. It never invents values: genes/cells that are missing are simply absent.
Column layouts differ slightly between DepMap releases, so every assumption is checked and printed.
"""
import re, sys, os
import pandas as pd

EXT = "data/external"; RAW = "data/raw/lincs"; PROC = "data/processed"
EXPR = next((f"{EXT}/{f}" for f in os.listdir(EXT) if f.lower().startswith("omicsexpression") and f.endswith(".csv")), None) if os.path.isdir(EXT) else None
MODEL = f"{EXT}/Model.csv"
GENE_INFO = next((f"{RAW}/{f}" for f in os.listdir(RAW) if "gene_info" in f and "cell" not in f), None) if os.path.isdir(RAW) else None
nc = lambda s: re.sub(r"[^A-Z0-9]", "", str(s).upper())

if not EXPR or not os.path.exists(MODEL): sys.exit(f"Need an OmicsExpression*.csv and Model.csv in {EXT}/ (see the docstring).")
if not GENE_INFO: sys.exit(f"LINCS gene_info file not found in {RAW}/")
gi = pd.read_csv(GENE_INFO, sep="\t", low_memory=False); lm = set(gi.loc[gi.pr_is_lm == 1, "pr_gene_symbol"].astype(str)); print("landmark genes:", len(lm))
head = pd.read_csv(EXPR, nrows=2); print("expression file columns (first 6):", list(head.columns[:6]))
idc = head.columns[0]
gene_cols = {c: c.split(" (")[0] for c in head.columns[1:] if re.search(r" \(\d+\)$", str(c))}
if not gene_cols: sys.exit("No columns of the form 'GENE (entrez)' found - this release has another layout; please check the file.")
use = [idc] + [c for c, g in gene_cols.items() if g in lm]
print("landmark genes present in DepMap:", len(use) - 1, "of", len(lm))
x = pd.read_csv(EXPR, usecols=use).rename(columns=gene_cols).rename(columns={idc: "ModelID"})
extra = [c for c in ("IsDefaultEntryForModel", "IsDefaultEntryForMC") if c in pd.read_csv(EXPR, nrows=1).columns]
if extra:   # newer releases hold several sequencing entries per model; keep the default entry only
    full = pd.read_csv(EXPR, usecols=[idc] + extra); keep = full[extra[0]].astype(str).str.lower().isin(["yes", "true", "1"]); x = x[keep.values]
x = x.drop_duplicates("ModelID")
m = pd.read_csv(MODEL); namecol = next((c for c in ("StrippedCellLineName", "CellLineName") if c in m.columns), None)
if namecol is None or "ModelID" not in m.columns: sys.exit(f"Model.csv lacks ModelID / StrippedCellLineName. Columns: {list(m.columns)[:15]}")
x["cell"] = x.ModelID.map(m.drop_duplicates("ModelID").set_index("ModelID")[namecol]); x = x.dropna(subset=["cell"]).drop(columns="ModelID")
x["cell"] = x.cell.map(nc); x = x.drop_duplicates("cell").set_index("cell"); x.index.name = "cell"
x.to_csv(f"{EXT}/cell_expression.csv"); print(f"wrote {EXT}/cell_expression.csv  shape={x.shape}")
dc = f"{PROC}/drugcomb_combinations.csv"
if os.path.exists(dc):
    cells = {nc(c) for c in pd.read_csv(dc, usecols=["cell_line_name"]).cell_line_name.unique()}
    print(f"DrugComb cell lines covered by DepMap: {len(cells & set(x.index))} of {len(cells)}")
    print("not covered:", sorted(cells - set(x.index))[:30])
