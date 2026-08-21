from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets

from apps.core.permissions import IsComplianceOrReadOnly

from .models import ActionItem, CommitteeMembership, GovernanceCommittee, GovernanceDocument, Meeting
from .serializers import (
    ActionItemSerializer,
    CommitteeMembershipSerializer,
    GovernanceCommitteeSerializer,
    GovernanceDocumentSerializer,
    MeetingSerializer,
)


class GovernanceCommitteeViewSet(viewsets.ModelViewSet):
    queryset = GovernanceCommittee.objects.select_related("chair").all()
    serializer_class = GovernanceCommitteeSerializer
    permission_classes = [IsComplianceOrReadOnly]


class CommitteeMembershipViewSet(viewsets.ModelViewSet):
    """REQ-GOV-008: working-group membership register."""

    queryset = CommitteeMembership.objects.select_related("committee", "user", "participant").all()
    serializer_class = CommitteeMembershipSerializer
    permission_classes = [IsComplianceOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["committee"]


class GovernanceDocumentViewSet(viewsets.ModelViewSet):
    """REQ-GOV-001..003."""

    queryset = GovernanceDocument.objects.select_related("committee", "uploaded_by").all()
    serializer_class = GovernanceDocumentSerializer
    permission_classes = [IsComplianceOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category", "committee", "access_level"]
    search_fields = ["title"]
    ordering_fields = ["created_at"]

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)


class MeetingViewSet(viewsets.ModelViewSet):
    """REQ-GOV-004..005."""

    queryset = (
        Meeting.objects.select_related("committee", "minutes_document")
        .prefetch_related("attendees", "action_items")
        .all()
    )
    serializer_class = MeetingSerializer
    permission_classes = [IsComplianceOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["committee"]
    ordering_fields = ["date"]


class ActionItemViewSet(viewsets.ModelViewSet):
    """REQ-GOV-006..007."""

    queryset = ActionItem.objects.select_related("meeting", "owner_user", "owner_participant").all()
    serializer_class = ActionItemSerializer
    permission_classes = [IsComplianceOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["status", "meeting", "owner_user", "owner_participant"]
    ordering_fields = ["due_date"]
