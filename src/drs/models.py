"""Model zoo. Default (untuned) hyperparameters; see METHODOLOGY.md for the limits of that choice."""
import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import AdaBoostRegressor, ExtraTreesRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNet, Lasso
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from xgboost import XGBRegressor

MODEL_LABEL = {"lasso": "LASSO", "elasticnet": "Elastic Net", "rf": "Random Forest", "extratrees": "Extra Trees",
               "adaboost": "AdaBoost", "xgb": "XGBoost", "svr": "SVR (RBF)", "multimodal_ensemble": "Multimodal Fusion Ensemble"}
MODEL_NAMES = list(MODEL_LABEL)
TREE_MODELS = {"xgb", "rf", "extratrees"}

class SubsampledSVR(BaseEstimator, RegressorMixin):
    """RBF-SVR is O(n^2): train on at most max_n rows (documented in METHODOLOGY.md)."""
    def __init__(self, max_n=8000, seed=0):
        self.max_n, self.seed = max_n, seed
    def fit(self, X, y):
        i = np.random.default_rng(self.seed).permutation(len(y))[: self.max_n]
        self.m_ = make_pipeline(StandardScaler(), SVR(C=10.0, epsilon=0.5, gamma="scale")).fit(X[i], y[i]); return self
    def predict(self, X):
        return self.m_.predict(X)

class FusionEnsemble(BaseEstimator, RegressorMixin):
    """Mean of XGBoost + Extra Trees + MLP, all trained on the fused multimodal feature space."""
    def __init__(self, seed=0, fast=False):
        self.seed, self.fast = seed, fast
    def fit(self, X, y):
        self.members = [get_model("xgb", self.seed, self.fast), get_model("extratrees", self.seed, self.fast),
                        make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(256, 64), alpha=1e-2, early_stopping=True,
                                                                    max_iter=150, random_state=self.seed))]
        for m in self.members: m.fit(X, y)
        return self
    def predict(self, X):
        return np.mean([m.predict(X) for m in self.members], axis=0)

def get_model(name, seed=0, fast=False):
    n = 80 if fast else 300
    if name == "lasso": return make_pipeline(StandardScaler(), Lasso(alpha=0.1, max_iter=5000, random_state=seed))
    if name == "elasticnet": return make_pipeline(StandardScaler(), ElasticNet(alpha=0.1, l1_ratio=0.5, max_iter=5000, random_state=seed))
    if name == "rf": return RandomForestRegressor(n_estimators=n, max_features=0.3, min_samples_leaf=2, n_jobs=-1, random_state=seed)
    if name == "extratrees": return ExtraTreesRegressor(n_estimators=n, max_features=0.3, min_samples_leaf=2, n_jobs=-1, random_state=seed)
    if name == "adaboost": return AdaBoostRegressor(n_estimators=n // 2, learning_rate=0.5, random_state=seed)
    if name == "xgb": return XGBRegressor(n_estimators=n, max_depth=6, learning_rate=0.08, subsample=0.8, colsample_bytree=0.5,
                                          reg_lambda=2.0, n_jobs=-1, random_state=seed, tree_method="hist", verbosity=0)
    if name == "svr": return SubsampledSVR(seed=seed)
    if name == "multimodal_ensemble": return FusionEnsemble(seed, fast)
    raise ValueError(name)
