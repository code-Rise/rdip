from rest_framework.routers import DefaultRouter

from .views import (
    ActionItemViewSet,
    CommitteeMembershipViewSet,
    GovernanceCommitteeViewSet,
    GovernanceDocumentViewSet,
    MeetingViewSet,
)

router = DefaultRouter()
router.register("governance/committees", GovernanceCommitteeViewSet, basename="governance-committee")
router.register("governance/memberships", CommitteeMembershipViewSet, basename="governance-membership")
router.register("governance/documents", GovernanceDocumentViewSet, basename="governance-document")
router.register("governance/meetings", MeetingViewSet, basename="governance-meeting")
router.register("governance/action-items", ActionItemViewSet, basename="governance-action-item")

urlpatterns = router.urls
