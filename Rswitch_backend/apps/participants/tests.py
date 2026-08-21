from datetime import timedelta

import pytest
from django.utils import timezone

from apps.compliance.models import ComplianceRequirement, ComplianceSubmissionStatus, Frequency, Submission

from .services import compute_risk_score


@pytest.mark.django_db
class TestRiskScore:
    def test_insufficient_history_returns_pending_message(self, participant):
        result = compute_risk_score(participant)
        assert result.sufficient_history is False
        assert result.score is None
        assert result.message == "Insufficient data — score pending."

    def test_sufficient_history_computes_composite_score(self, participant):
        requirement = ComplianceRequirement.objects.create(
            participant=participant,
            requirement_name="Monthly AML report",
            frequency=Frequency.MONTHLY,
            due_date=timezone.localdate() + timedelta(days=30),
            submission_status=ComplianceSubmissionStatus.APPROVED,
        )
        old_submission = Submission.objects.create(
            requirement=requirement, status=ComplianceSubmissionStatus.APPROVED
        )
        old_submission.created_at = timezone.now() - timedelta(days=120)
        old_submission.save(update_fields=["created_at"])

        result = compute_risk_score(participant)
        assert result.sufficient_history is True
        assert result.score is not None
        assert 0 <= result.score <= 100


@pytest.mark.django_db
class TestParticipantViewSetRBAC:
    def test_technical_can_create_participant(self, auth_client):
        client, _ = auth_client(role="technical")
        resp = client.post(
            "/api/v1/participants/",
            {"name": "Equity Bank", "institution_type": "commercial_bank", "fsp_code": "085"},
            format="json",
        )
        assert resp.status_code == 201

    def test_compliance_cannot_create_participant(self, auth_client):
        client, _ = auth_client(role="compliance")
        resp = client.post(
            "/api/v1/participants/",
            {"name": "Equity Bank", "institution_type": "commercial_bank"},
            format="json",
        )
        assert resp.status_code == 403

    def test_compliance_can_view_participants(self, auth_client, participant):
        client, _ = auth_client(role="compliance")
        resp = client.get("/api/v1/participants/")
        assert resp.status_code == 200
        assert resp.data["count"] == 1
