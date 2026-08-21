from rest_framework import serializers

from .models import FinancialInclusionMetric


class FinancialInclusionMetricSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialInclusionMetric
        fields = [
            "id",
            "institution_type",
            "region",
            "metric_name",
            "value",
            "period",
            "data_source",
            "last_updated",
        ]
        read_only_fields = ["id", "last_updated"]
