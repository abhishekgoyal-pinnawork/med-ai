# MediFlow AI

**MediFlow AI** is a multi-tenant SaaS platform for US healthcare practices and health systems (expanding later to Canada, Australia, and New Zealand). It provides five AI agents—**Receptionist**, **Medical Scribe**, **Medical Coding**, **Prior Authorization**, and **Revenue Cycle**—coordinated by a shared event-driven platform with human-in-the-loop review, strict tenant isolation, and full auditability.

> **Status:** Repository initialized (pre-M0). Application code has not been created yet.

## Architecture Overview

- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2 (async), Alembic, PostgreSQL 16 (Row-Level Security + pgvector), Redis, Celery
- **Frontend:** Next.js (App Router) + React + TypeScript, Tailwind CSS, shadcn/ui
- **AI Layer:** Provider-agnostic LLM gateway (Gemini, Anthropic, Bedrock, OpenAI) using structured JSON output and region-aware routing

## Documentation Index (`/docs`)

| Document | Purpose |
|---|---|
| [docs/BLUEPRINT_V2.md](docs/BLUEPRINT_V2.md) | **What we are building:** product vision, user roles, safety & AI governance rules, specifications for all five agents, data model, UI/UX requirements, US country pack, and quality gates. |
| [docs/TECH_STACK.md](docs/TECH_STACK.md) | **How we build it:** modular monolith architecture, monorepo layout, database & RLS design, LLM gateway rules, frontend stack, security/compliance, and target market requirements (US, CA, AU, NZ). |
| [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md) | **When we build it:** milestone roadmap (M0–M10), owner account/vendor checklist, evaluation plan, and risk register. |
| [docs/DESIGN.md](docs/DESIGN.md) | **How it looks and feels:** binding UI/UX design direction, colour/typography/spacing tokens, component rules, copy tone, and anti-slop review checklist. |
| [docs/PROMPTS.md](docs/PROMPTS.md) | **Step-by-step build prompts:** sequential instructions for executing each milestone. |
