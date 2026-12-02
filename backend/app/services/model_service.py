"""Model registry, prediction and explanation. Every number comes from a trained artifact; nothing is hardcoded."""
import json
from functools import lru_cache
import joblib, numpy as np, pandas as pd
from ..core.config import C
from drs import explain as X, config as DC
from drs.models import MODEL_LABEL

class Unsupported(Exception):
    """Input cannot be answered by the selected model (reason is shown to the user)."""

def registry():
    return json.loads(C.F_REGISTRY.read_text()) if C.F_REGISTRY.exists() else {}

@lru_cache(maxsize=32)
def _model(file, m): return joblib.load(C.MODELS / file)["model"]
@lru_cache(maxsize=8)
def _fs(file, m): return joblib.load(C.MODELS / file)

def load(model_id):
    r = registry().get(model_id)
    if not r: raise Unsupported(f"Model '{model_id}' has not been trained. Available: {', '.join(registry()) or 'none (run the pipeline)'}")
    f = C.MODELS / r["file"]
    return r, _model(r["file"], f.stat().st_mtime), _fs(r["featurespace"], (C.MODELS / r["featurespace"]).stat().st_mtime)

def availability():
    """configs -> models that actually exist, for the Prediction Lab dropdowns."""
    reg = registry(); out = {}
    for r in reg.values():
        d = out.setdefault(r["config"], dict(config=r["config"], label=r["config_label"], models=[]))
        d["models"].append(dict(id=r["id"], model=r["model"], label=r["model_label"], explain=r["explain"], rmse_pair_group=(r["cv"].get("pair_group") or {}).get("RMSE")))
    return list(out.values())

def _target():
    p = C.RESULTS / "target_distribution.json"
    return json.loads(p.read_text()) if p.exists() else None

def _observed(a, b, cell):
    if not C.F_PAIRS.exists(): return None
    p = _pairs()
    lo, hi = sorted([a, b]); m = p[(p.drug_a == lo) & (p.drug_b == hi) & (p.cell == cell)]
    return None if m.empty else dict(synergy=float(m.synergy.iloc[0]), n_blocks=int(m.n_blocks.iloc[0]))

@lru_cache(maxsize=1)
def _pairs(): return pd.read_csv(C.F_PAIRS)

def check_inputs(fs, a, b, cell):
    if a == b: raise Unsupported("Drug A and Drug B must be different.")
    miss = [d for d in (a, b) if d not in fs.drug_mat.index]
    if miss: raise Unsupported(f"No features for drug(s) {', '.join(miss)} in the '{fs.config}' feature space. The drug needs structure, DS and DRS data (DRS needs >= 6 cell lines with both LINCS and GDSC data).")
    if fs.cell_mat is not None and cell not in fs.cell_mat.index:
        raise Unsupported(f"Cell line '{cell}' has no context features ({fs.cell_source}) so this model cannot score it.")

def interpret(pred, lo, hi, tgt):
    thr = (tgt or {}).get("threshold", DC.PAPER_THRESHOLD)
    d = dict(threshold=thr, threshold_source="S >= 10 is the synergy threshold used by the reference paper (Mozaffarilegha & Gharaghani 2025); it is a convention for the DrugComb S score, not a clinical cut-off.",
             at_or_above_threshold=bool(pred >= thr))
    if lo is not None:
        d["interval_crosses_threshold"] = bool(lo < thr <= hi)
        d["summary"] = ("Predicted at or above the threshold" if pred >= thr else "Predicted below the threshold") + (", but the prediction interval includes the threshold, so the call is uncertain." if d["interval_crosses_threshold"] else ".")
    else: d["summary"] = "Predicted at or above the threshold." if pred >= thr else "Predicted below the threshold."
    if tgt:
        q = np.array(tgt["quantiles"]); d["percentile_in_training_scores"] = float(np.searchsorted(q, pred) )  # 0..101 -> approx percentile
        d["percentile_in_training_scores"] = float(min(100, d["percentile_in_training_scores"]))
    d["disclaimer"] = "Computational prediction from public cell-line data. It is not evidence of clinical effectiveness."
    return d

