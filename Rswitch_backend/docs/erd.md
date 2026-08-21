# RDIP core data model — ERD

Sprint 2 item 5 deliverable. Reflects the tables actually created by the
migrations under `apps/*/migrations/0001_initial.py`, reconciled with the
SRS data model (Section 10) and the RSwitch-supplied Participant/FSP-code
sample data (`documentation/Data Requirements-Solide AUCA (1).docx`).

Every FK below is indexed by Django by default; additional composite
indexes (participant+status, due_date, etc.) and the `pg_trgm` GIN index
on `participants.name` are listed under **Indexing strategy**.

```mermaid
erDiagram
    USER ||--o{ INCIDENT : "raises / assigned"
    USER ||--o{ AI_ALERT_NOTE : authors
    USER ||--o{ USER_AUDIT_LOG : "acts on"
    USER ||--o| MFA_DEVICE : has

    PARTICIPANT ||--o{ PARTICIPANT_NOTE : has
    PARTICIPANT ||--o{ INTEGRATION : has
    PARTICIPANT ||--o{ COMPLIANCE_REQUIREMENT : has
    PARTICIPANT ||--o{ COMPLIANCE_DOCUMENT : has
    PARTICIPANT ||--o{ INCIDENT : has
    PARTICIPANT ||--o{ AI_ALERT : has

    INTEGRATION ||--o{ PIPELINE_JOB : runs

    COMPLIANCE_REQUIREMENT ||--o{ SUBMISSION : has
    SUBMISSION }o--o| SUBMISSION : supersedes

    INCIDENT ||--o{ REMEDIATION_ACTION : has

    GOVERNANCE_COMMITTEE ||--o{ COMMITTEE_MEMBERSHIP : has
    GOVERNANCE_COMMITTEE ||--o{ MEETING : holds
    GOVERNANCE_COMMITTEE ||--o{ GOVERNANCE_DOCUMENT : owns
    MEETING ||--o{ ACTION_ITEM : produces
    MEETING }o--o| GOVERNANCE_DOCUMENT : "minutes_document"
    PARTICIPANT ||--o{ ACTION_ITEM : "owner_participant"
    USER ||--o{ ACTION_ITEM : "owner_user"

    AI_ALERT ||--o{ AI_ALERT_NOTE : "transition notes"

    REPORT }o--o| USER : "generated_by"
    REPORT_SCHEDULE }o--o{ USER : recipients

    NOTIFICATION }o--|| USER : recipient

    PARTICIPANT {
        bigint id PK
        string name UK
        string short_name
        string fsp_code UK "RSwitch switch reference code"
        int legacy_participant_id UK "source-system participantId"
        string institution_type
        string region
        date registration_date
        string status "active/inactive/suspended"
        bool is_active "legacy trade-eligibility flag"
        float risk_score "nullable, min 3mo history"
    }

    INTEGRATION {
        bigint id PK
        bigint participant_id FK
        string source_name
        string integration_mode
        text endpoint_url "Fernet-encrypted"
        text credentials "Fernet-encrypted"
        string status "connected/degraded/disconnected/maintenance/not_configured"
        datetime last_sync_at
    }

    PIPELINE_JOB {
        bigint id PK
        bigint integration_id FK
        string status "running/completed/failed/queued/paused"
        int records_processed
        int error_count
    }

    COMPLIANCE_REQUIREMENT {
        bigint id PK
        bigint participant_id FK
        string requirement_name
        date due_date
        string submission_status
    }

    SUBMISSION {
        bigint id PK
        bigint requirement_id FK
        bigint supersedes_id FK "nullable, prior failed attempt"
        string status
        json validation_errors
    }

    COMPLIANCE_DOCUMENT {
        bigint id PK
        bigint participant_id FK
        string document_type
        date expiry_date
        string status "on_file/missing/expiring_soon/expired"
    }

    INCIDENT {
        bigint id PK
        bigint participant_id FK
        string severity
        string status
        date remediation_due_date
    }

    AI_ALERT {
        bigint id PK
        bigint participant_id FK
        string indicator
        float deviation_percent
        string status "generated/acknowledged/under_investigation/resolved/escalated/closed"
    }

    USER {
        bigint id PK
        string email UK
        string role "compliance/business/technical"
        string status "active/inactive/invited"
        bool mfa_enabled
        int failed_login_count
        datetime locked_until
    }
```

## Indexing strategy

| Table | Index | Why |
|---|---|---|
| `participants` | GIN trigram on `name` (`pg_trgm`) | Fuzzy participant name search (dashboard/report filters) |
| `participants` | `(institution_type, status)`, `(region)` | Filter widgets (REQ-DASH-009) |
| `integrations` | `(participant, status)`, `(status)` | Integration health rollups |
| `pipeline_jobs` | `(status, created_at)`, `(integration, status)` | Pipeline Monitor table/filtering |
| `compliance_requirements` | `(participant, submission_status)`, `(due_date)` | Compliance calendar, overdue queries |
| `compliance_submissions` | `(requirement, status)` | Submission history per requirement |
| `compliance_documents` | `(participant, document_type)`, `(status)`, `(expiry_date)` | Document repository lookups, expiry alerts |
| `incidents` | `(participant, status)`, `(severity, status)` | Incident dashboards |
| `ai_alerts` | `(participant, status)`, `(status, acknowledged_at)` | Alert queues, auto-escalation sweep |
| `governance_action_items` | `(status, due_date)` | Overdue action item dashboard (REQ-GOV-007) |
| `users` | `(role, status)` | RBAC-scoped user listings |
| `notifications` | `(recipient, is_read)`, `(created_at)` | Notification bell |
| `webhook_delivery_logs` | `(event, success, created_at)` | n8n webhook execution audit |

## Audit trail

`django-simple-history` is attached to every table that represents
material business state (`Participant`, `Integration`, `PipelineJob`,
`ComplianceRequirement`, `Submission`, `Incident`, `ComplianceDocument`,
`GovernanceDocument`, `AIAlert`, `User`) via `history = HistoricalRecords()`,
giving a row-level version history (who changed what, when) without a
hand-rolled audit table per model. User-management actions (invite, role
change, deactivate) additionally get an explicit `UserAuditLog` entry
(REQ-USR-006), since those are cross-cutting actions rather than a single
model's field history.

## Regenerating this diagram from the live schema

```
python manage.py graph_models -a -g -o docs/erd-full.png   # requires django-extensions + graphviz, optional
```

This hand-authored Mermaid version is the source of truth for review
(renders in GitHub/GitLab and this repo's docs tooling without extra
binary dependencies); the `graph_models` command is available for a full
auto-generated diagram of every field once `django-extensions` and
`pygraphviz`/`graphviz` are installed locally.
