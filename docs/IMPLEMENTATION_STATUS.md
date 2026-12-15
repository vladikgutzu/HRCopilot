# Implementation status

This checklist follows `HR_Copilot_GDD.md` section 14. A phase is not started until the preceding phase is accepted by the project owner.

## Phase 1 — Scaffold

- [x] Initialize the monorepo structure.
- [x] Compose the frontend, backend, and PostgreSQL services.
- [x] Add typed backend and frontend configuration.
- [x] Add the application and database health endpoint.
- [x] Add linting and test configuration.
- [x] Add an Alembic migration baseline.
- [x] Document exact setup and verification commands.
- [x] Exit acceptance: clean container startup verified.
- [x] Exit acceptance: Compose health checks verified against PostgreSQL.

Status: complete, verified, and accepted by the owner.

## Phase 2 — Foundation

- [x] Authentication and session lifecycle.
- [x] Permission dependencies and server-side role isolation.
- [x] Departments and employees.
- [x] Fictional seed users.
- [x] Audit infrastructure.
- [x] Exit acceptance: login and role-isolation tests pass.

Status: complete, verified, and accepted by the owner.

## Phase 3 — UI shell

- [x] Responsive routes and role-aware navigation.
- [x] Romanian/English localization dictionaries.
- [x] Dashboard and employee pages backed by real API data.
- [x] Loading, empty, and error states.
- [x] Exit acceptance: all roles see correctly scoped real data and states.

Status: complete, verified, and accepted by the owner.

## Phase 4 — Leave

- [x] Deterministic working-day and coverage service.
- [x] Balance ledger, preview, and safe transitions.
- [x] Calendar API and scoped leave UI.
- [x] Concurrent PostgreSQL approval test.
- [x] Exit acceptance: full concurrency/coverage-override UI verification.

Status: complete, verified, and accepted by the owner.

## Phase 5 — Recruitment

- [x] Vacancies, candidates, and protected PDF upload.
- [x] Applications, accessible stages, interviews, and history.
- [x] Transactional confirmed hire and onboarding tasks.
- [x] Exit acceptance: complete non-AI recruitment flow passes.

Status: complete and verified; owner authorized continuation through all remaining phases.

## Phase 6 — Offboarding

- [x] Deterministic templates, assignments, and deadlines.
- [x] Task transitions and mandatory safeguards.
- [x] Transactional closure/cancellation and session revocation.
- [x] Exit acceptance: full workflow and authorization tests pass.

Status: complete and verified; continuing to Phase 7 under owner authorization.

## Phase 7 — AI

- [x] Provider interface with clearly labeled mock/live modes.
- [x] Structured, evidence-grounded CV extraction.
- [x] Editable drafts and scoped tool calling.
- [x] Persistent assistant drawer.
- [x] Exit acceptance: all specified mocked AI fixtures pass; live smoke reported separately.

Status: complete and verified in mock mode; live provider smoke is not run because no API key is configured. Continuing to Phase 8 under owner authorization.

## Phase 8 — Notifications, audit UI, security hardening

- [x] Complete domain-event notifications and audit views.
- [x] Cross-department and nested-resource access tests.
- [x] Redaction, upload limits, CSRF, and rate limits.
- [x] Exit acceptance: unauthorized access is prevented and provider failures are safe.

Status: complete and verified; continuing to Phase 9 under owner authorization.

## Phase 9 — Integration and polish

- [x] Playwright end-to-end role-isolation and workflow smoke flows.
- [ ] Translation, responsive, and error-state polish (responsive/error states are implemented; full dictionary migration remains).
- [x] Relative fictional seed data and delivery documentation.
- [x] Exit acceptance: a fresh clone starts with one documented Compose command and all automated gates pass.

Status: in progress. Manual acceptance uses `docs/MANUAL_ACCEPTANCE_CHECKLIST.md`; optional live AI remains unverified without an API key.

Phase 9, 2026-12-14:

