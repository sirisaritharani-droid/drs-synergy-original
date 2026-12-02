"""STEP 14 - extract the selected signatures from the LEVEL 5 GCTX and verify the mapping.

Needs the UNZIPPED file:
  data/raw/lincs/GSE92742_Broad_LINCS_Level5_COMPZ.MODZ_n473647x12328.gctx
Run:  python src/14_extract_level5_expression.py
Writes: data/processed/lincs_level5_expression.csv   (rows = sig_id, columns = landmark gene symbols)
        reports/lincs_extraction_verification.json
Exits with an error (and writes no expression file) if ANY verification gate fails.
"""
import json, os, sys, glob
import h5py, numpy as np, pandas as pd

RAW = "data/raw/lincs"; PROC = "data/processed"; REP = "reports"
os.makedirs(REP, exist_ok=True)
cand = glob.glob(f"{RAW}/*Level5*.gctx")
if not cand: sys.exit("Level 5 .gctx not found in data/raw/lincs (gunzip it first).")
gctx = cand[0]
sel = pd.read_csv(f"{PROC}/lincs_selected_signatures.csv")
gene = pd.read_csv(f"{RAW}/GSE92742_Broad_LINCS_gene_info.txt", sep="\t", dtype={"pr_gene_id": str})
lm = gene[gene.pr_is_lm == 1].set_index("pr_gene_id").pr_gene_symbol

dec = lambda a: [x.decode() if isinstance(x, bytes) else str(x) for x in a]
report = {"file": os.path.basename(gctx), "requested": int(len(sel))}
gates = {}
with h5py.File(gctx, "r") as f:
    cid = dec(f["/0/META/COL/id"][:]); rid = dec(f["/0/META/ROW/id"][:])
    M = f["/0/DATA/0/matrix"]
    report.update(n_columns=len(cid), n_rows=len(rid), matrix_shape=list(M.shape))
    by_cols = M.shape == (len(cid), len(rid))            # GCTX stores samples as the first axis
    by_rows = M.shape == (len(rid), len(cid))
    gates["matrix_shape_matches_ids"] = bool(by_cols or by_rows)
    # gate: this must be a Level-5 file, i.e. its columns are sig_ids, not instance ids
    sig_all = set(pd.read_csv(f"{RAW}/GSE92742_Broad_LINCS_sig_info.txt", sep="\t", usecols=["sig_id"]).sig_id)
    ov = len(set(cid) & sig_all) / max(len(cid), 1)
    report["fraction_columns_in_sig_info"] = ov
    gates["columns_are_sig_ids"] = ov > 0.99
    pos = {c: i for i, c in enumerate(cid)}
    sel = sel[sel.sig_id.isin(pos)].copy()
    report["found"] = int(len(sel))
    gates["all_requested_found"] = report["found"] == report["requested"]
    sel["ci"] = sel.sig_id.map(pos); sel = sel.sort_values("ci")
    lm_rows = [i for i, r in enumerate(rid) if r in lm.index]
    report["landmark_genes_found"] = len(lm_rows)
    gates["978_landmark_genes"] = len(lm_rows) == 978
    out = []
    idx = sel.ci.to_numpy()
    for s in range(0, len(idx), 500):
        blk = idx[s:s + 500]
        a = M[blk, :] if by_cols else M[:, blk].T
        out.append(np.asarray(a)[:, lm_rows])
    X = np.vstack(out).astype(np.float32) if out else np.zeros((0, 978), np.float32)
    syms = [lm[rid[i]] for i in lm_rows]
gates["no_nan_or_inf"] = bool(np.isfinite(X).all())
gates["not_constant"] = bool((X.std(axis=1) > 1e-6).all()) if len(X) else False
report.update(zscore_min=float(X.min()) if len(X) else None, zscore_max=float(X.max()) if len(X) else None,
              zscore_mean_abs=float(np.abs(X).mean()) if len(X) else None)
gates["duplicate_gene_symbols_absent"] = len(set(syms)) == len(syms)
report["gates"] = gates; report["passed"] = all(gates.values())
json.dump(report, open(f"{REP}/lincs_extraction_verification.json", "w"), indent=2)
print(json.dumps(report, indent=2))
if not report["passed"]:
    sys.exit("VERIFICATION FAILED - expression file NOT written. See reports/lincs_extraction_verification.json")
df = pd.DataFrame(X, columns=syms); df.insert(0, "sig_id", sel.sig_id.to_numpy())
meta = sel[["sig_id", "pert_iname", "cell_id", "drug", "cell", "pert_time", "pert_dose"]]
df = meta.merge(df, on="sig_id"); df.to_csv(f"{PROC}/lincs_level5_expression.csv", index=False)
print(f"OK: {df.shape[0]} signatures x {len(syms)} genes -> {PROC}/lincs_level5_expression.csv")
