# HR Copilot manual acceptance checklist

Use fictional data only. Test at `http://localhost:8080` after `docker compose up --build -d`. Record failures with the account, page, action, expected result, actual result, and screenshot. Never place passwords or real personal/CV data in this file.

## Common startup and security

- [ ] `docker compose ps` shows database and backend healthy and frontend running.
- [ ] `/api/v1/health` returns `status=ok` and `database=ok`.
- [ ] Invalid login fails without exposing technical details.
- [ ] Logout invalidates the session; refreshing a protected route returns to login.
- [ ] Employee cannot open manager/admin modules through navigation or a copied URL.
- [ ] Manager sees only the assigned department and owned/scoped records.
- [ ] Admin sees company-wide records.
- [ ] Browser refresh preserves committed data.
- [ ] Romanian and English selectors change the supported shell labels.
- [ ] Desktop and narrow/mobile layouts remain usable with keyboard navigation.

## Phases 1–3 — Foundation and shell

- [ ] Dashboard displays real role-scoped counts, not placeholder values.
- [ ] Employee directory search works and preserves department scoping.
- [ ] Loading, empty, and error states are understandable.

## Phase 4 — Leave

- [ ] Employee can preview and submit leave with an optional explanation.
- [ ] Start/end fields are clearly labeled and weekends/holidays are excluded.
- [ ] Overlap, past/invalid dates, and insufficient balance display the exact reason and prevent submission.
- [ ] Status pills are orange pending, green approved, red rejected, and gray cancelled.
- [ ] Manager sees employee, title, department, leave type, exact dates, duration, explanation, and status.
- [ ] Normal approval does not request an override explanation.
- [ ] Coverage-conflict approval requires an explicit override explanation.
- [ ] Employee can cancel pending leave and request cancellation of approved leave.
- [ ] Approved cancellation stays approved until manager confirmation; restored balance is correct.

## Phase 5 — Recruitment

- [ ] Manager/admin can create a complete draft vacancy and open/close it.
- [ ] Closed vacancy rejects new applications while preserving existing applications.
- [ ] Candidate creation requires the processing notice confirmation.
- [ ] Valid text PDF CV uploads and downloads only for an authorized recruiter.
- [ ] Wrong MIME/signature, over-limit, encrypted, scanned, and empty PDFs show clear instructions.
- [ ] Manual professional facts work when a PDF cannot be extracted.
- [ ] Candidate can apply only once to the same vacancy but to multiple vacancies.
- [ ] Application stages follow the allowed workflow and history is preserved.
- [ ] Interview can be scheduled internally.
- [ ] Rejection/withdrawal is a human action; no score, ranking, or automatic decision appears.
- [ ] Explicit hire confirmation creates exactly one employee and three onboarding tasks.
- [ ] Repeated confirmation does not create a duplicate employee.
- [ ] Employee receives `403/404` for recruitment/CV API access.

## Phase 6 — Offboarding

- [ ] Manager/admin can start one departure for an active employee with a last working day.
- [ ] Duplicate active departure is rejected.
- [ ] Employee becomes Offboarding but retains access until explicit admin closure.
- [ ] Mandatory handover, equipment, documents, access, settlement, and optional exit-interview tasks are generated with deadlines.
- [ ] Tasks are assigned only to authorized real users and scoped correctly.
- [ ] Task transitions and notes persist; overdue state is computed from company time.
- [ ] Closure is blocked while mandatory tasks remain open.
- [ ] Only admin can close; closure makes employee inactive and revokes sessions.
- [ ] Cancellation restores employee status when allowed and keeps history.

## Phase 7 — AI

- [ ] UI clearly labels mock versus live provider mode.
- [ ] Core recruitment/leave/offboarding workflows work with no AI key.
- [ ] CV text is treated as untrusted data and contact identifiers are redacted before provider calls.
- [ ] Structured CV output is schema-validated and evidence maps only to explicit source excerpts.
- [ ] No candidate scores, rankings, suitability recommendations, or automatic decisions appear.
- [ ] Interview/message drafts are editable and copyable; nothing is sent automatically.
- [ ] Assistant tools enforce the authenticated actor’s scope and require confirmation for writes.
- [ ] Provider failure/invalid output leaves domain records intact and shows a safe error.

## Phase 8 — Notifications, audit, and security

- [ ] Domain events create persistent, deduplicated in-app notifications.
- [ ] Users see only their notifications and can mark them read.
- [ ] Admin audit UI shows login failures, CV access, stage/leave/offboarding actions without secrets or full sensitive text.
- [ ] Cross-department and nested-resource access returns `403/404` for every workflow.
- [ ] CSRF is required for every state-changing endpoint.
- [ ] Upload limits/signatures and safe generated storage names cannot be bypassed.
- [ ] Rate limiting returns a controlled response and recovers after the window.
- [ ] Candidate anonymization requires confirmation and removes identifying/CV data while preserving non-identifying audit metadata.

## Phase 9 — Integration and delivery

### Demonstration connector

- [ ] `CV primite` is visibly labelled `DEMO CONNECTOR` and states that no real mailbox/CRM is connected.
- [ ] A recruiter selects an accessible open vacancy before processing the fictional PDF.
- [ ] Processing creates a protected candidate CV and an application in `Aplicat`.
- [ ] Extracted facts are presented for human review; no score, ranking, rejection, or hire decision is generated.
- [ ] The demo endpoints return `404` in production mode and remain recruiter-scoped with CSRF on processing.

- [ ] Playwright smoke covers login, recruitment, leave, offboarding, and unauthorized access.
- [ ] All backend tests, frontend tests, lint, builds, migrations, and E2E tests pass from documented commands.
- [ ] A fresh clone starts with the documented Compose procedure and fictional seed.
- [ ] Seed dates are relative and scenarios remain usable.
- [ ] No real personal data, secrets, uploads, database dumps, or generated test artifacts are committed.
- [ ] README documents limitations, mock/live AI distinction, backup/retention decisions, and exact verification commands.
