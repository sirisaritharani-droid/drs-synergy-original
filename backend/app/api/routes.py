import json
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import FileResponse
from sqlalchemy import select, func
from sqlalchemy.orm import Session
import pandas as pd
from ..core.config import C, APP_NAME, APP_VERSION
from ..database.db import Prediction, get_db
from ..schemas.api import PredictRequest, ExplainRequest
from ..services import data_service as D, model_service as M, report_service as R, workflow_service as W, biology_service as B
from drs.status import get_status

r = APIRouter(prefix="/api")

def guard(fn, *a, **k):
    try: return fn(*a, **k)
    except D.NotAvailable as e: raise HTTPException(409, dict(code="data_not_available", message=str(e)))
    except M.Unsupported as e: raise HTTPException(422, dict(code="unsupported_input", message=str(e)))
    except KeyError as e: raise HTTPException(404, dict(code="not_found", message=f"Unknown {e}"))

@r.get("/health")
def health(db: Session = Depends(get_db)):
    reg = M.registry()
    return dict(status="ok", app=APP_NAME, version=APP_VERSION, models_trained=len(reg), database="ok" if db.execute(select(func.count(Prediction.id))) is not None else "error",
                datasets_available=sum(d["available"] for d in D.catalog()))

@r.get("/dashboard/summary")
def dashboard(db: Session = Depends(get_db)):
    reg = M.registry(); integ = json.loads(C.F_INTEG.read_text()) if C.F_INTEG.exists() else None
    out = dict(pipeline=get_status(), integration=integ, n_models=len(reg), setup_needed=[])
    if integ is None: out["setup_needed"].append("Dataset integration has not been run (python -m drs.cli all).")
    if not reg: out["setup_needed"].append("No trained models found.")
    out["cards"] = dict(drugs=integ and integ["drugs_used_in_models"], cell_lines=integ and integ["cells_used"], combination_records=integ and integ["rows_used"],
                        expression_profiles=integ and integ.get("drugs_with_DS") and int(pd.read_csv(C.F_L5_EXPR, usecols=["sig_id"]).shape[0]) if C.F_L5_EXPR.exists() else None, models=len(reg))
    best = None
    for m in reg.values():
        c = m["cv"].get("pair_group")
        if c and (best is None or c["RMSE"] < best["rmse"]): best = dict(model_id=m["id"], label=f'{m["model_label"]} / {m["config_label"]}', rmse=c["RMSE"], r2=c["R2"], pearson=c["Pearson"], split="pair_group")
    out["latest_performance"] = best
    try:
        p = pd.read_csv(C.F_PAIRS)
        out["charts"] = dict(drug_records=[dict(name=k, count=int(v)) for k, v in pd.concat([p.drug_a, p.drug_b]).value_counts().head(15).items()],
                             cell_records=[dict(name=k, count=int(v)) for k, v in p.cell.value_counts().head(15).items()])
    except FileNotFoundError: out["charts"] = None
    t = C.RESULTS / "target_distribution.json"; out["synergy_distribution"] = json.loads(t.read_text()) if t.exists() else None
    rows = [dict(model=m["model_label"], config=m["config_label"], rmse=(m["cv"].get("pair_group") or {}).get("RMSE")) for m in reg.values() if m["cv"].get("pair_group")]
    out["model_performance"] = rows
    if reg:
        fs_id = next((m["featurespace"] for m in reg.values() if m["config"] == "multimodal"), None)
        if fs_id:
            _, _, fs = M.load(next(i for i, m in reg.items() if m["config"] == "multimodal")); cats = {}
            from drs.explain import parse
            for n in fs.names: b = parse(n)[0]; cats[b] = cats.get(b, 0) + 1
            out["feature_categories"] = [dict(name=k, count=v) for k, v in cats.items()]
    out["recent_predictions"] = [x.to_dict() for x in db.scalars(select(Prediction).order_by(Prediction.id.desc()).limit(5))]
    return out

# ---------------- datasets ----------------
@r.get("/datasets/summary")
def ds_summary():
    integ = json.loads(C.F_INTEG.read_text()) if C.F_INTEG.exists() else None
    ver = C.REPORTS / "lincs_extraction_verification.json"
    return dict(datasets=D.catalog(), integration=integ, lincs_verification=json.loads(ver.read_text()) if ver.exists() else None)

@r.get("/datasets/{key}/describe")
def ds_describe(key: str): return guard(D.describe, key)

@r.get("/datasets/{key}/distribution")
def ds_dist(key: str, column: str, bins: int = 30): return guard(D.distribution, key, column, bins)

@r.get("/datasets/drugs")
def drugs(): return guard(D.drug_table)

