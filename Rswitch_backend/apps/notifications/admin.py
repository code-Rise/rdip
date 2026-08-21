from django.contrib import admin

from .models import Notification, WebhookDeliveryLog


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["recipient", "event", "title", "is_read", "created_at"]
    list_filter = ["event", "is_read"]


@admin.register(WebhookDeliveryLog)
class WebhookDeliveryLogAdmin(admin.ModelAdmin):
    list_display = ["event", "target_url", "success", "response_status", "created_at"]
    list_filter = ["event", "success"]
    readonly_fields = [f.name for f in WebhookDeliveryLog._meta.fields]

    def has_add_permission(self, request):
        return False
