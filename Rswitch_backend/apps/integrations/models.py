from django.db import models
from simple_history.models import HistoricalRecords

from apps.core.fields import EncryptedTextField
from apps.core.models import TimeStampedModel
from apps.participants.models import Participant


class IntegrationMode(models.TextChoices):
    MANUAL = "manual", "Manual Upload"
    AUTOMATED_API = "automated_api", "Automated API"


class IntegrationStatus(models.TextChoices):
    """Matches the RSwitch-supplied sample data for the Integrations
    feature (Connected / Degraded / Disconnected / Maintenance)."""

    CONNECTED = "connected", "Connected"
    DEGRADED = "degraded", "Degraded"
    DISCONNECTED = "disconnected", "Disconnected"
    MAINTENANCE = "maintenance", "Maintenance"
    NOT_CONFIGURED = "not_configured", "Not Configured"


class Integration(TimeStampedModel):
    """SRS 10.2 Integration Configuration."""

    participant = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name="integrations")
    source_name = models.CharField(max_length=150, help_text='e.g. "Core Banking", "Mobile Money"')
    integration_mode = models.CharField(max_length=20, choices=IntegrationMode.choices)
    endpoint_url = EncryptedTextField(blank=True, default="")
    credentials = EncryptedTextField(blank=True, default="")
    schedule_cron = models.CharField(max_length=100, blank=True, help_text='e.g. "0 0 * * *"')
    status = models.CharField(
        max_length=20, choices=IntegrationStatus.choices, default=IntegrationStatus.NOT_CONFIGURED
    )
    last_sync_at = models.DateTimeField(null=True, blank=True)
    last_sync_records = models.PositiveIntegerField(default=0)
    last_sync_errors = models.PositiveIntegerField(default=0)
    notes = models.CharField(max_length=255, blank=True)

    history = HistoricalRecords()

    class Meta:
        db_table = "integrations"
        indexes = [
            models.Index(fields=["participant", "status"]),
            models.Index(fields=["status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["participant", "source_name"], name="unique_integration_per_source"
            ),
        ]

    def __str__(self):
        return f"{self.participant.name} — {self.source_name}"


class PipelineJobStatus(models.TextChoices):
    RUNNING = "running", "Running"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"
    QUEUED = "queued", "Queued"
    PAUSED = "paused", "Paused"


class PipelineJob(TimeStampedModel):
    """SRS 5.4 Pipeline Monitor. Only aggregate counts/metadata — never
    individual customer-level transaction records (REQ-PIPE-010)."""

    integration = models.ForeignKey(Integration, on_delete=models.CASCADE, related_name="pipeline_jobs")
    job_name = models.CharField(max_length=150)
    status = models.CharField(
        max_length=20, choices=PipelineJobStatus.choices, default=PipelineJobStatus.QUEUED
    )
    progress_percent = models.PositiveSmallIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    records_processed = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)
    execution_log = models.TextField(blank=True, help_text="Step-by-step execution log (REQ-PIPE-004).")

    history = HistoricalRecords()

    class Meta:
        db_table = "pipeline_jobs"
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["integration", "status"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.job_name} [{self.status}]"

    @property
    def duration_seconds(self):
        if self.started_at and self.finished_at:
            return (self.finished_at - self.started_at).total_seconds()
        return None
