"""Chemical features from LINCS pert_info canonical SMILES (RDKit): Morgan bits + 6 descriptors."""
import numpy as np, pandas as pd
from . import config as C
from .norm import nd

DESC = ["MolWt", "LogP", "TPSA", "HBD", "HBA", "RotB"]

def mol_from(smiles):
    from rdkit import Chem
    return Chem.MolFromSmiles(smiles) if isinstance(smiles, str) and smiles not in ("-666", "") else None

def featurize(smiles, n_bits=1024):
    from rdkit.Chem import Descriptors, Crippen, rdMolDescriptors, rdFingerprintGenerator
    m = mol_from(smiles)
    if m is None:
        return None
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=n_bits)
    fp = np.array(gen.GetFingerprintAsNumPy(m), dtype=np.float32)
    d = [Descriptors.MolWt(m), Crippen.MolLogP(m), rdMolDescriptors.CalcTPSA(m),
         rdMolDescriptors.CalcNumHBD(m), rdMolDescriptors.CalcNumHBA(m), rdMolDescriptors.CalcNumRotatableBonds(m)]
    return fp, np.array(d, dtype=np.float32)

def run(drugs=None):
    from .status import set_status
    if drugs is None and C.F_DS.exists():
        drugs = pd.read_csv(C.F_DS, index_col=0).index.tolist()   # only drugs that have a signature
    p = pd.read_csv(C.F_PERT_INFO, sep="\t", low_memory=False, usecols=["pert_iname", "pert_type", "canonical_smiles"])
    p = p[p.pert_type == "trt_cp"].copy(); p["drug"] = p.pert_iname.map(nd)
    if drugs is not None:
        p = p[p.drug.isin(set(drugs))]
    p = p.drop_duplicates("drug")
    rows, bad = {}, []
    for r in p.itertuples():
        f = featurize(r.canonical_smiles)
        if f is None: bad.append(r.pert_iname); continue
        rows[r.drug] = np.concatenate([f[0], f[1]])
    cols = [f"bit{i}" for i in range(1024)] + DESC
    df = pd.DataFrame.from_dict(rows, orient="index", columns=cols)
    df.insert(0, "smiles", p.set_index("drug").canonical_smiles.reindex(df.index))
    df.insert(1, "name", p.set_index("drug").pert_iname.reindex(df.index))
    df.to_csv(C.F_CHEM)
    set_status("chemistry", "done", f"{len(df)} drugs featurised; {len(bad)} without a valid SMILES", n=len(df), failed=bad[:20])
    return df
