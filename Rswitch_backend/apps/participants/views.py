from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.core.permissions import COMPLIANCE, IsTechnicalOrReadOnlyForComplianceBusiness

from .models import Participant
from .serializers import (
    ParticipantListSerializer,
    ParticipantNoteSerializer,
    ParticipantSerializer,
    RiskScoreSerializer,
)
from .services import compute_risk_score


class ParticipantViewSet(viewsets.ModelViewSet):
    """SRS 5.6 Participant 360 + 19.2 Participants API."""

    queryset = Participant.objects.all()
    permission_classes = [IsTechnicalOrReadOnlyForComplianceBusiness]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["institution_type", "region", "status", "is_active"]
    search_fields = ["name", "short_name", "fsp_code"]
    ordering_fields = ["name", "risk_score", "registration_date"]

    def get_serializer_class(self):
        return ParticipantListSerializer if self.action == "list" else ParticipantSerializer

    @action(detail=True, methods=["get"])
    def submissions(self, request, pk=None):
        """REQ-P360-004: chronological submission history."""
        from apps.compliance.serializers import SubmissionSerializer

        participant = self.get_object()
        qs = participant.compliance_requirements.prefetch_related("submissions").values_list(
            "submissions__id", flat=True
        )
        from apps.compliance.models import Submission

        submissions = (
            Submission.objects.filter(id__in=qs).select_related("requirement").order_by("-created_at")
        )
        return Response(SubmissionSerializer(submissions, many=True).data)

    @action(detail=True, methods=["get"])
    def incidents(self, request, pk=None):
        """REQ-P360-006."""
        from apps.compliance.serializers import IncidentSerializer

        participant = self.get_object()
        return Response(IncidentSerializer(participant.incidents.all(), many=True).data)

    @action(detail=True, methods=["get"], url_path="risk-score")
    def risk_score(self, request, pk=None):
        """REQ-P360-009..012."""
        participant = self.get_object()
        result = compute_risk_score(participant)

        if result.sufficient_history and result.score != participant.risk_score:
            participant.risk_score = result.score
            participant.save(update_fields=["risk_score", "updated_at"])

        return Response(RiskScoreSerializer(result.__dict__).data)

    @action(detail=True, methods=["get", "post"])
    def notes(self, request, pk=None):
        """REQ-P360-014: Compliance users can add notes/annotations."""
        participant = self.get_object()

        if request.method == "GET":
            return Response(ParticipantNoteSerializer(participant.notes.all(), many=True).data)

        role = getattr(request.user, "role", None)
        if not (request.user.is_superuser or role == COMPLIANCE):
            return Response(
                {"detail": "Only Compliance users can annotate a participant profile."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = ParticipantNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(participant=participant, author=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def get_permissions(self):
        if self.action == "notes":
            return [IsAuthenticated()]
        return super().get_permissions()
