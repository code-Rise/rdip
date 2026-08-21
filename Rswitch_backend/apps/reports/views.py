from django.http import FileResponse, Http404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import ReportsPermission

from .models import Report, ReportSchedule
from .serializers import ReportGenerateSerializer, ReportScheduleSerializer, ReportSerializer
from .services import generate_report


class ReportViewSet(viewsets.ReadOnlyModelViewSet):
    """REQ-RPT-001..004."""

    queryset = Report.objects.select_related("generated_by").all()
    serializer_class = ReportSerializer
    permission_classes = [ReportsPermission]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["report_type", "format"]

    @action(detail=False, methods=["post"])
    def generate(self, request):
        serializer = ReportGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        report = Report.objects.create(
            report_type=data["report_type"],
            name=data.get("name") or f"{data['report_type']}-{Report.objects.count() + 1}",
            filters=data.get("filters", {}),
            generated_by=request.user,
        )
        generate_report(report)
        return Response(ReportSerializer(report).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        report = self.get_object()
        if not report.file:
            raise Http404("Report file is not available.")
        return FileResponse(
            report.file.open("rb"), as_attachment=True, filename=report.file.name.split("/")[-1]
        )


class ReportScheduleViewSet(viewsets.ModelViewSet):
    """REQ-RPT-005."""

    queryset = ReportSchedule.objects.prefetch_related("recipients").all()
    serializer_class = ReportScheduleSerializer
    permission_classes = [ReportsPermission]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["report_type", "frequency", "is_active"]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
