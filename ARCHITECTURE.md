# DRS-Synergy AI: Architecture

Predicts cancer drug-pair synergy (DrugComb S score) from gene expression (LINCS), drug-resistance signatures (GDSC IC50) and chemical structure (RDKit), with explainability (SHAP) and calibrated uncertainty (split-conformal).

## 1. System overview

![DRS-Synergy AI system architecture](architecture.png)

The same structure as editable Mermaid:

```mermaid
flowchart LR
  subgraph Offline["Offline pipeline (src/drs, CLI)"]
    RAW[("Raw data<br/>LINCS L5, GDSC2,<br/>DrugComb")] --> SIG[signatures.py<br/>DS + DRS]
    RAW --> CHEM[chem.py<br/>RDKit features]
    SIG --> DATASET[dataset.py<br/>integrate + pair encode]
    CHEM --> DATASET
    DATASET --> EVAL[evaluate.py<br/>4 splits + ablation]
    DATASET --> TRAIN[train.py<br/>fit + conformal calib]
    TRAIN --> EXPL[explain.py / pathways.py<br/>SHAP, enrichment]
    EVAL --> FIG[figures.py]
  end

  TRAIN --> ART[("Artefacts<br/>models/*.joblib, registry.json<br/>data/processed/*.csv<br/>results/, reports/")]
  EXPL --> ART
  EVAL --> ART
  FIG --> ART

  subgraph Backend["Backend: FastAPI (backend/app)"]
    API[api/routes.py<br/>/api/*] --> SVC["services/<br/>model · data · biology<br/>workflow · report"]
    SVC --> ART
    API --> DB[("SQLite / Postgres<br/>prediction history")]
  end

  subgraph Frontend["Frontend: React + Vite + Tailwind"]
    PAGES["pages/<br/>Landing · Dashboard · PredictionLab<br/>ModelComparison · ExplainableAI<br/>BiologicalInsights · DatasetExplorer<br/>Workflow · Reports · About"]
    PAGES --> HOOK[hooks/useApi + services/api.js]
  end

  HOOK -- "REST/JSON" --> API
```

Key idea: **training is offline, serving is read-only.** The API never trains. It loads artefacts and answers from them, and the UI shows an honest "not computed, run this command" state when one is missing.

## 2. Layers

| Layer | Path | Responsibility |
|---|---|---|
| ML pipeline | `src/drs/` | signatures (DS/DRS), chemistry, dataset integration, benchmarking, training, SHAP, pathways, figures. Driven by `python -m drs.cli <stage>`. |
| Data prep | `src/13–15_*.py` | Select and verify LINCS Level 5 signatures, optionally build DepMap cell expression (not used by the current models). |
| API | `backend/app/api/routes.py` | Thin HTTP layer with a `guard()` wrapper that turns service errors into clean responses. |
| Services | `backend/app/services/` | `model_service` (registry, metrics, OOF, SHAP, predict), `data_service` (tables, distributions), `biology_service` (genes, heatmap, enrichment), `workflow_service` (stage status), `report_service` (exports). |
| Persistence | `backend/app/database/db.py` | SQLAlchemy. Stores only prediction history. Everything else is file artefacts. |
| Schemas / config | `schemas/api.py`, `core/config.py` | Pydantic request and response models. Env-driven config (`DRS_ROOT`, `DATABASE_URL`, `CORS_ORIGINS`). |
| UI | `frontend/src` | One page per user task. Shared components: Heatmap, Molecule, DataTable, Combobox. |

## 3. Modelling architecture

```mermaid
flowchart TB
  A[Drug A] & B[Drug B] & C[Cell line] --> F
  subgraph F["Feature blocks"]
    DS[DS: mean L5 z-score]
    DRS[DRS: expr vs IC50 t-stat]
    ST[Structure: Morgan 1024 + descriptors]
    CX[Cell context: GDSC IC50 profile<br/>DepMap optional, not used]
  end
  F --> ENC["Order-invariant pair encoding<br/>[f(A)+f(B), |f(A)−f(B)|]<br/>+ cell-context vector"]
  ENC --> M1[Lasso / ElasticNet]
  ENC --> M2[XGBoost / AdaBoost]
  ENC --> M3[Fusion ensemble, local only<br/>XGB + ExtraTrees + MLP, not deployed]
  M1 & M2 & M3 --> OUT["S-score prediction<br/>+ 90% conformal interval<br/>+ SHAP attribution"]
```

