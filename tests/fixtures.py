"""SYNTHETIC fixture data in the exact file formats of the real project. USED ONLY BY AUTOMATED TESTS.
It lets the whole pipeline + API be tested without the 20 GB Level-5 file. Nothing here is ever shipped in data/."""
import numpy as np, pandas as pd, h5py
from pathlib import Path

SMILES = ["CC(=O)Oc1ccccc1C(=O)O", "CC(C)Cc1ccc(cc1)C(C)C(=O)O", "Cn1cnc2c1c(=O)n(C)c(=O)n2C", "CC(=O)Nc1ccc(O)cc1",
          "COc1ccc2cc(ccc2c1)C(C)C(=O)O", "CN(C)C(=N)N=C(N)N", "CN1CCCC1c1cccnc1", "Cc1ccccc1", "Oc1ccccc1", "Nc1ccccc1",
          "c1ccncc1", "c1ccc2[nH]ccc2c1", "c1ccc2ncccc2c1", "c1ccc2ccccc2c1", "CC(=O)Nc1ccccc1", "OC(=O)c1ccccc1",
          "OC(=O)c1ccccc1O", "COc1cc(C=O)ccc1O", "NC(N)=O", "c1c[nH]cn1", "c1ccsc1", "c1ccoc1", "C1CCNCC1", "C1COCCN1",
          "CCOC(=O)c1ccccc1", "Clc1ccccc1", "Brc1ccccc1", "CC(C)(C)c1ccccc1"]

