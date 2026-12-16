# Project rules for AI coding agents (MediFlow AI)

Read docs/BLUEPRINT_V2.md, docs/TECH_STACK.md, docs/BUILD_PLAN.md before any work. They are the source of truth.
Before any frontend or UI work, also read docs/DESIGN.md and follow it strictly.

Engineering rules
- Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic, PostgreSQL, Redis, Celery. Frontend: Next.js + TypeScript only for UI.
- Monorepo layout from TECH_STACK.md section 2. Do not invent a different structure.
- Domain code never imports an AI provider SDK; only packages/backend/mediflow/platform/llm/* adapters do.
- Model IDs, regions, thresholds live ONLY in settings/environment. Never hard-code them. If a model returns 404, log the full error and surface it; do not silently fall back.
- AI output is always structured JSON validated with Pydantic, with one repair retry. Do NOT use native function calling. Use the JSON action protocol.
- Every endpoint: authenticated, role-checked, tenant-scoped (org_id from the token only), validated, audited when it touches PHI.
- Never log PHI. Never put secrets in code or git. Use .env (gitignored) and .env.example.
- Every feature ships with tests (pytest / Vitest / Playwright) and updates docs. Run lint, type-check and tests before finishing.
- Small commits with clear messages on a feature branch; never commit to main directly; never force-push.
- Never run a production build (next build) while the dev server runs; stop it first.
- Use synthetic data only. No real PHI.
- If something is ambiguous or risky, stop and ask. If a step needs something I (the owner) must do, say so in plain language with exact click-by-click steps.

Working style
- I am non-technical. Explain results in plain language. Keep the app runnable after every step.
- At the end of each task: summarize what changed, how to run/verify it, test results, and known limitations.
