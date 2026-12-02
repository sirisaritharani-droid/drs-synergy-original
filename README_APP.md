# DRS-Synergy AI: setup and demo guide

*Discovering Smarter Cancer Drug Combinations Through Explainable AI.*
Research title: **An Explainable Multimodal and Resistance-Aware Framework for Cancer Drug Synergy Prediction Using Gene Expression and Chemical Features.**
Reference: Mozaffarilegha & Gharaghani, Front. Pharmacol. 2025, doi:10.3389/fphar.2025.1614758.

> **Read this first.** This package contains the complete application, pipeline and tests. It contains **no data and no trained models**.
> The numbers you will show come from *your* real data, which you generate in Part 2. Nothing in the app is pre-filled or invented:
> where something has not been computed, the page says so and tells you the command to run.

## 0. What you need (once)
* macOS, Python 3.12 or 3.13, Node.js 20+ (`brew install node`), about 50 GB free disk for LINCS Level 5.
* The files you already have in `data/raw` and `data/processed` (LINCS sig_info/pert_info/gene_info, GDSC2 xlsx, DrugComb combinations, `common_drugs.csv`).

## 1. Install (unzip *over* your project folder, then)
```bash
cd durg-synergy-improved
source .venv/bin/activate
pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
```
The zip only adds files (`src/drs/`, `src/15_*.py`, `backend/`, `frontend/`, `tests/`, docs). Your own `README.md`, `requirements.txt`, `.gitignore`, `data/` are not touched.

## 2. Build the real data (the step that makes the results real)
```bash
# a) pick the LINCS signatures you need and check feasibility (fast; you have already run this)
python src/13_select_lincs_signatures.py

# b) download LINCS Level 5 (GSE92742, ~20 GB) and unzip it into data/raw/lincs/
cd data/raw/lincs
curl -L -O "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE92nnn/GSE92742/suppl/GSE92742_Broad_LINCS_Level5_COMPZ.MODZ_n473647x12328.gctx.gz"
gunzip GSE92742_Broad_LINCS_Level5_COMPZ.MODZ_n473647x12328.gctx.gz
cd ../../..

# c) extract and VERIFY the Level 5 expression for the selected signatures
python src/14_extract_level5_expression.py
```
Step c checks that the file really is Level 5 (columns are `sig_id`, all 978 landmark genes, no NaN, all requested signatures found).
**If any check fails it writes nothing and tells you why.** A handful of matched signatures is *not* treated as success.

Recommended: baseline cell-line expression (otherwise the models use a GDSC IC50 profile as cell context, which the app labels honestly):
```bash
# download the two DepMap files named in data/external/README.md into data/external/, then
python src/15_make_cell_expression_from_depmap.py
```

## 3. Run the pipeline
```bash
export PYTHONPATH=src
python -m drs.cli signatures      # DS and DRS
python -m drs.cli chemistry       # RDKit features
python -m drs.cli dataset         # integrate DrugComb + features  (prints how many records survive)
python -m drs.cli benchmark --fast --folds 3 --models lasso,xgb,multimodal_ensemble   # quick first run
python -m drs.cli train --fast --models lasso,xgb,multimodal_ensemble
python -m drs.cli figures
# when happy, run the full thing (slower, all 8 algorithms, 5 folds):
#   python -m drs.cli all
python -m drs.cli status
```
Check `reports/lincs_extraction_verification.json` and the Dataset Explorer integration panel before trusting any number.

## 4. Start the application
Terminal 1 (backend, http://127.0.0.1:8000, API docs at /docs):
```bash
cd backend && uvicorn app.main:app --reload
```
Terminal 2 (frontend, http://localhost:5173):
```bash
cd frontend && npm run dev
```
Or with Docker: `docker compose up --build` then open http://localhost:3000 (not tested in the build environment).

## 5. Demonstration script (about 6 minutes)
1. **Landing**: title, tagline, what the system does; click *Get Started*.
2. **Dashboard**: live counts, best cross-validated model, pipeline status.
3. **Dataset Explorer**: DrugComb, GDSC, LINCS, DS, DRS; filters; the integration panel and the LINCS verification badge.
4. **Prediction Lab**: click **Sample walkthrough** (loads a real held-out record), then try your own pair. Point out the interval, the threshold note, the "this combination is in the training data" warning and the SHAP bars.
5. **Explainable AI**: global SHAP, block importance (chemistry vs DS vs DRS vs cell context), explain a stored prediction.
6. **Model Comparison**: use *Pair-held-out*; show the ablation including the **shuffled-DRS control**, and the "external validation: not evaluated" panel.
7. **Biological Insights**, **Research Workflow**, **Reports** (download a prediction PDF), **About** (limitations).

Edit your names, supervisor and institution in `frontend/src/config/team.js` before the demo.

## 6. Tests
```bash
cd backend && python -m pytest -q          # builds a SYNTHETIC fixture project, runs the real pipeline and tests every endpoint (~2 min)
cd frontend && npx vitest run && npm run build
```
Synthetic fixtures exist only inside the tests; they are never written to `data/`.

## 7. Deploy (optional)
Backend: `render.yaml` (Docker). Frontend: Vercel (`frontend/vercel.json`), set `VITE_API_URL` to `https://<backend>/api`. The API needs the trained models and results on disk, so for a hosted demo copy `models/` and `results/` or use a persistent disk. For the viva, running locally is the safest option.

## 8. Troubleshooting
* *"Cannot reach the backend"* in the app: start the backend (step 4) or check port 8000.
* *"Data not available yet"*: the page names the missing step; run it.
* `pip install shap` or `rdkit` fails: use Python 3.12 (`brew install python@3.12`) and recreate `.venv`.
* Benchmark too slow: add `--max-rows 20000 --fast` for a rehearsal.

See `METHODOLOGY.md` for exactly what is computed, the limitations, and the claims you should not make.
