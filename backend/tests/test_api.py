import pytest

def test_health(client):
    j = client.get("/api/health").json(); assert j["status"] == "ok" and j["models_trained"] >= 5 and j["database"] == "ok"

def test_dashboard(client):
    j = client.get("/api/dashboard/summary").json()
    assert j["cards"]["drugs"] == 24 and j["cards"]["models"] >= 5 and j["latest_performance"]["rmse"] > 0 and j["charts"]["drug_records"]

def test_datasets(client):
    s = client.get("/api/datasets/summary").json(); assert any(d["key"] == "drugcomb" and d["available"] for d in s["datasets"]) and s["integration"]["rows_used"] > 0
    r = client.get("/api/datasets/records", params=dict(dataset="drugcomb", page_size=5, sort="S", desc=True)).json()
    assert len(r["rows"]) == 5 and r["rows"][0]["S"] >= r["rows"][1]["S"]
    assert client.get("/api/datasets/records", params=dict(dataset="drugcomb", search="zzzz-no-match")).json()["total"] == 0
    assert client.get("/api/datasets/drugcomb/describe").json()["rows"] > 0
    assert client.get("/api/datasets/drugcomb/distribution", params=dict(column="S")).json()["kind"] == "numeric"
    assert client.get("/api/datasets/drugcomb/download").status_code == 200
    assert client.get("/api/datasets/nope/download").status_code == 404

def test_models_metrics(client):
    m = client.get("/api/models").json(); assert m["availability"] and any(x["cv"] for x in m["models"])   # models without benchmark folds simply have no CV numbers (shown as n/a)
    t = client.get("/api/models/metrics", params=dict(split="pair_group")).json(); assert t["available"] and all(r["split"] == "pair_group" for r in t["rows"])
    assert t["external_validation"]["available"] is False   # no external data in fixture: must be an honest empty state
    assert {"drs_shuffled"} <= {r["config"] for r in t["rows"]}

def test_predict_and_history(client, ids):
    a, b, c = ids
    r = client.post("/api/predict", json=dict(drug_a=a, drug_b=b, cell_line=c, config="multimodal", model="xgb"))
    assert r.status_code == 200; j = r.json()
    assert j["lower"] < j["predicted"] < j["upper"] and j["interpretation"]["threshold"] == 10.0 and j["explanation"]["available"] and "disclaimer" in j["interpretation"]
    r2 = client.post("/api/predict", json=dict(drug_a=b, drug_b=a, cell_line=c, config="multimodal", model="xgb")).json()
    assert abs(r2["predicted"] - j["predicted"]) < 1e-6          # order invariance
    h = client.get("/api/predictions/history").json(); assert h["total"] >= 2 and h["items"][0]["id"] == r2["id"]
    e = client.post("/api/explain", json=dict(prediction_id=j["id"])).json(); assert e["available"] and e["top_features"]

def test_predict_errors(client, ids):
    a, b, c = ids
    for body, code in [(dict(drug_a=a, drug_b=a, cell_line=c), 422), (dict(drug_a=a, drug_b=b, cell_line="NOPE"), 422), (dict(drug_a="nodrug", drug_b=b, cell_line=c), 422),
                       (dict(drug_a=a, drug_b=b, cell_line=c, model="svr"), 422), (dict(drug_a=a), 422)]:
        r = client.post("/api/predict", json=body); assert r.status_code == code, body
    assert "message" in client.post("/api/predict", json=dict(drug_a=a, drug_b=a, cell_line=c)).json()["detail"]

def test_explain_unsupported_model(client, ids):
    a, b, c = ids
    r = client.post("/api/explain", json=dict(drug_a=a, drug_b=b, cell_line=c, config="multimodal", model="nope")); assert r.status_code == 422
    assert client.post("/api/explain", json=dict(prediction_id=999999)).status_code == 404

def test_walkthrough(client):
    w = client.get("/api/walkthrough").json(); assert w["available"] and w["observed"] is not None
    p = client.post("/api/predict", json=dict(drug_a=w["drug_a"], drug_b=w["drug_b"], cell_line=w["cell_line"], config=w["config"], model=w["model"])).json()
    assert p["in_training_data"] and abs(p["observed"]["synergy"] - w["observed"]) < 1e-3

def test_biology(client, ids):
    a, b, _ = ids
    assert client.get("/api/biology/genes", params=dict(drug=a)).json()["up"]
    assert -1 <= client.get("/api/biology/compare", params=dict(drug=a)).json()["spearman"] <= 1
    assert client.get("/api/biology/response", params=dict(drug=a)).json()["hist"]
    h = client.get("/api/biology/heatmap", params=dict(drugs=f"{a},{b}")).json(); assert len(h["values"]) == 2
    assert client.get("/api/biology/enrichment", params=dict(drug=a)).json()["available"] is False   # no GMT supplied -> honest empty state
    assert client.get("/api/biology/recurrent").json()["genes"]
    assert client.get("/api/biology/genes", params=dict(drug="nodrug")).status_code == 409

def test_structure(client, ids):
    r = client.get(f"/api/drugs/{ids[0]}/structure.svg"); assert r.status_code == 200 and b"<svg" in r.content
    assert client.get("/api/drugs/nodrug/structure.svg").status_code == 404

def test_workflow(client):
    s = client.get("/api/workflow/status").json()["stages"]; assert len(s) == 14 and {x["state"] for x in s} <= {"done", "pending", "running", "blocked", "failed"}

def test_reports(client, ids):
    a, b, c = ids
    pid = client.post("/api/predict", json=dict(drug_a=a, drug_b=b, cell_line=c, config="ds", model="xgb")).json()["id"]
    for t, magic in [("predictions", b"id"), ("datasets", b"key,label"), ("metrics", b"RMSE"), ("shap", b""), ("figures", b"PK"), ("research", b"%PDF")]:
        r = client.get("/api/reports/export", params=dict(type=t)); assert r.status_code == 200 and r.content.startswith(magic) or magic in r.content[:400], t
    r = client.get("/api/reports/export", params=dict(type="prediction", prediction_id=pid)); assert r.content.startswith(b"%PDF")
    assert client.get("/api/reports/export", params=dict(type="prediction", prediction_id=999999)).status_code == 404
    assert client.get("/api/reports/export", params=dict(type="bogus")).status_code == 404
    assert client.get("/api/reports/catalog").json()

def test_figures_path_safety(client):
    assert client.get("/api/figures/..%2Fcv_metrics.csv").status_code in (404, 422)
    assert client.get("/api/figures/nope.png").status_code == 404
