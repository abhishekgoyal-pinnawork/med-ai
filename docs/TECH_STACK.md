# TECH STACK AND ENGINEERING STANDARDS (Production)

> Audience: AI coding agents and engineers. This file defines the target production stack for the healthcare AI agent platform ("MediFlow AI"). The existing Next.js prototype (see BLUEPRINT.md) is the functional spec and UI reference; the backend is rebuilt in Python.
> TARGET MARKETS (final): **United States, Canada, Australia, New Zealand ONLY.** India is out of scope. See section 13 for market-specific requirements; they override anything generic below.
> Core rules: (1) one language per tier (Python backend, TypeScript frontend only), (2) every external dependency sits behind an interface (ports and adapters), (3) healthcare data means security, audit and data residency come first, (4) AI providers must be swappable by configuration.

---

## 1. Architecture style
**Modular monolith + separate worker processes + separate web frontend.**
- `api` (FastAPI) and `worker` (background jobs) share one Python codebase and one set of domain modules, deployed as separate containers.
- Modules are isolated by clear interfaces so any module can be extracted into its own service later. Do NOT start with microservices.

```
Browser / WhatsApp / Phone / Website widget
        │
   [CDN + WAF]
        │
   Web app (Next.js, TypeScript)  ──►  FastAPI (REST + WebSocket/SSE)
                                           │
              ┌────────────────────────────┼─────────────────────────┐
              │                            │                         │
         PostgreSQL 16              Redis (cache, rate         Object storage (S3)
         (RLS, pgvector)             limits, broker)           audio, documents
              │
        Workers (Celery) ──► LLM Gateway ──► Gemini | Anthropic | OpenAI
              │
        Adapters: EHR (FHIR), payers/clearinghouse, WhatsApp, telephony, STT/TTS
```

## 2. Backend (Python)
| Concern | Choice |
|---|---|
| Language/runtime | **Python 3.12+** (pin the minor version in `.python-version`) |
| Web framework | **FastAPI** (async), Uvicorn/Gunicorn workers |
| Validation/schemas | **Pydantic v2** (also the schema source for LLM structured output) |
| ORM / migrations | **SQLAlchemy 2.0 (async)** + **Alembic**; driver `asyncpg` |
| Settings | `pydantic-settings` (12-factor, env vars only, no secrets in code) |
| Package/env mgmt | **uv** (lockfile committed) |
| Lint/format/types | **Ruff** (lint+format), **mypy** (strict on `platform/` and `modules/`) |
| Background jobs | **Celery + Redis** for Phase 1 (retries, schedules, idempotency keys). Introduce **Temporal** in Phase 3 for long-running human-in-the-loop workflows (prior auth, claim lifecycle) if needed |
| Events | **Transactional outbox** table written in the same DB transaction as the business change; a worker publishes/handles it (no lost events, idempotent handlers) |
| Realtime | SSE/WebSocket from FastAPI (chat streaming, demo progress, live queues) |
| API contract | Versioned `/api/v1`, OpenAPI auto-generated; TypeScript client generated from OpenAPI for the frontend |
| Rate limiting | Redis-based (e.g. slowapi) per IP, per tenant and per user |
| Logging | `structlog` JSON logs with request id, tenant id, user id (never PHI in logs) |

### Suggested repository layout (monorepo)
```
/apps
  /api            FastAPI app (app/main.py, routers)
  /worker         Celery entrypoint (shares code with api via package)
  /web            Next.js frontend
/packages
  /backend        Shared Python package: all domain code
    /mediflow
      /platform   auth, rbac, tenancy, audit, consent, config, events/outbox,
                  llm/, speech/, guardrails/, country_packs/, observability
      /modules    patients, scheduling, receptionist, scribe, coding,
                  prior_auth, revenue, review_queue, demo
      /adapters   ehr/, payer/, clearinghouse/, whatsapp/, telephony/  (mock + real)
  /api-client     Generated TypeScript client + types
/evals            Golden datasets, eval runners, safety suites
/infra            Terraform, Dockerfiles, compose files
/docs             Architecture, ADRs, runbooks, compliance notes
```
Each module follows: `router.py` (HTTP) · `service.py` (business logic) · `models.py` (SQLAlchemy) · `schemas.py` (Pydantic) · `agent.py` (AI logic) · `prompts/` (versioned prompt files) · `tests/`.

