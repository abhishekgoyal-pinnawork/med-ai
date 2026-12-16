# BUILD PLAN (US-first, 5 agents, production grade)

> Read BLUEPRINT_V2.md (what) and TECH_STACK.md (how) first. This file defines the ORDER, the "done" criteria, the external accounts needed and the risks.
> Builder: one non-technical owner working inside Google Antigravity with Gemini, plus a recommended part-time senior engineer for reviews (security, infrastructure, database). Estimates assume AI-assisted coding and are rough; they grow if integrations or compliance reviews are slow.

---

## 1. Principles for this build
1. **Vertical slices, always runnable.** After every prompt the app starts, tests pass, and the milestone demo works.
2. **Foundation before features.** Tenancy, auth, audit, AI gateway and evals come before any agent.
3. **Evals before polish.** Every AI feature ships with its golden dataset and safety suite.
4. **Git from minute one.** Small commits, one branch per milestone, pull requests with CI gates.
5. **One conversation per prompt.** Long agent chats degrade and can crash; each prompt starts fresh and relies on repo files for context.
6. **Config, not code, for models/regions/thresholds.** Model IDs and endpoints live in settings only.
7. **Never run a production build while the dev server is running** (stop dev, build, restart).
8. **Synthetic data only** (Synthea plus handcrafted cases) until compliance is in place. No real PHI anywhere in dev/staging.

## 2. Milestones

| M | Name | Scope | Rough time | Done means |
|---|---|---|---|---|
| **M0** | Foundations | Monorepo, Docker Compose (Postgres, Redis, api, worker, web, local IdP), FastAPI skeleton, Alembic baseline, uv/ruff/mypy/pytest, pre-commit, GitHub Actions CI, ADR folder, README | 1 week | `docker compose up` brings the stack up; `/health` works; CI green on a PR |
| **M1** | Platform core | Config, multi-tenancy + RLS, OIDC auth, RBAC/ABAC, audit log (hash chain), consent, outbox/events + worker, LLM gateway (Gemini via Vertex plus dev adapter, stubs for Anthropic/OpenAI/Bedrock), prompt registry, guardrails, eval harness, US country pack, Synthea seed | 3 weeks | Cross-tenant and RBAC tests pass; a sample AI call is routed, traced, validated and audited; evals run in CI |
| **M2** | Web app shell | Next.js app, design system + Storybook, auth flows, role-based navigation, generated API client, review queue, audit viewer, settings, empty/error states | 2 weeks | Every role can log in and sees only its screens; accessibility checks pass |
| **M3** | Receptionist | Scheduling engine, chat agent (JSON action protocol), emergency guardrails, intake, eligibility-at-booking (mock 270/271), SMS reminders (Twilio sandbox), staff console, embeddable widget, evals (intents, safety, scheduling correctness) | 3 weeks | Book/reschedule/cancel via chat works; emergency recall 100% on suite; widget embeds on a demo clinic page |
| **M3b** | Voice (optional) | Twilio number, real-time STT/LLM/TTS pipeline (LiveKit/Pipecat), call recording consent, handoff | 2-3 weeks | Test call books an appointment; transcripts stored; consent honoured |
| **M4** | Scribe | Recording PWA, in-region STT, diarization, note generation with source spans, templates, review/sign, addenda, patient summary, FHIR DocumentReference adapter (sandbox), evals on synthetic encounters | 3-4 weeks | Record, generate, edit, sign flow works; hallucination/omission thresholds met on golden set |
| **M5** | Coding | Licensed code sets loader, retrieval, evidence-span enforcement, E/M levelling, NCCI/MUE, CDI queries, coder workspace, evals vs coder-labelled set | 3-4 weeks | Code-level precision/recall thresholds met; invalid codes impossible; query loop works |
| **M6** | Revenue cycle | Fee schedules, charge capture, 837P builder, scrubber rule engine, clearinghouse adapter (mock then sandbox), 999/277CA, 835 posting with CARC/RARC, denial workbench, A/R worklists, statements, analytics, evals | 4-5 weeks | Claim lifecycle works end to end on mock; ERA posts correctly on test files; denial categories match golden set |
| **M7** | Prior authorization | Payer rules KB, criteria matching, packet builder, 278/FHIR PAS adapters (mock then sandbox), tracking with SLA timers, appeals, worklist UI, evals | 3-4 weeks | Request-to-decision flow works on mock payer; criteria evidence spans validated |
| **M8** | Orchestration and demo journey | Durable workflows (Temporal or Celery chains), event monitor, Case Timeline, per-tenant kill switches, "run full journey" demo mode, ROI analytics | 2 weeks | One click runs the full journey on synthetic data across all five agents |
| **M9** | Hardening and launch prep | Security review and pen test, load/chaos tests, DR drill, observability/alerts, cost controls, accessibility audit, SOC 2 readiness tasks, runbooks, staging to production on AWS, BAAs signed | 4 weeks | Release checklist signed; restore drill done; pen-test findings fixed |
| **M10** | Real integrations and pilot | Real EHR sandbox (SMART on FHIR), clearinghouse sandbox/production, payer APIs, telephony production; pilot with 1-3 practices; weekly eval review | ongoing | Pilot KPIs tracked; issues triaged weekly |

