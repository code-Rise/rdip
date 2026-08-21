from rest_framework import serializers

from .models import Notification, NotificationEvent, WebhookDeliveryLog


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "event", "title", "body", "link", "is_read", "created_at"]
        read_only_fields = fields


class WebhookDeliveryLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookDeliveryLog
        fields = [
            "id",
            "event",
            "target_url",
            "payload",
            "success",
            "response_status",
            "response_body",
            "error",
            "created_at",
        ]
        read_only_fields = fields


class WebhookTestTriggerSerializer(serializers.Serializer):
    event = serializers.ChoiceField(
        choices=NotificationEvent.choices, default=NotificationEvent.INCIDENT_CREATED
    )
    message = serializers.CharField(required=False, default="RDIP webhook prototype test")
