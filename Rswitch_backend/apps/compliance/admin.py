from django.contrib import admin

from .models import (
    ComplianceDocument,
    ComplianceRequirement,
    Incident,
    RemediationAction,
    Submission,
)


@admin.register(ComplianceRequirement)
class ComplianceRequirementAdmin(admin.ModelAdmin):
    list_display = ["requirement_name", "participant", "frequency", "due_date", "submission_status"]
    list_filter = ["submission_status", "frequency"]
    search_fields = ["requirement_name", "participant__name"]


class RemediationActionInline(admin.TabularInline):
    model = RemediationAction
    extra = 0


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ["id", "requirement", "status", "record_count", "error_count", "created_at"]
    list_filter = ["status"]


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ["id", "participant", "severity", "status", "assigned_owner", "created_at"]
    list_filter = ["severity", "status"]
    inlines = [RemediationActionInline]


@admin.register(ComplianceDocument)
class ComplianceDocumentAdmin(admin.ModelAdmin):
    list_display = ["document_name", "participant", "document_type", "status", "expiry_date"]
    list_filter = ["document_type", "status"]
    search_fields = ["document_name", "participant__name"]
