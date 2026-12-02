"""Pipeline stage status, written by every stage and read by the web app (never invented)."""
import json, time
from . import config as C

def _load():
    return json.loads(C.F_STATUS.read_text()) if C.F_STATUS.exists() else {}

def set_status(stage: str, state: str, detail: str = "", **info):
    d = _load()
    d[stage] = dict(state=state, detail=detail, updated=time.strftime("%Y-%m-%d %H:%M:%S"), **info)
    C.F_STATUS.write_text(json.dumps(d, indent=2, default=str))

def get_status():
    return _load()
