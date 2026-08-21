from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from apps.core.models import TimeStampedModel

from .managers import UserManager


class Role(models.TextChoices):
    COMPLIANCE = "compliance", "Compliance User"
    BUSINESS = "business", "Business User"
    TECHNICAL = "technical", "Technical / Admin User"


class UserStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    INACTIVE = "inactive", "Inactive"
    INVITED = "invited", "Invited"


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    """RDIP internal staff account (SRS 10.5). All users are RSwitch staff —
    there is no participant-facing self-registration (SRS 2.6)."""

    email = models.EmailField(unique=True, db_index=True)
    full_name = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.COMPLIANCE)
    status = models.CharField(max_length=20, choices=UserStatus.choices, default=UserStatus.INVITED)
    mfa_enabled = models.BooleanField(default=False)  # REQ-AUTH-002
    is_staff = models.BooleanField(default=False)
    invited_at = models.DateTimeField(null=True, blank=True)
    invite_token_expires_at = models.DateTimeField(null=True, blank=True)  # REQ-USR-002: 48h expiry
    failed_login_count = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)  # REQ-AUTH-003: 30 min lockout

    history = HistoricalRecords()

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        db_table = "users"
        indexes = [models.Index(fields=["role", "status"])]
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.full_name} <{self.email}>"

    @property
    def is_active(self):
        return self.status == UserStatus.ACTIVE

    @is_active.setter
    def is_active(self, value):
        self.status = UserStatus.ACTIVE if value else UserStatus.INACTIVE

    def mark_invited(self):
        self.status = UserStatus.INVITED
        self.invited_at = timezone.now()
        self.invite_token_expires_at = timezone.now() + timezone.timedelta(hours=48)


class MFADevice(TimeStampedModel):
    """TOTP secret backing REQ-AUTH-002 (6-digit MFA for all users)."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="mfa_device")
    secret = models.CharField(max_length=64)
    confirmed = models.BooleanField(default=False)

    class Meta:
        db_table = "mfa_devices"

    def __str__(self):
        return f"MFA device for {self.user.email}"


class UserAuditAction(models.TextChoices):
    INVITE = "invite", "Invite"
    ROLE_CHANGE = "role_change", "Role Change"
    DEACTIVATE = "deactivate", "Deactivate"
    REACTIVATE = "reactivate", "Reactivate"


class UserAuditLog(TimeStampedModel):
    """REQ-USR-006: audit log of all user management actions."""

    actor = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="audit_actions_performed"
    )
    target = models.ForeignKey(User, on_delete=models.CASCADE, related_name="audit_actions_received")
    action = models.CharField(max_length=20, choices=UserAuditAction.choices)
    detail = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "user_audit_logs"
        indexes = [models.Index(fields=["action", "created_at"])]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} on {self.target_id} by {self.actor_id}"


class LoginAttempt(TimeStampedModel):
    """REQ-AUTH-007: log every login attempt, success and failure."""

    email = models.EmailField(db_index=True)
    successful = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "login_attempts"
        indexes = [models.Index(fields=["email", "created_at"])]
        ordering = ["-created_at"]
