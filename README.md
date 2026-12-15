# HR Copilot

HR Copilot is the single-company HR administration MVP defined by [HR_Copilot_GDD.md](HR_Copilot_GDD.md). It covers authenticated role-scoped employee data, recruitment, leave, offboarding, persistent in-app notifications, audit history, and an optional grounded AI assistant. Humans retain every approval and employment decision.

## Run with Docker Compose

Requirements: Docker Desktop/Engine with Compose v2 and hardware virtualization enabled.

```powershell
Copy-Item .env.example .env
notepad .env
docker compose up --build -d
docker compose exec backend python -m app.seed
Invoke-RestMethod 'http://localhost:8080/api/v1/health'
```

Set unique local values for `POSTGRES_PASSWORD`, `JWT_SECRET`, and every `DEMO_*_PASSWORD` before startup. Open <http://localhost:8080>. The expected health response is `{"status":"ok","database":"ok"}`. The backend automatically runs all Alembic migrations before serving.

Fictional demo accounts are `ana.popescu@example.com` (admin), `mihai.ionescu@example.com` and `elena.rusu@example.com` (managers), and `victor.munteanu@example.com` and `daniel.lupu@example.com` (employees). Passwords exist only in `.env`. To change existing demo passwords, run `docker compose exec backend python -m app.seed --reset-passwords`.

Stop without deleting data using `docker compose down`. `docker compose down --volumes` intentionally deletes the local database and is destructive.

## Architecture and security

- React, TypeScript, Vite, Tailwind, React Router and TanStack Query; Nginx serves the production build and same-origin `/api` proxy.
- FastAPI, Pydantic, SQLAlchemy and Alembic with PostgreSQL 17.
- Argon2id passwords; short-lived JWT in an HttpOnly `SameSite=Strict` cookie; persistent revocable sessions; CSRF protection on writes; server-side RBAC and ownership checks.
- Private generated CV filenames, authenticated downloads, PDF signature/text/size validation, anonymization with confirmation, scoped audit events and rate limits.
- Deterministic backend services own leave arithmetic, balances, coverage and workflow transitions. AI never approves, ranks, rejects or hires.

## AI modes

`AI_MODE=mock` is the default and needs no credential. Mock output is visibly labeled. For the optional real provider path set `AI_MODE=live`, `OPENAI_API_KEY`, and `OPENAI_MODEL`; it uses the official OpenAI Python SDK and Responses API. CV text is locally extracted, best-effort redacted, and sent only after explicit confirmation. The live path has not been verified in this repository without a user-supplied key; core workflows remain available when AI is unavailable.

## Verification

Backend, from `backend/`:

```powershell
python -m pip install -e ".[dev]"
ruff format --check .
ruff check .
pytest -q
python -m compileall -q app migrations tests
alembic check
```

Frontend, from `frontend/`:

```powershell
npm ci
npm run lint
npm test
npm run build
npm audit --audit-level=low
npx playwright install chromium
$env:E2E_BASE_URL='http://localhost:8080'
$env:DEMO_MANAGER_PASSWORD='<value from root .env>'
$env:DEMO_EMPLOYEE_PASSWORD='<value from root .env>'
npm run test:e2e
```

The complete manual role/workflow checklist is [docs/MANUAL_ACCEPTANCE_CHECKLIST.md](docs/MANUAL_ACCEPTANCE_CHECKLIST.md). Actual phase verification results are recorded in [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md).

## Demo video

### Simulated incoming CV

The recruitment page includes a development-only **CV primite** demo connector. It simulates three distinct sources (Rabota.md, LinkedIn Jobs, and a careers mailbox), stores generated fictional PDFs, extracts professional facts through the configured mock/live provider, and creates applications for human review. It does not connect to those external services, and the route is unavailable when `APP_ENV=production`. A production integration would require an authorized webhook/API, sender validation, consent and retention policy, malware scanning, idempotency, and operational monitoring.

With the stack running, create a short desktop WebM from `frontend/`:

```powershell
$env:E2E_BASE_URL='http://localhost:8080'
$env:DEMO_MANAGER_PASSWORD='<value from root .env>'
npm run demo:video
```

The recording is written under `frontend/demo-video-output/`. A Romanian voice-over script and timing guide is available in [docs/DEMO_VIDEO_SCRIPT.md](docs/DEMO_VIDEO_SCRIPT.md). Generated videos are ignored by Git because they may contain local demo state.

## Boundaries

This is an MVP, not a legal-compliance or complete HR replacement. Payroll, real email delivery, public job publishing, OCR, electronic signatures, external calendar sync and automatic external account revocation are intentionally excluded. Demo leave values are fictional policy assumptions. Notifications are internal only. Production retention and regulatory policy require company review.
