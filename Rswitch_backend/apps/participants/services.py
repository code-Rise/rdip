"""REQ-P360-009..012 / SRS 11.5: composite participant risk score.

Weighted average of: integration reliability (30%), compliance adherence
rate (30%), incident frequency (20%), overdue submission rate (20%). Each
component is expressed 0 (best) .. 100 (worst) so the composite is directly
comparable to the stored risk_score. Score is only computed once at least
3 months of submission history exists; otherwise callers get an
"Insufficient data" result rather than a misleading number.
"""

from dataclasses import dataclass

from django.utils import timezone

MIN_HISTORY_DAYS = 90


@dataclass
class RiskScoreResult:
    participant_id: int
    score: float | None
    compliance_risk: float | None
    operational_risk: float | None
    technical_risk: float | None
    sufficient_history: bool
    message: str | None


def _integration_reliability_risk(participant) -> float:
    integrations = list(participant.integrations.all())
    if not integrations:
        return 0.0
    unhealthy = sum(1 for i in integrations if i.status not in ("connected", "maintenance"))
    return round((unhealthy / len(integrations)) * 100, 2)


def _compliance_adherence_risk(participant) -> float:
    requirements = list(participant.compliance_requirements.all())
    if not requirements:
        return 0.0
    non_approved = sum(1 for r in requirements if r.submission_status != "approved")
    return round((non_approved / len(requirements)) * 100, 2)


def _overdue_submission_risk(participant) -> float:
    requirements = list(participant.compliance_requirements.all())
    if not requirements:
        return 0.0
    overdue = sum(1 for r in requirements if r.submission_status == "overdue")
    return round((overdue / len(requirements)) * 100, 2)


_SEVERITY_WEIGHT = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def _incident_frequency_risk(participant) -> float:
    twelve_months_ago = timezone.now() - timezone.timedelta(days=365)
    incidents = participant.incidents.filter(created_at__gte=twelve_months_ago)
    if not incidents.exists():
        return 0.0
    weighted = sum(_SEVERITY_WEIGHT.get(i.severity, 1) for i in incidents)
    # Normalize: 10+ weighted-severity points in a year saturates the score.
    return round(min(weighted / 10 * 100, 100), 2)


def _earliest_submission_date(participant):
    from apps.compliance.models import Submission

    first = (
        Submission.objects.filter(requirement__participant=participant)
        .order_by("created_at")
        .values_list("created_at", flat=True)
        .first()
    )
    return first


def compute_risk_score(participant) -> RiskScoreResult:
    earliest = _earliest_submission_date(participant)
    history_days = (timezone.now() - earliest).days if earliest else 0

    if history_days < MIN_HISTORY_DAYS:
        return RiskScoreResult(
            participant_id=participant.id,
            score=None,
            compliance_risk=None,
            operational_risk=None,
            technical_risk=None,
            sufficient_history=False,
            message="Insufficient data — score pending.",
        )

    technical_risk = _integration_reliability_risk(participant)
    compliance_risk = _compliance_adherence_risk(participant)
    operational_risk = _incident_frequency_risk(participant)
    overdue_risk = _overdue_submission_risk(participant)

    composite = round(
        technical_risk * 0.30 + compliance_risk * 0.30 + operational_risk * 0.20 + overdue_risk * 0.20,
        2,
    )

    return RiskScoreResult(
        participant_id=participant.id,
        score=composite,
        compliance_risk=compliance_risk,
        operational_risk=operational_risk,
        technical_risk=technical_risk,
        sufficient_history=True,
        message=None,
    )
