# ANTIGRAVITY PROMPTS (US-first build)

## 0. Hinglish guide for the owner (read this first)

### Aapka setup (Windows, ek baar)
1. **Antigravity mein folder kholna:** pehle `C:\mediflow` naam ka khaali folder banao (Desktop/Documents ke andar nahi). Antigravity mein **File → Open Folder** se wahi folder kholo. Agar na khule: Antigravity restart, Google se sign in confirm karo, "Run as administrator" try karo; phir bhi na ho to error ka screenshot bhejo.
2. **Install karo:** Git, Docker Desktop (WSL2 on), Node.js LTS, Python 3.12 + `uv`. (Agar kuch install karna na aata ho, Prompt 0.0 Antigravity se khud check karwata hai aur bataata hai kya missing hai.)
3. **Accounts:** GitHub (private repo `mediflow`), Google Cloud (Vertex AI on, billing on). Baaki baad mein.
4. Antigravity mein **model: Gemini ka sabse accha available Pro model** chuno. Planning/review ke liye mujhse (Claude) yahin poochte raho.
5. **Files folder mein rakho:** `BLUEPRINT_V2.md`, `TECH_STACK.md`, `BUILD_PLAN.md`, `PROMPTS.md`. Phir `AGENTS.md` (section 1 neeche) bhi bana lo, Prompt 0.0 ye khud kar dega.

### Rules jo har baar follow karne hain
- **Har prompt naya conversation mein.** Lambi chat se agent crash karta hai.
- Ek prompt ke baad **verify** karo (har prompt ke end mein likha hai) aur tabhi agla do.
- Antigravity jab terminal commands ke liye permission maange to **Allow** karo (docker, uv, npm, git, pytest, alembic). Kuch bhi delete/force-push/secret dikhane wala maange to ruko aur mujhse poochho.
- Error aaye to poora text yahan paste karo ya naye conversation mein: "Fix this root cause, add a test, show me the result."
- Dev server chalte waqt **production build mat chalwao**.
- Gemini key ya passwords chat/screenshot mein mat dikhao. Sab `.env` mein.

---

## 1. AGENTS.md (standing instructions; Prompt 0.0 creates this file in the repo root)

```
# Project rules for AI coding agents (MediFlow AI)

Read BLUEPRINT_V2.md, TECH_STACK.md, BUILD_PLAN.md before any work. They are the source of truth.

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
```

---

## 2. M0: Foundations

### Prompt 0.0: Environment check and repo bootstrap
```
Read BLUEPRINT_V2.md, TECH_STACK.md and BUILD_PLAN.md in this folder. We are starting a brand-new project from scratch (the old prototype is obsolete).

1. Check which of these are installed on this Windows machine and report versions: git, docker (and docker compose), node, npm, python, uv. For anything missing, give me exact click-by-click install steps in plain language (do not try to install Docker yourself). If Docker Desktop is installed but not running, tell me how to start it.
2. Initialize a git repository here, create .gitignore (python, node, env files, IDE, docker volumes), and create AGENTS.md with the standing rules I will paste below. Create a README.md with a short project description and the doc index.
3. Do not create any application code yet.
At the end: tell me exactly what I must do next (for example: create a private GitHub repo named "mediflow" and how to connect it) and wait.

AGENTS.md content:
[paste section 1 AGENTS.md block here]
```