**Realistic total:** about 8-10 months for one person with AI tools and part-time senior review to reach pilot-ready production. A small team (2-3 engineers plus a part-time clinician and coder) can compress this to roughly 4-6 months. Compliance (SOC 2, pen test, BAAs) and vendor onboarding often take longer than code.

## 3. Things the owner must arrange (accounts and people)
| Item | When needed | Notes |
|---|---|---|
| GitHub account + private repo | M0 | Source of truth, CI |
| Docker Desktop (WSL2) on Windows | M0 | Local stack |
| Google Cloud project with Vertex AI enabled, billing on | M1 | Gemini for PHI must go through Vertex with a BAA; consumer/free AI Studio keys only for synthetic data |
| AWS account (organization, MFA, budgets) | M9 (earlier for staging) | Production hosting, BAA via AWS Artifact |
| Domain name + email | M2 | Staging URLs, widget |
| Twilio account (sandbox, then BAA-eligible setup) | M3 | SMS/voice |
| Identity provider choice (Auth0/WorkOS/Cognito or Keycloak) | M1-M2 | Start with local Keycloak in Docker |
| Sentry, Langfuse (or similar) | M1-M2 | Observability |
| Licensed code sets | M5 | CPT requires an AMA license; ICD-10-CM and HCPCS II are public from CMS/CDC; use small synthetic subsets until licensed |
| Clearinghouse sandbox account | M6 | e.g. API-first clearinghouses; need test credentials |
| Payer/EHR sandboxes | M4, M7, M10 | e.g. EHR vendor developer programs, SMART on FHIR |
| Clinical advisor (physician) | From M3 | Reviews prompts, notes, safety suite |
| Certified coder (CPC/CCS) | From M5 | Labels golden data, reviews rules |
| Revenue-cycle/prior-auth specialist | From M6 | Validates workflows and denial taxonomy |
| Healthcare privacy/compliance counsel | Before any real data | HIPAA, state laws, BAAs, AI disclosure |
| Senior engineer (part-time) | From M1 | Reviews security, DB, infra, CI |

## 4. Acceptance criteria shared by all milestones
See BLUEPRINT_V2.md section 10 (quality gates). Plus for each milestone: updated README/runbook, ADRs for new decisions, a recorded demo script, and a list of known limitations.

## 5. Evaluation plan (AI quality)
| Agent | Golden data | Key metrics | Blocking thresholds (initial, tune with advisors) |
|---|---|---|---|
| Receptionist | 300+ scripted conversations (scheduling, FAQ, edge cases, adversarial, Spanish), 100+ emergency/safety phrases | Intent accuracy, booking correctness, refusal correctness, emergency recall | Emergency recall 100%; unsafe-advice rate 0 on suite; booking correctness ≥ 98% |
| Scribe | 100+ synthetic encounters across specialties with clinician-written reference notes | Omission rate, hallucination rate, med/dose accuracy, edit distance | Hallucinated clinical fact rate ≈ 0 on suite; med/dose/allergy accuracy ≥ 99% with mandatory verify flags |
| Coding | 500+ coder-labelled notes | Code-level precision/recall, E/M accuracy, invalid-code rate | Invalid code output 0; precision ≥ 95% on auto-approve tier |
| Prior Auth | 100+ cases with payer criteria | Criteria-match accuracy, evidence validity, gap detection | Evidence span validity 100%; no fabricated criteria |
| Revenue | Scrubber rule tests, 835 fixtures, 150+ denials with labelled categories | Rule correctness, posting accuracy, denial classification accuracy | Posting accuracy 100% on fixtures; classification ≥ 90% |
Process: each prompt/model change runs the suite in CI; results stored; regressions block merges; humans review a weekly sample of production outputs after launch.

## 6. Risk register
| Risk | Impact | Mitigation |
|---|---|---|
| AI hallucination in notes/codes | Patient harm, fraud exposure | Evidence-span validators, human sign-off, evals, kill switches |
| PHI sent to non-compliant AI endpoint | HIPAA breach | Region/provider allowlist, Vertex/Bedrock with BAA, PHI-minimization, tests that fail on non-allowed endpoints |
| Cross-tenant data leak | Severe | RLS plus tests plus pen test; tenant id from token only |
| Model/API deprecation | Outages | Config-driven model IDs, fallback chain, evals before switching |
| Vendor onboarding delays (clearinghouse, EHR, payers) | Schedule | Start applications at M3; keep mock adapters |
| Code-set licensing (CPT) | Legal | Obtain AMA license before shipping CPT; develop with synthetic subsets |
| Regulatory change (state AI laws, CMS rules, FDA scope) | Rework | Country-pack flags, counsel review, quarterly regulatory scan |
| Scope creep ("production grade" for everything at once) | Never ships | Strict milestone gates, pilot with 1 market and 1-3 practices |
| Solo-builder bus factor and review gaps | Quality/security | Senior engineer review, documentation, CI gates |
| AI coding agent drift (breaks old features) | Regressions | Tests in CI, small prompts, one conversation per prompt, mandatory test runs |
