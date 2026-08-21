from unittest.mock import Mock, patch

import pytest
import requests

from .models import NotificationEvent, WebhookDeliveryLog
from .services import trigger_n8n_webhook


@pytest.mark.django_db
class TestWebhookTrigger:
    @patch("apps.notifications.services.requests.post")
    def test_successful_call_is_logged(self, mock_post, settings):
        settings.N8N_WEBHOOK_ENABLED = True
        mock_post.return_value = Mock(ok=True, status_code=200, text="")

        log = trigger_n8n_webhook(NotificationEvent.INCIDENT_CREATED, {"participant": "Bank of Kigali"})

        assert log.success is True
        assert log.response_status == 200
        assert WebhookDeliveryLog.objects.count() == 1

    @patch("apps.notifications.services.requests.post")
    def test_network_failure_is_logged_not_raised(self, mock_post, settings):
        settings.N8N_WEBHOOK_ENABLED = True
        mock_post.side_effect = requests.ConnectionError("n8n unreachable")

        log = trigger_n8n_webhook(NotificationEvent.INTEGRATION_FAILED, {"integration_id": 1})

        assert log.success is False
        assert "unreachable" in log.error

    def test_disabled_flag_skips_call_but_still_logs(self, settings):
        settings.N8N_WEBHOOK_ENABLED = False

        log = trigger_n8n_webhook(NotificationEvent.INCIDENT_CREATED, {"x": 1})

        assert log.success is False
        assert "skipped" in log.error


@pytest.mark.django_db
class TestWebhookTestTriggerView:
    def test_technical_only(self, auth_client):
        client, _ = auth_client(role="business")
        resp = client.post("/api/v1/notifications/webhook-test", {"event": "incident_created"}, format="json")
        assert resp.status_code == 403

    @patch("apps.notifications.services.requests.post")
    def test_technical_can_trigger(self, mock_post, auth_client, settings):
        settings.N8N_WEBHOOK_ENABLED = True
        mock_post.return_value = Mock(ok=True, status_code=200, text="")
        client, _ = auth_client(role="technical")
        resp = client.post("/api/v1/notifications/webhook-test", {"event": "incident_created"}, format="json")
        assert resp.status_code == 200
        assert resp.data["success"] is True
