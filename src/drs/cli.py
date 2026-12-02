"""python -m drs.cli <command>      (run from the project root with PYTHONPATH=src)

commands: signatures | chemistry | dataset | benchmark | train | figures | all | status
"""
import argparse, json, sys, traceback
from . import config as C
from .status import get_status, set_status

def main(argv=None):
    ap = argparse.ArgumentParser(prog="drs")
    ap.add_argument("command", choices=["signatures", "chemistry", "dataset", "benchmark", "train", "figures", "all", "status"])
    ap.add_argument("--models", default="lasso,elasticnet,rf,extratrees,adaboost,xgb,svr,multimodal_ensemble")
    ap.add_argument("--ablation", default="structure,ds,drs_paper,drs,ds_drs,multimodal,drs_shuffled")
    ap.add_argument("--splits", default="random,pair_group,cell_blind,drug_blind")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--fast", action="store_true", help="fewer trees (quick check, lower quality)")
    ap.add_argument("--max-rows", type=int, default=None, help="subsample pair x cell records for quick runs")
    a = ap.parse_args(argv)
    models, splits = a.models.split(","), a.splits.split(",")
    if a.command == "status":
        print(json.dumps(get_status(), indent=2)); return 0
    from . import signatures, chem, dataset, train, figures
    try:
        steps = {"signatures": lambda: signatures.run(),
                 "chemistry": lambda: chem.run(),
                 "dataset": lambda: dataset.run(),
                 "benchmark": lambda: train.benchmark(models, a.ablation.split(","), splits=splits, folds=a.folds, fast=a.fast, max_rows=a.max_rows),
                 "train": lambda: train.fit_final(models, max_rows=a.max_rows, fast=a.fast),
                 "figures": lambda: figures.make()}
        order = ["signatures", "chemistry", "dataset", "benchmark", "train", "figures"] if a.command == "all" else [a.command]
        for s in order:
            print(f"== {s}", flush=True); steps[s]()
            if s == "signatures" and a.command == "all":
                pass
    except Exception as e:
        set_status(a.command if a.command != "all" else "pipeline", "failed", f"{type(e).__name__}: {e}")
        traceback.print_exc(); return 1
    print("done"); return 0

if __name__ == "__main__":
    sys.exit(main())
