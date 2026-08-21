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
