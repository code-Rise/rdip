from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import AIAlertViewSet, AlertSettingsView

router = DefaultRouter()
router.register("ai-alerts", AIAlertViewSet, basename="ai-alert")

urlpatterns = router.urls + [
    path("ai-alerts-settings", AlertSettingsView.as_view(), name="ai-alert-settings"),
]
