from rest_framework import serializers

from .models import ActionItem, CommitteeMembership, GovernanceCommittee, GovernanceDocument, Meeting


class GovernanceCommitteeSerializer(serializers.ModelSerializer):
    class Meta:
        model = GovernanceCommittee
        fields = ["id", "name", "chair"]


class CommitteeMembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = CommitteeMembership
        fields = ["id", "committee", "user", "participant", "role_title"]

    def validate(self, attrs):
        if not attrs.get("user") and not attrs.get("participant"):
            raise serializers.ValidationError(
                "A membership needs either a user or a participant representative."
            )
        return attrs


class GovernanceDocumentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.full_name", read_only=True, default=None)

    class Meta:
        model = GovernanceDocument
        fields = [
            "id",
            "title",
            "category",
            "committee",
            "version",
            "uploaded_by",
            "uploaded_by_name",
            "file",
            "access_level",
            "created_at",
        ]
        read_only_fields = ["id", "uploaded_by", "created_at"]


class ActionItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActionItem
        fields = ["id", "meeting", "description", "owner_user", "owner_participant", "due_date", "status"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        owner_user = attrs.get("owner_user", getattr(self.instance, "owner_user", None))
        owner_participant = attrs.get("owner_participant", getattr(self.instance, "owner_participant", None))
        if not owner_user and not owner_participant:
            raise serializers.ValidationError("An action item needs an owner (RSwitch user or participant).")
        return attrs


class MeetingSerializer(serializers.ModelSerializer):
    committee_name = serializers.CharField(source="committee.name", read_only=True)
    action_items = ActionItemSerializer(many=True, read_only=True)
    decisions_and_action_items = ActionItemSerializer(many=True, write_only=True, required=False)

    class Meta:
        model = Meeting
        fields = [
            "id",
            "committee",
            "committee_name",
            "date",
            "attendees",
            "agenda",
            "minutes_document",
            "action_items",
            "decisions_and_action_items",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def create(self, validated_data):
        items_data = validated_data.pop("decisions_and_action_items", [])
        meeting = super().create(validated_data)
        for item in items_data:
            ActionItem.objects.create(meeting=meeting, **item)
        return meeting