## 3. Database and data layer
| Concern | Choice |
|---|---|
| Primary DB | **PostgreSQL 16+**, managed (AWS RDS/Aurora PostgreSQL or Cloud SQL), Multi-AZ, PITR backups |
| Multi-tenancy | Shared schema with `org_id` on every tenant table + **Row-Level Security**; per-request `SET LOCAL app.org_id`. Option for dedicated DB per large hospital |
| Vector search | **pgvector** (code-set retrieval, FAQ retrieval); no separate vector DB initially |
| Cache/broker | **Redis** (managed) |
| Object storage | **S3-compatible** bucket per region, SSE-KMS, signed URLs, lifecycle rules (audio retention policy) |
| PHI protection | Encryption at rest (KMS), TLS everywhere, **application-level envelope encryption** for the most sensitive fields (notes, transcripts, identifiers) |
| Audit | Append-only `audit_log` table (no UPDATE/DELETE grants), hash-chained rows, partitioned by month, export to cold storage |
| Migrations | Alembic only; every migration reviewed; backward-compatible (expand/contract) |
| Data residency | One full stack per market, tenant pinned to its region, no cross-region PHI replication (including backups, logs, LLM calls, STT/TTS, vector stores). US: us-east-1/us-east-2. Canada: ca-central-1 (Montreal), optionally ca-west-1 (Calgary). Australia: ap-southeast-2 (Sydney) with ap-southeast-4 (Melbourne) for DR. New Zealand: ap-southeast-6 (Auckland), with Australia as an approved DR option only if the customer and law allow. Quebec tenants need extra transfer-risk handling (section 13) |

## 4. AI layer: provider-agnostic by design
**Goal:** switch between Gemini, Anthropic (Claude) and OpenAI by changing configuration, not code. Gemini is the default today.

### 4.1 Ports and adapters
```
mediflow/platform/llm/
  base.py        # LLMClient (Protocol): generate_text(), generate_structured(schema), embed(), transcribe()
  models.py      # LLMRequest, LLMResponse, Usage, ProviderError types
  gemini.py      # GeminiClient   (Gemini via Vertex AI regional endpoints for PHI; AI Studio key only for synthetic/dev data)
  anthropic.py   # AnthropicClient (direct API, non-PHI/dev)
  bedrock.py     # BedrockClient  (Claude and other models through AWS Bedrock in-region / geographic inference profiles)
  openai.py      # OpenAIClient   (direct or Azure OpenAI in-region)
  region.py      # maps tenant.region -> allowed providers/endpoints (residency enforcement)
  router.py      # picks provider+model by "task tier" from config; fallback chain; retries
  prompts.py     # loads versioned prompts, renders templates
  guardrails.py  # pre/post checks, PHI minimization
  tracing.py     # usage, latency, cost, prompt version -> Langfuse + audit log
```
### 4.2 Rules (non-negotiable)
1. **Domain code never imports a provider SDK.** Only `platform/llm/*` adapters do.
2. **Config-driven routing:** `LLM_ROUTES` in settings maps a task tier (`fast`, `balanced`, `reasoning`, `audio`, `embedding`) to `provider:model`, with an ordered fallback list. Model IDs live ONLY in config (models get retired; never hard-code).
3. **Structured output via Pydantic models.** Each adapter translates the JSON schema to its provider's mechanism (Gemini response schema, Anthropic tool/JSON mode, OpenAI structured outputs) and ALWAYS validates with Pydantic, with one repair retry.
4. **No provider-specific features in business logic.** Avoid native multi-turn function calling across providers (it has provider-specific state such as Gemini thought signatures). Use the **JSON action protocol**: the model returns `{action, args, message}`; our code executes tools; results go back as plain text turns.
5. **Prompts are provider-neutral files** (Jinja2 templates) under each module's `prompts/` with a version id; provider-specific tweaks live in adapter-level overrides, not in domain prompts.
6. **Evals gate every switch:** run the golden datasets for the module on the candidate provider/model and compare against the incumbent before changing routes.
7. **Cost and latency budgets** per task tier; every call logged with provider, model, prompt version, tokens, latency, cost, tenant.
8. **Data policy per provider:** use only paid/enterprise endpoints with a no-training and data-processing agreement (BAA in the US) before any real patient data; PHI-minimization helper strips direct identifiers when not needed. A free AI Studio / consumer API key must NEVER receive real patient data.
9. **Offline/fallback mode** is explicit and labelled in the UI ("sample output"), never silent.
10. **Region-aware routing (new, critical for AU/NZ/CA):** the router chooses provider AND endpoint from `tenant.region`. Inference must be processed in the tenant's permitted geography (e.g. Australia tenants: Australian endpoints only; NZ tenants: NZ or the approved ANZ geographic profile; Canada tenants: Canadian endpoints; US: US endpoints). If no compliant endpoint exists for a model in that region, the router must refuse to route and fall back to another compliant model, never to a non-compliant region. Every call logs the endpoint region actually used.

