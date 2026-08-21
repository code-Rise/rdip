from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.response import Response

from apps.core.permissions import TECHNICAL, IsBusinessOrReadOnly, RolePermission

from .models import ALLOWED_TRANSITIONS, AIAlert, AlertNote, AlertSettings, AlertStatus
from .serializers import AIAlertSerializer, AlertSettingsSerializer, AlertTransitionSerializer


class IsTechnicalForSettings(RolePermission):
    manage_roles = {TECHNICAL}
    view_roles = {TECHNICAL}


class AIAlertViewSet(viewsets.ReadOnlyModelViewSet):
    """REQ-AI-001..009. Alerts are system-generated (see apps.ai_support.services);
    the API surface manages their advisory lifecycle, never their creation."""

    queryset = AIAlert.objects.select_related("participant").prefetch_related("transition_notes").all()
    serializer_class = AIAlertSerializer
    permission_classes = [IsBusinessOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["participant", "status", "baseline_method"]
    ordering_fields = ["deviation_percent", "created_at"]

    @action(detail=False, methods=["get"], url_path="priority-list")
    def priority_list(self, request):
        """REQ-AI-005: participants ranked by composite risk signal strength.

        Prototype ranking uses absolute deviation percent across open
        alerts as the signal-strength proxy.
        """
        alerts = (
            self.get_queryset()
            .exclude(status__in=[AlertStatus.CLOSED, AlertStatus.RESOLVED])
            .order_by("-deviation_percent")[:25]
        )
        return Response(AIAlertSerializer(alerts, many=True).data)

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        """REQ-AI-006/006a/006c: enforced lifecycle with mandatory notes."""
        alert = self.get_object()
        serializer = AlertTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        to_status = serializer.validated_data["to_status"]
        note = serializer.validated_data["note"]

        if to_status not in [c.value for c in AlertStatus]:
            return Response({"detail": "Unknown target status."}, status=status.HTTP_400_BAD_REQUEST)

        current = AlertStatus(alert.status)
        target = AlertStatus(to_status)

        if target not in ALLOWED_TRANSITIONS.get(current, set()):
            return Response(
                {"detail": f"Cannot move an alert from {current.label} to {target.label}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if target == AlertStatus.CLOSED and len(note) < 20:
            return Response(
                {"detail": "Closing an alert requires a resolution summary of at least 20 characters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        AlertNote.objects.create(
            alert=alert, author=request.user, from_status=current, to_status=target, note=note
        )

        alert.status = target
        if target == AlertStatus.ACKNOWLEDGED:
            alert.acknowledged_at = timezone.now()
        if target == AlertStatus.CLOSED:
            alert.resolution_summary = note
        alert.save()

        return Response(AIAlertSerializer(alert).data)


class AlertSettingsView(RetrieveUpdateAPIView):
    """REQ-AI-012: Technical/Admin-configurable sensitivity thresholds."""

    serializer_class = AlertSettingsSerializer
    permission_classes = [IsTechnicalForSettings]

    def get_object(self):
        return AlertSettings.load()
