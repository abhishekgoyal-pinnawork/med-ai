# MEDIFLOW AI: PRODUCT BLUEPRINT V2 (US-first, production grade)

> Audience: AI coding agents (Google Antigravity with Gemini, Claude Code) and engineers. This is the single source of truth for WHAT we build. HOW we build it is in TECH_STACK.md; WHEN is in BUILD_PLAN.md; the exact instructions per step are in PROMPTS.md. If documents conflict: TECH_STACK.md wins on technology, this file wins on behaviour and scope. If anything is ambiguous, ask instead of guessing.
> The previous Next.js prototype is obsolete. Do NOT reuse its code. Its only value is as a rough UI idea.
> The owner is non-technical. Make engineering decisions autonomously, explain results in plain language, keep the project runnable at all times, and never leave work half-done.

---

## 1. Vision and scope

### 1.1 Product
A multi-tenant SaaS platform for US healthcare practices and health systems with **five AI agents** that automate the administrative journey of a patient visit:

1. **AI Medical Receptionist**: scheduling, intake, reminders, FAQs, escalation (chat/web widget, SMS, later voice).
2. **AI Medical Scribe**: ambient documentation, notes, patient summaries, orders extraction.
3. **AI Medical Coding Agent**: ICD-10-CM, CPT, HCPCS coding with evidence, E/M levelling, documentation queries.
4. **AI Prior Authorization Agent**: determination, packet assembly, submission, tracking, appeals.
5. **AI Revenue Cycle Agent**: eligibility, charge capture, claims, scrubbing, remittance posting, denials, A/R, patient billing.

An **orchestrator** hands work between agents, and a **human review layer** keeps clinicians, coders and billers in control.

### 1.2 First market
**United States** first. Canada, Australia and New Zealand follow as country packs (see TECH_STACK.md section 13). Everything market-specific lives in a **country pack**, never hard-coded in agents.

### 1.3 Who uses it
| Role | Description | Main work areas |
|---|---|---|
| `org_admin` | Practice/health-system administrator | Users, settings, agents on/off, analytics, audit |
| `front_desk` | Scheduling/reception staff | Receptionist console, calendar, escalations |
| `clinician` | Physician, NP, PA | Scribe workspace, sign notes, answer queries, orders |
| `coder` | Certified coder | Coding queue, evidence, queries |
| `biller` | Billing/revenue staff | Claims, denials, A/R, statements |
| `auth_specialist` | Prior-authorization staff | Prior-auth worklist, packets, appeals |
| `compliance_officer` | Compliance/privacy | Read-only audit, access reports, AI oversight |
| `patient` | Patient (web widget/portal) | Chat, appointments, forms, balances |
| `platform_admin` | Our internal operators | Tenant management; PHI access only through logged break-glass |

### 1.4 What "production grade" means here
- Every feature has: automated tests, audit logging, RBAC, input validation, error handling, observability, and documentation.
- Every AI feature has: a golden evaluation dataset, a safety suite, a human-review path, and cost/latency budgets.
- No silent fallbacks, no hard-coded model IDs, no secrets in code, no PHI in logs.
- Real third-party integrations (EHR, clearinghouse, payers, telephony) are built behind **adapter interfaces** with a mock AND a real implementation. Real ones need vendor accounts/sandboxes (listed in BUILD_PLAN.md); until credentials exist, the mock is used and labelled.

### 1.5 Non-goals (for now)
Native mobile apps; clinical decision support (diagnosis/treatment suggestions); e-prescribing; payment processing of patient cards beyond a certified processor's hosted fields; becoming a clearinghouse or EHR.

---

## 2. Global safety, ethics and AI governance (apply to ALL agents)
1. **No clinical advice to patients.** Receptionist never diagnoses, triages by symptom, recommends medication or specialties for symptoms.
2. **Emergency escalation.** Emergency/self-harm/abuse language triggers immediate escalation: show 911 (and 988 for crisis) instructions, create URGENT human task, stop automation for that conversation. Emergency recall must be 100% on the safety suite.
3. **Human sign-off.** Clinical notes need clinician signature; codes below confidence/with flags need coder review; appeals and write-offs need human approval; nothing is sent to a payer on an AI's say-so alone unless the tenant enabled auto-submit for that action with thresholds.
4. **Evidence required.** Every extracted fact and every code carries an exact evidence span from source text; ungrounded output is rejected by validators.
5. **No upcoding / no fabricated documentation.** Systems must never recommend codes or write content unsupported by the record. Revenue is never an objective for coding decisions.
6. **Transparency.** AI-generated content is labelled and versioned (model, prompt version, timestamp). Patients are told when AI is used (disclosure text from the country pack).
7. **Privacy by design.** Minimum necessary data to the model, in-region inference, no training on customer data, PHI redaction in logs, per-tenant isolation.
8. **Monitoring and incidents.** Track edit rates, rejection rates, override reasons, drift; documented incident process for AI errors; kill switch per agent per tenant.
9. **Fairness.** Evaluate performance across languages/accents/demographics where data allows; track disparities.
10. **Records.** Immutable audit trail of AI inputs/outputs (hashes + redacted payloads) and human decisions.

