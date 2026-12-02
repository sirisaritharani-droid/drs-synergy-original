"""CSV / PDF exports generated from stored results and the prediction history."""
import io, json, zipfile
from datetime import datetime
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, Image
from ..core.config import C
from . import data_service as D, model_service as M

S = getSampleStyleSheet()

def _tbl(rows, widths=None):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b1f3a")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8),
                           ("GRID", (0, 0), (-1, -1), .25, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t

def _pdf(story):
    b = io.BytesIO(); SimpleDocTemplate(b, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm).build(story); return b.getvalue()

def prediction_pdf(p: dict, ex: dict | None):
    i = p["interpretation"]; st = [Paragraph("DRS-Synergy AI - Prediction report", S["Title"]), Paragraph(datetime.now().strftime("Generated %Y-%m-%d %H:%M"), S["Normal"]), Spacer(1, 12),
        _tbl([["Field", "Value"], ["Drug A", p["drug_a_name"]], ["Drug B", p["drug_b_name"]], ["Cell line", p["cell_line"]], ["Model", p["model_label"]], ["Feature configuration", p["config_label"]],
              ["Predicted S score", f'{p["predicted"]:.2f}'], ["90% interval", "n/a" if p.get("lower") is None else f'{p["lower"]:.2f} to {p["upper"]:.2f}'],
              ["Interpretation", i["summary"]], ["Threshold", f'S >= {i["threshold"]} (reference paper convention)'],
              ["Observed S in dataset", "not in dataset" if not p.get("observed") else f'{p["observed"]["synergy"]:.2f} (model saw this record in training)']], [5 * cm, 11 * cm]), Spacer(1, 12)]
    cv = (p.get("cv") or {}).get("pair_group")
    if cv: st += [Paragraph("Model performance (pair-held-out cross-validation)", S["Heading3"]), Paragraph(f'RMSE {cv["RMSE"]:.2f}, MAE {cv["MAE"]:.2f}, R2 {cv["R2"]:.2f}, Pearson {cv["Pearson"]:.2f}, Spearman {cv["Spearman"]:.2f}', S["Normal"])]
    if ex and ex.get("available"):
        st += [Paragraph("Top feature contributions", S["Heading3"]), _tbl([["Block", "Feature", "Contribution"]] + [[r["block"], r["feature"], f'{r["contribution"]:+.3f}'] for r in ex["all_aggregated"][:15]], [4 * cm, 8 * cm, 4 * cm]),
               Spacer(1, 6), Paragraph(ex["warning"], S["Italic"])]
    st += [Spacer(1, 12), Paragraph(i["disclaimer"], S["Italic"]), Paragraph(i["threshold_source"], S["Italic"])]
    return _pdf(st)

def research_pdf():
    st = [Paragraph("DRS-Synergy AI - Research summary report", S["Title"]), Paragraph(datetime.now().strftime("Generated %Y-%m-%d %H:%M from stored pipeline artifacts"), S["Normal"]), Spacer(1, 10)]
    ip = C.F_INTEG
    if ip.exists():
        d = json.loads(ip.read_text()); st += [Paragraph("Dataset integration", S["Heading2"]), _tbl([["Item", "Value"]] + [[k.replace("_", " "), str(v)] for k, v in d.items() if not isinstance(v, list)], [9 * cm, 7 * cm])]
    else: st.append(Paragraph("Dataset integration statistics are not available yet (pipeline not run).", S["Normal"]))
    mt = M.metrics_table()
    if mt:
        rows = [["Split", "Config", "Model", "RMSE", "MAE", "R2", "Pearson", "Spearman"]]
        for r in sorted(mt, key=lambda r: (r["split"], r["config"], r["RMSE"]))[:60]: rows.append([r["split"], r["config"], r["model_label"], *(f'{r[k]:.3f}' for k in ("RMSE", "MAE", "R2", "Pearson", "Spearman"))])
        st += [Spacer(1, 10), Paragraph("Cross-validated performance (mean over folds)", S["Heading2"]), _tbl(rows)]
    else: st.append(Paragraph("No benchmark results available yet.", S["Normal"]))
    for f in ["model_comparison_rmse.png"]:
        p = C.FIGS / f
        if p.exists(): st += [Spacer(1, 8), Image(str(p), width=14 * cm, height=7.5 * cm)]
    st += [Spacer(1, 10), Paragraph("Limitations", S["Heading2"]), Paragraph("DRS contrasts rest on few cell lines per drug (see drs_meta.csv). SHAP values are associations, not causal mechanisms. Predictions are computational and not evidence of clinical effectiveness. Hyperparameters are defaults and were not tuned.", S["Normal"])]
    return _pdf(st)

def csv_bytes(df): return df.to_csv(index=False).encode()

def datasets_summary_csv():
    return csv_bytes(pd.DataFrame(D.catalog()))

def metrics_csv(): return csv_bytes(pd.DataFrame(M.metrics_table()))

def shap_csv():
    rows = []
    for f in sorted(C.RESULTS.glob("shap_global__*.json")):
        d = json.loads(f.read_text())
        rows += [dict(model_id=f.stem.replace("shap_global__", ""), block=r["block"], feature=r["feature"], mean_abs_shap=r["mean_abs_shap"]) for r in d["top_genes"]]
    return csv_bytes(pd.DataFrame(rows))

def figures_zip():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for p in sorted(C.FIGS.glob("*.png")): z.write(p, p.name)
    return b.getvalue()

def catalog():
    shap = any(C.RESULTS.glob("shap_global__*.json"))
    return [dict(type="predictions", label="Prediction history", formats=["csv"], available=True),
            dict(type="datasets", label="Dataset summaries", formats=["csv"], available=any(v["path"].exists() for v in D.DATASETS.values())),
            dict(type="metrics", label="Model evaluation metrics", formats=["csv"], available=C.F_CV.exists()),
            dict(type="shap", label="Global SHAP importances", formats=["csv"], available=shap),
            dict(type="figures", label="Figures (PNG bundle)", formats=["zip"], available=any(C.FIGS.glob("*.png"))),
            dict(type="research", label="Research summary report", formats=["pdf"], available=True),
            dict(type="prediction", label="Single prediction report", formats=["pdf"], available=True, note="pick a prediction in the Prediction Lab or history")]