- **Feature sets** (ablation): `ds`, `drs`, `ds_drs`, `structure`, `multimodal`, plus a shuffled-DRS null control.
- **Deployed models**: 4 algorithms (Lasso, ElasticNet, XGBoost, AdaBoost) × 5 feature sets (`ds`, `drs`, `ds_drs`, `structure`, `multimodal`) = 20 in `deploy/models/registry.json`. The `multimodal` feature set is the concatenation of all blocks. The fusion ensemble, RF, ExtraTrees and SVR exist in the code but are not shipped.
- **Validation**: `random`, **`pair_group` (headline)**, `cell_blind`, `drug_blind`.
- **Cell context**: a standardised vector of the top 150 GDSC IC50 columns (`cell|ic50:*`), appended to the pair features. This is what the shipped models use (`cell_source: gdsc_ic50_profile`).
- **Resistance-score interaction (inactive)**: the code in `features.py` can add `rs|sum/absdiff/prod/max` (cosine between a drug's DRS and the cell line's expression). It only switches on when `cell_source == "expression"` (DepMap file present) and the `multimodal` config is used. No shipped model has it (`resistance_score: false` in `registry.json`), so it is not part of the current pipeline.
- **Leakage guard**: DrugComb `ic50_*`, `css_*`, `ri_*` are never features.

## 4. Request flow: prediction

```mermaid
sequenceDiagram
  participant U as PredictionLab
  participant A as POST /api/predict
  participant M as model_service
  participant F as artefacts (joblib)
  participant D as DB
  U->>A: drugA, drugB, cell line, model
  A->>M: predict()
  M->>F: load featurespace + model + calibration
  M-->>A: score, interval, top features
  A->>D: save prediction
  A-->>U: result + id
  U->>A: POST /api/explain (SHAP), GET /api/reports/export
```

## 5. API surface (`/api`)

| Group | Endpoints |
|---|---|
| Health / dashboard | `/health`, `/dashboard/summary` |
| Datasets | `/datasets/summary`, `/{key}/describe`, `/{key}/distribution`, `/records`, `/drugs`, `/cell-lines`, `/{key}/download`, `/drugs/{key}/structure.svg` |
| Models | `/models`, `/models/metrics`, `/models/oof`, `/models/shap/{id}` |
| Prediction | `POST /predict`, `POST /explain`, `/predictions/history`, `/predictions/{id}`, `/walkthrough` |
| Biology | `/biology/genes`, `/recurrent`, `/heatmap`, `/compare`, `/response`, `/enrichment` |
| Workflow / reports | `/workflow/status`, `/reports/catalog`, `/reports/export`, `/figures`, `/figures/{name}` |

## 6. Deployment

```mermaid
flowchart LR
  GH[GitHub repo] -- "pages.yml" --> GP["GitHub Pages<br/>static React build"]
  GH -- "render.yaml + backend/Dockerfile" --> RN["Render (Docker, free)<br/>FastAPI + deploy/ trimmed models<br/>SQLite on ephemeral disk"]
  GP -- "HTTPS, CORS_ORIGINS" --> RN
  LOCAL["Local: docker-compose<br/>frontend :3000 (nginx) → backend :8000<br/>volumes: data, models, results, reports"]
```

| Target | Frontend | Backend | Artefacts |
|---|---|---|---|
| Production | GitHub Pages | Render Docker image | `deploy/` bundle baked in (XGB, Lasso, ElasticNet, AdaBoost only) |
| Local | nginx container | uvicorn container | mounted from host disk (full model set) |

Trade-offs of the free tier: the backend sleeps when idle, so the first request is slow. The disk is ephemeral, so prediction history can reset. Both are acceptable because nothing critical is written.

## 7. Design decisions

1. **Offline training, file-based artefacts**: reproducible, and the API stays tiny and stateless apart from history.
2. **Honest empty states**: nothing is pre-filled, and missing results point to the CLI command that makes them.
3. **Order-invariant pair encoding**: A+B and B+A give the same prediction.
4. **Conformal intervals** instead of bare point estimates.
5. **Pair-group split as the headline metric**, because random splits are optimistic.
6. **Swappable DB** via `DATABASE_URL` (SQLite → Postgres).

## 8. Known limitations

Cell-line data only (no clinical claims). DRS is weak (≤ ~9 cell lines per drug). The "multimodal" model is a fusion ensemble, not a new deep architecture. Full detail is in [METHODOLOGY.md](METHODOLOGY.md).