---

## 3. Platform capabilities (shared services)
| Capability | Requirements |
|---|---|
| Multi-tenancy | Every tenant row has `org_id`; Postgres RLS enforced; tenant resolved from auth token; cross-tenant tests mandatory |
| Identity | OIDC; MFA for staff; SSO/SAML for health systems; session timeouts; device/IP logging |
| Authorization | RBAC plus attribute rules (e.g. clinician sees only patients at their locations; coder sees signed notes only; front_desk never sees clinical notes) |
| Audit | Append-only, hash-chained; logs every PHI read/write, AI call and human decision; searchable; exportable; 6-year retention policy |
| Consent | Patient consent records (AI use, recording, messaging) with versioned texts; enforce before recording/outreach |
| Review queue | Unified HITL tasks (type, priority, SLA, assignee role, evidence, actions approve/reject/edit) |
| Events/workflows | Transactional outbox, idempotent handlers, retries, dead-letter queue, durable workflows for multi-day processes |
| Notifications | In-app, email, SMS; templates per country pack; user preferences |
| LLM gateway | Provider-agnostic, region-aware, structured-JSON, prompt registry, tracing, budgets (see TECH_STACK.md section 4) |
| Evals | Golden datasets, regression on every prompt/model change, safety suite gating releases |
| Analytics | Operational KPIs per agent and ROI view; PHI-free aggregates only |
| Admin | Tenant settings, feature flags, agent kill switches, thresholds, user management |
| Billing (SaaS) | Subscription plans per agent bundle, usage metering (Stripe) |

---

## 4. Agent specifications (US)

### 4.1 AI Medical Receptionist
**Channels:** web chat widget (embed), patient portal page, SMS; voice via Twilio + real-time voice pipeline in a later milestone. Staff console for monitoring and takeover.
**Capabilities:**
- Understand intent: book, reschedule, cancel, check appointment, clinic info/FAQ, forms/intake, refill request (route only), billing question (route), speak to human.
- **Scheduling engine** (deterministic, NOT the LLM): providers, locations, appointment types/durations, templates, buffers, holidays, double-booking prevention, waitlist, new vs established patient rules, insurance-network rules, per-provider visit-type restrictions.
- Intake: demographics, insurance capture (card photo OCR optional later), consent, reason for visit (free text, no triage).
- **Eligibility at booking:** call eligibility adapter (270/271) and flag inactive coverage/copay estimate to staff.
- Reminders and confirmations (SMS/email) with reply handling (C/R/X), no-show risk score from simple, explainable features, waitlist backfill.
- **Emergency detection** before the LLM on every message (rule-based lists plus classifier), country-pack emergency text.
- Languages: English and Spanish (pack-configurable).
- Handoff to human with full context summary.
**Compliance:** HIPAA consent, TCPA opt-in/opt-out for texts, call-recording consent by state (voice phase), identity verification before sharing any PHI (name + DOB + one more factor), no PHI in SMS content beyond minimum.
**Outputs:** Conversation, Appointment, Intake record, Escalation task, Reminder jobs, Events.
**LLM pattern:** JSON action protocol: model returns `{action, args, message}`; code executes scheduling tools; results returned as plain text turns.
**Metrics:** containment rate, booking conversion, handoff reasons, emergency recall (must be 100% on suite), no-show rate, response latency, CSAT.

