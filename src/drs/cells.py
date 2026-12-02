"""Cell-line context features.

Preferred : data/external/cell_expression.csv (cell lines x gene symbols; e.g. DepMap/CCLE, see README).
Fallback  : GDSC LN_IC50 profile of the cell line (mean-imputed) - available from your existing GDSC file.
The source used is recorded and shown in the app; the two are never mixed silently.
"""
import numpy as np, pandas as pd
from . import config as C
from .norm import nc, nd

def load_cell_context(restrict_genes=None, k=200):
    """Return (z_top, source, z_full). z_top = cells x features (standardised); z_full = standardised expression over
    restrict_genes (only for source=expression, used for the resistance-score interaction)."""
    if C.F_CELL_EXPR.exists():
        x = pd.read_csv(C.F_CELL_EXPR, index_col=0)
        x.index = [nc(i) for i in x.index]
        x = x[~x.index.duplicated()]
        if restrict_genes is not None:
            x = x[[g for g in x.columns if g in set(restrict_genes)]]
        x = x.loc[:, x.notna().mean() > 0.9].fillna(x.mean())
        full = (x - x.mean()) / x.std().replace(0, 1)
        keep = x.var().nlargest(k).index
        return full[keep], "expression", full
    if C.F_GDSC_LONG.exists():
        g = pd.read_csv(C.F_GDSC_LONG)
        g["drug"] = g.DRUG_NAME.map(nd); g["cell"] = g.CELL_LINE_NAME.map(nc)
        m = g.groupby(["cell", "drug"]).LN_IC50.mean().unstack()
        m = m.loc[:, m.notna().mean().sort_values(ascending=False).index[:150]]
        m = m.fillna(m.mean())
        z = (m - m.mean()) / m.std().replace(0, 1)
        z.columns = [f"ic50:{c}" for c in z.columns]
        return z, "gdsc_ic50_profile", None
    return None, "none", None
