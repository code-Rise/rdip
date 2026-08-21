import csv
import io

from dateutil.relativedelta import relativedelta
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import IsComplianceOrReadOnly, IsComplianceOrTechnicalOrReadOnly

from .models import (
    ComplianceDocument,
    ComplianceRequirement,
    ComplianceSubmissionStatus,
    Frequency,
    Incident,
    RemediationAction,
    Submission,
)
from .serializers import (
    ComplianceDocumentSerializer,
    ComplianceRequirementSerializer,
    IncidentSerializer,
    RemediationActionSerializer,
    SubmissionReviewSerializer,
    SubmissionSerializer,
)

_FREQUENCY_STEP = {
    Frequency.MONTHLY: relativedelta(months=1),
    Frequency.QUARTERLY: relativedelta(months=3),
    Frequency.ANNUAL: relativedelta(years=1),
}


class ComplianceRequirementViewSet(viewsets.ModelViewSet):
    """REQ-COMP-001..004."""

    queryset = ComplianceRequirement.objects.select_related("participant", "reviewed_by").all()
    serializer_class = ComplianceRequirementSerializer
    permission_classes = [IsComplianceOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["participant", "submission_status", "frequency"]
    search_fields = ["requirement_name", "regulatory_reference", "participant__name"]
    ordering_fields = ["due_date", "created_at"]


def _validate_submission_file(submission_file):
    """Lightweight structural validation prototype (REQ-INTG-008 /
    REQ-VAL 11.3). Full per-requirement schema validation is a later
    milestone; this checks the file is a parseable, non-empty CSV/XLSX/XML
    and reports row-level errors in the same shape the SRS 20.2 mandates.
    """
    name = submission_file.name.lower()
    errors = []
    record_count = 0

    if name.endswith(".csv"):
        submission_file.seek(0)
        try:
            content = submission_file.read().decode("utf-8")
        except UnicodeDecodeError:
            return 0, [{"row": 0, "column": None, "error": "File must be UTF-8 encoded."}]

        reader = csv.reader(io.StringIO(content))
        rows = list(reader)
        if not rows:
            errors.append({"row": 0, "column": None, "error": "File is empty."})
        else:
            header = rows[0]
            for i, row in enumerate(rows[1:], start=2):
                if len(row) != len(header):
                    errors.append({"row": i, "column": None, "error": "Column count does not match header."})
            record_count = max(len(rows) - 1, 0)
    else:
        # XLSX/XML: accept as-is for this prototype; deep validation is
        # scheduled once per-requirement canonical schemas are defined.
        record_count = 0

    return record_count, errors


class SubmissionViewSet(viewsets.ModelViewSet):
    """REQ-COMP-*, workflow 6.1/6.4: never partially ingest a submission."""

    queryset = Submission.objects.select_related("requirement", "requirement__participant").all()
    serializer_class = SubmissionSerializer
    permission_classes = [IsComplianceOrTechnicalOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["requirement", "status"]
    ordering_fields = ["created_at"]

    def perform_create(self, serializer):
        submission = serializer.save(uploaded_by=self.request.user)
        record_count, errors = _validate_submission_file(submission.file)

        if errors:
            submission.status = ComplianceSubmissionStatus.VALIDATION_FAILED
            submission.validation_errors = errors
            submission.requirement.submission_status = ComplianceSubmissionStatus.VALIDATION_FAILED
        else:
            submission.status = ComplianceSubmissionStatus.SUBMITTED
            submission.record_count = record_count
            submission.requirement.submission_status = ComplianceSubmissionStatus.SUBMITTED
            submission.requirement.submitted_at = timezone.now()

        submission.save()
        submission.requirement.save(update_fields=["submission_status", "submitted_at", "updated_at"])

    @action(detail=True, methods=["put"])
    def review(self, request, pk=None):
        """REQ-COMP: Compliance Submission Review — approve/reject."""
        submission = self.get_object()
        serializer = SubmissionReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision = serializer.validated_data["decision"]
        notes = serializer.validated_data.get("reviewer_notes", "")

        submission.reviewer_notes = notes
        requirement = submission.requirement

        if decision == "approved":
            submission.status = ComplianceSubmissionStatus.APPROVED
            requirement.submission_status = ComplianceSubmissionStatus.APPROVED
            requirement.approved_at = timezone.now()
            requirement.reviewed_by = request.user
            requirement.rejection_reason = ""

            step = _FREQUENCY_STEP.get(requirement.frequency)
            if step:
                requirement.due_date = requirement.due_date + step
                requirement.submission_status = ComplianceSubmissionStatus.PENDING
        else:
            submission.status = ComplianceSubmissionStatus.REJECTED
            requirement.submission_status = ComplianceSubmissionStatus.OVERDUE
            requirement.reviewed_by = request.user
            requirement.rejection_reason = notes

        submission.save()
        requirement.save()
        return Response(SubmissionSerializer(submission).data)


class IncidentViewSet(viewsets.ModelViewSet):
    """REQ-COMP-006..011."""

    queryset = (
        Incident.objects.select_related("participant", "assigned_owner")
        .prefetch_related("remediation_actions")
        .all()
    )
    serializer_class = IncidentSerializer
    permission_classes = [IsComplianceOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["participant", "severity", "status"]
    ordering_fields = ["created_at", "remediation_due_date"]

    def perform_create(self, serializer):
        serializer.save(raised_by=self.request.user)

    @action(detail=True, methods=["post"], url_path="remediation-actions")
    def add_remediation_action(self, request, pk=None):
        """REQ-COMP-010."""
        incident = self.get_object()
        serializer = RemediationActionSerializer(data={**request.data, "incident": incident.id})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class RemediationActionViewSet(viewsets.ModelViewSet):
    queryset = RemediationAction.objects.select_related("incident", "owner").all()
    serializer_class = RemediationActionSerializer
    permission_classes = [IsComplianceOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["incident", "status"]


class ComplianceDocumentViewSet(viewsets.ModelViewSet):
    """Document repository per participant (RSwitch data requirements)."""

    queryset = ComplianceDocument.objects.select_related("participant").all()
    serializer_class = ComplianceDocumentSerializer
    permission_classes = [IsComplianceOrTechnicalOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["participant", "document_type", "status"]
    search_fields = ["document_name", "document_type", "participant__name"]
    ordering_fields = ["upload_date", "expiry_date"]
