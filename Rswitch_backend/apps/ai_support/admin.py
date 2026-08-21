from django.contrib import admin

from .models import AIAlert, AlertNote, AlertSettings


class AlertNoteInline(admin.TabularInline):
    model = AlertNote
    extra = 0
    readonly_fields = ["author", "from_status", "to_status", "note", "created_at"]


@admin.register(AIAlert)
class AIAlertAdmin(admin.ModelAdmin):
    list_display = ["participant", "indicator", "status", "deviation_percent", "baseline_method"]
    list_filter = ["status", "baseline_method"]
    inlines = [AlertNoteInline]


@admin.register(AlertSettings)
class AlertSettingsAdmin(admin.ModelAdmin):
    list_display = ["escalation_threshold_days", "default_deviation_sensitivity_percent"]

    def has_add_permission(self, request):
        return not AlertSettings.objects.exists()
