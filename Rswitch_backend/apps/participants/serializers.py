from rest_framework import serializers

from .models import Participant, ParticipantNote


class ParticipantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Participant
        fields = [
            "id",
            "name",
            "short_name",
            "description",
            "fsp_code",
            "legacy_participant_id",
            "institution_type",
            "country",
            "region",
            "registration_date",
            "primary_contact_name",
            "primary_contact_email",
            "status",
            "is_active",
            "risk_score",
            "created_by_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "risk_score", "created_at", "updated_at"]


class ParticipantListSerializer(serializers.ModelSerializer):
    """Lighter payload for list views / dashboard widgets."""

    class Meta:
        model = Participant
        fields = [
            "id",
            "name",
            "short_name",
            "fsp_code",
            "institution_type",
            "region",
            "status",
            "risk_score",
        ]


class ParticipantNoteSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True, default=None)

    class Meta:
        model = ParticipantNote
        fields = ["id", "participant", "author", "author_name", "body", "created_at"]
        read_only_fields = ["id", "participant", "author", "created_at"]


class RiskScoreSerializer(serializers.Serializer):
    """REQ-P360-009..012: composite risk score with category breakdown."""

    participant_id = serializers.IntegerField()
    score = serializers.FloatField(allow_null=True)
    compliance_risk = serializers.FloatField(allow_null=True)
    operational_risk = serializers.FloatField(allow_null=True)
    technical_risk = serializers.FloatField(allow_null=True)
    sufficient_history = serializers.BooleanField()
    message = serializers.CharField(allow_null=True)