### Prompt 0.1: Monorepo skeleton and Docker stack
```
Follow AGENTS.md. Implement milestone M0 from BUILD_PLAN.md.

Create the monorepo exactly as in TECH_STACK.md section 2:
- /apps/api (FastAPI app: app factory, /health and /ready endpoints, versioned /api/v1 router, structured JSON logging with structlog, request-id middleware, global exception handlers, CORS from settings)
- /apps/worker (Celery app sharing the backend package; one example task; health task)
- /apps/web (Next.js App Router + TypeScript + Tailwind; just a placeholder home page calling the API /health)
- /packages/backend/mediflow (Python package with platform/ and modules/ folders, pydantic-settings config in platform/config.py loading from environment)
- /packages/api-client (empty for now), /evals, /infra, /docs/adr
Tooling: uv workspace with lockfile, Ruff (lint+format), mypy (strict on platform/), pytest with pytest-asyncio and httpx, pre-commit hooks, Makefile or simple task runner scripts for common commands.
Docker Compose for local development: PostgreSQL 16 (with pgvector extension), Redis, api (hot reload), worker, web, Keycloak (local OIDC identity provider with a preconfigured dev realm), and Mailpit (dev email). Volumes for data. A single command `docker compose up` must start everything. Provide .env.example with every variable and a safe local .env generated from it (do not commit .env).
Database: SQLAlchemy 2 async engine/session setup, Alembic configured with an empty baseline migration, and a test that connects to a real Postgres via testcontainers or the compose database.
CI: GitHub Actions workflow that runs ruff, mypy, pytest (with Postgres/Redis services) and the Next.js lint/type-check on every pull request.
Write ADR-0001 (modular monolith), ADR-0002 (Postgres with RLS multi-tenancy) in /docs/adr.

VERIFY and show me: `docker compose up` starts all services, http://localhost:8000/health returns OK, http://localhost:3000 shows the placeholder page reading the API, the test suite passes, linters pass. Commit on branch `m0-foundations`. Then tell me in plain language how to start and stop everything.
```

---

## 3. M1: Platform core (run these four prompts in order, each in a new conversation)

### Prompt 1.1: Tenancy, identity, RBAC
```
Follow AGENTS.md. Milestone M1, part 1 (BLUEPRINT_V2.md sections 1.3 and 3, TECH_STACK.md sections 3 and 6).

Implement in packages/backend/mediflow/platform:
1. Models and migrations: organization, location, user, role_assignment, consent_record, feature_flag. UUID primary keys, created_at/updated_at.
2. Multi-tenancy: org_id on every tenant table; PostgreSQL Row-Level Security policies; a per-request database session that does `SET LOCAL app.org_id` from the authenticated token; a database role used by the app that cannot bypass RLS. Provide a reusable SQLAlchemy base/mixin so every future tenant table gets RLS by default, and a migration helper that enables RLS.
3. Authentication: validate OIDC JWTs (JWKS) from the local Keycloak dev realm; map token claims to user, org and roles; support MFA claim checks; session/token expiry handling. Add a dev realm with users for every role in BLUEPRINT_V2 section 1.3 (org_admin, front_desk, clinician, coder, biller, auth_specialist, compliance_officer, platform_admin) in two different organizations so isolation can be tested.
4. Authorization: FastAPI dependencies `require_roles(...)` and an attribute-rule layer (location scoping; clinical-note access only for clinician, coder (signed only), compliance_officer (read-only audit); front_desk can never read clinical notes). Deny by default.
5. Endpoints: /api/v1/me, /api/v1/orgs/current, users/roles admin endpoints (org_admin only).
6. Tests (mandatory): RBAC matrix test covering every role against every protected endpoint; cross-tenant isolation tests proving org A can never read or write org B data, including via raw SQL with a misconfigured session (RLS must still block); token tampering/expiry tests.
VERIFY and show: test results, plus a short table of role versus endpoint access. Commit on branch `m1-platform`.
```

