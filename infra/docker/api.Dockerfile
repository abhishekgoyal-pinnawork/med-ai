FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY pyproject.toml uv.lock* ./
COPY packages/backend/pyproject.toml packages/backend/pyproject.toml
COPY apps/api/pyproject.toml apps/api/pyproject.toml
COPY apps/worker/pyproject.toml apps/worker/pyproject.toml

RUN uv sync --no-dev --package mediflow-api

COPY packages/backend packages/backend
COPY apps/api apps/api

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app/packages/backend:/app/apps/api"

EXPOSE 8000

CMD ["uvicorn", "mediflow_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "/app/apps/api", "--reload-dir", "/app/packages/backend"]
