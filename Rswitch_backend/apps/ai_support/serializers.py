from rest_framework import serializers

from .models import AIAlert, AlertNote, AlertSettings


class AlertNoteSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True, default=None)

    class Meta:
        model = AlertNote
        fields = ["id", "author", "author_name", "from_status", "to_status", "note", "created_at"]
        read_only_fields = fields


class AIAlertSerializer(serializers.ModelSerializer):
    participant_name = serializers.CharField(source="participant.name", read_only=True)
    transition_notes = AlertNoteSerializer(many=True, read_only=True)

    class Meta:
        model = AIAlert
        fields = [
            "id",
            "participant",
            "participant_name",
            "indicator",
            "baseline_value",
            "current_value",
            "deviation_percent",
            "recommended_investigation_area",
            "baseline_method",
            "status",
            "acknowledged_at",
            "resolution_summary",
            "source_reference",
            "transition_notes",
            "created_at",
        ]
        read_only_fields = ["id", "status", "acknowledged_at", "resolution_summary", "created_at"]


class AlertTransitionSerializer(serializers.Serializer):
    to_status = serializers.CharField()
    note = serializers.CharField()


class AlertSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlertSettings
        fields = ["escalation_threshold_days", "default_deviation_sensitivity_percent"]
