"""Read-only access to the processed datasets produced by the pipeline. Nothing is generated here."""
import json
from functools import lru_cache
import numpy as np, pandas as pd
from ..core.config import C

DATASETS = {
    "drugcomb": dict(label="DrugComb (filtered combinations)", path=C.F_DRUGCOMB, desc="Drug-pair synergy experiments (S score and other synergy metrics) after filtering to the project's drug set."),
    "gdsc": dict(label="GDSC2 (IC50, long form)", path=C.F_GDSC_LONG, desc="LN_IC50 per drug and cell line from GDSC2 fitted dose response."),
    "lincs": dict(label="LINCS Level 5 expression (selected signatures)", path=C.F_L5_EXPR, desc="Level-5 z-score signatures of the selected compounds (978 landmark genes)."),
    "lincs_signatures": dict(label="LINCS selected signature metadata", path=C.F_SEL_SIGS, desc="sig_info rows chosen for extraction, with GDSC/DrugComb overlap flags."),
    "drs": dict(label="Processed DRS (t-statistics)", path=C.F_DRS, desc="Drug Resistance Signature per drug: t-statistic of expression vs z-scored LN_IC50 across cell lines."),
    "drs_median": dict(label="Processed DRS (paper definition)", path=C.F_DRS_MEDIAN, desc="mean(resistant) - mean(sensitive), median LN_IC50 split."),
    "ds": dict(label="Processed DS", path=C.F_DS, desc="Conventional drug signature: mean Level-5 z-score of a drug across cell lines."),
    "pairs": dict(label="Modelling table (pair x cell)", path=C.F_PAIRS, desc="Unordered drug pair x cell line records used for model training (mean S over replicate blocks)."),
}
DRUG_COLS = ["drug_row", "drug_col", "drug_a", "drug_b", "drug", "DRUG_NAME", "pert_iname"]
CELL_COLS = ["cell_line_name", "cell", "cell_id", "CELL_LINE_NAME"]

class NotAvailable(Exception):
    pass

def _index_col(key, df):
    return key in ("drs", "drs_median", "ds")

@lru_cache(maxsize=16)
def _load(key, mtime):
    p = DATASETS[key]["path"]
    df = pd.read_csv(p, low_memory=False)
    if _index_col(key, df):
        df = df.rename(columns={df.columns[0]: "drug"})
    return df

def load(key):
    if key not in DATASETS: raise KeyError(key)
    p = DATASETS[key]["path"]
    if not p.exists(): raise NotAvailable(f"{DATASETS[key]['label']} has not been generated yet ({p.relative_to(C.ROOT)} is missing).")
    return _load(key, p.stat().st_mtime)

def catalog():
    out = []
    for k, v in DATASETS.items():
        ex = v["path"].exists(); d = dict(key=k, label=v["label"], description=v["desc"], available=ex, file=str(v["path"].relative_to(C.ROOT)))
        if ex:
            df = load(k); d.update(rows=int(len(df)), columns=int(df.shape[1]), size_mb=round(v["path"].stat().st_size / 1e6, 2))
        out.append(d)
    return out

def describe(key):
    df = load(key); cols = []
    for c in df.columns:
        s = df[c]; d = dict(name=str(c), dtype=str(s.dtype), missing=int(s.isna().sum()), missing_pct=round(float(s.isna().mean() * 100), 3), n_unique=int(s.nunique()))
        if pd.api.types.is_numeric_dtype(s) and s.notna().any():
            d.update(min=float(s.min()), max=float(s.max()), mean=float(s.mean()))
        cols.append(d)
    return dict(key=key, rows=int(len(df)), columns=cols, n_columns=len(cols), total_missing=int(df.isna().sum().sum()))

def _filter(df, search=None, drug=None, cell=None):
    if drug:
        cs = [c for c in DRUG_COLS if c in df.columns]
        if cs: df = df[np.logical_or.reduce([df[c].astype(str).str.lower() == drug.lower() for c in cs])]
    if cell:
        cs = [c for c in CELL_COLS if c in df.columns]
        if cs: df = df[np.logical_or.reduce([df[c].astype(str).str.lower() == cell.lower() for c in cs])]
    if search:
        cs = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])][:6] or list(df.columns[:6])   # (pandas 3 string dtype is not `object`)
        m = np.logical_or.reduce([df[c].astype(str).str.contains(search, case=False, regex=False) for c in cs]); df = df[m]
    return df

def records(key, page=1, page_size=25, search=None, drug=None, cell=None, sort=None, desc=False, max_cols=14):
    df = _filter(load(key), search, drug, cell)
    if sort and sort in df.columns: df = df.sort_values(sort, ascending=not desc)
    total = len(df); show = list(df.columns[:max_cols])
    part = df.iloc[(page - 1) * page_size: page * page_size][show]
    part = part.replace({np.nan: None})
    return dict(total=int(total), page=page, page_size=page_size, columns=[str(c) for c in show], hidden_columns=max(0, df.shape[1] - max_cols),
                rows=json.loads(part.to_json(orient="records", double_precision=5)))

def distribution(key, column, bins=30):
    s = load(key)[column].dropna()
    if pd.api.types.is_numeric_dtype(s):
        h, e = np.histogram(s, bins=bins); return dict(kind="numeric", column=column, bins=[dict(label=f"{e[i]:.2f}", x0=float(e[i]), x1=float(e[i + 1]), count=int(h[i])) for i in range(len(h))])
    vc = s.astype(str).value_counts().head(25); return dict(kind="categorical", column=column, bins=[dict(label=str(k), count=int(v)) for k, v in vc.items()])

def drug_table():
    """Drugs that models can use (structure + DS + DRS) with display names."""
    if not C.F_CHEM.exists() or not C.F_DRS.exists() or not C.F_DS.exists(): raise NotAvailable("Drug features have not been generated yet. Run the pipeline (see README).")
    chem = pd.read_csv(C.F_CHEM, index_col=0)[["name", "smiles"]]
    drs, ds = pd.read_csv(C.F_DRS, index_col=0).index, pd.read_csv(C.F_DS, index_col=0).index
    meta = pd.read_csv(C.F_DRS_META).set_index("drug") if C.F_DRS_META.exists() else pd.DataFrame()
    cnt = {}
    if C.F_PAIRS.exists():
        p = pd.read_csv(C.F_PAIRS); cnt = pd.concat([p.drug_a, p.drug_b]).value_counts().to_dict()
    keys = sorted(set(chem.index) & set(drs) & set(ds))
    return [dict(key=k, name=str(chem.loc[k, "name"]), smiles=str(chem.loc[k, "smiles"]), n_cells_drs=int(meta.loc[k, "n_cells_used"]) if k in meta.index else None,
                 n_records=int(cnt.get(k, 0))) for k in keys]

def cell_table():
    if not C.F_PAIRS.exists(): raise NotAvailable("The modelling table has not been generated yet.")
    p = pd.read_csv(C.F_PAIRS); vc = p.cell.value_counts()
    return [dict(key=k, name=k, n_records=int(v)) for k, v in vc.items()]
