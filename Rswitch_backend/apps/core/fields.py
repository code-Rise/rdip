"""
Field-level encryption for secrets that must never be stored or displayed
in plain text (REQ-INTG-005, REQ-SET-002, NFR 17.2 "secrets storage").

Uses Fernet (AES-128-CBC + HMAC) with a key derived from
settings.FIELD_ENCRYPTION_KEY. Values are encrypted before hitting the
database and transparently decrypted on load; masked_value() supports the
"view masked" requirement for API keys without ever returning the secret.
"""

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import models


def _fernet() -> Fernet:
    return Fernet(settings.FIELD_ENCRYPTION_KEY)


class EncryptedTextField(models.TextField):
    """Transparently encrypts/decrypts a TextField at rest."""

    def get_prep_value(self, value):
        if value is None or value == "":
            return value
        return _fernet().encrypt(value.encode()).decode()

    def from_db_value(self, value, expression, connection):
        if not value:
            return value
        try:
            return _fernet().decrypt(value.encode()).decode()
        except InvalidToken:
            # Value predates the current key or is corrupt; surface as empty
            # rather than raising, so a single bad row doesn't break listing.
            return ""

    def to_python(self, value):
        return value


def masked_value(value: str, visible: int = 4) -> str:
    """e.g. 'sk_live_abcd1234' -> '••••••••1234' for display in the UI."""
    if not value:
        return ""
    tail = value[-visible:] if len(value) > visible else value
    return "•" * max(len(value) - len(tail), 4) + tail
