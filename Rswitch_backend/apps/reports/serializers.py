from rest_framework import serializers

from .models import Report, ReportSchedule, ReportType


class ReportSerializer(serializers.ModelSerializer):
    generated_by_name = serializers.CharField(source="generated_by.full_name", read_only=True, default=None)

    class Meta:
        model = Report
        fields = [
            "id",
            "report_type",
            "name",
            "format",
            "filters",
            "file",
            "generated_by",
            "generated_by_name",
            "created_at",
        ]
        read_only_fields = ["id", "file", "generated_by", "created_at"]


class ReportGenerateSerializer(serializers.Serializer):
    report_type = serializers.ChoiceField(choices=ReportType.choices)
    name = serializers.CharField(max_length=255, required=False)
    filters = serializers.JSONField(required=False, default=dict)


class ReportScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportSchedule
        fields = [
            "id",
            "report_type",
            "frequency",
            "filters",
            "recipients",
            "created_by",
            "is_active",
            "last_run_at",
            "created_at",
        ]
        read_only_fields = ["id", "created_by", "last_run_at", "created_at"]
