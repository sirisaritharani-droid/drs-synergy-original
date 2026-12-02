"""SHAP-based explanations (tree models), signed coefficient contributions (linear models).

SHAP values describe how the MODEL's prediction depends on its inputs. They are statistical associations
learned from data, NOT causal biological mechanisms.
"""
import numpy as np, pandas as pd

def inner(model):
    """The estimator we can explain: XGBoost member of the ensemble, else the model itself."""
    if hasattr(model, "members"): return model.members[0], "xgboost component of the fusion ensemble"
    return model, "model"

def kind_of(model):
    m, _ = inner(model)
    if type(m).__name__ == "XGBRegressor": return "shap"
    last = m.steps[-1][1] if hasattr(m, "steps") else m
    return "linear" if hasattr(last, "coef_") else None

def parse(name):
    if name.startswith("rs|"): return "resistance_score", "interaction", name[3:]
    kind, rest = name.split("|", 1)
    if kind == "cell": return "cell_context", "cell", rest
    block, feat = rest.split(":", 1)
    return block, kind, feat

def contributions(model, X, names, X_background=None):
    """Return (values [n, p], base_value, note)."""
    m, note = inner(model); k = kind_of(model)
    if k == "shap":
        import shap
        ex = shap.TreeExplainer(m)
        v = ex.shap_values(X)
        b = ex.expected_value
        return np.asarray(v), float(np.ravel(b)[0]), note
    if k == "linear":
        last = m.steps[-1][1]; sc = m.steps[0][1] if len(m.steps) > 1 else None
        Z = sc.transform(X) if sc is not None and hasattr(sc, "transform") else X
        v = Z * last.coef_[None, :]
        return v, float(last.intercept_), "linear model: coefficient x standardised feature"
    raise ValueError("no explanation available for this model type")

def aggregate(values, names, X=None):
    """Sum signed contributions of sum|absdiff|cell variants of the same biological feature."""
    df = pd.DataFrame([parse(n) for n in names], columns=["block", "kind", "feature"])
    df["abs_mean"] = np.abs(values).mean(0); df["mean"] = values.mean(0)
    g = df.groupby(["block", "feature"], as_index=False).agg(mean_abs_shap=("abs_mean", "sum"))
    return g.sort_values("mean_abs_shap", ascending=False)

def local_table(values_row, x_row, names):
    df = pd.DataFrame([parse(n) for n in names], columns=["block", "kind", "feature"])
    df["contribution"] = values_row; df["feature_value"] = x_row; df["column"] = names
    g = df.groupby(["block", "feature"], as_index=False).agg(contribution=("contribution", "sum"))
    return df.sort_values("contribution", key=np.abs, ascending=False), g.sort_values("contribution", key=np.abs, ascending=False)

def global_summary(model, X, names, n=1500, seed=0, n_points=150, top=15):
    rng = np.random.default_rng(seed)
    i = rng.permutation(len(X))[:n]; Xs = X[i]
    v, base, note = contributions(model, Xs, names)
    agg = aggregate(v, names)
    blk = pd.DataFrame([parse(nm) for nm in names], columns=["block", "kind", "feature"]); blk["a"] = np.abs(v).mean(0)
    by_block = blk.groupby("block").a.sum().sort_values(ascending=False)
    imp = pd.Series(np.abs(v).mean(0), index=names).sort_values(ascending=False)
    pts = []
    for nm in imp.index[:top]:
        j = names.index(nm); s = rng.permutation(len(Xs))[:n_points]
        pts.append(dict(feature=nm, points=[dict(value=float(Xs[k, j]), shap=float(v[k, j])) for k in s]))
    return dict(note=note, n_samples=int(len(Xs)), base_value=base,
                top_features=[dict(feature=k, mean_abs_shap=float(x)) for k, x in imp.head(30).items()],
                top_genes=[dict(block=r.block, feature=r.feature, mean_abs_shap=float(r.mean_abs_shap)) for r in agg.head(30).itertuples()],
                by_block=[dict(block=k, mean_abs_shap=float(x)) for k, x in by_block.items()], beeswarm=pts)
