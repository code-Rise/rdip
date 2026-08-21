from django.db import models
from simple_history.models import HistoricalRecords

from apps.core.models import TimeStampedModel
from apps.participants.models import Participant


class BaselineMethod(models.TextChoices):
    """REQ-AI-011: phased baseline rollout."""

    PREDEFINED_THRESHOLD = "predefined_threshold", "Predefined Threshold (Release 1)"
    ROLLING_HISTORICAL = "rolling_historical", "Rolling Historical Baseline (Release 2)"
    PEER_GROUP = "peer_group", "Peer-Group Comparison (Release 3)"


class AlertStatus(models.TextChoices):
    """SRS 9.3 AI Alert Status lifecycle."""

    GENERATED = "generated", "Generated"
    ACKNOWLEDGED = "acknowledged", "Acknowledged"
    UNDER_INVESTIGATION = "under_investigation", "Under Investigation"
    RESOLVED = "resolved", "Resolved"
    ESCALATED = "escalated", "Escalated"
    CLOSED = "closed", "Closed"


# Valid forward transitions. Generated -> Under Investigation directly is
# deliberately absent (REQ-AI-006a: must pass through Acknowledged first).
ALLOWED_TRANSITIONS = {
    AlertStatus.GENERATED: {AlertStatus.ACKNOWLEDGED},
    AlertStatus.ACKNOWLEDGED: {AlertStatus.UNDER_INVESTIGATION, AlertStatus.ESCALATED},
    AlertStatus.UNDER_INVESTIGATION: {AlertStatus.RESOLVED, AlertStatus.ESCALATED},
    AlertStatus.RESOLVED: {AlertStatus.CLOSED},
    AlertStatus.ESCALATED: {AlertStatus.UNDER_INVESTIGATION, AlertStatus.RESOLVED},
    AlertStatus.CLOSED: set(),  # REQ-AI-006c: closed alerts are read-only, cannot be reopened
}


class AlertSettings(TimeStampedModel):
    """Singleton: Technical/Admin-configurable AI alert thresholds
    (REQ-AI-006b, REQ-AI-012). Settings module writes to row pk=1."""

    escalation_threshold_days = models.PositiveSmallIntegerField(default=3)
    default_deviation_sensitivity_percent = models.PositiveSmallIntegerField(default=25)

    class Meta:
        db_table = "ai_alert_settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class AIAlert(TimeStampedModel):
    """SRS 5.9 AI Decision Support — advisory, explainable, never
    automated-decisioning (REQ-AI-002)."""

    participant = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name="ai_alerts")
    indicator = models.CharField(max_length=255, help_text="e.g. submission error rate, failure rate change")
    baseline_value = models.FloatField()
    current_value = models.FloatField()
    deviation_percent = models.FloatField()
    recommended_investigation_area = models.TextField()
    baseline_method = models.CharField(
        max_length=25, choices=BaselineMethod.choices, default=BaselineMethod.PREDEFINED_THRESHOLD
    )
    status = models.CharField(max_length=25, choices=AlertStatus.choices, default=AlertStatus.GENERATED)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolution_summary = models.TextField(blank=True)
    source_reference = models.CharField(
        max_length=255, blank=True, help_text="Drill-down link/id to the underlying data."
    )

    history = HistoricalRecords()

    class Meta:
        db_table = "ai_alerts"
        indexes = [
            models.Index(fields=["participant", "status"]),
            models.Index(fields=["status", "acknowledged_at"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.indicator} — {self.participant.name} [{self.status}]"


class AlertNote(TimeStampedModel):
    """REQ-AI-006: every status transition requires a mandatory note."""

    alert = models.ForeignKey(AIAlert, on_delete=models.CASCADE, related_name="transition_notes")
    author = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True)
    from_status = models.CharField(max_length=25, choices=AlertStatus.choices)
    to_status = models.CharField(max_length=25, choices=AlertStatus.choices)
    note = models.TextField()

    class Meta:
        db_table = "ai_alert_notes"
        ordering = ["created_at"]
