from django.contrib import admin

from .models import FinancialInclusionMetric


@admin.register(FinancialInclusionMetric)
class FinancialInclusionMetricAdmin(admin.ModelAdmin):
    list_display = ["metric_name", "institution_type", "region", "period", "value"]
    list_filter = ["institution_type", "period"]
