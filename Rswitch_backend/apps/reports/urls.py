from rest_framework.routers import DefaultRouter

from .views import ReportScheduleViewSet, ReportViewSet

router = DefaultRouter()
router.register("reports/schedules", ReportScheduleViewSet, basename="report-schedule")
router.register("reports", ReportViewSet, basename="report")

urlpatterns = router.urls
