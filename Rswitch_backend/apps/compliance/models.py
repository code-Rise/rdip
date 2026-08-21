from django.db import models
from simple_history.models import HistoricalRecords

from apps.core.models import TimeStampedModel
from apps.participants.models import Participant


class Frequency(models.TextChoices):
    MONTHLY = "monthly", "Monthly"
    QUARTERLY = "quarterly", "Quarterly"
    ANNUAL = "annual", "Annual"
    AD_HOC = "ad_hoc", "Ad hoc"


class ComplianceSubmissionStatus(models.TextChoices):
    """SRS 9.2."""

    PENDING = "pending", "Pending"
    SUBMITTED = "submitted", "Submitted"
    VALIDATION_FAILED = "validation_failed", "Validation Failed"
    PENDING_CORRECTION = "pending_correction", "Pending Correction"
    UNDER_REVIEW = "under_review", "Under Review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    OVERDUE = "overdue", "Overdue"


class ComplianceRequirement(TimeStampedModel):
    """SRS 10.3 — one recurring obligation for a participant."""

    participant = models.ForeignKey(
        Participant, on_delete=models.CASCADE, related_name="compliance_requirements"
    )
    requirement_name = models.CharField(max_length=255)
    regulatory_reference = models.CharField(
        max_length=255, blank=True, help_text='e.g. "BNR Directive 07/2024"'
    )
    frequency = models.CharField(max_length=20, choices=Frequency.choices, default=Frequency.MONTHLY)
    due_date = models.DateField(db_index=True)
    submission_status = models.CharField(
        max_length=20,
        choices=ComplianceSubmissionStatus.choices,
        default=ComplianceSubmissionStatus.PENDING,
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)

    history = HistoricalRecords()

    class Meta:
        db_table = "compliance_requirements"
        indexes = [
            models.Index(fields=["participant", "submission_status"]),
            models.Index(fields=["due_date"]),
        ]
        ordering = ["due_date"]

    def __str__(self):
        return f"{self.requirement_name} — {self.participant.name}"


def submission_upload_path(instance, filename):
    return f"compliance/{instance.requirement.participant_id}/{instance.requirement_id}/{filename}"


class Submission(TimeStampedModel):
    """One uploaded file against a ComplianceRequirement (SRS 6.1/6.4).
    A submission either passes validation entirely or is rejected entirely
    — partial ingestion is never permitted."""

    requirement = models.ForeignKey(
        ComplianceRequirement, on_delete=models.CASCADE, related_name="submissions"
    )
    file = models.FileField(upload_to=submission_upload_path)
    reporting_period = models.CharField(max_length=50, blank=True)
    status = models.CharField(
        max_length=20,
        choices=ComplianceSubmissionStatus.choices,
        default=ComplianceSubmissionStatus.SUBMITTED,
    )
    record_count = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)
    validation_errors = models.JSONField(default=list, blank=True, help_text="Row/field-level error report.")
    uploaded_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="+")
    reviewer_notes = models.TextField(blank=True)
    supersedes = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="superseded_by",
        help_text="Prior failed/rejected attempt this resubmission corrects.",
    )

    history = HistoricalRecords()

    class Meta:
        db_table = "compliance_submissions"
        indexes = [models.Index(fields=["requirement", "status"])]
        ordering = ["-created_at"]

    def __str__(self):
        return f"Submission #{self.pk} [{self.status}]"


class IncidentSeverity(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class IncidentStatus(models.TextChoices):
    """SRS 9.4."""

    OPEN = "open", "Open"
    UNDER_INVESTIGATION = "under_investigation", "Under Investigation"
    REMEDIATION_IN_PROGRESS = "remediation_in_progress", "Remediation In Progress"
    RESOLVED = "resolved", "Resolved"
    CLOSED = "closed", "Closed"


class Incident(TimeStampedModel):
    """SRS 10.4."""

    participant = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name="incidents")
    raised_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="+")
    description = models.TextField()
    severity = models.CharField(max_length=10, choices=IncidentSeverity.choices)
    status = models.CharField(max_length=25, choices=IncidentStatus.choices, default=IncidentStatus.OPEN)
    assigned_owner = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_incidents"
    )
    remediation_due_date = models.DateField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    history = HistoricalRecords()

    class Meta:
        db_table = "incidents"
        indexes = [
            models.Index(fields=["participant", "status"]),
            models.Index(fields=["severity", "status"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"Incident #{self.pk} — {self.participant.name} [{self.severity}]"


class RemediationActionStatus(models.TextChoices):
    OPEN = "open", "Open"
    IN_PROGRESS = "in_progress", "In Progress"
    COMPLETED = "completed", "Completed"
    OVERDUE = "overdue", "Overdue"


class RemediationAction(TimeStampedModel):
    """REQ-COMP-010: remediation action items for unresolved incidents."""

    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="remediation_actions")
    description = models.CharField(max_length=500)
    owner = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="+")
    due_date = models.DateField()
    status = models.CharField(
        max_length=15, choices=RemediationActionStatus.choices, default=RemediationActionStatus.OPEN
    )

    class Meta:
        db_table = "remediation_actions"
        indexes = [models.Index(fields=["incident", "status"])]
        ordering = ["due_date"]


class ComplianceDocumentStatus(models.TextChoices):
    """From the RSwitch data-requirements note: Compliance is primarily a
    document repository mapped to each participant."""

    ON_FILE = "on_file", "On File"
    MISSING = "missing", "Missing"
    EXPIRING_SOON = "expiring_soon", "Expiring Soon"
    EXPIRED = "expired", "Expired"


def compliance_document_upload_path(instance, filename):
    return f"compliance-documents/{instance.participant_id}/{filename}"


class ComplianceDocument(TimeStampedModel):
    """The document repository RSwitch asked for: every compliance document
    linked to a participantId, browsable from that participant's profile."""

    participant = models.ForeignKey(
        Participant, on_delete=models.CASCADE, related_name="compliance_documents"
    )
    document_type = models.CharField(
        max_length=100,
        help_text="e.g. BNR license, UAT sign-off, cybersecurity/infosec documentation, contact list",
    )
    document_name = models.CharField(max_length=255)
    file = models.FileField(upload_to=compliance_document_upload_path, blank=True, null=True)
    upload_date = models.DateField(auto_now_add=True)
    expiry_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=ComplianceDocumentStatus.choices, default=ComplianceDocumentStatus.ON_FILE
    )
    notes = models.TextField(blank=True)

    history = HistoricalRecords()

    class Meta:
        db_table = "compliance_documents"
        indexes = [
            models.Index(fields=["participant", "document_type"]),
            models.Index(fields=["status"]),
            models.Index(fields=["expiry_date"]),
        ]
        ordering = ["-upload_date"]

    def __str__(self):
        return f"{self.document_name} — {self.participant.name}"
