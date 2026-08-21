# RDIP — RSwitch Data Intelligence Platform (v1)

A monorepo replacing RSwitch's email-based transaction reporting with
structured, validated uploads, plus integration monitoring, a compliance
document repository, and issue tracking.

- `Rswitch_backend/` — FastAPI + SQLModel + PostgreSQL + MinIO
- `RSwitch_frontend/` — React + TanStack Router/Query, no component/chart library
- `UI/RDIP Prototype.dc.html` — the design and information-architecture reference both apps are built against

## Scope

v1 is four modules only: Data Ingestion, Integrations Monitor, Compliance
Document Repository, and Reporting & Issue Tracking. AI/ML detection,
automated API pulls, financial inclusion analytics, and governance are
explicitly out of scope for this codebase — governance in particular is a
separate, smaller coordination project, not a module here.

## Quickstart

```bash
docker compose up
```

- Frontend: http://localhost:5183
- Backend API docs: http://localhost:8010/docs
- MinIO console: http://localhost:9003

Ports are non-default (5183/8010/9002-9003) to avoid clashing with other
projects' containers already running on this machine — change them freely
in `docker-compose.yml` if that's not a concern in your environment.

A default admin user is seeded on first backend startup:
`admin@rswitch.rw` / `changeme123`.

## Access model

Two tiers, enforced server-side (not just hidden in the UI):

- **Staff** (Compliance / Business / Board / Technical) see the whole
  network. Which staff screens look detailed vs. high-level is a frontend
  choice tied to the role switcher in the header — Board gets the trend
  dashboard, everyone else gets the detail tables. There's no backend
  distinction between staff sub-roles yet.
- **Participant** logins are hard-scoped to exactly one participant —
  every endpoint filters to that participant's id server-side regardless
  of what the client asks for, and the frontend shows only their own
  submissions, documents, and issues (read-only; uploads and status
  changes stay staff-only, matching the original "participant or staff on
  their behalf" ingestion model).

## Demo data

`docker exec <backend-container> python -m app.seed_demo` seeds 5
participants with 6 months of real, validated submission history (run
through the actual ingestion pipeline, not fabricated numbers), varied
document/integration/issue states, and login accounts for every role:

- `admin@rswitch.rw`, `board@rswitch.rw`, `compliance@rswitch.rw` (staff, password `changeme123`)
- `ops@kvu.rw`, `ops@aks.rw`, `ops@mob.rw`, `ops@nym.rw`, `ops@rus.rw` (participant logins, password `changeme123`)
