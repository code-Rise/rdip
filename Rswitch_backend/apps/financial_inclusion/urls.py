from rest_framework.routers import DefaultRouter

from .views import FinancialInclusionMetricViewSet

router = DefaultRouter()
router.register(
    "financial-inclusion/metrics", FinancialInclusionMetricViewSet, basename="financial-inclusion-metric"
)

urlpatterns = router.urls
