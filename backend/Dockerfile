FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 DRS_ROOT=/app
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libxrender1 libxext6 libsm6 libgomp1 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt
COPY src ./src
COPY backend ./backend
# Hosted build: ship the trimmed artefacts from deploy/ (see scripts/make_deploy_bundle.py), not the 485 MB models/.
COPY deploy/models ./models
COPY deploy/data ./data
COPY results ./results
COPY reports ./reports
RUN mkdir -p data/raw data/external
WORKDIR /app/backend
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
