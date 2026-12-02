"""Pair-level feature spaces.

Pair encoding is order-invariant: [f(A)+f(B), |f(A)-f(B)|] so A+B and B+A are the same input.
Cell-line context is appended to EVERY configuration, so ablations isolate the drug-side representation.

configs                      drug-side blocks
  structure                  Morgan bits + RDKit descriptors
  ds                         conventional drug signature
  drs                        drug resistance signature (continuous t-statistic)   [ours]
  drs_paper                  DRS as in the paper (mean resistant - mean sensitive)
  ds_drs                     DS + DRS
  multimodal                 structure + DS + DRS (+ resistance-score interaction if cell expression exists)
  drs_shuffled               DRS rows permuted across drugs: NULL CONTROL (never served)
"""
import numpy as np, pandas as pd
from . import config as C
from .cells import load_cell_context

CONFIG_BLOCKS = {"structure": ["struct"], "ds": ["ds"], "drs": ["drs"], "drs_paper": ["drs_median"],
                 "ds_drs": ["ds", "drs"], "multimodal": ["struct", "ds", "drs"], "drs_shuffled": ["drs_shuf"]}
SERVE_CONFIGS = ["structure", "ds", "drs", "ds_drs", "multimodal"]
CONFIG_LABEL = {"structure": "Structure only", "ds": "DS only", "drs": "DRS only", "ds_drs": "DRS + DS",
                "multimodal": "Multimodal", "drs_paper": "DRS (paper definition)", "drs_shuffled": "DRS shuffled (null control)"}
TOPK = 200

def _std(df):
    sd = df.std().replace(0, 1).fillna(1)
    return (df - df.mean()) / sd

class Resources:
    """Drug blocks (restricted to drugs having ALL modalities) + cell context."""
    def __init__(self, seed=0):
        chem = pd.read_csv(C.F_CHEM, index_col=0)
        ds, drs = pd.read_csv(C.F_DS, index_col=0), pd.read_csv(C.F_DRS, index_col=0)
        med = pd.read_csv(C.F_DRS_MEDIAN, index_col=0)
        self.drugs = sorted(set(chem.index) & set(ds.index) & set(drs.index) & set(med.index))
        if not self.drugs:
            raise RuntimeError("No drug has structure + DS + DRS. Check the pipeline outputs.")
        self.names = chem.name.reindex(self.drugs).to_dict()
        self.smiles = chem.smiles.reindex(self.drugs).to_dict()
        ch = chem.loc[self.drugs].drop(columns=["smiles", "name"])
        bits = [c for c in ch.columns if c.startswith("bit")]
        cnt = ch[bits].sum()
        ok = cnt[(cnt >= 2) & (cnt <= len(self.drugs) - 2)].index
        keep = ch[ok].var().nlargest(256).index.tolist() if len(ok) else []
        desc = [c for c in ch.columns if not c.startswith("bit")]
        self.blocks = {"struct": _std(ch[keep + desc])}
        top = lambda df: df.loc[self.drugs, df.loc[self.drugs].var().nlargest(TOPK).index]
        self.blocks["ds"], self.blocks["drs"] = _std(top(ds)), _std(top(drs))
        self.blocks["drs_median"] = _std(top(med))
        rng = np.random.default_rng(seed)
        d = self.blocks["drs"]
        self.blocks["drs_shuf"] = pd.DataFrame(d.to_numpy()[rng.permutation(len(d))], index=d.index, columns=d.columns)
        self.drs_full = drs.loc[self.drugs]
        self.cell_top, self.cell_source, self.cell_full = load_cell_context(restrict_genes=list(drs.columns))
        self.has_rs = self.cell_source == "expression" and len(set(self.cell_full.columns) & set(drs.columns)) >= 50
        if self.has_rs:
            g = sorted(set(self.cell_full.columns) & set(drs.columns))
            self.rs_genes = g
            u = self.drs_full[g].to_numpy(float); u = u / (np.linalg.norm(u, axis=1, keepdims=True) + 1e-9)
            self.rs_drug = pd.DataFrame(u, index=self.drugs, columns=g)
            c = self.cell_full[g].to_numpy(float); c = c / (np.linalg.norm(c, axis=1, keepdims=True) + 1e-9)
            self.rs_cell = pd.DataFrame(c, index=self.cell_full.index, columns=g)
        self.cells = [] if self.cell_top is None else list(self.cell_top.index)

class FeatureSpace:
    def __init__(self, config: str, res: Resources):
        assert config in CONFIG_BLOCKS
        self.config, self.cell_source = config, res.cell_source
        self.drug_mat = pd.concat([res.blocks[b].add_prefix(b + ":") for b in CONFIG_BLOCKS[config]], axis=1)
        self.cell_mat = res.cell_top
        self.use_rs = config == "multimodal" and res.has_rs
        if self.use_rs:
            self.rs_drug, self.rs_cell = res.rs_drug, res.rs_cell
        dn = list(self.drug_mat.columns)
        self.names = ["sum|" + c for c in dn] + ["absdiff|" + c for c in dn]
        if self.cell_mat is not None:
            self.names += ["cell|" + c for c in self.cell_mat.columns]
        if self.use_rs:
            self.names += ["rs|sum", "rs|absdiff", "rs|prod", "rs|max"]
        self.drugs, self.cells = res.drugs, res.cells
        self.display = res.names

    def supports(self, a, b, cell):
        return a in self.drug_mat.index and b in self.drug_mat.index and (self.cell_mat is None or cell in self.cell_mat.index)

    def transform(self, a, b, cell):
        """a, b, cell: array-likes of keys. Returns float32 matrix with columns == self.names (fixed order)."""
        dm = self.drug_mat
        fa, fb = dm.loc[list(a)].to_numpy(), dm.loc[list(b)].to_numpy()
        parts = [fa + fb, np.abs(fa - fb)]
        if self.cell_mat is not None:
            parts.append(self.cell_mat.loc[list(cell)].to_numpy())
        if self.use_rs:
            ca = self.rs_cell.loc[list(cell)].to_numpy()
            ra = (self.rs_drug.loc[list(a)].to_numpy() * ca).sum(1); rb = (self.rs_drug.loc[list(b)].to_numpy() * ca).sum(1)
            parts.append(np.c_[ra + rb, np.abs(ra - rb), ra * rb, np.maximum(ra, rb)])
        return np.hstack(parts).astype(np.float32)

    def describe(self):
        return dict(config=self.config, n_features=len(self.names), drug_features=self.drug_mat.shape[1],
                    cell_features=0 if self.cell_mat is None else self.cell_mat.shape[1],
                    cell_source=self.cell_source, resistance_score=self.use_rs)
