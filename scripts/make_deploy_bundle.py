"""Build deploy/ : the small subset of trained artefacts that the hosted (Render) backend needs.

Run from the project root after the pipeline:   python scripts/make_deploy_bundle.py
Drops the large tree models (random forest, extra trees, SVR, the fusion ensemble) so the bundle is ~15 MB
instead of ~485 MB and fits a small free instance. Benchmark results for ALL models stay in results/ and are
still shown on the Model Comparison page; only the live Prediction Lab list is shorter.
"""
import json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deploy"
KEEP_MODELS = {"lasso", "elasticnet", "xgb", "adaboost"}
KEEP_DATA = ["common_drugs.csv", "drs_median_signatures.csv", "drs_meta.csv", "drs_signatures.csv", "drug_chem_features.csv",
             "ds_signatures.csv", "gdsc2_ic50_long.csv", "integration_stats.json", "lincs_selected_signatures.csv", "synergy_pairs.csv"]

if OUT.exists(): shutil.rmtree(OUT)
(OUT / "models").mkdir(parents=True); (OUT / "data/processed").mkdir(parents=True)

reg = json.loads((ROOT / "models/registry.json").read_text())
kept = {k: v for k, v in reg.items() if v["model"] in KEEP_MODELS}
need = {v["file"] for v in kept.values()} | {v["featurespace"] for v in kept.values()}
for f in sorted(need): shutil.copy2(ROOT / "models" / f, OUT / "models" / f)
(OUT / "models/registry.json").write_text(json.dumps(kept, indent=1))
for f in KEEP_DATA: shutil.copy2(ROOT / "data/processed" / f, OUT / "data/processed" / f)

mb = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) / 1e6
print(f"kept {len(kept)}/{len(reg)} models, {len(need)} model files; deploy/ = {mb:.1f} MB")
