"""STEP 13 - choose which LINCS Level-5 signatures you need, and check feasibility BEFORE
downloading the 20 GB Level-5 file. Uses only files you already have. Changes nothing but
writes two new files.

Run from the project root:  python src/13_select_lincs_signatures.py
Writes: data/processed/lincs_selected_signatures.csv
        reports/lincs_feasibility.csv   (one row per drug)
"""
import re, sys, os
import pandas as pd

RAW = "data/raw"; PROC = "data/processed"; REP = "reports"
SIG = f"{RAW}/lincs/GSE92742_Broad_LINCS_sig_info.txt"
GDSC = f"{RAW}/gdsc/GDSC2_fitted_dose_response_27Oct23.xlsx"
GDSC_CACHE = f"{PROC}/gdsc2_ic50_long.csv"
COMMON = f"{PROC}/common_drugs.csv"
DC = f"{PROC}/drugcomb_combinations.csv"
MIN_CELLS = 6       # minimum cell lines per drug to build a resistant-vs-sensitive contrast
os.makedirs(REP, exist_ok=True)

def nd(s):  # drug name key
    return re.sub(r"[^a-z0-9]", "", str(s).lower())
def nc(s):  # cell-line key
    return re.sub(r"[^A-Z0-9]", "", str(s).upper())

sig = pd.read_csv(SIG, sep="\t", low_memory=False)
need = {"sig_id", "pert_iname", "pert_type", "cell_id", "pert_dose", "pert_dose_unit", "pert_time"}
if not need <= set(sig.columns): sys.exit(f"sig_info missing {need - set(sig.columns)}")
print("sig_info rows:", len(sig), "| pert_type counts:", sig.pert_type.value_counts().head(4).to_dict())

common = pd.read_csv(COMMON).iloc[:, 0].map(nd)
common = set(common)
print("drugs in common_drugs.csv:", len(common))

# drug-combination cell lines
dcdf = pd.read_csv(DC, usecols=["drug_row", "drug_col", "cell_line_name"])
dcdf["a"] = dcdf.drug_row.map(nd); dcdf["b"] = dcdf.drug_col.map(nd); dcdf["c"] = dcdf.cell_line_name.map(nc)
dc_cells = set(dcdf.c)
print("cell lines in DrugComb subset:", len(dc_cells))

# GDSC IC50 (long form, cached)
if os.path.exists(GDSC_CACHE):
    g = pd.read_csv(GDSC_CACHE)
else:
    raw = pd.read_excel(GDSC)
    miss = {"DRUG_NAME", "CELL_LINE_NAME", "LN_IC50"} - set(raw.columns)
    if miss: sys.exit(f"GDSC file missing columns {miss}; has {list(raw.columns)}")
    g = raw[["DRUG_NAME", "CELL_LINE_NAME", "LN_IC50"]].copy(); g.to_csv(GDSC_CACHE, index=False)
g["drug"] = g.DRUG_NAME.map(nd); g["cell"] = g.CELL_LINE_NAME.map(nc)
g = g.groupby(["drug", "cell"], as_index=False).LN_IC50.mean()
print("GDSC drug x cell pairs:", len(g), "| drugs:", g.drug.nunique(), "| cells:", g.cell.nunique())

sig = sig[sig.pert_type == "trt_cp"].copy()          # small-molecule treatments only
sig["drug"] = sig.pert_iname.map(nd); sig["cell"] = sig.cell_id.map(nc)
sig["dose_um"] = pd.to_numeric(sig.pert_dose, errors="coerce")
um = sig.pert_dose_unit.astype(str).str.lower().isin(["um", "µm", "μm"])

conds = {
    "24h_10uM (paper)": (sig.pert_time == 24) & um & ((sig.dose_um - 10).abs() < 1e-6),
    "24h_any_dose":     (sig.pert_time == 24),
    "any_time_dose":    sig.pert_time.notna(),
}
summary, chosen = [], {}
for name, m in conds.items():
    s = sig[m & sig.drug.isin(common)]
    pairs = s[["drug", "cell"]].drop_duplicates().merge(g, on=["drug", "cell"])   # has LINCS and GDSC
    per_drug = pairs.groupby("drug").cell.nunique()
    ok = per_drug[per_drug >= MIN_CELLS]
    feas_set, lincs_set = set(ok.index), set(s.drug)
    n_both_feas = int((dcdf.a.isin(feas_set) & dcdf.b.isin(feas_set)).sum())
    n_both_lincs = int((dcdf.a.isin(lincs_set) & dcdf.b.isin(lincs_set)).sum())
    summary.append(dict(condition=name, signatures=len(s), drugs_with_lincs=s.drug.nunique(),
                        lincs_cells=s.cell.nunique(), drug_cell_pairs_with_ic50=len(pairs),
                        drugs_with_ge_6_cells_and_ic50=len(ok),
                        drugs_with_ge_3=int((per_drug >= 3).sum()),
                        combo_rows_both_drugs_DRS_feasible=n_both_feas, combo_rows_both_drugs_in_lincs=n_both_lincs))
    chosen[name] = (s, per_drug)
summ = pd.DataFrame(summary); print("\n", summ.to_string(index=False))

s_all, _ = chosen["any_time_dose"]
s_all = s_all.assign(paper_condition=conds["24h_10uM (paper)"].reindex(s_all.index).fillna(False))
s, per_drug = chosen["24h_10uM (paper)"]
s_all = s_all.assign(has_ic50=s_all.set_index(["drug", "cell"]).index.isin(g.set_index(["drug", "cell"]).index))
s_all.drop(columns=["dose_um"]).to_csv(f"{PROC}/lincs_selected_signatures.csv", index=False)
s = s.assign(in_drugcomb_cells=s.cell.isin(dc_cells), has_ic50=s.set_index(["drug", "cell"]).index.isin(g.set_index(["drug", "cell"]).index))
feas = (s.groupby("drug").agg(n_sigs=("sig_id", "size"), n_lincs_cells=("cell", "nunique"))
          .join(per_drug.rename("n_cells_with_ic50")).fillna(0).astype(int).sort_values("n_cells_with_ic50", ascending=False))
feas["DRS_possible"] = feas.n_cells_with_ic50 >= MIN_CELLS
feas.to_csv(f"{REP}/lincs_feasibility.csv")
summ.to_csv(f"{REP}/lincs_feasibility_by_condition.csv", index=False)
print(f"\nSelected {len(s_all)} Level-5 signatures to extract (all times/doses; {len(s)} are the paper condition) -> {PROC}/lincs_selected_signatures.csv")
print(f"Drugs where a resistant-vs-sensitive DRS is feasible (>= {MIN_CELLS} cell lines): {int(feas.DRS_possible.sum())} of {len(feas)}")
print("Top 10 drugs by cell-line coverage:\n", feas.head(10).to_string())
