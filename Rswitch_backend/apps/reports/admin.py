from django.contrib import admin

from .models import Report, ReportSchedule


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["name", "report_type", "format", "generated_by", "created_at"]
    list_filter = ["report_type", "format"]


@admin.register(ReportSchedule)
class ReportScheduleAdmin(admin.ModelAdmin):
    list_display = ["report_type", "frequency", "is_active", "last_run_at"]
    list_filter = ["report_type", "frequency", "is_active"]
