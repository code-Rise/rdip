import pytest


@pytest.mark.django_db
class TestLogin:
    def test_valid_credentials_return_tokens(self, api_client, make_user):
        make_user(email="a@rswitch.rw", role="compliance")
        resp = api_client.post(
            "/api/v1/auth/login",
            {"email": "a@rswitch.rw", "password": "Sup3r-Secret-Passw0rd!"},
            format="json",
        )
        assert resp.status_code == 200
        assert "access" in resp.data
        assert "refresh" in resp.data

    def test_invalid_password_rejected(self, api_client, make_user):
        make_user(email="b@rswitch.rw", role="compliance")
        resp = api_client.post(
            "/api/v1/auth/login",
            {"email": "b@rswitch.rw", "password": "wrong"},
            format="json",
        )
        assert resp.status_code == 401

    def test_account_locks_after_five_failed_attempts(self, api_client, make_user):
        make_user(email="c@rswitch.rw", role="compliance")
        for _ in range(5):
            api_client.post(
                "/api/v1/auth/login", {"email": "c@rswitch.rw", "password": "wrong"}, format="json"
            )

        resp = api_client.post(
            "/api/v1/auth/login",
            {"email": "c@rswitch.rw", "password": "Sup3r-Secret-Passw0rd!"},
            format="json",
        )
        assert resp.status_code == 423


@pytest.mark.django_db
class TestUserInvite:
    def test_technical_can_invite(self, auth_client):
        client, _ = auth_client(role="technical")
        resp = client.post(
            "/api/v1/users/invite/",
            {"email": "new@rswitch.rw", "full_name": "New Person", "role": "business"},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["status"] == "invited"

    def test_compliance_cannot_invite(self, auth_client):
        client, _ = auth_client(role="compliance")
        resp = client.post(
            "/api/v1/users/invite/",
            {"email": "new2@rswitch.rw", "full_name": "New Person", "role": "business"},
            format="json",
        )
        assert resp.status_code == 403
