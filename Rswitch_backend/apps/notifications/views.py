from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsTechnicalOnly

from .models import Notification, WebhookDeliveryLog
from .serializers import (
    NotificationSerializer,
    WebhookDeliveryLogSerializer,
    WebhookTestTriggerSerializer,
)
from .services import trigger_n8n_webhook


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """REQ-NOTIF-001/004/005: the current user's own notification history."""

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()
        return Notification.objects.filter(recipient=self.request.user)

    @action(detail=True, methods=["put"], url_path="read")
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=["is_read", "updated_at"])
        return Response(NotificationSerializer(notification).data)

    @action(detail=False, methods=["put"], url_path="read-all")
    def mark_all_read(self, request):
        self.get_queryset().update(is_read=True)
        return Response({"detail": "All notifications marked as read."})


class WebhookDeliveryLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Execution log for the Django -> n8n webhook prototype (item 6)."""

    queryset = WebhookDeliveryLog.objects.all()
    serializer_class = WebhookDeliveryLogSerializer
    permission_classes = [IsTechnicalOnly]


class WebhookTestTriggerView(APIView):
    """POST /api/v1/notifications/webhook-test — manually fire the n8n
    webhook to verify Django -> n8n -> Slack/Email end to end."""

    permission_classes = [IsTechnicalOnly]
    serializer_class = WebhookTestTriggerSerializer

    @extend_schema(request=WebhookTestTriggerSerializer, responses={200: WebhookDeliveryLogSerializer})
    def post(self, request):
        serializer = WebhookTestTriggerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        log = trigger_n8n_webhook(
            serializer.validated_data["event"],
            {"message": serializer.validated_data["message"], "triggered_by": request.user.email},
        )
        return Response(WebhookDeliveryLogSerializer(log).data)
