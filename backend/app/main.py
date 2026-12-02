from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .core.config import CORS_ORIGINS, APP_NAME, APP_VERSION
from .database.db import init_db
from .api.routes import r

@asynccontextmanager
async def lifespan(app):
    init_db(); yield

app = FastAPI(title=f"{APP_NAME} API", version=APP_VERSION, lifespan=lifespan,
              description="Resistance-aware cancer drug synergy prediction. All scientific outputs come from trained artifacts produced by the `drs` pipeline; endpoints return clear errors when data or models are missing.")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
app.include_router(r)