- Backend `ruff format --check .`, `ruff check .`, `pytest -q`, and bytecode compilation passed (default suite includes five explicitly skipped live tests).
- Frontend `npm run lint`, `npm test` (2 tests), and `npm run build` passed.
- `npm audit --audit-level=low` passed with 0 vulnerabilities.
- Docker Compose rebuilt successfully; PostgreSQL and backend are healthy, migration `20261214_0008 (head)` is current, `alembic check` reports no drift, and proxied health returns `status=ok, database=ok`.
- Playwright passed 4/4 checks: manager workflow/assistant and employee route isolation on desktop Chromium and Pixel 7 viewport.
- The dedicated demo-video Playwright tour passed and produced a 17.5-second, 1440×900 WebM plus a Romanian narration script.
- The final demo was expanded into three real end-to-end cases: confirmed hire with onboarding tasks, employee leave preview/submission plus manager approval, and offboarding initiation with six generated tasks. The 1440×900 recording passes in 24 seconds.
- The presentation version now runs for about 1 minute 12 seconds with a visible highlighted cursor, deliberate mouse clicks, character-by-character form entry, and pauses after each business result; it remains below the two-minute limit.
- The submission-ready version runs for about 1 minute 36 seconds and adds on-screen Romanian captions for the three required cases, deterministic automation, AI limits, and the decisions retained by humans.
- Replaced the system hire prompts with an accessible in-app confirmation dialog containing job title, start date, cancel, and explicit human-confirmation actions.
- Migration `20261214_0009` normalizes legacy anonymized demo addresses so strict response validation cannot break the candidate list.
- The AI CV extraction action now requires an explicit processing confirmation and renders evidence-oriented facts for human review.
- Remaining polish: migrate workflow-page Romanian literals into the Romanian/English translation dictionary. Live OpenAI smoke remains optional and was not run because no key is configured.

## Verification log

Phase 1, 2026-12-11:

- `ruff check .` — passed.
- `pytest -q` — passed, 2 tests.
- `python -m compileall -q app migrations tests` — passed.
- `npm run lint` — passed.
- `npm test` — passed, 1 component test.
- `npm run build` — passed.
- `npm audit --audit-level=low` — passed, 0 vulnerabilities.
- `docker-compose.yml` YAML parse — passed.
- `docker compose up --build -d` — passed; PostgreSQL and backend healthy, frontend started.
- `docker compose ps` — passed; all three services remained running and backend/database were healthy.
- `GET http://localhost:8080/api/v1/health` — passed through the same-origin frontend proxy with `{"status":"ok","database":"ok"}`.
- `docker compose exec -T backend alembic current` — passed against PostgreSQL; migration `20261211_0001 (head)` is current.

Phase 2, 2026-12-13:

- `ruff check .` — passed.
- `pytest -q` — passed, 5 tests covering health, Argon2id login, persistent session/logout, CSRF, RBAC, and department scoping.
- `python -m compileall -q app migrations tests` — passed.
- `npm run lint`, `npm test`, `npm run build` — passed; Phase 2 introduces no UI beyond the existing shell.
- `docker compose build backend` and `docker compose up -d` — passed; backend and PostgreSQL healthy.
- `alembic current` — PostgreSQL is at `20261213_0002 (head)`.
- Fictional seed — created 3 departments, 8 employees, and 5 accounts; second run safely skipped.
- Manager HTTP isolation — returned 3 employees from own department and `403` for `/users`.
- Employee HTTP isolation — returned only the employee's own record.
- CSRF logout — passed; the revoked cookie/session returned `401` on subsequent `/auth/me`.

Phase 3, 2026-12-13:

- `ruff check .` and `pytest -q` — passed, 5 backend tests including scoped dashboard counts.
- `npm run lint` — passed.
- `npm test` — passed, 2 component tests covering unauthenticated login and employee navigation restrictions.
- `npm run build` — passed.
- `docker compose up --build -d` — passed; complete stack rebuilt and healthy.
- `alembic check` — passed with no new upgrade operations.
- Live manager verification — dashboard returned 3 active staff and employee directory returned 3 department-scoped records.
- Live frontend verification — HTTP 200; Romanian login, responsive manager dashboard, and responsive employee directory visually inspected at the mobile viewport.

Phase 4, 2026-12-13:

