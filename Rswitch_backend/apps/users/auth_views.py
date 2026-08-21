from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.mail import send_mail
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import LoginAttempt
from .serializers import (
    LoginSerializer,
    MFAVerifySerializer,
    PasswordResetRequestSerializer,
    PasswordResetSerializer,
)

User = get_user_model()


class TokenPairResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()


class MFARequiredResponseSerializer(serializers.Serializer):
    mfa_required = serializers.BooleanField()
    mfa_token = serializers.CharField()


class DetailResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class LogoutRequestSerializer(serializers.Serializer):
    refresh = serializers.CharField()


MFA_SIGNING_SALT = "rdip.mfa-challenge"


def _issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def _client_meta(request):
    ip = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", ""))
    return ip.split(",")[0].strip(), request.META.get("HTTP_USER_AGENT", "")[:512]


class LoginView(APIView):
    """POST /api/v1/auth/login — REQ-AUTH-001/003/007."""

    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    @extend_schema(request=LoginSerializer, responses={200: TokenPairResponseSerializer})
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]
        ip, user_agent = _client_meta(request)

        user = User.objects.filter(email__iexact=email).first()
        now = timezone.now()

        if user and user.locked_until and user.locked_until > now:
            LoginAttempt.objects.create(email=email, successful=False, ip_address=ip, user_agent=user_agent)
            return Response(
                {"detail": "Account is temporarily locked. Try again later."},
                status=status.HTTP_423_LOCKED,
            )

        valid = bool(user) and user.status == "active" and user.check_password(password)
        LoginAttempt.objects.create(email=email, successful=valid, ip_address=ip, user_agent=user_agent)

        if not valid:
            if user:
                user.failed_login_count += 1
                if user.failed_login_count >= settings.LOGIN_MAX_FAILED_ATTEMPTS:
                    user.locked_until = now + timezone.timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
                user.save(update_fields=["failed_login_count", "locked_until", "updated_at"])
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        user.failed_login_count = 0
        user.locked_until = None
        user.last_login = now
        user.save(update_fields=["failed_login_count", "locked_until", "last_login", "updated_at"])

        if user.mfa_enabled and getattr(user, "mfa_device", None) and user.mfa_device.confirmed:
            mfa_token = signing.dumps({"user_id": user.id}, salt=MFA_SIGNING_SALT)
            return Response({"mfa_required": True, "mfa_token": mfa_token})

        return Response(_issue_tokens(user))


class MFAVerifyView(APIView):
    """POST /api/v1/auth/mfa/verify — REQ-AUTH-002."""

    permission_classes = [AllowAny]
    serializer_class = MFAVerifySerializer

    @extend_schema(request=MFAVerifySerializer, responses={200: TokenPairResponseSerializer})
    def post(self, request):
        serializer = MFAVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            payload = signing.loads(
                serializer.validated_data["mfa_token"],
                salt=MFA_SIGNING_SALT,
                max_age=settings.MFA_CHALLENGE_TIMEOUT_SECONDS,
            )
        except signing.BadSignature:
            return Response(
                {"detail": "MFA challenge is invalid or expired."}, status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.filter(id=payload["user_id"]).first()
        device = getattr(user, "mfa_device", None) if user else None
        if not device:
            return Response(
                {"detail": "MFA is not configured for this account."}, status=status.HTTP_400_BAD_REQUEST
            )

        import pyotp

        totp = pyotp.TOTP(device.secret)
        if not totp.verify(serializer.validated_data["code"], valid_window=1):
            return Response({"detail": "Invalid MFA code."}, status=status.HTTP_401_UNAUTHORIZED)

        return Response(_issue_tokens(user))


class LogoutView(APIView):
    """POST /api/v1/auth/logout — blacklists the refresh token."""

    permission_classes = [IsAuthenticated]
    serializer_class = LogoutRequestSerializer

    @extend_schema(request=LogoutRequestSerializer, responses={204: None})
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response({"detail": "refresh token is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            RefreshToken(refresh_token).blacklist()
        except Exception:  # noqa: BLE001 - token may already be invalid/blacklisted
            pass
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetRequestView(APIView):
    """POST /api/v1/auth/password/reset-request — REQ-AUTH-004."""

    permission_classes = [AllowAny]
    serializer_class = PasswordResetRequestSerializer

    @extend_schema(request=PasswordResetRequestSerializer, responses={200: DetailResponseSerializer})
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=serializer.validated_data["email"]).first()

        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            send_mail(
                subject="RDIP password reset",
                message=(
                    "Use this token to reset your password within 60 minutes.\n" f"uid: {uid}\ntoken: {token}"
                ),
                from_email=None,
                recipient_list=[user.email],
            )
        # Always 200: don't reveal whether the email exists.
        return Response({"detail": "If that account exists, a reset email has been sent."})


class PasswordResetConfirmView(APIView):
    """POST /api/v1/auth/password/reset — completes the reset with the emailed token."""

    permission_classes = [AllowAny]
    serializer_class = PasswordResetSerializer

    @extend_schema(request=PasswordResetSerializer, responses={200: DetailResponseSerializer})
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            uid = urlsafe_base64_decode(data["uid"]).decode()
            user = User.objects.get(pk=uid)
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            return Response({"detail": "Invalid reset link."}, status=status.HTTP_400_BAD_REQUEST)

        if not default_token_generator.check_token(user, data["token"]):
            return Response({"detail": "Invalid or expired reset link."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(data["new_password"])
        user.failed_login_count = 0
        user.locked_until = None
        user.save(update_fields=["password", "failed_login_count", "locked_until", "updated_at"])
        return Response({"detail": "Password updated."})
