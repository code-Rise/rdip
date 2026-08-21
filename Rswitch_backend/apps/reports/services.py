"""Report generation (SRS 14). Each builder returns (headers, rows) for the
report type; generate_report() writes them to an .xlsx workbook and attaches
it to the Report record."""

import io

from django.core.files.base import ContentFile
from openpyxl import Workbook

from apps.compliance.models import ComplianceRequirement, Incident
from apps.governance.models import ActionItem
from apps.integrations.models import Integration
from apps.participants.models import Participant


def _compliance_summary(filters):
    qs = ComplianceRequirement.objects.select_related("participant", "reviewed_by").all()
    if participant_id := filters.get("participant"):
        qs = qs.filter(participant_id=participant_id)
    if status := filters.get("status"):
        qs = qs.filter(submission_status=status)
    headers = [
        "Participant",
        "Requirement",
        "Due Date",
        "Submitted At",
        "Status",
        "Reviewer",
        "Rejection Reason",
    ]
    rows = [
        [
            r.participant.name,
            r.requirement_name,
            r.due_date,
            r.submitted_at,
            r.submission_status,
            r.reviewed_by.full_name if r.reviewed_by else "",
            r.rejection_reason,
        ]
        for r in qs
    ]
    return headers, rows


def _integration_health(filters):
    qs = Integration.objects.select_related("participant").all()
    if participant_id := filters.get("participant"):
        qs = qs.filter(participant_id=participant_id)
    headers = ["Participant", "Source", "Status", "Last Sync", "Records", "Errors"]
    rows = [
        [i.participant.name, i.source_name, i.status, i.last_sync_at, i.last_sync_records, i.last_sync_errors]
        for i in qs
    ]
    return headers, rows


def _participant_performance(filters):
    qs = Participant.objects.all()
    if institution_type := filters.get("institution_type"):
        qs = qs.filter(institution_type=institution_type)
    if region := filters.get("region"):
        qs = qs.filter(region=region)
    headers = ["Participant", "Type", "Region", "Risk Score", "Open Incidents", "Overdue Requirements"]
    rows = []
    for p in qs:
        open_incidents = p.incidents.exclude(status="closed").count()
        overdue = p.compliance_requirements.filter(submission_status="overdue").count()
        rows.append([p.name, p.institution_type, p.region, p.risk_score, open_incidents, overdue])
    return headers, rows


def _incident_report(filters):
    qs = Incident.objects.select_related("participant").all()
    if severity := filters.get("severity"):
        qs = qs.filter(severity=severity)
    if status := filters.get("status"):
        qs = qs.filter(status=status)
    headers = ["Incident ID", "Participant", "Severity", "Description", "Raised At", "Status", "Resolved At"]
    rows = [
        [i.id, i.participant.name, i.severity, i.description, i.created_at, i.status, i.resolved_at]
        for i in qs
    ]
    return headers, rows


def _governance_action_items(filters):
    qs = ActionItem.objects.select_related("owner_user", "owner_participant", "meeting").all()
    if status := filters.get("status"):
        qs = qs.filter(status=status)
    headers = ["Description", "Owner", "Due Date", "Status"]
    rows = [
        [
            a.description,
            a.owner_user.full_name if a.owner_user else a.owner_participant.name,
            a.due_date,
            a.status,
        ]
        for a in qs
    ]
    return headers, rows


def _financial_inclusion(filters):
    from apps.financial_inclusion.models import FinancialInclusionMetric

    qs = FinancialInclusionMetric.objects.all()
    if institution_type := filters.get("institution_type"):
        qs = qs.filter(institution_type=institution_type)
    if region := filters.get("region"):
        qs = qs.filter(region=region)
    headers = ["Institution Type", "Region", "Metric", "Value", "Data Source", "Last Updated"]
    rows = [[m.institution_type, m.region, m.metric_name, m.value, m.data_source, m.last_updated] for m in qs]
    return headers, rows


_BUILDERS = {
    "compliance_summary": _compliance_summary,
    "integration_health": _integration_health,
    "participant_performance": _participant_performance,
    "incident_report": _incident_report,
    "governance_action_items": _governance_action_items,
    "financial_inclusion": _financial_inclusion,
}


def generate_report(report):
    """Populates report.file with an .xlsx export for report.report_type."""
    builder = _BUILDERS[report.report_type]
    headers, rows = builder(report.filters or {})

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = report.report_type[:31]
    sheet.append(headers)
    for row in rows:
        sheet.append([str(cell) if cell is not None else "" for cell in row])

    buffer = io.BytesIO()
    workbook.save(buffer)
    buffer.seek(0)

    report.file.save(f"{report.report_type}-{report.id}.xlsx", ContentFile(buffer.read()), save=True)
    return report
