# RDIP Backend

Django 5.2 / DRF backend for the RSwitch Data Intelligence Platform (RDIP)
— see `documentation/RSwitch SRS (1).pdf` and
`documentation/Data Requirements-Solide AUCA (1).docx` in the repo root
for the full spec this implements against.

## Sprint 1 & 2 scope delivered

| # | Item | Where |
|---|---|---|
| 1 | Django 5.2 + DRF + django-environ + ruff + pytest | `config/settings/{base,development,staging,production,test}.py`, `pyproject.toml`, `requirements/` |
| 2 | n8n self-hosted (Docker Compose dev / ECS Fargate prod) | `docker-compose.yml`, `deploy/docker/`, `deploy/ecs/` |
| 3 | GitHub Actions: lint → test → build → deploy-dev, ECR push | `.github/workflows/ci.yml` |
| 4 | DRF ViewSets + drf-spectacular OpenAPI 3.0 (130+ operations across 67 paths) | every `apps/*/views.py` + `apps/*/urls.py`, schema at `/api/schema/`, docs at `/api/docs/` |
| 5 | Core tables, indexing, `django-simple-history` audit, `pg_trgm` search | `apps/*/models.py`, `docs/erd.md` |
| 6 | Django → n8n → Slack/Email webhook prototype | `apps/notifications/`, `deploy/n8n/rdip-notifications-workflow.json` |

## Quickstart (Docker Compose — recommended)

```bash
cp .env.example .env          # edit FIELD_ENCRYPTION_KEY etc. for real use
docker compose up -d
docker compose exec backend python manage.py createsuperuser
```

- Django admin: http://localhost:8000/admin/
- DRF browsable API: http://localhost:8000/api/v1/
- OpenAPI docs (Swagger UI): http://localhost:8000/api/docs/
- OpenAPI schema: http://localhost:8000/api/schema/
- n8n UI: http://localhost:5679 (admin / see `docker-compose.yml`)

> Ports 5433 (Postgres) and 5679 (n8n) are used instead of the defaults
> 5432/5678 to avoid clashing with other services that may already be
> running locally — see the comments in `docker-compose.yml`.

## Quickstart (local Python, no Docker for the app)

```bash
python -m venv .venv
source .venv/Scripts/activate   # .venv\Scripts\activate on native Windows shells
pip install -r requirements/dev.txt
cp .env.example .env
docker compose up -d db n8n     # still need Postgres + n8n
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Testing & linting

```bash
ruff check .
ruff format --check .
pytest --cov=apps --cov-report=term
```

27 tests currently cover the highest-risk logic: AI alert lifecycle
enforcement (REQ-AI-006a/006c), the composite risk score's
insufficient-history guard, submission file validation + review/approve
workflow (including recurring due-date rollover), RBAC boundaries per
role, login lockout, and the n8n webhook trigger (success, network
failure, and disabled-flag paths). Coverage is ~85%, above the SRS's 80%
target (Section 22).

## Architecture notes

- **Settings split**: `config/settings/base.py` holds everything
  environment-agnostic; `development` / `staging` / `production` / `test`
  layer environment-specific behavior on top. Every value that differs by
  environment is read via `django-environ` from the process environment
  (`.env` locally, real env vars / secrets manager in staging/prod) — see
  `.env.example` for the full list.
- **RBAC**: `apps/core/permissions.py` implements the three-role matrix
  from SRS Section 4.2/12.1 (`compliance` / `business` / `technical`) as
  composable `RolePermission` subclasses, applied per ViewSet.
- **Secrets at rest**: `apps/core/fields.py` provides a Fernet-backed
  `EncryptedTextField` used for integration credentials/endpoints and
  masked in API responses (`masked_value()`), per REQ-INTG-005 / REQ-SET-002.
- **Data model flexibility**: per SRS 10 ("all data fields ... are
  indicative"), models favor plain fields + JSON where the SRS itself
  flags a field as still-to-be-confirmed (e.g.
  `FinancialInclusionMetric`, `Submission.validation_errors`).
- **n8n webhook prototype**: `apps/notifications/services.py:trigger_n8n_webhook()`
  POSTs to n8n and unconditionally logs the attempt
  (`WebhookDeliveryLog`) — success or failure — so the execution trail is
  provable independent of whether n8n/Slack/SMTP creds are configured in
  a given environment. `apps/notifications/signals.py` wires it to
  `Incident` creation, `Integration` disconnection, and `AIAlert`
  generation. `POST /api/v1/notifications/webhook-test` (Technical/Admin
  only) fires it manually for verification.

## Repository layout

```
config/            Django project: settings, root urls, wsgi/asgi
apps/
  core/             Shared abstractions: TimeStampedModel, RBAC, encrypted fields, pagination, error envelope
  users/            Custom User model, auth (JWT + TOTP MFA), invites, audit log
  participants/     Participant catalog (Participant 360), risk scoring
  integrations/     Integration configs + Pipeline Monitor
  compliance/       Compliance requirements, submissions, incidents, document repository
  governance/       Committees, meetings, documents, action items
  ai_support/       AI alert lifecycle (advisory, never auto-decisioning)
  financial_inclusion/  Indicative inclusion metrics (Release 3 per SRS, scaffolded now)
  reports/          Report generation (.xlsx) + recurring schedules
  notifications/    In-app notifications + n8n webhook prototype
deploy/
  docker/           Postgres init script (creates n8n DB, enables pg_trgm)
  n8n/              Importable n8n workflow for the notification webhook
  ecs/              Production ECS/Fargate task definitions + README
docs/
  erd.md            Entity-relationship diagram + indexing rationale
.github/workflows/ci.yml   lint -> test -> build -> deploy-dev pipeline
```
