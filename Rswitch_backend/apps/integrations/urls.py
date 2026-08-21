from rest_framework.routers import DefaultRouter

from .views import IntegrationViewSet, PipelineJobViewSet

router = DefaultRouter()
router.register("integrations", IntegrationViewSet, basename="integration")
router.register("pipelines/jobs", PipelineJobViewSet, basename="pipeline-job")

urlpatterns = router.urls
