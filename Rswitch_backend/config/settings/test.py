from .base import *  # noqa: F403

DEBUG = False
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # faster test runs
N8N_WEBHOOK_ENABLED = False
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
