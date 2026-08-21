from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from .models import ComplianceRequirement, ComplianceSubmissionStatus, Frequency


@pytest.fixture
def requirement(db, participant):
    return ComplianceRequirement.objects.create(
        participant=participant,
        requirement_name="Monthly AML report",
        frequency=Frequency.MONTHLY,
        due_date=timezone.localdate() + timedelta(days=10),
    )


@pytest.mark.django_db
class TestSubmissionUpload:
    def test_valid_csv_is_accepted(self, auth_client, requirement):
        client, _ = auth_client(role="compliance")
        csv_file = SimpleUploadedFile(
            "data.csv", b"name,amount\nAlice,100\nBob,200\n", content_type="text/csv"
        )
        resp = client.post(
            "/api/v1/compliance/submissions/",
            {"requirement": requirement.id, "file": csv_file},
            format="multipart",
        )
        assert resp.status_code == 201
        assert resp.data["status"] == ComplianceSubmissionStatus.SUBMITTED
        requirement.refresh_from_db()
        assert requirement.submission_status == ComplianceSubmissionStatus.SUBMITTED

    def test_malformed_csv_fails_validation_and_reports_row_errors(self, auth_client, requirement):
        client, _ = auth_client(role="compliance")
        bad_csv = SimpleUploadedFile("data.csv", b"name,amount\nAlice,100,extra\n", content_type="text/csv")
        resp = client.post(
            "/api/v1/compliance/submissions/",
            {"requirement": requirement.id, "file": bad_csv},
            format="multipart",
        )
        assert resp.status_code == 201
        assert resp.data["status"] == ComplianceSubmissionStatus.VALIDATION_FAILED
        assert resp.data["validation_errors"]

    def test_oversized_file_rejected(self, auth_client, requirement):
        client, _ = auth_client(role="compliance")
        big_file = SimpleUploadedFile("data.csv", b"x" * (51 * 1024 * 1024), content_type="text/csv")
        resp = client.post(
            "/api/v1/compliance/submissions/",
            {"requirement": requirement.id, "file": big_file},
            format="multipart",
        )
        assert resp.status_code == 400

    def test_technical_can_upload_on_behalf(self, auth_client, requirement):
        client, _ = auth_client(role="technical")
        csv_file = SimpleUploadedFile("data.csv", b"name\nAlice\n", content_type="text/csv")
        resp = client.post(
            "/api/v1/compliance/submissions/",
            {"requirement": requirement.id, "file": csv_file},
            format="multipart",
        )
        assert resp.status_code == 201

    def test_business_cannot_upload(self, auth_client, requirement):
        client, _ = auth_client(role="business")
        csv_file = SimpleUploadedFile("data.csv", b"name\nAlice\n", content_type="text/csv")
        resp = client.post(
            "/api/v1/compliance/submissions/",
            {"requirement": requirement.id, "file": csv_file},
            format="multipart",
        )
        assert resp.status_code == 403


@pytest.mark.django_db
class TestSubmissionReview:
    def test_reject_requires_20_char_reason(self, auth_client, requirement):
        client, _ = auth_client(role="compliance")
        csv_file = SimpleUploadedFile("data.csv", b"name\nAlice\n", content_type="text/csv")
        submission = client.post(
            "/api/v1/compliance/submissions/",
            {"requirement": requirement.id, "file": csv_file},
            format="multipart",
        ).data

        resp = client.put(
            f"/api/v1/compliance/submissions/{submission['id']}/review/",
            {"decision": "rejected", "reviewer_notes": "too short"},
            format="json",
        )
        assert resp.status_code == 400

    def test_approve_advances_recurring_due_date(self, auth_client, requirement):
        client, _ = auth_client(role="compliance")
        original_due_date = requirement.due_date
        csv_file = SimpleUploadedFile("data.csv", b"name\nAlice\n", content_type="text/csv")
        submission = client.post(
            "/api/v1/compliance/submissions/",
            {"requirement": requirement.id, "file": csv_file},
            format="multipart",
        ).data

        resp = client.put(
            f"/api/v1/compliance/submissions/{submission['id']}/review/",
            {"decision": "approved"},
            format="json",
        )
        assert resp.status_code == 200
        requirement.refresh_from_db()
        assert requirement.due_date > original_due_date
        assert requirement.submission_status == ComplianceSubmissionStatus.PENDING
