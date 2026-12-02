"""Builds a SYNTHETIC fixture project in a temp dir (tests only), runs the real pipeline on it, then serves the real API."""
import os, subprocess, sys
from pathlib import Path
import pytest

PROJ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJ / "tests")); sys.path.insert(0, str(PROJ / "src")); sys.path.insert(0, str(PROJ / "backend"))

@pytest.fixture(scope="session")
def root(tmp_path_factory):
    from fixtures import make_fixture
    r = tmp_path_factory.mktemp("drs_root"); make_fixture(r)
    env = dict(os.environ, DRS_ROOT=str(r), PYTHONPATH=str(PROJ / "src"))
    for script in ("13_select_lincs_signatures.py", "14_extract_level5_expression.py"):   # the same scripts the user runs
        p = subprocess.run([sys.executable, str(PROJ / "src" / script)], env=env, capture_output=True, text=True, cwd=r)
        assert p.returncode == 0, f"{script} failed:\n{p.stdout[-1500:]}\n{p.stderr[-1500:]}"
    for cmd in (["signatures"], ["chemistry"], ["dataset"],
                ["benchmark", "--fast", "--folds", "2", "--splits", "pair_group,cell_blind", "--models", "lasso,xgb", "--ablation", "structure,ds,drs,ds_drs,multimodal,drs_shuffled"],
                ["train", "--fast", "--models", "lasso,xgb", "--ablation", "structure,ds,drs,ds_drs,multimodal"], ["figures"]):
        p = subprocess.run([sys.executable, "-m", "drs.cli", *cmd], env=env, capture_output=True, text=True, cwd=r)
        assert p.returncode == 0, f"{cmd} failed:\n{p.stdout[-1500:]}\n{p.stderr[-1500:]}"
    return r

@pytest.fixture(scope="session")
def client(root):
    os.environ["DRS_ROOT"] = str(root); os.environ["DATABASE_URL"] = f"sqlite:///{root / 'test.db'}"
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c: yield c

@pytest.fixture(scope="session")
def ids(client):
    d = client.get("/api/datasets/drugs").json(); c = client.get("/api/datasets/cell-lines").json()
    return d[0]["key"], d[1]["key"], c[0]["key"]
