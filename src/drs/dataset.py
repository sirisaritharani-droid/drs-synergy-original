"""Build the modelling table (unordered drug pair x cell line -> mean S) and the integration statistics."""
import json
import numpy as np, pandas as pd
from . import config as C
from .norm import nd, nc
from .features import Resources

def run():
    from .status import set_status
    if not C.F_DRUGCOMB.exists():
        set_status("dataset", "blocked", "drugcomb_combinations.csv missing"); raise FileNotFoundError(C.F_DRUGCOMB)
    res = Resources()
    dc = pd.read_csv(C.F_DRUGCOMB, usecols=["block_id", "drug_row", "drug_col", "cell_line_name", "S"])
    n_total = len(dc)
    dc["a"], dc["b"], dc["cell"] = dc.drug_row.map(nd), dc.drug_col.map(nd), dc.cell_line_name.map(nc)
    n_s = int(dc.S.notna().sum()); dc = dc.dropna(subset=["S"])
    in_d = dc.a.isin(res.drugs) & dc.b.isin(res.drugs)
    ctx_ok = dc.cell.isin(res.cells) if res.cells else pd.Series(True, index=dc.index)
    keep = dc[in_d & ctx_ok & (dc.a != dc.b)].copy()
    lo, hi = keep[["a", "b"]].min(axis=1), keep[["a", "b"]].max(axis=1)
    keep["drug_a"], keep["drug_b"] = lo, hi
    pairs = keep.groupby(["drug_a", "drug_b", "cell"], as_index=False).agg(
        synergy=("S", "mean"), synergy_sd=("S", "std"), n_blocks=("block_id", "nunique"))
    pairs["pair_id"] = pairs.drug_a + "|" + pairs.drug_b
    pairs.to_csv(C.F_PAIRS, index=False)
    all_drugs = set(dc.a) | set(dc.b)
    sel = pd.read_csv(C.F_SEL_SIGS) if C.F_SEL_SIGS.exists() else pd.DataFrame(columns=["drug", "cell"])
    stats = dict(
        drugcomb_rows_total=n_total, drugcomb_rows_with_S=n_s,
        rows_both_drugs_have_all_modalities=int(in_d.sum()), rows_removed_no_cell_context=int((in_d & ~ctx_ok).sum()),
        rows_used=len(keep), pairs_used=len(pairs), unique_drug_pairs=int(pairs.pair_id.nunique()),
        rows_unmatched=int(n_s - len(keep)),
        drugs_in_drugcomb_subset=len(all_drugs), drugs_with_lincs_signature=len(all_drugs & set(sel.drug)),
        drugs_with_DS=int(len(pd.read_csv(C.F_DS, index_col=0))), drugs_with_DRS=int(len(pd.read_csv(C.F_DRS, index_col=0))),
        drugs_with_structure=int(len(pd.read_csv(C.F_CHEM, index_col=0))), drugs_used_in_models=len(res.drugs),
        cells_in_drugcomb_subset=int(dc.cell.nunique()), cells_with_context=int(dc.cell[dc.cell.isin(res.cells)].nunique()) if res.cells else 0,
        cells_used=int(pairs.cell.nunique()), cell_context_source=res.cell_source,
        resistance_score_available=bool(res.has_rs),
        filtering=["S score present", "both drugs have structure + DS + DRS", "cell line has context features",
                   "replicate blocks of the same unordered pair x cell averaged", "drug_a == drug_b removed"])
    C.F_INTEG.write_text(json.dumps(stats, indent=2))
    set_status("dataset", "done", f"{len(pairs)} pair x cell records, {len(res.drugs)} drugs, {pairs.cell.nunique()} cell lines", **{k: stats[k] for k in ("rows_used", "pairs_used")})
    return pairs, stats
