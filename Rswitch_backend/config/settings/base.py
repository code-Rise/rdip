"""
Base settings shared by every environment.

12-factor config: every environment-specific value is read from the
process environment via django-environ, never hardcoded here. See
.env.example for the full list of supported variables.
"""

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
)

# Reads a .env file if present; in real deployments the platform (ECS,
# GitHub Actions, etc.) injects real environment variables instead.
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="django-insecure-change-me-in-env")

# Fernet key backing apps.core.fields.EncryptedTextField (credentials,
# integration endpoints, API keys). Generate with:
#   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
FIELD_ENCRYPTION_KEY = env(
    "FIELD_ENCRYPTION_KEY",
    # Dev-only fallback key. Every non-dev environment MUST set its own via
    # the environment / secrets manager — never reuse this value.
    default="_4MPM_DvUbfw27qXomIvrhvdIbf85FL-I4pok4h8s5E=",
)
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "django_filters",
    "corsheaders",
    "simple_history",
]

LOCAL_APPS = [
    "apps.core",
    "apps.users",
    "apps.participants",
    "apps.integrations",
    "apps.compliance",
    "apps.governance",
    "apps.ai_support",
    "apps.financial_inclusion",
    "apps.reports",
    "apps.notifications",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "simple_history.middleware.HistoryRequestMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default="postgres://rswitch:rswitch@localhost:5432/rswitch",
    ),
}
DATABASES["default"]["ATOMIC_REQUESTS"] = True

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "users.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# I18N / TZ
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = env("DJANGO_TIME_ZONE", default="Africa/Kigali")
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static / media
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# DRF
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardResultsPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "EXCEPTION_HANDLER": "apps.core.exceptions.rdip_exception_handler",
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

SIMPLE_JWT = {
    # REQ-AUTH-005: 30 minute inactivity session timeout
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# REQ-AUTH-004: password reset link expires in 60 minutes
PASSWORD_RESET_TIMEOUT = 60 * 60

# REQ-AUTH-003: lock account for 30 minutes after 5 consecutive failed attempts
LOGIN_MAX_FAILED_ATTEMPTS = 5
LOGIN_LOCKOUT_MINUTES = 30
# Time window an issued MFA challenge token remains valid
MFA_CHALLENGE_TIMEOUT_SECONDS = 5 * 60

SPECTACULAR_SETTINGS = {
    "TITLE": "RSwitch Data Intelligence Platform (RDIP) API",
    "DESCRIPTION": (
        "Operational intelligence and governance API for RSwitch and its "
        "participating financial institutions. Covers participant "
        "monitoring, compliance tracking, integrations/pipeline health, "
        "governance, AI decision support, and reporting."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": r"/api/v1",
    "SWAGGER_UI_SETTINGS": {"deepLinking": True},
    # Several models share a "status" field name with distinct choice sets
    # (Integration, PipelineJob, Submission, Incident, ActionItem, AIAlert);
    # name each enum explicitly instead of letting drf-spectacular
    # auto-suffix them (StatusF04Enum, etc.).
    "ENUM_NAME_OVERRIDES": {
        "IntegrationStatusEnum": "apps.integrations.models.IntegrationStatus",
        "PipelineJobStatusEnum": "apps.integrations.models.PipelineJobStatus",
        "ComplianceSubmissionStatusEnum": "apps.compliance.models.ComplianceSubmissionStatus",
        "IncidentStatusEnum": "apps.compliance.models.IncidentStatus",
        "ComplianceDocumentStatusEnum": "apps.compliance.models.ComplianceDocumentStatus",
        # RemediationAction and ActionItem share the same
        # Open/In Progress/Completed/Overdue value set, so drf-spectacular
        # merges them into one enum component under a single name.
        "ProgressStatusEnum": "apps.governance.models.ActionItemStatus",
        "AlertStatusEnum": "apps.ai_support.models.AlertStatus",
        "UserStatusEnum": "apps.users.models.UserStatus",
        "ParticipantStatusEnum": "apps.participants.models.ParticipantStatus",
    },
}

# ---------------------------------------------------------------------------
# CORS (frontend runs on a separate origin during development)
# ---------------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:5173"])

# ---------------------------------------------------------------------------
# n8n webhook integration (Sprint 2 item 6 — notification prototype)
# ---------------------------------------------------------------------------
N8N_BASE_URL = env("N8N_BASE_URL", default="http://localhost:5678")
N8N_WEBHOOK_PATH = env("N8N_WEBHOOK_PATH", default="/webhook/rdip-notifications")
N8N_WEBHOOK_TOKEN = env("N8N_WEBHOOK_TOKEN", default="")
N8N_WEBHOOK_TIMEOUT_SECONDS = env.int("N8N_WEBHOOK_TIMEOUT_SECONDS", default=5)
N8N_WEBHOOK_ENABLED = env.bool("N8N_WEBHOOK_ENABLED", default=True)

# ---------------------------------------------------------------------------
# Security defaults (tightened further in production.py)
# ---------------------------------------------------------------------------
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_AGE = 60 * 30  # REQ-AUTH-005: 30 minute session timeout

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
        },
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "verbose"},
    },
    "root": {"handlers": ["console"], "level": env("DJANGO_LOG_LEVEL", default="INFO")},
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "rdip": {"handlers": ["console"], "level": "DEBUG", "propagate": False},
    },
}
