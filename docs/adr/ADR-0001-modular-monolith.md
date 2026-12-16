# ADR-0001: Modular Monolith Architecture

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** MediFlow AI Engineering

## Context

MediFlow AI spans five administrative healthcare agents (Receptionist, Scribe, Coding, Prior Authorization, and Revenue Cycle) sharing core platform services (authentication, RBAC, tenancy, audit logging, consent, transactional outbox, and an LLM gateway). Starting with microservices would introduce distributed-transaction complexity, network latency, deployment overhead, and slow iteration for a small team.

## Decision

We will build MediFlow AI as a **modular monolith** in Python 3.12+ with separate deployable runtime processes (`api` via FastAPI and `worker` via Celery) sharing a single domain package (`packages/backend/mediflow`), alongside a standalone Next.js TypeScript frontend (`apps/web`):

- `mediflow/platform/`: Cross-cutting infrastructure (config, database, logging, auth, RBAC, tenancy, audit, LLM gateway, country packs).
- `mediflow/modules/`: Isolated domain modules (`receptionist`, `scribe`, `coding`, `prior_auth`, `revenue`, `review_queue`, etc.).
- `mediflow/adapters/`: Ports and adapters for external integrations (EHR/FHIR, payers, clearinghouses, telephony) with mock and real implementations.

Modules communicate through well-defined service interfaces and the transactional outbox rather than direct cross-module database table writes.

## Consequences

- **Positive:** Simple local development (`docker compose up`), single codebase, strong type checking across boundaries, atomic DB transactions, and easy refactoring.
- **Positive:** Any module can be extracted into a separate service later if scaling or compliance isolation requires it.
- **Negative:** Requires discipline (enforced by code review and lint/import rules) to prevent modules from reaching into each other's internal tables or importing AI provider SDKs outside `platform/llm/`.
