from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets

from apps.core.permissions import IsBusinessOrReadOnly

from .models import FinancialInclusionMetric
from .serializers import FinancialInclusionMetricSerializer


class FinancialInclusionMetricViewSet(viewsets.ModelViewSet):
    """REQ-FIN-001..006."""

    queryset = FinancialInclusionMetric.objects.all()
    serializer_class = FinancialInclusionMetricSerializer
    permission_classes = [IsBusinessOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["institution_type", "region", "period"]