### 4.3 Other AI components (also behind interfaces)
| Component | Interface | Default / options |
|---|---|---|
| Speech-to-text | `STTClient` | Evaluate on real clinic audio per market: US/Canadian/Australian/New Zealand English accents, Spanish (US), French (Quebec), te reo Maori terms and place/person names (NZ), plus common community languages; candidates: Gemini audio, Google STT, Deepgram, Whisper (self-hosted in-region), AWS Transcribe Medical-class services. Must be processed in-region |
| Text-to-speech | `TTSClient` | Provider-neutral; evaluate for Indian languages |
| Voice calls | LiveKit Agents or Pipecat (both Python) | STT -> LLM -> TTS pipeline over SIP/WebRTC |
| Embeddings | `llm.embed()` | Config-driven; store embedding model id with vectors for re-indexing |
| Evaluation | `/evals` | pytest-based harness + golden sets (doctor/coder verified); optional promptfoo; LLM-as-judge only as a supplement to human labels |
| LLM observability | Langfuse (self-hosted or cloud with DPA) | traces, prompt versions, cost |

## 5. Frontend (TypeScript)
| Concern | Choice |
|---|---|
| Framework | **Next.js (App Router) + React + TypeScript**, used as a pure frontend (no business logic, no DB access) |
| UI | Tailwind CSS, shadcn/ui, lucide-react, Recharts (see BLUEPRINT.md design system) |
| Data fetching | TanStack Query with the **generated OpenAPI client** |
| Forms/validation | React Hook Form + zod (UI-level only; backend is source of truth) |
| Realtime | SSE/WebSocket hooks |
| PWA | Service worker + MediaRecorder for Scribe recording on phones/tablets |
| Embeddable widget | Separate small bundle + iframe page, per-clinic public key, domain allowlist, theme options |
| i18n | `next-intl`; UI in English first, patient-facing widget multilingual |
| Testing | Vitest + React Testing Library, **Playwright** E2E |

## 6. Identity, access and security
| Concern | Choice |
|---|---|
| AuthN | **OIDC** with a managed identity provider (Auth0 / WorkOS / AWS Cognito class) or self-hosted Keycloak; MFA mandatory for staff; SSO/SAML for hospitals. FastAPI only validates JWTs (keep standard OIDC so the vendor is swappable) |
| AuthZ | Role-based + attribute-based policy layer in `platform/rbac` (roles: admin, front_desk, doctor, coder, billing, patient), enforced in dependencies on EVERY route; consider OPA/Casbin when policies grow |
| Secrets | Cloud Secrets Manager + KMS; no secrets in repo/images; rotation policy |
| Network | Private subnets for DB/Redis/workers, WAF + rate limits at the edge, security headers, strict CORS |
| App security | Input validation everywhere, SSRF protection on outbound adapters, dependency scanning, SAST, secret scanning, container scanning |
| Compliance | US: HIPAA (Privacy, Security, Breach Notification), BAAs, state health-privacy and AI-disclosure laws (verify per state). Canada: PIPEDA plus provincial health/private-sector laws (e.g. Ontario PHIPA, Alberta HIA, Quebec Law 25). Australia: Privacy Act 1988 and APPs (incl. APP 8 cross-border), state health records laws, TGA rules for scribes with clinical features. New Zealand: Privacy Act 2020, Health Information Privacy Code 2020, ACC and Health NZ AI guidance. Common: consent records, retention/deletion policies, DPAs with all vendors, annual pen test, SOC 2 / ISO 27001 path. Details in section 13 |
| Audit | Every read of clinical data and every AI/human decision logged (who, what, when, which model/prompt version) |

