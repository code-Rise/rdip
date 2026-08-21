from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import LoginAttempt, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    model = User
    ordering = ["full_name"]
    list_display = ["email", "full_name", "role", "status", "mfa_enabled", "is_staff", "last_login"]
    list_filter = ["role", "status", "mfa_enabled", "is_staff"]
    search_fields = ["email", "full_name"]
    readonly_fields = ["last_login", "created_at", "updated_at"]

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("full_name", "role", "status", "mfa_enabled")}),
        ("Permissions", {"fields": ("is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "invited_at", "invite_token_expires_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "role", "password1", "password2"),
            },
        ),
    )


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    list_display = ["email", "successful", "ip_address", "created_at"]
    list_filter = ["successful"]
    search_fields = ["email", "ip_address"]
    readonly_fields = [f.name for f in LoginAttempt._meta.fields]

    def has_add_permission(self, request):
        return False