### 4.2 AI Medical Scribe
**Inputs:** live recording (browser/PWA/mobile web) or uploaded audio, or pasted transcript; patient context (problem list, meds, allergies, prior notes via FHIR when available); visit type; specialty template.
**Pipeline:** in-region STT with diarization and medical vocabulary → transcript cleanup → clinical fact extraction with source spans → note generation from templates (SOAP, H&P, progress note, procedure note; specialty templates configurable) → patient-friendly visit summary → orders/referrals/follow-up extraction → clinician review → sign → write-back to EHR (FHIR `DocumentReference`/`Composition`, or PDF + manual) → emit `note.signed`.
**Rules:**
- Never invent findings; absent items are "not documented"; every sentence links to a transcript span.
- Medication names/doses/allergies/laterality/numbers are highlighted for mandatory verification.
- No diagnosis or treatment suggestions (keeps the product on the administrative side of regulatory lines; any such feature needs separate regulatory review).
- Clinician edits are captured as structured diffs (training data for evals, never for external model training without consent).
- Consent for recording captured and displayed; patient opt-out supported.
**UI:** record/pause/stop with live waveform; transcript with speaker colours; note editor with section confidence; click-to-source; "verify" chips; sign-off bar; addendum flow after signing (signed notes are immutable; changes create addenda with audit).
**Metrics:** time-to-note, edit distance, omission/hallucination rate on golden set, sign-off time, clinician satisfaction.

### 4.3 AI Medical Coding Agent
**Inputs:** signed note, encounter metadata (visit type, place of service, provider, payer), orders, problem list.
**Capabilities:**
- Retrieval-constrained code selection: candidate generation from licensed code sets (ICD-10-CM, CPT, HCPCS Level II) using keyword + pgvector retrieval; model may choose ONLY from candidates; post-validation rejects any code not in the set or not effective on the date of service.
- **Evidence spans** for each code (exact substring match enforced), rationale, confidence.
- **E/M levelling** per current AMA/CMS guidelines (MDM or time) with component breakdown; flags documentation gaps.
- **Modifiers and bundling:** NCCI procedure-to-procedure edits, MUE limits, common modifiers (25, 59/X{EPSU}, etc.), laterality.
- **CDI queries** to clinicians for specificity/gaps (compliant, non-leading query templates).
- HCC/risk-adjustment capture as optional module later; never at the expense of accuracy.
- Learning loop: coder corrections stored for evals; no auto-learning in production without review.
**Workflow:** `note.signed` → agent run → auto-approve only if tenant threshold met and no flags → else coder queue → approved codes → `coding.approved` → Revenue agent.
**Compliance:** no upcoding incentives; periodic random audit sample forced into human review; full audit of code changes.
**Metrics:** agreement with certified coders (code-level precision/recall), E/M level accuracy, query rate, auto-approval rate, denial rate attributable to coding.

### 4.4 AI Prior Authorization Agent
**Triggers:** order created that requires authorization (rules by payer/plan/service/CPT/drug), or manual request.
**Capabilities:**
- **Need determination** from a versioned payer-rules knowledge base (payer, plan type, service/CPT/HCPCS/drug, site of service, criteria, required documents, turnaround times). Rules are data, not code, with effective dates and sources.
- **Clinical criteria matching:** for each payer criterion produce Met / Not met / Unknown with exact evidence spans from notes, labs, imaging, prior treatments; produce a gap list and tasks to obtain missing documents.
- **Packet assembly:** request form fields, clinical summary, letter of medical necessity (draft for clinician review/sign), attachments.
- **Submission** through adapters: X12 278, payer FHIR Prior Authorization APIs (the CMS interoperability and prior-authorization rule drives payer API availability from 2027, verify current dates), portal automation only as a last-resort adapter with human oversight.
- **Tracking:** status model `draft → ready_for_review → submitted → pended/info_requested → approved | partially_approved | denied → appeal_drafted → appealed → final`, SLA timers (standard vs expedited), reminders, payer response parsing.
- **Denial handling:** classify reason, draft appeal or peer-to-peer briefing, escalate to clinician; every outgoing appeal requires human approval.
- Approval details stored (auth number, valid dates, units) and linked to scheduling and claims.
**Metrics:** time to submission, first-pass approval rate, turnaround, overturn rate on appeals, staff hours saved, expired-auth incidents (target zero).