## 7. Healthcare integrations (all behind `adapters/`, each with mock + real implementation)
- **FHIR R4** via `fhir.resources` (Pydantic models); FHIR server option: Medplum or HAPI; HL7 v2 via `hl7apy`.
- **US:** EHR via FHIR R4/SMART on FHIR and vendor APIs; clearinghouse API for eligibility (270/271), claims (837), remits (835), prior authorization (278 / payer FHIR prior-auth APIs where available); payer portals via RPA only as last resort.
- **Canada:** provincial plan billing and eligibility interfaces (e.g. OHIP, MSP, RAMQ, AHCIP; each province differs), provincial EMR vendors, extended-health insurers, e-referral/lab/Rx networks per province.
- **Australia:** Medicare claiming and eligibility channels, private health fund claiming, My Health Record, PBS authority prescriptions, practice-software integrations; healthcare identifiers (HPI-I/HPI-O/IHI) via national services.
- **New Zealand:** ACC claim lodgement and provider contracts, NHI (National Health Index) and HPI identifiers, PHO/enrolment data, NZ practice software, Health NZ digital standards.
- **Code sets (per market, all licensed and versioned with effective dates and an update job):** US: ICD-10-CM, CPT (AMA license), HCPCS, NDC, RxNorm. Canada: ICD-10-CA, CCI (interventions), provincial fee schedules/billing codes, SNOMED CT (Canadian edition). Australia: ICD-10-AM/ACHI/ACS for hospital coding, MBS item numbers for medical billing, PBS items, SNOMED CT-AU, AMT. New Zealand: ICD-10-AM/ACHI (as used by Health NZ), ACC/NZ funding codes, NZMT, SNOMED CT NZ edition. Common: LOINC.
- **Messaging:** SMS and email by default (TCPA/CASL/Spam Act/Unsolicited Electronic Messages rules apply: consent and unsubscribe handling); WhatsApp is optional and low priority in these markets; patient portals and web widget first.
- **Telephony:** Twilio (US/CA), Australian and NZ carriers or Twilio local numbers through a `TelephonyPort`; call recording consent rules differ by state/province/country.

## 8. Infrastructure and DevOps
| Concern | Choice |
|---|---|
| Cloud | **AWS** by default, four regional stacks (US, Canada, Australia, New Zealand; see section 3 for regions). AWS has an Auckland region (ap-southeast-6) and offers Bedrock there with ANZ geographic inference. GCP is an acceptable alternative (Vertex AI regional endpoints for Gemini). Keep services portable (containers, Postgres, Redis, S3 API). Control plane (CI/CD, IaC state, metrics without PHI) may be shared; anything with PHI is regional |
| Runtime | Docker; **ECS Fargate** (or Cloud Run) for api, worker, web. Kubernetes only if scale demands |
| IaC | **Terraform**, remote state, per-environment workspaces |
| Environments | dev, staging (prod-like, synthetic data only), prod (per region) |
| CI/CD | **GitHub Actions**: lint, type-check, tests, security scans, build images, migrate, deploy with approvals; blue/green or rolling with automatic rollback |
| Observability | OpenTelemetry traces, Prometheus/Grafana or Datadog, **Sentry** for errors, uptime checks, alerting on SLOs; separate dashboards for LLM cost/latency/error rate |
| Reliability | Health checks, graceful shutdown, idempotency keys, retries with backoff, dead-letter queues, circuit breakers on external adapters, DB backups with tested restores, DR runbook |
| Feature flags | Per-tenant flags (enabled agents/bundles, country packs) stored in DB; optional Unleash/Flagsmith later |

