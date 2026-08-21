from django.urls import include, path

urlpatterns = [
    path("", include("apps.users.urls")),
    path("", include("apps.participants.urls")),
    path("", include("apps.integrations.urls")),
    path("", include("apps.compliance.urls")),
    path("", include("apps.governance.urls")),
    path("", include("apps.ai_support.urls")),
    path("", include("apps.financial_inclusion.urls")),
    path("", include("apps.reports.urls")),
    path("", include("apps.notifications.urls")),
]
