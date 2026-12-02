"""Leakage-aware cross-validation + metrics.

random      : K-fold on rows (paper-style; the same drug pair can sit in train and test)
pair_group  : an unordered drug pair is entirely in train OR test            <- headline split
cell_blind  : whole cell lines held out (new cell-line scenario)
drug_blind  : test rows have BOTH drugs unseen; training rows contain neither (hardest)
"""
import numpy as np, pandas as pd, time
from scipy import stats
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, roc_auc_score
from sklearn.model_selection import GroupKFold, KFold
from . import config as C
from .features import FeatureSpace
from .models import get_model

SPLITS = ("random", "pair_group", "cell_blind", "drug_blind")

def metrics(y, p, thr=C.PAPER_THRESHOLD):
    y, p = np.asarray(y, float), np.asarray(p, float)
    mse = mean_squared_error(y, p)
    ok = p.std() > 0 and y.std() > 0
    lab = y >= thr
    k = max(1, int(len(y) * 0.05))
    return dict(MSE=mse, RMSE=float(np.sqrt(mse)), MAE=mean_absolute_error(y, p), R2=r2_score(y, p),
                Pearson=float(stats.pearsonr(y, p)[0]) if ok else 0.0, Spearman=float(stats.spearmanr(y, p)[0]) if ok else 0.0,
                AUC=float(roc_auc_score(lab, p)) if 0 < lab.sum() < len(lab) else np.nan,
                **{"Precision@5%": float(lab[np.argsort(-p)[:k]].mean())})

def make_splits(pairs, kind, n_splits=5, seed=0):
    idx = np.arange(len(pairs)); rng = np.random.default_rng(seed)
    if kind == "random":
        yield from KFold(n_splits, shuffle=True, random_state=seed).split(idx)
    elif kind == "pair_group":
        g = pd.factorize(pairs.pair_id)[0]; g = rng.permutation(g.max() + 1)[g]
        yield from GroupKFold(n_splits).split(idx, groups=g)
    elif kind == "cell_blind":
        cells = pairs.cell.unique()
        if len(cells) < n_splits: return
        g = pd.factorize(pairs.cell)[0]; g = rng.permutation(g.max() + 1)[g]
        yield from GroupKFold(n_splits).split(idx, groups=g)
    elif kind == "drug_blind":
        drugs = np.unique(pairs[["drug_a", "drug_b"]].to_numpy()); rng.shuffle(drugs)
        for f in np.array_split(drugs, n_splits):
            fs = set(f); a, b = pairs.drug_a.isin(fs), pairs.drug_b.isin(fs)
            te, tr = np.where(a & b)[0], np.where(~a & ~b)[0]
            if len(te) >= 20 and len(tr) >= 50: yield tr, te
    else:
        raise ValueError(kind)

def run_cv(pairs, res, configs, models, splits=SPLITS, n_folds=5, seed=0, fast=False, oof_split="pair_group", verbose=True):
    rows, oof = [], {}
    y = pairs.synergy.to_numpy(float)
    for cfg in configs:
        fs = FeatureSpace(cfg, res)
        X = fs.transform(pairs.drug_a, pairs.drug_b, pairs.cell)
        for sp in splits:
            for fold, (tr, te) in enumerate(make_splits(pairs, sp, n_folds, seed)):
                for m in models:
                    t0 = time.time()
                    mdl = get_model(m, seed, fast).fit(X[tr], y[tr]); p = mdl.predict(X[te])
                    rows.append(dict(split=sp, fold=fold, config=cfg, model=m, n_train=len(tr), n_test=len(te),
                                     seconds=round(time.time() - t0, 1), **metrics(y[te], p)))
                    if sp == oof_split:
                        oof.setdefault((cfg, m), np.full(len(y), np.nan))[te] = p
            if verbose: print(f"  cv config={cfg} split={sp} done ({len(models)} models)", flush=True)
    cv = pd.DataFrame(rows)
    parts = []
    for (cfg, m), p in oof.items():
        ok = np.where(~np.isnan(p))[0]
        ok = np.random.default_rng(seed).permutation(ok)[:4000]
        parts.append(pd.DataFrame(dict(config=cfg, model=m, drug_a=pairs.drug_a.to_numpy()[ok], drug_b=pairs.drug_b.to_numpy()[ok],
                                       cell=pairs.cell.to_numpy()[ok], actual=y[ok], predicted=p[ok])))
    return cv, (pd.concat(parts) if parts else pd.DataFrame())
