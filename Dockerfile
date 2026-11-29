# SOC Arena API — long-lived FastAPI (SSE + in-memory ops). Prefer Render Blueprint; Docker optional.
# Build from repo root:
#   docker build -t soc-arena-api .
#   docker run -p 8000:8000 -e SOC_AUTO_START_SIMULATION=0 soc-arena-api

FROM python:3.12.8-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends bash \
  && rm -rf /var/lib/apt/lists/*

COPY Backend/backend/requirements.txt /tmp/backend-requirements.txt
COPY SOC-ARENA-feature-prathiksha-simulation/simulation/requirements.txt /tmp/pratiksha-requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
  && pip install --no-cache-dir -r /tmp/backend-requirements.txt \
  && pip install --no-cache-dir -r /tmp/pratiksha-requirements.txt

COPY . /app

RUN python Backend/backend/scripts/integrate_team_packages.py \
  && test -f Backend/backend/output/SOC-IDS-001/events.jsonl \
  && test -f Backend/backend/scenarios/SOC-IDS-001/questions.json

ENV SOC_STORY_ROOT=/app/Backend/backend
ENV SOC_SIMULATION_ROOT=/app/SOC-ARENA-feature-prathiksha-simulation/simulation
ENV SOC_DEFAULT_SCENARIO_ID=SOC-IDS-001
ENV SOC_AUTO_START_SIMULATION=0
ENV PYTHONPATH=/app/Backend/backend:/app/SOC-ARENA-feature-prathiksha-simulation/simulation/src
ENV PORT=8000

WORKDIR /app/Backend/backend
EXPOSE 8000

CMD ["bash", "-lc", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