### Prompt 1.2: Audit, consent, outbox and events
```
Follow AGENTS.md. Milestone M1, part 2.

1. Audit log: append-only `audit_log` table (no UPDATE/DELETE privileges for the app role), hash-chained rows (each row stores the hash of the previous row for its org), monthly partitions, fields: actor type (user/agent/system/break_glass), actor id, org, action, entity type/id, outcome, ip, request id, redacted metadata. A service `audit.log()` plus a FastAPI dependency/decorator that automatically logs reads and writes of PHI-flagged resources. A verification command that checks the hash chain for tampering.
2. Consent: services to record and check consent (AI_USE, RECORDING, SMS, EMAIL) with versioned texts and expiry; helper `require_consent(patient, kind)`.
3. Transactional outbox: `event_outbox` table written in the same DB transaction as business changes; a Celery worker that publishes/handles events with idempotency keys `(event_id, handler)`, retries with exponential backoff, dead-letter table and an admin endpoint to list/retry dead letters. A tiny example handler to prove the flow.
4. Notifications skeleton (in-app + email via Mailpit) driven by events.
5. Review queue backend: `review_task` model, endpoints to list/claim/resolve with SLA fields and role-based visibility.
6. Tests: hash-chain tamper detection, outbox exactly-once handler behaviour under retries and duplicate delivery, audit coverage test (every PHI endpoint produces an audit row), consent enforcement.
VERIFY and show: test results, and a demo script that creates an event, shows it handled once even if delivered twice, and shows the audit chain verifying OK then failing after a simulated tamper. Commit.
```

### Prompt 1.3: LLM gateway, guardrails, prompt registry, eval harness
```
Follow AGENTS.md. Milestone M1, part 3. This is the most important platform piece: read TECH_STACK.md section 4 carefully.

Implement packages/backend/mediflow/platform/llm:
1. `base.py`: `LLMClient` protocol with generate_text, generate_structured(schema: type[BaseModel]), embed, transcribe; request/response models including usage, latency, provider, model, region used.
2. Adapters: `gemini.py` (Gemini through Vertex AI regional endpoints using the official google-genai SDK; also a clearly-marked dev mode using an API key that is ONLY allowed when the tenant/environment is flagged "synthetic data"), plus working `anthropic.py`, `openai.py` and `bedrock.py` adapters that are implemented to the same interface and covered by contract tests using recorded fixtures/mocks (no live keys required).
3. `router.py`: configuration-driven routing from task tiers (fast, balanced, reasoning, audio, embedding) to ordered provider:model lists with fallbacks; `region.py` enforces tenant region to allowed endpoints. If no compliant endpoint exists the router must refuse (raise a clear error), never route to a non-compliant region. All model IDs and regions come from settings only; add a startup check that validates configured model IDs by listing available models and reports clearly if one is unavailable (this fixes the class of bug where a model is retired).
4. Structured output: Pydantic schema to each provider's mechanism; validate; one automatic repair retry; typed errors. NO native function calling anywhere; implement the JSON action protocol helper (`{action, args, message}`) used by agents.
5. `prompts.py`: versioned prompt registry (files with Jinja2 templates and a version id per module), provider-neutral, with unit tests that render prompts with sample data.
6. `guardrails.py`: pre/post checks: PHI minimization/redaction helpers, prompt-injection heuristics for user-supplied text, output validators hooks, emergency-phrase detector interface (rule-based, config-driven; US pack supplies the phrases), medical-advice detector.
7. `tracing.py`: record every call to `ai_run` (provider, model, prompt version, tokens, latency, cost, region, redacted io hash) and emit to Langfuse-compatible interface (no-op locally).
8. Eval harness in /evals: dataset format (YAML/JSONL cases), runner (pytest-based CLI) that runs cases against the router with a chosen provider/model, scorers (exact match, schema validity, substring/evidence validity, custom rubric functions), JSON report, and a CI job that fails on threshold regressions. Provide a tiny sample dataset to prove it works.
9. A script `scripts/test_llm.py` that makes one plain text call and one structured call through the router and prints the full raw error if any fails (so we can see problems immediately).
10. Tests: router/fallback behaviour, region refusal, structured-output repair, adapter contract tests, redaction tests.
VERIFY and show: test results and the output of scripts/test_llm.py using my Vertex AI configuration (tell me exactly what I must set in .env and click in Google Cloud if something is missing; if it cannot run yet, run the mock path and explain). Commit.
```