@r.get("/datasets/cell-lines")
def cells(): return guard(D.cell_table)

@r.get("/datasets/records")
def records(dataset: str, page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=200), search: str | None = None, drug: str | None = None,
            cell: str | None = None, sort: str | None = None, desc: bool = False):
    return guard(D.records, dataset, page, page_size, search, drug, cell, sort, desc)

@r.get("/datasets/{key}/download")
def ds_download(key: str):
    if key not in D.DATASETS: raise HTTPException(404, "unknown dataset")
    p = D.DATASETS[key]["path"]
    if not p.exists(): raise HTTPException(409, dict(code="data_not_available", message=f"{p.name} has not been generated yet."))
    return FileResponse(p, filename=p.name, media_type="text/csv")

@r.get("/drugs/{key}/structure.svg")
def structure(key: str):
    from rdkit import Chem
    from rdkit.Chem.Draw import rdMolDraw2D
    chem = pd.read_csv(C.F_CHEM, index_col=0) if C.F_CHEM.exists() else None
    if chem is None or key not in chem.index: raise HTTPException(404, "no structure for this drug")
    m = Chem.MolFromSmiles(chem.loc[key, "smiles"]); d = rdMolDraw2D.MolDraw2DSVG(320, 220); d.drawOptions().clearBackground = False
    rdMolDraw2D.PrepareAndDrawMolecule(d, m); d.FinishDrawing(); return Response(d.GetDrawingText(), media_type="image/svg+xml")

# ---------------- models ----------------
@r.get("/models")
def models(): reg = M.registry(); return dict(models=list(reg.values()), availability=M.availability())

@r.get("/models/metrics")
def metrics(split: str | None = None, config: str | None = None, model: str | None = None):
    t = M.metrics_table()
    t = [x for x in t if (not split or x["split"] == split) and (not config or x["config"] == config) and (not model or x["model"] == model)]
    return dict(available=bool(t), rows=t, external_validation=dict(available=(C.RESULTS / "external_validation.csv").exists(),
                reason=None if (C.RESULTS / "external_validation.csv").exists() else "No independent external dataset (e.g. ALMANAC, O'Neil) has been evaluated. Place results/external_validation.csv to display them."))

@r.get("/models/oof")
def oof(config: str, model: str): return dict(points=M.oof(config, model))

@r.get("/models/shap/{model_id}")
def shap_global(model_id: str): return guard(M.global_shap, model_id)

# ---------------- predict / explain ----------------
@r.post("/predict")
def predict(req: PredictRequest, db: Session = Depends(get_db)):
    res = guard(M.predict, req.drug_a, req.drug_b, req.cell_line, f"{req.config}__{req.model}")
    if req.explain: res["explanation"] = guard(M.explain, req.drug_a, req.drug_b, req.cell_line, res["model_id"])
    row = Prediction(drug_a=req.drug_a, drug_b=req.drug_b, cell_line=req.cell_line, model_id=res["model_id"], config=res["config"], model=res["model"], predicted=res["predicted"],
                     lower=res["lower"], upper=res["upper"], observed=(res["observed"] or {}).get("synergy"), in_training_data=res["in_training_data"])
    db.add(row); db.flush(); res["id"] = row.id; row.payload = json.dumps(res, default=float); db.commit()
    return res

@r.post("/explain")
def explain(req: ExplainRequest, db: Session = Depends(get_db)):
    if req.prediction_id is not None:
        p = db.get(Prediction, req.prediction_id)
        if not p: raise HTTPException(404, "prediction not found")
        a, b, c, mid = p.drug_a, p.drug_b, p.cell_line, p.model_id
    else:
        if not all([req.drug_a, req.drug_b, req.cell_line, req.config, req.model]): raise HTTPException(422, "give prediction_id or drug_a, drug_b, cell_line, config, model")
        a, b, c, mid = req.drug_a, req.drug_b, req.cell_line, f"{req.config}__{req.model}"
    return guard(M.explain, a, b, c, mid, req.top)

@r.get("/predictions/history")
def history(limit: int = Query(50, ge=1, le=500), db: Session = Depends(get_db)):
    rows = db.scalars(select(Prediction).order_by(Prediction.id.desc()).limit(limit)).all()
    return dict(total=db.scalar(select(func.count(Prediction.id))), items=[x.to_dict() for x in rows])

@r.get("/predictions/{pid}")
def prediction(pid: int, db: Session = Depends(get_db)):
    p = db.get(Prediction, pid)
    if not p: raise HTTPException(404, "prediction not found")
    return p.to_dict()

