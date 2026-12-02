"""Drug Signature (DS) and Drug Resistance Signature (DRS) from LINCS Level 5 + GDSC IC50.

DS   : mean Level-5 z-score of a drug across the cell lines it was profiled in (paper condition 24 h, 10 uM).
DRS  : per drug, contrast resistant vs sensitive cell lines using GDSC LN_IC50.
       median     - paper definition: mean(resistant) - mean(sensitive), split at the median LN_IC50.
       continuous - ours: slope of expression on z-scored LN_IC50 and its t statistic (no arbitrary cut,
                    uses every cell line; the t statistic is used as the model feature).
A drug needs >= MIN_CELLS cell lines with both a LINCS signature and a GDSC IC50.
Signatures use LINCS + GDSC only (never DrugComb synergy labels), so they cannot leak the target.
"""
import numpy as np, pandas as pd
from scipy import stats
from . import config as C
from .norm import nd, nc

MIN_CELLS = 6
META = ["sig_id", "pert_iname", "cell_id", "drug", "cell", "pert_time", "pert_dose"]

def load_expression():
    e = pd.read_csv(C.F_L5_EXPR)
    genes = [c for c in e.columns if c not in META]
    sel = pd.read_csv(C.F_SEL_SIGS, usecols=["sig_id", "paper_condition"])
    e = e.merge(sel, on="sig_id", how="left")
    e["paper_condition"] = e.paper_condition.fillna(False).astype(bool)
    return e, genes

def load_ic50():
    g = pd.read_csv(C.F_GDSC_LONG)
    g["drug"] = g.DRUG_NAME.map(nd); g["cell"] = g.CELL_LINE_NAME.map(nc)
    return g.groupby(["drug", "cell"], as_index=False).LN_IC50.mean()

def build_ds(e, genes):
    p = e[e.paper_condition]
    cell_mean = p.groupby(["drug", "cell"])[genes].mean()          # replicate signatures -> one per drug x cell
    return cell_mean.groupby("drug").mean(), cell_mean

def build_drs(cell_mean, ic50, genes, min_cells=MIN_CELLS):
    cont_t, cont_b, med, meta = {}, {}, {}, []
    for d, sub in cell_mean.groupby(level="drug"):
        x = sub.droplevel("drug").join(ic50[ic50.drug == d].set_index("cell").LN_IC50, how="inner")
        n = len(x)
        meta.append(dict(drug=d, n_cells_lincs=len(sub), n_cells_used=n))
        if n < min_cells:
            continue
        y = x.pop("LN_IC50").to_numpy(); X = x[genes].to_numpy(float)
        z = (y - y.mean()) / (y.std() + 1e-9)
        Xc = X - X.mean(0)
        slope = (Xc * z[:, None]).sum(0) / (z @ z)
        resid = Xc - np.outer(z, slope)
        se = np.sqrt((resid ** 2).sum(0) / max(n - 2, 1) / (z @ z)) + 1e-9
        cont_b[d], cont_t[d] = slope, slope / se
        res = y >= np.median(y)
        if res.sum() >= 2 and (~res).sum() >= 2:
            med[d] = X[res].mean(0) - X[~res].mean(0)
    mk = lambda dct: pd.DataFrame.from_dict(dct, orient="index", columns=genes)
    return mk(cont_t), mk(cont_b), mk(med), pd.DataFrame(meta)

def run():
    from .status import set_status
    for f in (C.F_L5_EXPR, C.F_SEL_SIGS, C.F_GDSC_LONG):
        if not f.exists():
            set_status("signatures", "blocked", f"missing {f.relative_to(C.ROOT)}")
            raise FileNotFoundError(f"{f} is missing. Run src/13 and src/14 first (see README).")
    e, genes = load_expression()
    ds, cell_mean = build_ds(e, genes)
    t, b, med, meta = build_drs(cell_mean, load_ic50(), genes)
    ds.to_csv(C.F_DS); t.to_csv(C.F_DRS); med.to_csv(C.F_DRS_MEDIAN); meta.to_csv(C.F_DRS_META, index=False)
    set_status("signatures", "done", f"DS for {len(ds)} drugs, DRS for {len(t)} drugs (>= {MIN_CELLS} cell lines)",
               n_ds=len(ds), n_drs=len(t), n_signatures=int(len(e)), n_genes=len(genes))
    return ds, t
