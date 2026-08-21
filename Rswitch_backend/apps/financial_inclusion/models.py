from django.db import models

from apps.core.models import TimeStampedModel
from apps.participants.models import InstitutionType


class FinancialInclusionMetric(TimeStampedModel):
    """SRS 5.10 / REQ-FIN-001..007. Indicative structure only — final
    fields/metrics are pending RSwitch data-availability confirmation
    (SRS 24.5), so this is deliberately schema-light and extensible."""

    institution_type = models.CharField(max_length=20, choices=InstitutionType.choices)
    region = models.CharField(max_length=100, blank=True)
    metric_name = models.CharField(max_length=150)
    value = models.FloatField()
    period = models.CharField(max_length=20, help_text='e.g. "2026-Q2"')
    data_source = models.CharField(max_length=150, blank=True)
    last_updated = models.DateField(auto_now=True)

    class Meta:
        db_table = "financial_inclusion_metrics"
        indexes = [
            models.Index(fields=["institution_type", "region", "period"]),
            models.Index(fields=["metric_name"]),
        ]
        ordering = ["-period"]

    def __str__(self):
        return f"{self.metric_name} — {self.institution_type} ({self.period})"
