from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import AuditLogViewPermission, IsTechnicalOnly

from .models import User, UserAuditAction, UserAuditLog, UserStatus
from .serializers import (
    UserAuditLogSerializer,
    UserInviteSerializer,
    UserRoleChangeSerializer,
    UserSerializer,
)


class UserViewSet(viewsets.ModelViewSet):
    """REQ-USR-001..006: invite, role management, deactivation, audit trail."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsTechnicalOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["role", "status"]
    search_fields = ["email", "full_name"]
    ordering_fields = ["full_name", "last_login", "created_at"]

    @extend_schema(request=UserInviteSerializer, responses=UserSerializer)
    @action(detail=False, methods=["post"])
    def invite(self, request):
        """REQ-USR-001/002: invite a new user by email; registration link expires in 48h."""
        serializer = UserInviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.create(
            email=serializer.validated_data["email"],
            full_name=serializer.validated_data["full_name"],
            role=serializer.validated_data["role"],
        )
        user.set_unusable_password()
        user.mark_invited()
        user.save()

        UserAuditLog.objects.create(
            actor=request.user,
            target=user,
            action=UserAuditAction.INVITE,
            detail=f"Invited as {user.role}",
        )

        from apps.notifications.services import send_user_invited_email

        send_user_invited_email(user)

        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=UserRoleChangeSerializer, responses=UserSerializer)
    @action(detail=True, methods=["put"], url_path="role")
    def change_role(self, request, pk=None):
        """REQ-USR-004: change a user's role."""
        user = self.get_object()
        serializer = UserRoleChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        old_role = user.role
        user.role = serializer.validated_data["role"]
        user.save(update_fields=["role", "updated_at"])

        UserAuditLog.objects.create(
            actor=request.user,
            target=user,
            action=UserAuditAction.ROLE_CHANGE,
            detail=f"{old_role} -> {user.role}",
        )
        return Response(UserSerializer(user).data)

    @action(detail=True, methods=["put"])
    def deactivate(self, request, pk=None):
        """REQ-USR-003: deactivate without deleting; preserves audit history."""
        user = self.get_object()
        user.status = UserStatus.INACTIVE
        user.save(update_fields=["status", "updated_at"])

        UserAuditLog.objects.create(
            actor=request.user,
            target=user,
            action=UserAuditAction.DEACTIVATE,
        )
        return Response(UserSerializer(user).data)


class AuditLogListView(generics.ListAPIView):
    """GET /api/audit-log — REQ-USR-006 / REQ-SET-005."""

    queryset = UserAuditLog.objects.select_related("actor", "target").all()
    serializer_class = UserAuditLogSerializer
    permission_classes = [AuditLogViewPermission]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["action", "target"]
    ordering_fields = ["created_at"]
