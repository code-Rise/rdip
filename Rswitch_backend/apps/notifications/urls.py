from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import NotificationViewSet, WebhookDeliveryLogViewSet, WebhookTestTriggerView

router = DefaultRouter()
router.register("notifications", NotificationViewSet, basename="notification")
router.register("notifications/webhook-logs", WebhookDeliveryLogViewSet, basename="webhook-log")

urlpatterns = router.urls + [
    path("notifications/webhook-test", WebhookTestTriggerView.as_view(), name="webhook-test-trigger"),
]