- `ruff check .` and `pytest -q` — passed, 7 tests.
- `npm run lint`, `npm test`, `npm run build` — passed.
- Migration `20261213_0003` applied; `alembic check` reported no drift.
- Real PostgreSQL flow passed: 5 working days preview, employee submission, manager approval, employee approved-cancellation blocked with `403`, manager cancellation completed.
- Ledger charge/restore idempotency and holiday/weekend arithmetic pass unit tests.
- Status pills now use semantic colors (pending orange, approved green, rejected red, cancelled gray).
- Approved employee cancellation request verified: approval remains active, `cancellation_requested=true`, and manager confirmation is required; migration `20261213_0004` is current with no drift.
- Live PostgreSQL concurrency test passed: simultaneous manager/admin approval produced one `200` and one `409`, leaving one approved request and one ledger charge.
- Coverage warnings are returned by preview/approval services; the manager approval UI captures and submits the required override reason.
- Final verification: backend `ruff check .`, `ruff format --check .`, and `pytest -q` passed (7 tests, 1 live test skipped in the default suite); the explicit live test passed separately.
- Final verification: frontend `npm run lint`, `npm test` (2 tests), and `npm run build` passed.
- Leave requests now capture and display an optional employee explanation (maximum 1000 characters).
- Preview now returns typed blocking reasons for overlapping dates and insufficient balance; the UI displays the reason and disables submission. Date-validation API errors are shown inline.
- Manager/admin request cards show employee identity, e-mail, title, department, leave type, labeled dates, duration, creation timestamp, explanation, and decision details.
- Coverage override text is requested only after the backend reports a real coverage conflict, not for every approval.

Phase 5, 2026-12-14:

- Added scoped vacancies, candidates, applications, stage history, interviews, confirmed hire, and onboarding tasks.
- Added protected generated-name CV storage; PDF MIME, signature, encryption, text content, and 10 MB limit are enforced. Scanned/empty PDFs return manual-entry guidance.
- Candidate CV download is authenticated and department/ownership scoped; employee access returns `403` and CV access is audited without logging CV contents.
- Added recruitment UI for vacancy lifecycle, manual professional facts, PDF upload/download, application stages, interview scheduling, explicit hire confirmation, and visible onboarding tasks.
- Migration `20261214_0005` applied to PostgreSQL; `alembic check` reports no drift.
- Fictional seed adds two vacancies, two candidates, and one application without committing real CV data.
- Backend `ruff check .`, compile check, and default `pytest -q` passed (10 tests, 2 live tests skipped by default).
- Frontend `npm run lint`, `npm test` (2 tests), and `npm run build` passed.
- Live PostgreSQL flow passed: create/open vacancy, create candidate, upload text PDF, create application, move stages, schedule interview, offer, explicit hire, employee creation, five history events, and three onboarding tasks.

Phase 6, 2026-12-14:

- Added scoped offboarding initiation, six deterministic task templates, real authorized assignees, due dates, progress/status updates, waiver safeguards, cancellation, and admin closure.
- Closure enforces last working day and all mandatory tasks, then marks the employee inactive and revokes application sessions transactionally.
- Migration `20261214_0006` applied; `alembic check` reports no drift.
- Backend unit suite passed (12 tests; live tests excluded by default); frontend lint, 2 tests, and production build passed.
- Live PostgreSQL flow passed: initiate, reject duplicate, reject premature closure, complete mandatory tasks, close, and verify employee recruitment/offboarding access isolation.
- Manual verification for all phases is recorded in `docs/MANUAL_ACCEPTANCE_CHECKLIST.md`.

Phase 7, 2026-12-14:

- Added a provider interface with safe mock default and optional official OpenAI Responses API adapter; no key is required for startup or core workflows.
- Added contact redaction, untrusted-document boundaries, structured CV facts/evidence validation, unsupported-evidence removal, no scoring/ranking, and explicit provider-processing confirmation.
- Added editable labeled drafts, read-only scoped assistant tools (maximum five), persistent owner-scoped conversations, Romanian/English locale input, and a persistent assistant drawer.
- Migration `20261214_0007` applied; `alembic check` reports no drift.
- AI fixture/unit suite and full default suite passed; mock live flow verified mode label, persistent conversation, manager tools, and employee authorization isolation.
- Live OpenAI smoke was not run because `OPENAI_API_KEY` is intentionally not configured; this behavior remains explicitly unverified rather than fabricated.

Phase 8, 2026-12-14:

- Added persistent deduplicated notifications with per-recipient read state and UI; leave requests/decisions, applications, and offboarding task assignments emit in-transaction events.
- Added admin-only audit API/UI over append-only API events, without full CVs, passwords, tokens, restricted reasons, or prompts.
- Added login/AI request rate limiting, protected candidate anonymization with explicit confirmation and CV deletion, and additional deduplication/rate tests.
- Migration `20261214_0008` applied; `alembic check` reports no drift.
- Default backend suite, frontend lint/tests/build, and live PostgreSQL notification/read/audit/anonymization/authorization flow passed.

