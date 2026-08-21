from django.contrib import admin

from .models import ActionItem, CommitteeMembership, GovernanceCommittee, GovernanceDocument, Meeting


@admin.register(GovernanceCommittee)
class GovernanceCommitteeAdmin(admin.ModelAdmin):
    list_display = ["name", "chair"]


@admin.register(CommitteeMembership)
class CommitteeMembershipAdmin(admin.ModelAdmin):
    list_display = ["committee", "user", "participant", "role_title"]


@admin.register(GovernanceDocument)
class GovernanceDocumentAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "committee", "version", "access_level"]
    list_filter = ["category", "access_level"]


class ActionItemInline(admin.TabularInline):
    model = ActionItem
    extra = 0


@admin.register(Meeting)
class MeetingAdmin(admin.ModelAdmin):
    list_display = ["committee", "date"]
    inlines = [ActionItemInline]


@admin.register(ActionItem)
class ActionItemAdmin(admin.ModelAdmin):
    list_display = ["description", "owner_user", "owner_participant", "due_date", "status"]
    list_filter = ["status"]
