from django.contrib import admin

from .models import Integration, PipelineJob


@admin.register(Integration)
class IntegrationAdmin(admin.ModelAdmin):
    list_display = ["participant", "source_name", "integration_mode", "status", "last_sync_at"]
    list_filter = ["status", "integration_mode"]
    search_fields = ["source_name", "participant__name"]
    exclude = ["credentials"]


@admin.register(PipelineJob)
class PipelineJobAdmin(admin.ModelAdmin):
    list_display = [
        "job_name",
        "integration",
        "status",
        "progress_percent",
        "records_processed",
        "error_count",
    ]
    list_filter = ["status"]
