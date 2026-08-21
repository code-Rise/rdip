from rest_framework.routers import DefaultRouter

from .views import (
    ComplianceDocumentViewSet,
    ComplianceRequirementViewSet,
    IncidentViewSet,
    RemediationActionViewSet,
    SubmissionViewSet,
)

router = DefaultRouter()
router.register("compliance/requirements", ComplianceRequirementViewSet, basename="compliance-requirement")
router.register("compliance/submissions", SubmissionViewSet, basename="compliance-submission")
router.register("compliance/incidents", IncidentViewSet, basename="compliance-incident")
router.register("compliance/remediation-actions", RemediationActionViewSet, basename="remediation-action")
router.register("compliance/documents", ComplianceDocumentViewSet, basename="compliance-document")

urlpatterns = router.urls