@r.get("/walkthrough")
def walkthrough():
    """A REAL held-out example, chosen by a fixed neutral rule: the record with the highest observed S among out-of-fold predictions of the best multimodal model."""
    if not C.F_OOF.exists() or not M.registry(): return dict(available=False, reason="Needs the benchmark and trained models (run the pipeline).")
    o = pd.read_csv(C.F_OOF); reg = M.registry()
    cand = [i for i, m in reg.items() if m["config"] == "multimodal" and (m["cv"].get("pair_group"))]
    if not cand: return dict(available=False, reason="No multimodal model with cross-validation results.")
    best = min(cand, key=lambda i: reg[i]["cv"]["pair_group"]["RMSE"]); m = reg[best]
    g = o[(o.config == m["config"]) & (o.model == m["model"])]
    if g.empty: return dict(available=False, reason="No out-of-fold predictions stored for the best model.")
    row = g.sort_values("actual", ascending=False).iloc[0]
    return dict(available=True, model_id=best, drug_a=row.drug_a, drug_b=row.drug_b, cell_line=row.cell, observed=float(row.actual), heldout_prediction=float(row.predicted),
                rule="Highest observed S among the stored out-of-fold records of the lowest-RMSE multimodal model. It is shown whether or not the model predicted it well.", config=m["config"], model=m["model"])

# ---------------- biology ----------------
@r.get("/biology/genes")
def genes(drug: str, kind: str = "drs", n: int = 20): return guard(B.top_genes, drug, kind, n)
@r.get("/biology/recurrent")
def recurrent(): return guard(B.recurrent_genes)
@r.get("/biology/heatmap")
def heat(drugs: str, kind: str = "drs", n_genes: int = 25): return guard(B.heatmap, [d for d in drugs.split(",") if d], kind, n_genes)
@r.get("/biology/compare")
def compare(drug: str): return guard(B.compare, drug)
@r.get("/biology/response")
def response(drug: str): return guard(B.response, drug)
@r.get("/biology/enrichment")
def enrichment(drug: str, kind: str = "drs"): return guard(B.enrichment, drug, kind)

# ---------------- workflow / reports ----------------
@r.get("/workflow/status")
def workflow(): return dict(stages=W.stages(), pipeline=get_status())

@r.get("/reports/catalog")
def report_catalog(): return R.catalog()

@r.get("/reports/export")
def export(type: str, prediction_id: int | None = None, db: Session = Depends(get_db)):
    if type == "predictions":
        rows = [x.to_dict() for x in db.scalars(select(Prediction).order_by(Prediction.id))]
        df = pd.DataFrame([dict(id=x["id"], created_at=x["created_at"], drug_a=x["drug_a_name"], drug_b=x["drug_b_name"], cell_line=x["cell_line"], model=x["model_label"], config=x["config_label"],
                                predicted=x["predicted"], lower=x["lower"], upper=x["upper"], observed=(x.get("observed") or {}).get("synergy"), in_training_data=x["in_training_data"]) for x in rows])
        if df.empty: raise HTTPException(409, dict(code="data_not_available", message="No predictions have been made yet."))
        return Response(R.csv_bytes(df), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=predictions.csv"})
    if type == "prediction":
        p = db.get(Prediction, prediction_id) if prediction_id else None
        if not p: raise HTTPException(404, "prediction not found")
        d = p.to_dict(); ex = d.get("explanation") or guard(M.explain, p.drug_a, p.drug_b, p.cell_line, p.model_id)
        return Response(R.prediction_pdf(d, ex), media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=prediction_{p.id}.pdf"})
    maker = dict(datasets=(R.datasets_summary_csv, "text/csv", "dataset_summary.csv"), metrics=(R.metrics_csv, "text/csv", "model_metrics.csv"), shap=(R.shap_csv, "text/csv", "shap_importances.csv"),
                 figures=(R.figures_zip, "application/zip", "figures.zip"), research=(R.research_pdf, "application/pdf", "research_summary.pdf")).get(type)
    if not maker: raise HTTPException(404, "unknown report type")
    data = maker[0]()
    if type in ("metrics", "shap", "figures") and not data: raise HTTPException(409, dict(code="data_not_available", message="Nothing to export yet."))
    if type == "figures" and len(data) < 30: raise HTTPException(409, dict(code="data_not_available", message="No figures have been generated yet (python -m drs.cli figures)."))
    return Response(data, media_type=maker[1], headers={"Content-Disposition": f"attachment; filename={maker[2]}"})

@r.get("/figures/{name}")
def figure(name: str):
    p = C.FIGS / name
    if not p.exists() or p.suffix != ".png" or p.parent != C.FIGS: raise HTTPException(404, "figure not found")
    return FileResponse(p)

@r.get("/figures")
def figures(): return [p.name for p in sorted(C.FIGS.glob("*.png"))]
