from django.contrib.postgres.indexes import GinIndex
from django.db import models
from simple_history.models import HistoricalRecords

from apps.core.models import TimeStampedModel


class InstitutionType(models.TextChoices):
    COMMERCIAL_BANK = "commercial_bank", "Commercial Bank"
    EMONEY_ISSUER = "emoney_issuer", "E-money Issuer"
    MFI = "mfi", "Microfinance Institution"
    SACCO = "sacco", "SACCO"


class ParticipantStatus(models.TextChoices):
    """RDIP-managed lifecycle status (SRS 10.1) — distinct from the legacy
    `is_active` trade-eligibility flag documented in the data requirements
    doc; a suspended participant can still have is_active=True upstream."""

    ACTIVE = "active", "Active"
    INACTIVE = "inactive", "Inactive"
    SUSPENDED = "suspended", "Suspended"


class Participant(TimeStampedModel):
    """Financial institution connected to the RSwitch network (SRS 10.1),
    reconciled with the existing Participant table fields supplied by
    RSwitch (participantId, name, description, isActive, createdDate,
    createdBy) and the FSP code reference table used by Integrations."""

    name = models.CharField(max_length=255, unique=True)
    short_name = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    fsp_code = models.CharField(
        max_length=10,
        unique=True,
        null=True,
        blank=True,
        help_text="Financial Service Provider code from the RSwitch switch reference table.",
    )
    legacy_participant_id = models.IntegerField(
        unique=True,
        null=True,
        blank=True,
        help_text="Original numeric participantId from the source switch database, if migrated.",
    )
    institution_type = models.CharField(max_length=20, choices=InstitutionType.choices)
    country = models.CharField(max_length=100, default="Rwanda")
    region = models.CharField(max_length=100, blank=True)
    registration_date = models.DateField(null=True, blank=True)
    primary_contact_name = models.CharField(max_length=255, blank=True)
    primary_contact_email = models.EmailField(blank=True)
    status = models.CharField(
        max_length=20, choices=ParticipantStatus.choices, default=ParticipantStatus.ACTIVE
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Legacy 'isActive' flag: whether this participant is currently allowed to trade. "
        "NOT the same as integration connectivity status.",
    )
    risk_score = models.FloatField(null=True, blank=True)  # REQ-P360-009..012, computed nightly
    created_by_name = models.CharField(max_length=150, blank=True, help_text="Legacy createdBy value.")

    history = HistoricalRecords()

    class Meta:
        db_table = "participants"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["institution_type", "status"]),
            models.Index(fields=["region"]),
            GinIndex(fields=["name"], name="participant_name_trgm", opclasses=["gin_trgm_ops"]),
        ]

    def __str__(self):
        return self.name


class ParticipantNote(TimeStampedModel):
    """REQ-P360-014: Compliance users can add notes/annotations to a profile."""

    participant = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name="notes")
    author = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True)
    body = models.TextField()

    class Meta:
        db_table = "participant_notes"
        ordering = ["-created_at"]