## 9. Quality engineering
- **Python:** pytest, pytest-asyncio, httpx test client, factory-boy, testcontainers (real Postgres/Redis in tests), `schemathesis` for API fuzzing against OpenAPI.
- **Frontend:** Vitest, Testing Library, Playwright (critical journeys per role).
- **AI quality:** golden datasets per agent (Receptionist intents and safety, Scribe notes vs clinician-written, Coding vs certified coder labels, Prior-auth criteria matching, Denial analysis); metrics tracked per release: accuracy, hallucination/unsupported-claim rate, escalation recall (emergencies MUST be 100% in the safety suite), edit rate.
- **Safety suite (blocks release):** emergency phrases in English/Hindi/Hinglish/Spanish, medical-advice refusals, prompt-injection attempts, PHI leakage checks, cross-tenant access attempts, RBAC matrix tests.
- **Non-functional:** load tests (k6/Locust), chaos tests on adapters, accessibility checks (axe).
- **Coverage gates:** minimum coverage on `platform/` and money/clinical logic; mutation testing optional later.

## 10. Country packs (extensible plug-ins)
Each country is a Python package implementing `CountryPack` (code sets loader, payer rules, claim format builder, consent texts, languages, emergency numbers, currency/locale, ID fields, compliance flags), registered through entry points so a new country is added without touching core code. Data lives in versioned tables/files with effective dates.

## 11. Decisions log (ADRs to write in /docs/adr)
1. Python/FastAPI modular monolith (not microservices).
2. PostgreSQL with RLS multi-tenancy.
3. Provider-agnostic LLM gateway, JSON action protocol (no native cross-provider tool calling).
4. Transactional outbox + Celery; Temporal later.
5. OIDC managed identity provider.
6. AWS regional stacks for data residency.
7. Next.js as frontend-only, OpenAPI-generated client.
8. Evals as release gate.

## 12. Migration plan from the Next.js prototype
1. Freeze prototype as reference; export its Prisma schema, country packs, prompts, seed data and sample transcripts into `/docs/reference` and `/evals`.
2. Stand up monorepo, CI, Docker, Postgres, Alembic baseline.
3. Build `platform/` first: config, tenancy+RLS, auth (OIDC), RBAC, audit, LLM gateway, guardrails, outbox/worker, country packs.
4. Port modules in this order: scheduling+receptionist, scribe, coding, revenue, prior_auth, review_queue, demo journey.
5. Repoint the existing frontend from Next API routes to FastAPI through the generated client, page by page.
6. Add evals and safety suite per module as it is ported; gate merges on them.
7. Deploy staging on AWS; pilot hardening (pen test, backups, runbooks).
8. Remove the India country pack and all India-specific seed data (INR, ABDM, TPA payers, Hinglish); replace with US, CA, AU, NZ packs (section 13).

---

## 13. TARGET MARKETS: United States, Canada, Australia, New Zealand

> Regulatory facts below were checked at a high level and MUST be validated by local healthcare counsel and compliance advisers per market before any real patient data is processed. Laws, guidance and fee schedules change.

