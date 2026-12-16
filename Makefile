.PHONY: up down logs ps lint format typecheck test migrate

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

ps:
	docker compose ps

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy packages/backend/mediflow/platform packages/backend/mediflow/modules apps/api apps/worker

test:
	uv run pytest

migrate:
	uv run alembic -c packages/backend/alembic.ini upgrade head
