from django.urls import path
from rest_framework.routers import DefaultRouter

from . import auth_views
from .views import AuditLogListView, UserViewSet

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")

auth_urlpatterns = [
    path("auth/login", auth_views.LoginView.as_view(), name="auth-login"),
    path("auth/mfa/verify", auth_views.MFAVerifyView.as_view(), name="auth-mfa-verify"),
    path("auth/logout", auth_views.LogoutView.as_view(), name="auth-logout"),
    path(
        "auth/password/reset-request",
        auth_views.PasswordResetRequestView.as_view(),
        name="auth-password-reset-request",
    ),
    path("auth/password/reset", auth_views.PasswordResetConfirmView.as_view(), name="auth-password-reset"),
    path("audit-log", AuditLogListView.as_view(), name="audit-log"),
]

urlpatterns = router.urls + auth_urlpatterns