### 4.5 AI Revenue Cycle Agent
**Capabilities:**
1. **Eligibility and benefits** (270/271): pre-visit verification, coverage details, copay/deductible/coinsurance, coordination of benefits flags.
2. **Charge capture and claim build** from approved codes (837P for professional, 837I later) with correct billing/rendering provider, NPI, taxonomy, place of service, diagnosis pointers, modifiers, units, charges from the fee schedule.
3. **Claim scrubber:** deterministic rule engine (required fields, code validity and effective dates, NCCI/MUE, medical necessity LCD/NCD checks where available, authorization present, timely filing, duplicate claims, payer-specific rules) plus AI explanations and fix proposals. Rules are versioned data.
4. **Submission and tracking** through the clearinghouse adapter: 999/277CA acknowledgements, 276/277 status, resubmissions and corrected claims (frequency codes).
5. **Remittance (835) posting:** parse ERA, match payments to claims/lines, apply adjustments using **CARC/RARC** codes, post patient responsibility, detect underpayments against contract rates.
6. **Denial management:** categorize by CARC/RARC and root cause (coding, eligibility, authorization, documentation, duplicate, timely filing, medical necessity), recommend action (correct and resubmit, appeal, write-off, patient responsibility), draft appeals, route to coding/prior-auth/clinician, track appeal deadlines.
7. **A/R follow-up:** prioritized worklists by balance, age and likelihood of payment; claim-status checks; payer call/task scripts.
8. **Patient billing:** statements, balance explanations in plain language, payment plans, hosted-field payments (PCI via processor), financial assistance flags, No Surprises Act/good faith estimate support where applicable.
9. **Analytics:** clean-claim rate, first-pass acceptance, denial rate by reason/payer/provider, days in A/R, net collection rate, underpayment recovery, forecast.
**Rules:** write-offs, adjustments over a threshold and appeals require human approval; all financial actions audited; no auto-modification of codes without coder involvement.

---

## 5. Orchestration and workflows
Event-driven, durable, idempotent. Canonical flow:
```
appointment.booked → eligibility.checked → (order requires auth) → priorauth.requested
encounter.completed → scribe.draft_ready → note.signed → coding.suggested → coding.approved
→ claim.built → claim.scrubbed → claim.submitted → claim.accepted|rejected
→ remittance.received → payment.posted | claim.denied → denial.analyzed → (fix|appeal|writeoff)
→ patient.statement_sent → payment.received → account.closed
```
Rules: every transition recorded with actor (human/agent/system); handlers idempotent by `(event_id, handler)`; retries with backoff; poison messages to dead-letter with alerting; human tasks pause workflows (signals) and resume on resolution; per-tenant kill switches stop agent actions immediately.
**Case Timeline:** one patient/encounter view across all agents, built from events.

---

## 6. Data model (domain, FHIR-aligned)
Tenancy/identity: `organization`, `location`, `user`, `role_assignment`, `api_key`, `consent_record`, `feature_flag`.
Clinical/admin: `patient`, `patient_identifier`, `coverage` (FHIR Coverage), `practitioner`, `provider_schedule`, `appointment_type`, `appointment`, `waitlist_entry`, `encounter`, `transcript`, `transcript_segment`, `note`, `note_version`, `note_section`, `addendum`, `order`, `document`.
Coding: `code_system`, `code`, `code_version`, `code_suggestion`, `code_evidence_span`, `doc_query`, `edit_rule` (NCCI/MUE).
Prior auth: `payer`, `payer_plan`, `payer_rule`, `auth_request`, `auth_criterion_result`, `auth_packet`, `auth_submission`, `auth_decision`, `appeal`.
Revenue: `fee_schedule`, `claim`, `claim_line`, `claim_status_history`, `remittance`, `remittance_line`, `adjustment` (CARC/RARC), `denial`, `ar_task`, `statement`, `payment`, `payment_plan`.
Platform: `conversation`, `message`, `ai_run` (provider, model, prompt version, tokens, latency, cost, region, redacted io), `review_task`, `event_outbox`, `audit_log`, `notification`, `eval_run`, `eval_case`.
Rules: UUID primary keys; `created_at/updated_at`; soft-delete only where law permits; PHI columns flagged for field-level encryption; indices on `(org_id, …)`; partition large append-only tables.

---

## 7. UI/UX specification

### 7.1 Applications
1. **Staff web app** (role-based): the main product.
2. **Patient widget/portal:** embeddable chat plus simple portal pages (appointments, forms, balance).
3. **Admin console:** tenant settings, users, agents/flags, thresholds, analytics, audit.
4. **Platform console (internal):** tenant provisioning, health, eval dashboards (later).

### 7.2 Design principles for clinical/administrative software
Speed over decoration; density with clarity; keyboard-first for staff; one primary action per screen; always show *why* (evidence, confidence, source); never hide AI involvement; undo/safe defaults; no dead ends; accessible by default (WCAG 2.2 AA); calm, professional visual tone; consistent patterns across the five agents.

### 7.3 Design system
Teal primary `#0F766E`, indigo AI accent `#4F46E5`, semantic success/warning/danger/info, neutral slate scale; Inter (self-hosted) plus a monospace for codes/IDs; 8-pt grid; 12px radius cards; light and dark themes via CSS variables; design tokens in one file; components from shadcn/ui, documented in **Storybook**; icons from lucide; charts with Recharts; motion minimal and respects reduced-motion.
Standard components: AppShell, Sidebar (grouped by agent), TopBar (org/location switcher, search, notifications, user menu), DataTable (sort/filter/saved views/bulk actions/export), Worklist, EvidenceViewer (source text with highlighted spans), SplitEditor, ConfidenceBadge, AiLabel, StatusChip, Timeline, ReviewDrawer, EmptyState, ErrorState, Skeletons, CommandPalette, Toasts, ConfirmDialog, FormKit.

