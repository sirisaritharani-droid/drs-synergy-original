import numpy as np, pandas as pd
from ..core.config import C
from . import data_service as D
from drs import pathways
from drs.norm import nd, nc

def _sig(kind):
    key = {"drs": "drs", "ds": "ds", "drs_median": "drs_median"}[kind]; return D.load(key).set_index("drug")

def top_genes(drug, kind="drs", n=20):
    s = _sig(kind)
    if drug not in s.index: raise D.NotAvailable(f"No {kind.upper()} for this drug.")
    r = s.loc[drug].sort_values()
    f = lambda x: [dict(gene=g, value=float(v)) for g, v in x.items()]
    return dict(drug=drug, kind=kind, up=f(r.tail(n)[::-1]), down=f(r.head(n)), n_genes=len(r))

def recurrent_genes(n=25, thr=2.0):
    """Genes whose DRS t-statistic is large in many drugs (candidate shared resistance-associated genes)."""
    s = _sig("drs"); up = (s >= thr).sum(); dn = (s <= -thr).sum()
    df = pd.DataFrame(dict(up=up, down=dn)); df["total"] = df.up + df.down
    return dict(threshold=thr, n_drugs=int(len(s)), genes=[dict(gene=g, up=int(r.up), down=int(r.down)) for g, r in df.sort_values("total", ascending=False).head(n).iterrows()],
                note="Counts of drugs in which the gene's DRS |t| exceeds the threshold. With few cell lines per drug these are exploratory associations.")

def heatmap(drugs, kind="drs", n_genes=25):
    s = _sig(kind); drugs = [d for d in drugs if d in s.index]
    if not drugs: raise D.NotAvailable("None of the selected drugs has this signature.")
    sub = s.loc[drugs]; genes = sub.abs().max().nlargest(n_genes).index.tolist()
    return dict(kind=kind, drugs=drugs, genes=genes, values=sub[genes].round(4).values.tolist())

def compare(drug, n=15):
    ds, drs = _sig("ds"), _sig("drs")
    if drug not in ds.index or drug not in drs.index: raise D.NotAvailable("This drug lacks DS or DRS.")
    a, b = ds.loc[drug], drs.loc[drug]
    top = lambda r: dict(up=[g for g in r.nlargest(n).index], down=[g for g in r.nsmallest(n).index])
    ta, tb = top(a), top(b)
    return dict(drug=drug, spearman=float(a.corr(b, method="spearman")), ds=ta, drs=tb,
                overlap_up=sorted(set(ta["up"]) & set(tb["up"])), overlap_down=sorted(set(ta["down"]) & set(tb["down"])),
                note="A low correlation means DRS carries information that the average drug response (DS) does not.")

def response(drug):
    g = D.load("gdsc"); g = g[g.DRUG_NAME.map(nd) == drug]
    if g.empty: raise D.NotAvailable("No GDSC IC50 for this drug.")
    med = float(g.LN_IC50.median()); h, e = np.histogram(g.LN_IC50, bins=15)
    return dict(drug=drug, n_cell_lines=int(g.CELL_LINE_NAME.nunique()), median_ln_ic50=med, hist=[dict(label=f"{e[i]:.1f}", count=int(h[i])) for i in range(len(h))],
                most_sensitive=g.nsmallest(5, "LN_IC50")[["CELL_LINE_NAME", "LN_IC50"]].to_dict("records"), most_resistant=g.nlargest(5, "LN_IC50")[["CELL_LINE_NAME", "LN_IC50"]].to_dict("records"))

def enrichment(drug, kind="drs", n=50):
    if not pathways.available():
        return dict(available=False, reason="No pathway library found. Place a GMT file (e.g. MSigDB Hallmark) at data/external/gene_sets.gmt (see data/external/README.md).")
    s = _sig(kind)
    if drug not in s.index: raise D.NotAvailable("No signature for this drug.")
    r = s.loc[drug]; up = r.nlargest(n).index; dn = r.nsmallest(n).index; bg = s.columns
    out = {}
    for name, g in (("up", up), ("down", dn)):
        df = pathways.enrich(g, bg); out[name] = df.head(10).to_dict("records") if len(df) else []
    return dict(available=True, drug=drug, kind=kind, top_n=n, results=out, method="hypergeometric test, BH-FDR; background = signature genes",
                note="Over-representation of the top up/down genes. Exploratory: pathway terms describe association, not mechanism.")
