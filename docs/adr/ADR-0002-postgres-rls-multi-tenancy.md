# ADR-0002: PostgreSQL with Row-Level Security (RLS) Multi-Tenancy

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** MediFlow AI Engineering

## Context

MediFlow AI is a multi-tenant B2B healthcare SaaS platform handling Protected Health Information (PHI). Preventing cross-tenant data leaks is a critical security and HIPAA compliance requirement. Relying solely on application-level `WHERE org_id = ...` filters risks accidental omission in new queries.

## Decision

We will use **PostgreSQL 16+ shared-schema multi-tenancy enforced by Row-Level Security (RLS)**, with `pgvector` in the same database for retrieval:

1. Every tenant-scoped table includes a non-null `org_id` UUID column indexed with `(org_id, ...)`.
2. `org_id` is resolved exclusively from the authenticated OIDC JWT token—never from request query parameters or bodies.
3. Each database transaction sets the PostgreSQL session variable (`SET LOCAL app.org_id = '<uuid>'`).
4. PostgreSQL RLS policies enforce `org_id = current_setting('app.org_id', true)::uuid` at the database engine level.
5. Large enterprise health systems may optionally be provisioned onto a dedicated database instance using the same schema and migrations.

## Consequences

- **Positive:** Defense-in-depth—even if an application query omits an `org_id` filter, PostgreSQL blocks cross-tenant reads and writes.
- **Positive:** Operational simplicity compared to managing hundreds of separate databases or schemas during early growth.
- **Negative:** Background workers, migrations, and cross-tenant platform operations must explicitly manage tenant context or use a separate non-RLS migration role. Cross-tenant isolation tests are mandatory in CI for every new table.
