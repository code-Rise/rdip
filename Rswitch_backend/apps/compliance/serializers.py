from rest_framework import serializers

from .models import (
    ComplianceDocument,
    ComplianceRequirement,
    Incident,
    RemediationAction,
    Submission,
)


class ComplianceRequirementSerializer(serializers.ModelSerializer):
    participant_name = serializers.CharField(source="participant.name", read_only=True)

    class Meta:
        model = ComplianceRequirement
        fields = [
            "id",
            "participant",
            "participant_name",
            "requirement_name",
            "regulatory_reference",
            "frequency",
            "due_date",
            "submission_status",
            "submitted_at",
            "reviewed_by",
            "approved_at",
            "rejection_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "submission_status",
            "submitted_at",
            "reviewed_by",
            "approved_at",
            "created_at",
            "updated_at",
        ]

    def validate_due_date(self, value):
        from django.utils import timezone

        if self.instance is None and value < timezone.localdate():
            raise serializers.ValidationError("Due date must be in the future (REQ-VAL 11.4).")
        return value


class SubmissionSerializer(serializers.ModelSerializer):
    participant_name = serializers.CharField(source="requirement.participant.name", read_only=True)

    class Meta:
        model = Submission
        fields = [
            "id",
            "requirement",
            "participant_name",
            "file",
            "reporting_period",
            "status",
            "record_count",
            "error_count",
            "validation_errors",
            "uploaded_by",
            "reviewer_notes",
            "supersedes",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "record_count",
            "error_count",
            "validation_errors",
            "uploaded_by",
            "created_at",
        ]

    def validate_file(self, value):
        max_size = 50 * 1024 * 1024
        if value.size > max_size:
            raise serializers.ValidationError("The uploaded file exceeds the 50 MB maximum size.")
        allowed_extensions = (".csv", ".xlsx", ".xml")
        if not value.name.lower().endswith(allowed_extensions):
            raise serializers.ValidationError("File type must be CSV, XLSX, or XML.")
        return value


class SubmissionReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approved", "rejected"])
    reviewer_notes = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["decision"] == "rejected" and len(attrs.get("reviewer_notes", "")) < 20:
            raise serializers.ValidationError(
                {"reviewer_notes": "Rejection requires a reason of at least 20 characters (REQ-VAL 11.4)."}
            )
        return attrs


class RemediationActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RemediationAction
        fields = ["id", "incident", "description", "owner", "due_date", "status"]
        read_only_fields = ["id"]


class IncidentSerializer(serializers.ModelSerializer):
    participant_name = serializers.CharField(source="participant.name", read_only=True)
    remediation_actions = RemediationActionSerializer(many=True, read_only=True)

    class Meta:
        model = Incident
        fields = [
            "id",
            "participant",
            "participant_name",
            "raised_by",
            "description",
            "severity",
            "status",
            "assigned_owner",
            "remediation_due_date",
            "resolved_at",
            "closed_at",
            "remediation_actions",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "raised_by", "resolved_at", "closed_at", "created_at", "updated_at"]


class ComplianceDocumentSerializer(serializers.ModelSerializer):
    participant_name = serializers.CharField(source="participant.name", read_only=True)

    class Meta:
        model = ComplianceDocument
        fields = [
            "id",
            "participant",
            "participant_name",
            "document_type",
            "document_name",
            "file",
            "upload_date",
            "expiry_date",
            "status",
            "notes",
            "created_at",
        ]
        read_only_fields = ["id", "upload_date", "created_at"]
