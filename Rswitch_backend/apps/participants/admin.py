from django.contrib import admin

from .models import Participant, ParticipantNote


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ["name", "fsp_code", "institution_type", "region", "status", "is_active", "risk_score"]
    list_filter = ["institution_type", "status", "is_active", "region"]
    search_fields = ["name", "short_name", "fsp_code"]


@admin.register(ParticipantNote)
class ParticipantNoteAdmin(admin.ModelAdmin):
    list_display = ["participant", "author", "created_at"]
    list_filter = ["participant"]