### 13.1 Market comparison
| Topic | United States | Canada | Australia | New Zealand |
|---|---|---|---|---|
| Health privacy law | HIPAA plus state laws | PIPEDA plus provincial laws (Ontario PHIPA, Alberta HIA, Quebec Law 25, others) | Privacy Act 1988 / APPs, state health-records laws | Privacy Act 2020 and Health Information Privacy Code 2020 |
| Cross-border / residency | No general residency rule; BAAs and security rules; some state/federal-program limits | No blanket localization law, but some provincial rules for health custodians/public bodies; Quebec requires privacy impact/transfer assessments for data leaving Quebec | APP 8 on offshore disclosure; health-sector guidance expects data stored and processed in Australia unless the patient explicitly consents | HIPC Rule 12 governs disclosure outside NZ; health sector strongly prefers NZ-hosted data |
| AI-specific regulators | FDA (clinical decision support / device rules), state AI-in-healthcare disclosure laws | Health Canada (software as a medical device), provincial privacy commissioners | **TGA**: scribes are medical devices if they have therapeutic functions; admin-only scribes are not | Health NZ AI guidance and assessments of ambient scribes; ACC position statement for ACC providers |
| Payer model | Multi-payer: commercial plans, Medicare, Medicaid, self-pay | Provincial single-payer for physician services (fee schedules), private extended health | Medicare (MBS, bulk billing), private health funds, DVA, workers comp/CTP | Public system plus **ACC** (injury) and private insurers |
| Prior authorization | Heavy, central pain point | Limited (some drug/imaging/program approvals) | Some (e.g. PBS authority, fund approvals, hospital pre-approvals) | Some (ACC approvals, private insurer pre-approval) |
| Claims and denials | Complex, high denial rates, 837/835 EDI | Mostly submissions to provincial plans against fee schedules; rejections are rule-based | Medicare claiming plus fund claiming; rules-based rejections | ACC claims and invoicing, capitation and funding rules |
| Diagnosis/procedure coding | ICD-10-CM, CPT, HCPCS | ICD-10-CA, CCI, provincial billing codes | ICD-10-AM/ACHI (hospital), MBS items (billing) | ICD-10-AM/ACHI, ACC/funding codes |
| Languages beyond English | Spanish and others | **French (mandatory in Quebec)** | Community languages (e.g. Mandarin, Arabic, Vietnamese) | te reo Maori terms, Pacific languages |
| AWS region | us-east-1/2 | ca-central-1 | ap-southeast-2 (+ ap-southeast-4) | ap-southeast-6 |

### 13.2 Agent fit per market (what each agent really does there)
| Agent | US | Canada | Australia | New Zealand |
|---|---|---|---|---|
| Receptionist | Strong | Strong (bilingual EN/FR) | Strong | Strong |
| Scribe | Strong, crowded market | Strong, crowded market | Strong, **TGA scope must be managed**, crowded market | Strong, Health NZ/ACC expectations |
| Coding | Core value (CPT/ICD-10-CM) | Lower (fee-code billing by physicians; hospital coding ICD-10-CA/CCI) | Hospital coding (ICD-10-AM) and MBS item selection | Hospital coding plus ACC/funding codes |
| Prior Auth | **Core value** | Minor/optional | Optional (PBS authority, fund pre-approvals) | Optional (ACC/insurer pre-approvals) |
| Revenue Cycle | **Core value** (denials, A/R) | Becomes "billing and claims" against provincial plans and insurers | "Billing and claims" for Medicare, funds, DVA, workers comp | "Billing and claims" for ACC, private insurers, patient fees |

Product implication: **Prior Auth and full Revenue Cycle are mainly US products.** In CA/AU/NZ the same modules are configured as lighter "claims and billing assistant" workflows. The country pack decides which agent features are enabled.

### 13.3 Compliance and safety requirements by market (implement as pack-level flags)
**United States**
- HIPAA: BAA with every subprocessor (cloud, LLM, STT, messaging); minimum necessary; breach notification workflow; audit controls; MFA.
- AI transparency/consent: several states have AI-in-healthcare disclosure or consent rules; keep a per-state rules table; consent/recording rules vary by state (one-party vs two-party consent for call recording).
- FDA: keep clinical-decision features out of scope or document the CDS exemption analysis; Receptionist/Scribe/Coding/Billing are administrative by design.
- TCPA for outbound texts/calls.

**Canada**
- PIPEDA plus provincial health laws; identify the custodian vs service-provider (agent) role per province; written agreements and privacy impact assessments.
- **Quebec (Law 25):** mandatory privacy impact assessment for high-risk processing and for transfers outside Quebec, privacy officer, breach reporting, **French-first UX and French AI output** for Quebec tenants.
- Residency: host in Canada; avoid sending PHI to non-Canadian AI endpoints; be aware that a US-owned cloud may still be reachable under foreign law (CLOUD Act), so some public-sector or provincial customers may require additional controls or Canadian-owned options.
- CASL for electronic messages.