### Prompt 1.4: US country pack, synthetic data, first sample module
```
Follow AGENTS.md. Milestone M1, part 4.

1. Country pack framework in platform/country_packs: a `CountryPack` interface and registry via entry points; implement the `us` pack per BLUEPRINT_V2.md section 8: locale, currency, emergency/crisis text (911/988), consent and AI-disclosure texts, emergency phrase lists (English and Spanish), call-recording and TCPA flags, state rule tables (start with a small config-driven table), payer catalogue with FICTIONAL demo payers and plan types, identifier fields, regulatory flags.
2. Reference data loaders (versioned, with effective dates): small demo subsets of ICD-10-CM and HCPCS II, a placeholder CPT-style subset clearly marked synthetic/unlicensed, POS codes, CARC/RARC lists, a sample NCCI-style edit table. Put a clear README explaining how real licensed data will be loaded later.
3. Synthetic data: integrate Synthea (or an equivalent generator) to create synthetic patients, encounters and coverage; plus handcrafted scenario fixtures (clean visit, denied claim, auth-required MRI, emergency chat). Seed script that creates two organizations (a primary-care clinic and a multi-specialty group) with locations, providers and users for every role.
4. `patients` module (first real domain module): patient CRUD with identifiers and coverage, tenant-scoped, audited, field-level encryption for sensitive identifiers using envelope encryption (KMS interface with a local dev key provider), search with pagination, and full test coverage.
5. Write docs: docs/architecture.md (diagrams in mermaid), docs/runbook-local.md (how to run, reset, seed), docs/ai-governance.md (rules from BLUEPRINT_V2 section 2 mapped to code).
VERIFY and show: seeded data visible through the API per role, RBAC and isolation tests still green, whole suite green, CI green on the PR. Merge branch m1-platform via pull request when green.
```

---

## 4. M2 onward (prompts will be written against the REAL code after each milestone)
The prompts for M2-M10 depend on what the code actually looks like after M1. When M1 is done, come back to Claude with: the output of the final verification, the repo tree, and any problems. Claude will then write the exact prompts for the next milestone, using the same structure: scope, constraints, evals/tests, verification, commit. Planned prompt sets:
- **M2 Web shell:** 2.1 design system + Storybook; 2.2 auth, role-based navigation, generated API client; 2.3 review queue, audit viewer, settings, accessibility pass.
- **M3 Receptionist:** 3.1 scheduling engine; 3.2 agent + guardrails + evals; 3.3 staff console + widget; 3.4 SMS/reminders/eligibility mock.
- **M4 Scribe:** 4.1 recording and STT; 4.2 note generation with source spans + evals; 4.3 review/sign/addenda UI; 4.4 FHIR adapter.
- **M5 Coding:** 5.1 code sets + retrieval; 5.2 agent + validators + E/M + NCCI; 5.3 coder workspace + queries; 5.4 evals.
- **M6 Revenue:** 6.1 claims + 837P; 6.2 scrubber; 6.3 clearinghouse adapter + acknowledgements; 6.4 835 posting; 6.5 denials/A-R/statements; 6.6 analytics.
- **M7 Prior auth:** 7.1 payer rules KB; 7.2 criteria matching; 7.3 packets/submission/tracking; 7.4 appeals + UI.
- **M8 Orchestration:** 8.1 durable workflows; 8.2 Case Timeline + demo journey; 8.3 kill switches + ROI.
- **M9 Hardening:** security, performance, DR, observability, accessibility, deployment to AWS, runbooks.

## 5. Antigravity usage tips
- Start each prompt in a **new conversation**; paste only the prompt text. The agent reads the repo docs itself.
- If the agent stops with "terminated due to error", open a new conversation and write: "Continue the task described in PROMPTS.md prompt X.Y; check git status and the current state first, then finish what is missing."
- Ask it to **show test output** every time. If it says "done" without test output, ask for it.
- Keep the Docker stack running while you work; use `docker compose logs -f api` to see errors.
- When unsure, paste the agent's final message here and ask Claude whether to proceed.
