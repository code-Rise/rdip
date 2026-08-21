from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import LoginAttempt, User, UserAuditLog


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "role",
            "status",
            "mfa_enabled",
            "is_staff",
            "last_login",
            "created_at",
        ]
        read_only_fields = ["id", "status", "mfa_enabled", "is_staff", "last_login", "created_at"]


class UserInviteSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=255)
    role = serializers.ChoiceField(choices=User._meta.get_field("role").choices)


class UserRoleChangeSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=User._meta.get_field("role").choices)


class LoginAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginAttempt
        fields = ["id", "email", "successful", "ip_address", "user_agent", "created_at"]


class UserAuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True, default=None)
    target_email = serializers.EmailField(source="target.email", read_only=True)

    class Meta:
        model = UserAuditLog
        fields = ["id", "actor", "actor_email", "target", "target_email", "action", "detail", "created_at"]


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class MFAVerifySerializer(serializers.Serializer):
    mfa_token = serializers.CharField()
    code = serializers.RegexField(regex=r"^\d{6}$")


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        validate_password(value)
        return value
