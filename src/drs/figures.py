"""PNG figures from stored results (served by the API and bundled in reports)."""
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, pandas as pd
from . import config as C

def make(split="pair_group"):
    out = []
    if C.F_CV.exists():
        cv = pd.read_csv(C.F_CV); t = cv[(cv.split == split) & (cv.config == "multimodal")].groupby("model").RMSE.agg(["mean", "std"]).sort_values("mean")
        if len(t):
            f, ax = plt.subplots(figsize=(7, 3.8)); ax.barh(t.index, t["mean"], xerr=t["std"].fillna(0), color="#22d3ee"); ax.set_xlabel(f"RMSE ({split} CV, mean ± SD over folds)")
            ax.set_title("Model comparison (multimodal features)"); f.tight_layout(); p = C.FIGS / "model_comparison_rmse.png"; f.savefig(p, dpi=140); plt.close(f); out.append(p)
    if C.F_OOF.exists():
        o = pd.read_csv(C.F_OOF)
        for (cfg, m), g in o.groupby(["config", "model"]):
            if cfg != "multimodal": continue
            f, ax = plt.subplots(1, 2, figsize=(10, 4)); ax[0].scatter(g.actual, g.predicted, s=4, alpha=.3); lo, hi = g.actual.min(), g.actual.max()
            ax[0].plot([lo, hi], [lo, hi], "k--", lw=1); ax[0].set_xlabel("Observed S"); ax[0].set_ylabel("Predicted S (out-of-fold)"); ax[0].set_title(f"{m}: observed vs predicted")
            ax[1].scatter(g.predicted, g.actual - g.predicted, s=4, alpha=.3); ax[1].axhline(0, color="k", lw=1); ax[1].set_xlabel("Predicted S"); ax[1].set_ylabel("Residual"); ax[1].set_title("Residuals")
            f.tight_layout(); p = C.FIGS / f"oof_{cfg}__{m}.png"; f.savefig(p, dpi=130); plt.close(f); out.append(p)
    for fp in C.RESULTS.glob("shap_global__*.json"):
        d = json.loads(fp.read_text()); top = d["top_genes"][:15][::-1]
        f, ax = plt.subplots(figsize=(7, 5)); ax.barh([f'{r["block"]}:{r["feature"]}' for r in top], [r["mean_abs_shap"] for r in top], color="#38bdf8")
        ax.set_xlabel("mean |SHAP| (association, not causation)"); ax.set_title(fp.stem.replace("shap_global__", "SHAP: ")); f.tight_layout()
        p = C.FIGS / f"{fp.stem}.png"; f.savefig(p, dpi=130); plt.close(f); out.append(p)
    return out
