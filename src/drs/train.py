"""Cross-validated benchmark + final model fitting, conformal calibration, global SHAP, registry."""
import json, time
import joblib, numpy as np, pandas as pd
from . import config as C, explain
from .evaluate import run_cv, SPLITS
from .features import FeatureSpace, Resources, SERVE_CONFIGS, CONFIG_LABEL
from .models import MODEL_LABEL, get_model
from .status import set_status

def load_pairs(max_rows=None, seed=0):
    p = pd.read_csv(C.F_PAIRS)
    if max_rows and len(p) > max_rows:
        ids = p.pair_id.unique(); keep = set(np.random.default_rng(seed).permutation(ids)[: int(len(ids) * max_rows / len(p)) + 1])
        p = p[p.pair_id.isin(keep)].reset_index(drop=True)
    return p

def benchmark(models, ablation_configs, compare_config="multimodal", splits=SPLITS, folds=5, fast=False, max_rows=None, abl_model="xgb"):
    set_status("benchmark", "running", "cross-validation in progress")
    pairs, res = load_pairs(max_rows), Resources()
    cv1, oof1 = run_cv(pairs, res, [compare_config], models, splits, folds, fast=fast)        # model comparison
    cv2, oof2 = run_cv(pairs, res, [c for c in ablation_configs if c != compare_config or abl_model not in models], [abl_model], splits, folds, fast=fast)
    cv = pd.concat([cv1, cv2]).drop_duplicates(["split", "fold", "config", "model"])
    cv.to_csv(C.F_CV, index=False); pd.concat([oof1, oof2]).to_csv(C.F_OOF, index=False)
    set_status("benchmark", "done", f"{len(cv)} fold results", n_rows=len(pairs), splits=list(splits), folds=folds)
    return cv

def _target_distribution(pairs):
    y = pairs.synergy.to_numpy(); h, e = np.histogram(y, bins=40)
    q = np.quantile(y, np.linspace(0, 1, 101))
    (C.RESULTS / "target_distribution.json").write_text(json.dumps(dict(
        n=int(len(y)), mean=float(y.mean()), sd=float(y.std()), min=float(y.min()), max=float(y.max()),
        fraction_ge_threshold=float((y >= C.PAPER_THRESHOLD).mean()), threshold=C.PAPER_THRESHOLD,
        quantiles=q.tolist(), hist=[dict(x0=float(e[i]), x1=float(e[i + 1]), count=int(h[i])) for i in range(len(h))])))

def fit_final(models, configs=SERVE_CONFIGS, max_rows=None, fast=False, seed=0, shap_for=("xgb", "multimodal_ensemble")):
    set_status("training", "running", "fitting final models")
    pairs, res = load_pairs(max_rows), Resources(); _target_distribution(pairs)
    rng = np.random.default_rng(seed); ids = pairs.pair_id.unique(); cal_ids = set(rng.permutation(ids)[: max(1, int(0.15 * len(ids)))])
    is_cal = pairs.pair_id.isin(cal_ids).to_numpy(); y = pairs.synergy.to_numpy(float)
    reg = json.loads(C.F_REGISTRY.read_text()) if C.F_REGISTRY.exists() else {}
    cv = pd.read_csv(C.F_CV) if C.F_CV.exists() else pd.DataFrame()
    for cfg in configs:
        fs = FeatureSpace(cfg, res); X = fs.transform(pairs.drug_a, pairs.drug_b, pairs.cell)
        joblib.dump(fs, C.MODELS / f"featurespace__{cfg}.joblib")
        for m in models:
            if m == "multimodal_ensemble" and cfg != "multimodal": continue
            t0 = time.time(); mdl = get_model(m, seed, fast).fit(X[~is_cal], y[~is_cal])
            res_abs = np.abs(y[is_cal] - mdl.predict(X[is_cal]))
            q90 = float(np.quantile(res_abs, min(1.0, np.ceil((len(res_abs) + 1) * 0.9) / len(res_abs))))
            mid = f"{cfg}__{m}"; joblib.dump(dict(model=mdl), C.MODELS / f"{mid}.joblib")
            kind = explain.kind_of(mdl)
            if kind and m in shap_for:
                (C.RESULTS / f"shap_global__{mid}.json").write_text(json.dumps(explain.global_summary(mdl, X[~is_cal], fs.names)))
            cvm = {}
            if not cv.empty:
                sub = cv[(cv.config == cfg) & (cv.model == m)]
                cvm = {sp: {k: float(g[k].mean()) for k in ("MSE", "RMSE", "MAE", "R2", "Pearson", "Spearman")} for sp, g in sub.groupby("split")}
            reg[mid] = dict(id=mid, config=cfg, config_label=CONFIG_LABEL[cfg], model=m, model_label=MODEL_LABEL[m],
                            file=f"{mid}.joblib", featurespace=f"featurespace__{cfg}.joblib", n_train=int((~is_cal).sum()), n_calibration=int(is_cal.sum()),
                            conformal_q90=q90, explain=kind, feature_info=fs.describe(), cv=cvm, trained_at=time.strftime("%Y-%m-%d %H:%M:%S"),
                            fit_seconds=round(time.time() - t0, 1))
            C.F_REGISTRY.write_text(json.dumps(reg, indent=2)); print(f"  trained {mid} (q90={q90:.2f})", flush=True)
    set_status("training", "done", f"{len(reg)} models in registry", n_models=len(reg))
    return reg
