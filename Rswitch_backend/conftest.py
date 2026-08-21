import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    from apps.users.models import User, UserStatus

    def _make(email="user@rswitch.rw", role="technical", **kwargs):
        user = User.objects.create_user(
            email=email,
            password="Sup3r-Secret-Passw0rd!",
            full_name="Test User",
            role=role,
        )
        user.status = UserStatus.ACTIVE
        for key, value in kwargs.items():
            setattr(user, key, value)
        user.save()
        return user

    return _make


@pytest.fixture
def auth_client(api_client, make_user):
    def _auth(role="technical"):
        user = make_user(email=f"{role}@rswitch.rw", role=role)
        api_client.force_authenticate(user=user)
        return api_client, user

    return _auth


@pytest.fixture
def participant(db):
    from apps.participants.models import InstitutionType, Participant

    return Participant.objects.create(
        name="Bank of Kigali",
        fsp_code="010",
        institution_type=InstitutionType.COMMERCIAL_BANK,
        region="Kigali",
    )
