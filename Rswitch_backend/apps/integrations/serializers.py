from rest_framework import serializers

from apps.core.fields import masked_value

from .models import Integration, PipelineJob


class IntegrationSerializer(serializers.ModelSerializer):
    participant_name = serializers.CharField(source="participant.name", read_only=True)
    credentials = serializers.CharField(write_only=True, required=False, allow_blank=True)
    credentials_masked = serializers.SerializerMethodField()

    class Meta:
        model = Integration
        fields = [
            "id",
            "participant",
            "participant_name",
            "source_name",
            "integration_mode",
            "endpoint_url",
            "credentials",
            "credentials_masked",
            "schedule_cron",
            "status",
            "last_sync_at",
            "last_sync_records",
            "last_sync_errors",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "last_sync_at",
            "last_sync_records",
            "last_sync_errors",
            "created_at",
            "updated_at",
        ]

    def get_credentials_masked(self, obj) -> str:
        return masked_value(obj.credentials)


class PipelineJobSerializer(serializers.ModelSerializer):
    source_institution = serializers.CharField(source="integration.participant.name", read_only=True)
    duration_seconds = serializers.FloatField(read_only=True)

    class Meta:
        model = PipelineJob
        fields = [
            "id",
            "integration",
            "source_institution",
            "job_name",
            "status",
            "progress_percent",
            "started_at",
            "finished_at",
            "duration_seconds",
            "records_processed",
            "error_count",
            "created_at",
        ]
        read_only_fields = fields


class PipelineJobLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = PipelineJob
        fields = ["id", "job_name", "execution_log"]
