import json
from ..core.config import C
from drs.status import get_status

def _ex(p): return p.exists()

def stages():
    st = get_status(); ver = C.REPORTS / "lincs_extraction_verification.json"
    v = json.loads(ver.read_text()) if ver.exists() else None
    reg = C.F_REGISTRY.exists() and bool(json.loads(C.F_REGISTRY.read_text()))
    shap = any(C.RESULTS.glob("shap_global__*.json"))
    def s(key, default="pending"): return st.get(key, {}).get("state", default), st.get(key, {}).get("detail", "")
    sig_state, sig_d = s("signatures"); chem_state, chem_d = s("chemistry"); ds_state, ds_d = s("dataset"); bm_state, bm_d = s("benchmark"); tr_state, tr_d = s("training")
    raw_ok = [C.F_SIG_INFO.exists(), C.F_PERT_INFO.exists(), C.F_GENE_INFO.exists(), (C.RAW / "gdsc").exists() and any((C.RAW / "gdsc").glob("*.xls*")) or C.F_GDSC_LONG.exists(), C.F_DRUGCOMB.exists()]
    l5 = "done" if (v and v.get("passed") and C.F_L5_EXPR.exists()) else ("failed" if (v and not v.get("passed")) else ("blocked" if not C.F_SEL_SIGS.exists() else "pending"))
    l5d = (f"{v['found']} of {v['requested']} signatures extracted; verification gates passed" if v and v.get("passed") else
           ("Verification FAILED: see reports/lincs_extraction_verification.json" if v else "Level 5 GCTX has not been extracted yet (run src/14_extract_level5_expression.py after downloading the Level 5 file)."))
    rows = [
        ("Raw datasets", "done" if all(raw_ok) else "pending", f"{sum(raw_ok)} of {len(raw_ok)} required raw/processed inputs found"),
        ("Data preprocessing", "done" if _ex(C.F_DRUGCOMB) else "pending", "drugcomb_combinations.csv present" if _ex(C.F_DRUGCOMB) else "drugcomb_combinations.csv missing"),
        ("Drug and cell-line matching", "done" if _ex(C.F_SEL_SIGS) else "pending", "LINCS signatures selected (src/13)" if _ex(C.F_SEL_SIGS) else "run src/13_select_lincs_signatures.py"),
        ("GDSC IC50 analysis", "done" if _ex(C.F_GDSC_LONG) else "pending", "GDSC2 LN_IC50 table present" if _ex(C.F_GDSC_LONG) else "run src/13"),
        ("Sensitive / resistant classification", sig_state, sig_d or "performed inside DRS construction"),
        ("LINCS gene-expression processing", l5, l5d),
        ("DS and DRS construction", sig_state, sig_d),
        ("Chemical feature extraction", chem_state, chem_d),
        ("Multimodal feature integration", ds_state, ds_d),
        ("Machine-learning model training", tr_state, tr_d),
        ("Model evaluation", bm_state, bm_d),
        ("SHAP explainability", "done" if shap else "pending", "global SHAP summaries available" if shap else "created during training"),
        ("Drug synergy prediction", "done" if reg else "pending", "trained models available to the API" if reg else "needs trained models"),
        ("Interactive dashboard", "done", "this application is running"),
    ]
    return [dict(step=i + 1, name=n, state=state, detail=d) for i, (n, state, d) in enumerate(rows)]
