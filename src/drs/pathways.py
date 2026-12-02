"""Over-representation analysis (hypergeometric + BH-FDR) against a user-supplied GMT file (data/external/gene_sets.gmt)."""
import numpy as np, pandas as pd
from scipy import stats
from . import config as C

def available(): return C.F_GMT.exists()

def read_gmt(path=None):
    sets = {}
    for line in open(path or C.F_GMT):
        p = line.rstrip("\n").split("\t")
        if len(p) > 2: sets[p[0]] = set(p[2:])
    return sets

def bh(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p); r = p[o] * n / (np.arange(n) + 1)
    r = np.minimum.accumulate(r[::-1])[::-1]; q = np.empty(n); q[o] = np.clip(r, 0, 1); return q

def enrich(genes, background, sets=None, min_overlap=2):
    sets = sets or read_gmt(); bg = set(background); genes = set(genes) & bg; rows = []
    for name, gs in sets.items():
        gs = gs & bg
        if len(gs) < 3: continue
        k = len(genes & gs)
        p = stats.hypergeom.sf(k - 1, len(bg), len(gs), len(genes)) if k else 1.0
        rows.append(dict(pathway=name, overlap=k, set_size=len(gs), p=float(p), genes=",".join(sorted(genes & gs))[:300]))
    df = pd.DataFrame(rows)
    if df.empty: return df
    df["q"] = bh(df.p.to_numpy()); df = df[df.overlap >= min_overlap]
    return df.sort_values("p").reset_index(drop=True)
