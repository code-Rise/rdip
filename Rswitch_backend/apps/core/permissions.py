"""
Role-based permissions matching the RDIP SRS Section 4.2 / 12.1 permission
matrix. Three roles exist: compliance, business, technical. "Manage" means
read+write+create+delete; "View" means read-only.
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

TECHNICAL = "technical"
COMPLIANCE = "compliance"
BUSINESS = "business"


class RolePermission(BasePermission):
    """
    Base class for view-level RBAC. Subclasses declare which roles may
    write (manage_roles) vs. which roles may only read (view_roles).
    Superusers always pass.
    """

    manage_roles: set[str] = set()
    view_roles: set[str] = set()

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.is_superuser:
            return True

        role = getattr(user, "role", None)
        if role in self.manage_roles:
            return True
        if request.method in SAFE_METHODS and role in self.view_roles:
            return True
        return False


class IsTechnicalOrReadOnlyForComplianceBusiness(RolePermission):
    """Integrations, Pipeline Monitor, Standards & Mapping: Technical manages, others view."""

    manage_roles = {TECHNICAL}
    view_roles = {TECHNICAL, COMPLIANCE, BUSINESS}


class IsComplianceOrReadOnly(RolePermission):
    """Governance, Compliance Monitoring: Compliance manages, others view."""

    manage_roles = {COMPLIANCE}
    view_roles = {TECHNICAL, COMPLIANCE, BUSINESS}


class IsBusinessOrReadOnly(RolePermission):
    """AI Decision Support, Financial Inclusion: Business manages, others view."""

    manage_roles = {BUSINESS}
    view_roles = {TECHNICAL, COMPLIANCE, BUSINESS}


class IsTechnicalOnly(RolePermission):
    """Users & Security, Settings management: Technical only."""

    manage_roles = {TECHNICAL}
    view_roles = {TECHNICAL}


class IsComplianceOrTechnicalOrReadOnly(RolePermission):
    """Compliance — Upload Submission: Compliance + Technical manage (SRS 12.1)."""

    manage_roles = {COMPLIANCE, TECHNICAL}
    view_roles = {TECHNICAL, COMPLIANCE, BUSINESS}


class ReportsPermission(RolePermission):
    """Reports — Generate/Schedule: Compliance + Business (SRS 12.1); Technical view-only."""

    manage_roles = {COMPLIANCE, BUSINESS}
    view_roles = {TECHNICAL, COMPLIANCE, BUSINESS}


class AuditLogViewPermission(RolePermission):
    """Audit Log — View: Compliance + Technical only (SRS 12.1); Business has no access."""

    manage_roles = {TECHNICAL}
    view_roles = {TECHNICAL, COMPLIANCE}


class ReadOnlyForAllRoles(RolePermission):
    """Participant 360, Dashboard: every authenticated role can view."""

    manage_roles: set[str] = set()
    view_roles = {TECHNICAL, COMPLIANCE, BUSINESS}
