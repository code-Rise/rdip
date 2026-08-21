# RDIP Frontend

React + TanStack Router/Query frontend for RDIP v1, rebuilt to match the
design and information architecture in `../UI/RDIP Prototype.dc.html` — the
seven screens there (Overview, Submit file, Participants, Integrations,
Documents, Issues, Configuration) map 1:1 to `src/routes/`.

No component library or chart library is used — the design is deliberately
flat (tables, KPI tiles, pill badges) to match the prototype, which contains
no chart elements at all.

## Quickstart

From the repo root: `docker compose up` (see the root `docker-compose.yml`).

Standalone:

```bash
npm install
npm run dev
```

Set `VITE_API_URL` (defaults to `http://localhost:8000`) if the backend runs
elsewhere.
