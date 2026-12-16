FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY pyproject.toml uv.lock* ./
COPY packages/backend/pyproject.toml packages/backend/pyproject.toml
COPY apps/api/pyproject.toml apps/api/pyproject.toml
COPY apps/worker/pyproject.toml apps/worker/pyproject.toml

RUN uv sync --no-dev --package mediflow-worker

COPY packages/backend packages/backend
COPY apps/worker apps/worker

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app/packages/backend:/app/apps/worker"

CMD ["celery", "-A", "mediflow_worker.celery_app", "worker", "--loglevel=info"]
