import os, sys
from pathlib import Path

ROOT = Path(os.environ.get("DRS_ROOT", Path(__file__).resolve().parents[3])).resolve()
SRC = Path(__file__).resolve().parents[3] / "src"   # pipeline code always lives beside the backend; DRS_ROOT only moves the data
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))          # lets the API import the same `drs` package used for training
os.environ.setdefault("DRS_ROOT", str(ROOT))

from drs import config as C  # noqa: E402  (paths shared with the pipeline)

DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{ROOT / 'data' / 'app.db'}")   # postgresql+psycopg://... also works
CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000").split(",") if o.strip()]
APP_NAME, APP_VERSION = "DRS-Synergy AI", "1.0.0"