def predict(a, b, cell, model_id):
    r, mdl, fs = load(model_id); check_inputs(fs, a, b, cell)
    x = fs.transform([a], [b], [cell]); p = float(mdl.predict(x)[0]); q = r.get("conformal_q90")
    lo, hi = (p - q, p + q) if q is not None else (None, None)
    obs = _observed(a, b, cell)
    return dict(drug_a=a, drug_b=b, drug_a_name=fs.display.get(a, a), drug_b_name=fs.display.get(b, b), cell_line=cell, model_id=model_id, model=r["model"], model_label=r["model_label"],
                config=r["config"], config_label=r["config_label"], predicted=p, lower=lo, upper=hi,
                uncertainty=dict(method="split conformal prediction, 90% interval", half_width=q, n_calibration=r["n_calibration"],
                                 caveat="Coverage holds for held-out drug pairs in cell lines like the calibration data; it can be lower for unseen cell lines or unseen drugs."),
                interpretation=interpret(p, lo, hi, _target()), observed=obs, in_training_data=obs is not None,
                observed_note=("This exact combination exists in the dataset the model was trained/calibrated on, so the prediction is not an independent test." if obs else None),
                cv=r["cv"], feature_info=r["feature_info"])

def explain(a, b, cell, model_id, top=15):
    r, mdl, fs = load(model_id); check_inputs(fs, a, b, cell)
    if r["explain"] is None: return dict(available=False, reason=f"{r['model_label']} has no built-in feature attribution here. Use XGBoost, the Fusion Ensemble (explains its XGBoost component) or a linear model.")
    x = fs.transform([a], [b], [cell]); v, base, note = X.contributions(mdl, x, fs.names)
    cols, agg = X.local_table(v[0], x[0], fs.names)
    genes = agg[agg.block.isin(["ds", "drs", "drs_median", "cell_context"])]
    drugf = agg[agg.block.isin(["struct", "resistance_score"])]
    f = lambda d: [dict(block=r.block, feature=r.feature, contribution=float(r.contribution)) for r in d.head(top).itertuples()]
    return dict(available=True, method=r["explain"], note=note, base_value=base, prediction=float(mdl.predict(x)[0]),
                top_features=[dict(column=c.column, block=c.block, kind=c.kind, feature=c.feature, contribution=float(c.contribution), feature_value=float(c.feature_value)) for c in cols.head(top).itertuples()],
                gene_contributions=f(genes), drug_feature_contributions=f(drugf), all_aggregated=f(agg),
                warning="Attributions describe how the model's output depends on its inputs. They are statistical associations, not causal biological mechanisms.")

def global_shap(model_id):
    p = C.RESULTS / f"shap_global__{model_id}.json"
    if not p.exists(): raise Unsupported("No global SHAP summary was generated for this model (only XGBoost and the Fusion Ensemble are summarised).")
    return json.loads(p.read_text())

def metrics_table():
    if not C.F_CV.exists(): return []
    cv = pd.read_csv(C.F_CV)
    g = cv.groupby(["split", "config", "model"])
    cols = ["MSE", "RMSE", "MAE", "R2", "Pearson", "Spearman", "AUC", "Precision@5%"]
    m, s, n = g[cols].mean(), g[cols].std(), g.size()
    out = []
    for k in m.index:
        out.append(dict(split=k[0], config=k[1], model=k[2], model_label=MODEL_LABEL.get(k[2], k[2]), n_folds=int(n[k]), n_test_mean=float(cv[(cv.split == k[0]) & (cv.config == k[1]) & (cv.model == k[2])].n_test.mean()),
                        **{c: (None if pd.isna(m.loc[k, c]) else float(m.loc[k, c])) for c in cols}, **{c + "_sd": (None if pd.isna(s.loc[k, c]) else float(s.loc[k, c])) for c in cols}))
    return out

def oof(config, model, n=2000):
    if not C.F_OOF.exists(): return []
    o = pd.read_csv(C.F_OOF); o = o[(o.config == config) & (o.model == model)].head(n)
    return json.loads(o[["actual", "predicted"]].to_json(orient="records", double_precision=4))
