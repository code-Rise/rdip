from django.db import models
from simple_history.models import HistoricalRecords

from apps.core.models import TimeStampedModel
from apps.participants.models import Participant


class GovernanceCommittee(TimeStampedModel):
    """REQ-GOV-008: register of committees / working groups."""

    name = models.CharField(max_length=150, unique=True)
    chair = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="chaired_committees"
    )

    class Meta:
        db_table = "governance_committees"
        ordering = ["name"]

    def __str__(self):
        return self.name


class CommitteeMembership(TimeStampedModel):
    committee = models.ForeignKey(GovernanceCommittee, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey("users.User", on_delete=models.CASCADE, null=True, blank=True, related_name="+")
    participant = models.ForeignKey(
        Participant, on_delete=models.CASCADE, null=True, blank=True, related_name="+"
    )
    role_title = models.CharField(max_length=150, blank=True)

    class Meta:
        db_table = "governance_committee_memberships"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(user__isnull=False) | models.Q(participant__isnull=False),
                name="membership_has_user_or_participant",
            ),
        ]


class DocumentCategory(models.TextChoices):
    POLICY = "policy", "Policy"
    MINUTES = "minutes", "Minutes"
    DECISION = "decision", "Decision"
    WORKING_PAPER = "working_paper", "Working Paper"
    OTHER = "other", "Other"


class AccessLevel(models.TextChoices):
    INTERNAL = "internal", "Internal"
    RESTRICTED = "restricted", "Restricted"


def governance_document_upload_path(instance, filename):
    return f"governance/{instance.committee_id or 'general'}/{filename}"


class GovernanceDocument(TimeStampedModel):
    """SRS 10.6."""

    title = models.CharField(max_length=255)
    category = models.CharField(max_length=20, choices=DocumentCategory.choices)
    committee = models.ForeignKey(
        GovernanceCommittee, on_delete=models.SET_NULL, null=True, blank=True, related_name="documents"
    )
    version = models.CharField(max_length=20, default="v1.0")
    uploaded_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="+")
    file = models.FileField(upload_to=governance_document_upload_path)
    access_level = models.CharField(max_length=15, choices=AccessLevel.choices, default=AccessLevel.INTERNAL)

    history = HistoricalRecords()

    class Meta:
        db_table = "governance_documents"
        indexes = [models.Index(fields=["category", "committee"])]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.version})"


class Meeting(TimeStampedModel):
    """SRS 6.3 Governance Meeting Workflow."""

    committee = models.ForeignKey(GovernanceCommittee, on_delete=models.CASCADE, related_name="meetings")
    date = models.DateTimeField()
    attendees = models.ManyToManyField("users.User", blank=True, related_name="meetings_attended")
    agenda = models.TextField(blank=True)
    minutes_document = models.ForeignKey(
        GovernanceDocument, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        db_table = "governance_meetings"
        indexes = [models.Index(fields=["committee", "date"])]
        ordering = ["-date"]

    def __str__(self):
        return f"{self.committee.name} — {self.date:%Y-%m-%d}"


class ActionItemStatus(models.TextChoices):
    """SRS 9.4 Governance Action Item Status."""

    OPEN = "open", "Open"
    IN_PROGRESS = "in_progress", "In Progress"
    COMPLETED = "completed", "Completed"
    OVERDUE = "overdue", "Overdue"


class ActionItem(TimeStampedModel):
    """REQ-GOV-006: owner may be an RSwitch user or a participant institution."""

    meeting = models.ForeignKey(
        Meeting, on_delete=models.CASCADE, null=True, blank=True, related_name="action_items"
    )
    description = models.CharField(max_length=500)
    owner_user = models.ForeignKey(
        "users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    owner_participant = models.ForeignKey(
        Participant, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    due_date = models.DateField()
    status = models.CharField(max_length=15, choices=ActionItemStatus.choices, default=ActionItemStatus.OPEN)

    class Meta:
        db_table = "governance_action_items"
        indexes = [
            models.Index(fields=["status", "due_date"]),
            models.Index(fields=["meeting"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(owner_user__isnull=False) | models.Q(owner_participant__isnull=False),
                name="action_item_has_owner",
            ),
        ]
        ordering = ["due_date"]

    def __str__(self):
        return self.description[:60]