### 7.4 Screens (minimum)
- **Home dashboard** per role (worklist counts, "needs attention", SLA risks, KPIs).
- **Receptionist:** live conversations, conversation view with action chips, escalations, calendar (day/week by provider/location), appointment drawer, waitlist, reminders log, FAQ/knowledge editor, widget settings.
- **Scribe:** encounters list, record screen, split transcript/note editor, summary and letters, signing, addenda, template manager.
- **Coding:** queue, evidence viewer with code list, E/M calculator view, query inbox (for clinicians), audit sample.
- **Prior Auth:** worklist board, request detail (criteria checklist, packet preview, timeline), payer rules browser, appeals editor.
- **Revenue:** claims list/detail, scrubber results, submissions/acks, remittances, denial workbench, A/R worklists, statements, payments, analytics.
- **Patient 360 / Case Timeline.**
- **Review queue**, **Audit log**, **Admin** (users, roles, locations, agents, thresholds, consent texts, templates, integrations status), **Analytics/ROI**.
- **Patient widget:** chat, quick actions, consent screen, language toggle, accessible mobile-first layout.
Each screen needs: loading, empty, error and permission-denied states; keyboard support; responsive behaviour; test IDs for E2E.

---

## 8. US country pack (content to implement)
- Locale `en-US` (and `es-US`), currency USD, time zones per location.
- Emergency text: 911; crisis: 988.
- Consent texts: HIPAA notice acknowledgement, AI-use disclosure, recording consent (state variants), SMS (TCPA) opt-in.
- Code sets: ICD-10-CM, CPT (licensed), HCPCS II, NDC/RxNorm (as needed), POS codes, modifier tables, NCCI/MUE tables (public CMS data), CARC/RARC (X12 code lists).
- Payer catalogue: fictional demo payers for development (e.g. "Northwind Health Plan", "Summit Medicare Advantage", "State Medicaid Demo") with rules; real payers added per customer.
- Claim formats: X12 837P (5010), 835, 270/271, 276/277, 278, 999/277CA.
- Identifier fields: member ID, group number, NPI, TIN, taxonomy; never store full SSN unless truly required (then field-level encryption).
- Regulatory flags: `hipaa`, `baa_required`, `tcpa`, `part2_sud_records` (route to restricted handling), `state_ai_disclosure_rules[state]`, `call_recording_consent[state]`.
- Demo data: synthetic patients generated with **Synthea** plus handcrafted scenarios; zero real PHI in dev/staging.

---

## 9. Non-functional requirements
| Area | Target |
|---|---|
| Availability | 99.9% monthly for staff app and API (SLO), multi-AZ |
| Performance | p95 API (non-AI) < 300 ms; chat first token < 2 s; note draft < 60 s after recording ends for a 15-minute visit |
| Scalability | Stateless api/worker; horizontal scaling; queue-based AI workloads |
| Durability | PITR backups (35 days), RPO ≤ 5 min, RTO ≤ 1 h, quarterly restore drills |
| Security | Encryption in transit/at rest, field-level encryption for PHI, secrets manager, WAF, least privilege, MFA, dependency/container scanning, annual pen test, SOC 2 readiness |
| Privacy | Data minimization, retention and deletion policies, per-tenant export, breach notification runbook |
| Observability | Structured logs without PHI, traces, metrics, SLO alerts, LLM cost/latency/quality dashboards |
| Accessibility | WCAG 2.2 AA, tested with axe and manual keyboard/screen-reader passes |
| Maintainability | Typed code, lint/format gates, ADRs, ≥80% coverage on core domain logic, documented runbooks |

---

## 10. Quality gates (every milestone)
1. Unit, integration and E2E tests green; coverage thresholds met.
2. Security checks (SAST, dependency, secrets, container) green.
3. RBAC matrix and cross-tenant isolation tests green.
4. AI: eval suite meets thresholds, safety suite 100% on blocking cases, cost/latency within budget.
5. Accessibility checks green for new screens.
6. Migrations reversible or expand/contract; staging deploy verified.
7. Docs updated (API, ADRs, runbooks, known limitations).
8. Demo script for the milestone works end to end on seeded synthetic data.