**Australia**
- Privacy Act 1988 / APPs: collection notice and consent for AI processing, APP 8 for any offshore processing (avoid), data stored and processed in Australia; privacy impact assessment per deployment.
- **TGA:** scribes limited to administrative transcription/summarisation are not medical devices; features that provide diagnosis/treatment recommendations or analyse data from other devices can make the software a regulated device (guidance is under review with changes expected around 1 November 2026, re-check). Design rule: Scribe never suggests diagnoses or treatments; any such feature sits behind a flag and requires regulatory assessment before release in AU.
- Professional obligations (AHPRA, RACGP guidance) require clinician review of AI output: keep sign-off mandatory.
- Spam Act for messaging; My Health Record and healthcare identifier rules for integrations.

**New Zealand**
- Privacy Act 2020 and HIPC 2020 (retention, disclosure outside NZ in Rule 12, unique identifiers such as NHI); informed consent and transparency for AI use.
- ACC position statement on AI applies to ACC-registered providers (your customers); software vendors are advised to consult ACC early.
- Health NZ is assessing ambient scribe tools and defining national standards; public-sector sales will need to pass them.
- Host in NZ where possible; Maori data sovereignty expectations (engage Maori advisers for any dataset or product touching Maori health data).

### 13.4 Country pack contents (replace the India/US demo packs)
Create four packs: `us`, `ca` (with provincial sub-configs: ON, BC, AB, QC at minimum), `au`, `nz`. Each defines: locale, currency (USD, CAD, AUD, NZD), languages and UI strings (EN, ES, FR-CA, EN-AU, EN-NZ with te reo support), emergency numbers (911, 911, 000, 111), consent and recording texts, privacy notices, code-set loaders and versions, payer catalogue with fictional demo payers, fee schedules (demo subsets), claim/billing formats, identifier fields (US: member ID; CA: provincial health card number; AU: Medicare number, IHI; NZ: NHI), enabled agent features, residency region, retention rules, regulator flags (e.g. `tga_scribe_scope`, `quebec_law25`, `acc_provider`, `hipaa_baa_required`).

### 13.5 Receptionist and voice specifics
- Emergency detection lists and instructions per market: 911 (US/CA), 000 (AU), 111 (NZ); include self-harm crisis lines per market via config (e.g. 988 in US/CA, local lines in AU/NZ; verify current numbers).
- Language: replace Hinglish/Hindi logic with Spanish (US), French (Quebec), and accent/dialect handling for English variants and place names (including te reo Maori).
- No WhatsApp-first assumption: web chat widget, SMS and phone (with call-recording consent) are primary.

### 13.6 Suggested market order (decision for the owner)
1. **United States first**: largest market and the only one where all five agents are fully valuable (especially Prior Auth and Revenue Cycle). Highest competition and compliance load.
2. **Canada second**: reuse US infrastructure patterns; Scribe and Receptionist first; add French and provincial billing.
3. **Australia third**: Scribe/Receptionist plus MBS billing assistant; budget time for TGA scope and AU residency.
4. **New Zealand fourth**: smallest market; ACC workflows are a differentiator; share the AU stack patterns but host in NZ.
Alternative: start in AU/NZ (smaller, closer-knit markets) with Receptionist + Scribe only if the founder has local relationships. Decide based on the first customer, not on market size alone.

### 13.7 Impact on the existing prototype
- Remove India pack, INR, DPDP/ABDM text, TPA payers, Hinglish and Hindi emergency lists, `IN-*` demo codes.
- Add demo packs for US, Canada (ON and QC variant with French), Australia and New Zealand with fictional payers and small demo code sets.
- Receptionist, Scribe, Coding, Revenue and Prior Auth prompts must read market rules from the pack rather than hard-coded text.
- The LLM gateway gets region-aware routing and Vertex/Bedrock adapters (section 4).
