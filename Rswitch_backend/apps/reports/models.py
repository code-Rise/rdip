from django.db import models

from apps.core.models import TimeStampedModel


class ReportType(models.TextChoices):
    """SRS 14: Section titles map 1:1 to REQ-RPT-001 categories."""

    COMPLIANCE_SUMMARY = "compliance_summary", "Compliance Summary"
    INTEGRATION_HEALTH = "integration_health", "Integration Health"
    PARTICIPANT_PERFORMANCE = "participant_performance", "Participant Performance"
    FINANCIAL_INCLUSION = "financial_inclusion", "Financial Inclusion"
    INCIDENT_REPORT = "incident_report", "Incident Report"
    GOVERNANCE_ACTION_ITEMS = "governance_action_items", "Governance Action Items"


class ReportFormat(models.TextChoices):
    XLSX = "xlsx", "Excel"
    CSV = "csv", "CSV"


def report_file_upload_path(instance, filename):
    return f"reports/{instance.report_type}/{filename}"


class Report(TimeStampedModel):
    """SRS 10 / 19.6 — a generated, downloadable report artifact."""

    report_type = models.CharField(max_length=30, choices=ReportType.choices)
    name = models.CharField(max_length=255)
    format = models.CharField(max_length=10, choices=ReportFormat.choices, default=ReportFormat.XLSX)
    filters = models.JSONField(default=dict, blank=True)
    file = models.FileField(upload_to=report_file_upload_path, blank=True, null=True)
    generated_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="+")

    class Meta:
        db_table = "reports"
        indexes = [models.Index(fields=["report_type", "created_at"])]
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class ReportScheduleFrequency(models.TextChoices):
    DAILY = "daily", "Daily"
    WEEKLY = "weekly", "Weekly"
    MONTHLY = "monthly", "Monthly"


class ReportSchedule(TimeStampedModel):
    """REQ-RPT-005: recurring reports with automatic email delivery."""

    report_type = models.CharField(max_length=30, choices=ReportType.choices)
    frequency = models.CharField(max_length=10, choices=ReportScheduleFrequency.choices)
    filters = models.JSONField(default=dict, blank=True)
    recipients = models.ManyToManyField("users.User", related_name="report_schedules", blank=True)
    created_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="+")
    is_active = models.BooleanField(default=True)
    last_run_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "report_schedules"
        indexes = [models.Index(fields=["report_type", "is_active"])]