def make_fixture(root, n_drugs=24, n_cells_lincs=14, n_cells_extra=6, seed=0):
    root = Path(root); rng = np.random.default_rng(seed)
    for d in ["data/raw/lincs", "data/raw/gdsc", "data/raw/drugcomb", "data/processed", "data/external"]:
        (root / d).mkdir(parents=True, exist_ok=True)
    genes = [f"GENE{i:04d}" for i in range(978)] + [f"EXTRA{i}" for i in range(50)]
    gids = [str(1000 + i) for i in range(len(genes))]
    drugs = [f"Testdrug-{i:02d}" for i in range(n_drugs)]
    lcells = [f"CELL{i:02d}" for i in range(n_cells_lincs)]; xcells = [f"XCELL{i:02d}" for i in range(n_cells_extra)]
    K = 6
    prog = rng.integers(0, K, 978); P = np.zeros((K, 978))
    for g, k in enumerate(prog): P[k, g] = rng.normal(1, .2) * rng.choice([-1, 1], p=[.3, .7])
    W = np.abs(rng.normal(0, 1, (n_drugs, K))) * (rng.random((n_drugs, K)) < .5)
    allc = lcells + xcells; A = np.abs(rng.normal(0, 1, (len(allc), K))) * (rng.random((len(allc), K)) < .6)
    # gene info / pert info
    pd.DataFrame(dict(pr_gene_id=gids, pr_gene_symbol=genes, pr_gene_title="t", pr_is_lm=[1] * 978 + [0] * 50, pr_is_bing=1)).to_csv(
        root / "data/raw/lincs/GSE92742_Broad_LINCS_gene_info.txt", sep="\t", index=False)
    pd.DataFrame(dict(pert_id=[f"BRD-{i}" for i in range(n_drugs)], pert_iname=drugs, pert_type="trt_cp", is_touchstone=1, inchi_key_prefix="x",
                      inchi_key="x", canonical_smiles=[SMILES[i % len(SMILES)] for i in range(n_drugs)], pubchem_cid=1)).to_csv(
        root / "data/raw/lincs/GSE92742_Broad_LINCS_pert_info.txt", sep="\t", index=False)
    # signatures: each drug profiled in 10 of the LINCS cells at 24h/10uM, plus extra 6h/1uM and a trt_sh row
    rows, X = [], []
    for di, d in enumerate(drugs):
        for ci in rng.permutation(n_cells_lincs)[:10]:
            for (t, dose) in [(24, 10.0), (6, 1.0)]:
                rows.append((f"SIG_{d}_{lcells[ci]}_{t}", d, "trt_cp", lcells[ci], dose, "µM", t, "|".join(f"I{di}{ci}{t}{k}" for k in range(3))))
                X.append(0.5 * rng.normal(0, .5, 978).tolist() if False else ((W[di] * A[ci]) @ P + rng.normal(0, .8, 978) + (0 if t == 24 else 0.3)))
    rows.append(("SIG_KD", "KRAS", "trt_sh", lcells[0], 1.0, "-666", 96, "Ix")); X.append(rng.normal(0, 1, 978))
    si = pd.DataFrame(rows, columns="sig_id pert_iname pert_type cell_id pert_dose pert_dose_unit pert_time distil_id".split())
    si.to_csv(root / "data/raw/lincs/GSE92742_Broad_LINCS_sig_info.txt", sep="\t", index=False)
    M = np.zeros((len(si), len(genes)), "f4"); M[:, :978] = np.array(X); M[:, 978:] = rng.normal(0, 1, (len(si), 50))
    with h5py.File(root / f"data/raw/lincs/GSE92742_Broad_LINCS_Level5_COMPZ.MODZ_n{len(si)}x{len(genes)}.gctx", "w") as f:
        f["/0/DATA/0/matrix"] = M; f["/0/META/COL/id"] = np.array(si.sig_id, dtype="S"); f["/0/META/ROW/id"] = np.array(gids, dtype="S")
    # GDSC (cells: lincs + extra + 30 gdsc-only) -> processed long csv is created by step 13 from the xlsx
    ic = []
    for di, d in enumerate(drugs):
        for ci, c in enumerate(allc): ic.append((d.upper(), c.replace("CELL", "Cell-"), 1.0 + (W[di] @ A[ci]) + rng.normal(0, .35)))
        for k in range(30): ic.append((d.upper(), f"GDSC-ONLY-{k}", rng.normal(1, 1)))
    pd.DataFrame(ic, columns=["DRUG_NAME", "CELL_LINE_NAME", "LN_IC50"]).assign(DATASET="GDSC2").to_excel(
        root / "data/raw/gdsc/GDSC2_fitted_dose_response_27Oct23.xlsx", index=False)
    pd.DataFrame({"normalized_drug": [d.lower().replace("-", "") for d in drugs]}).to_csv(root / "data/processed/common_drugs.csv", index=False)
    # cell expression (optional external file)
    cexp = pd.DataFrame(A @ P + rng.normal(0, .8, (len(allc), 978)), index=allc, columns=genes[:978])
    cexp.to_csv(root / "data/external/cell_expression.csv")
    # DrugComb (processed combinations format)
    out, b = [], 0
    for ci, c in enumerate(allc):
        act = A[ci] > 0
        for i in range(n_drugs):
            for j in range(i + 1, n_drugs):
                if rng.random() > .8: continue
                ca, cb = W[i] * act, W[j] * act
                s = 4 * np.abs(ca - cb).sum() + 2 * np.minimum(ca, cb).sum() - 6
                for rep in range(rng.integers(1, 3)):
                    b += 1; out.append((b, drugs[i], drugs[j], c.replace("CELL", "Cell-"), s + rng.normal(0, 3)))
    dc = pd.DataFrame(out, columns=["block_id", "drug_row", "drug_col", "cell_line_name", "S"])
    for col in ["conc_r_unit", "conc_c_unit", "css", "synergy_zip", "synergy_bliss", "synergy_loewe", "synergy_hsa", "ic50_row", "ic50_col", "ri_row", "ri_col", "css_row", "css_col"]:
        dc[col] = 0.0
    dc.to_csv(root / "data/processed/drugcomb_combinations.csv", index=False)
    return dict(drugs=drugs, cells=allc)
