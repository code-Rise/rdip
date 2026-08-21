from django.db import models

from apps.core.models import TimeStampedModel


class NotificationEvent(models.TextChoices):
    """SRS 13 Notifications matrix."""

    INTEGRATION_FAILED = "integration_failed", "Integration fails"
    SUBMISSION_OVERDUE = "submission_overdue", "Participant submission overdue"
    SUBMISSION_REJECTED = "submission_rejected", "Compliance submission rejected"
    SUBMISSION_APPROVED = "submission_approved", "Compliance submission approved"
    INCIDENT_CREATED = "incident_created", "Incident created"
    INCIDENT_REMEDIATION_OVERDUE = "incident_remediation_overdue", "Incident remediation overdue"
    GOVERNANCE_ACTION_DUE_7D = "governance_action_due_7d", "Governance action item due in 7 days"
    GOVERNANCE_ACTION_DUE_1D = "governance_action_due_1d", "Governance action item due in 1 day"
    GOVERNANCE_ACTION_OVERDUE = "governance_action_overdue", "Governance action item overdue"
    USER_INVITED = "user_invited", "New user invited"
    USER_ROLE_CHANGED = "user_role_changed", "User role changed"
    AI_ALERT_GENERATED = "ai_alert_generated", "AI alert generated"
    REPORT_GENERATED = "report_generated", "Scheduled report generated"
    PASSWORD_RESET_REQUESTED = "password_reset_requested", "Password reset requested"


class Notification(TimeStampedModel):
    """REQ-NOTIF-001..005: in-app notification bell entries."""

    recipient = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name="notifications")
    event = models.CharField(max_length=40, choices=NotificationEvent.choices)
    title = models.CharField(max_length=255)
    body = models.TextField(blank=True)
    link = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        db_table = "notifications"
        indexes = [
            models.Index(fields=["recipient", "is_read"]),
            models.Index(fields=["created_at"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.event} -> {self.recipient.email}"


class WebhookDeliveryLog(TimeStampedModel):
    """Sprint 2 item 6: proof that Django -> n8n webhook calls fire and are
    logged, independent of whether n8n/Slack/Email actually accepted them."""

    event = models.CharField(max_length=40, choices=NotificationEvent.choices)
    target_url = models.CharField(max_length=500)
    payload = models.JSONField(default=dict)
    success = models.BooleanField(default=False)
    response_status = models.PositiveSmallIntegerField(null=True, blank=True)
    response_body = models.TextField(blank=True)
    error = models.TextField(blank=True)

    class Meta:
        db_table = "webhook_delivery_logs"
        indexes = [models.Index(fields=["event", "success", "created_at"])]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.event} -> {self.target_url} [{'ok' if self.success else 'failed'}]"
