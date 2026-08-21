import pytest

from .models import AIAlert, AlertStatus, BaselineMethod


@pytest.fixture
def alert(db, participant):
    return AIAlert.objects.create(
        participant=participant,
        indicator="submission error rate",
        baseline_value=2.0,
        current_value=18.0,
        deviation_percent=800.0,
        recommended_investigation_area="Check ETL job.",
        baseline_method=BaselineMethod.PREDEFINED_THRESHOLD,
    )


@pytest.mark.django_db
class TestAlertLifecycle:
    def test_cannot_skip_acknowledged(self, auth_client, alert):
        client, _ = auth_client(role="business")
        resp = client.post(
            f"/api/v1/ai-alerts/{alert.id}/transition/",
            {"to_status": AlertStatus.UNDER_INVESTIGATION, "note": "skipping ahead"},
            format="json",
        )
        assert resp.status_code == 400
        alert.refresh_from_db()
        assert alert.status == AlertStatus.GENERATED

    def test_acknowledge_then_investigate(self, auth_client, alert):
        client, _ = auth_client(role="business")
        resp = client.post(
            f"/api/v1/ai-alerts/{alert.id}/transition/",
            {"to_status": AlertStatus.ACKNOWLEDGED, "note": "seen it"},
            format="json",
        )
        assert resp.status_code == 200
        alert.refresh_from_db()
        assert alert.status == AlertStatus.ACKNOWLEDGED
        assert alert.acknowledged_at is not None

        resp = client.post(
            f"/api/v1/ai-alerts/{alert.id}/transition/",
            {"to_status": AlertStatus.UNDER_INVESTIGATION, "note": "digging in"},
            format="json",
        )
        assert resp.status_code == 200

    def test_closing_requires_20_char_summary(self, auth_client, alert):
        client, _ = auth_client(role="business")
        alert.status = AlertStatus.RESOLVED
        alert.save()

        resp = client.post(
            f"/api/v1/ai-alerts/{alert.id}/transition/",
            {"to_status": AlertStatus.CLOSED, "note": "too short"},
            format="json",
        )
        assert resp.status_code == 400

        resp = client.post(
            f"/api/v1/ai-alerts/{alert.id}/transition/",
            {"to_status": AlertStatus.CLOSED, "note": "Root cause identified and fully remediated today."},
            format="json",
        )
        assert resp.status_code == 200
        alert.refresh_from_db()
        assert alert.status == AlertStatus.CLOSED

    def test_closed_alert_cannot_transition_again(self, auth_client, alert):
        client, _ = auth_client(role="business")
        alert.status = AlertStatus.CLOSED
        alert.resolution_summary = "Already closed out with full detail here."
        alert.save()

        resp = client.post(
            f"/api/v1/ai-alerts/{alert.id}/transition/",
            {"to_status": AlertStatus.RESOLVED, "note": "reopening attempt"},
            format="json",
        )
        assert resp.status_code == 400

    def test_compliance_role_cannot_manage_alerts(self, auth_client, alert):
        client, _ = auth_client(role="compliance")
        resp = client.post(
            f"/api/v1/ai-alerts/{alert.id}/transition/",
            {"to_status": AlertStatus.ACKNOWLEDGED, "note": "trying anyway"},
            format="json",
        )
        assert resp.status_code == 403
