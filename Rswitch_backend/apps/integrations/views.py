from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import IsTechnicalOrReadOnlyForComplianceBusiness

from .models import Integration, IntegrationStatus, PipelineJob, PipelineJobStatus
from .serializers import IntegrationSerializer, PipelineJobLogSerializer, PipelineJobSerializer


class IntegrationViewSet(viewsets.ModelViewSet):
    """REQ-INTG-001..011."""

    queryset = Integration.objects.select_related("participant").all()
    serializer_class = IntegrationSerializer
    permission_classes = [IsTechnicalOrReadOnlyForComplianceBusiness]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "integration_mode", "participant"]
    search_fields = ["source_name", "participant__name"]
    ordering_fields = ["last_sync_at", "created_at"]

    @action(detail=True, methods=["post"])
    def sync(self, request, pk=None):
        """REQ-INTG-006: trigger a manual sync for a configured integration.

        Prototype implementation: runs synchronously and records a
        completed PipelineJob rather than dispatching to a real queue
        worker, which is out of scope for this sprint.
        """
        integration = self.get_object()
        now = timezone.now()

        job = PipelineJob.objects.create(
            integration=integration,
            job_name=f"manual-sync-{integration.source_name}",
            status=PipelineJobStatus.RUNNING,
            started_at=now,
        )

        job.status = PipelineJobStatus.COMPLETED
        job.progress_percent = 100
        job.finished_at = timezone.now()
        job.records_processed = 0
        job.execution_log = f"[{now.isoformat()}] Manual sync triggered by {request.user.email}\nCompleted."
        job.save()

        integration.status = IntegrationStatus.CONNECTED
        integration.last_sync_at = job.finished_at
        integration.last_sync_records = job.records_processed
        integration.last_sync_errors = job.error_count
        integration.save(
            update_fields=["status", "last_sync_at", "last_sync_records", "last_sync_errors", "updated_at"]
        )

        return Response(
            {
                "integration": IntegrationSerializer(integration).data,
                "job": PipelineJobSerializer(job).data,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class PipelineJobViewSet(viewsets.ReadOnlyModelViewSet):
    """REQ-PIPE-001..010."""

    queryset = PipelineJob.objects.select_related("integration", "integration__participant").all()
    serializer_class = PipelineJobSerializer
    permission_classes = [IsTechnicalOrReadOnlyForComplianceBusiness]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["status", "integration", "integration__participant"]
    ordering_fields = ["created_at", "started_at"]

    @action(detail=True, methods=["get"])
    def logs(self, request, pk=None):
        """REQ-PIPE-004: step-by-step execution log."""
        job = self.get_object()
        return Response(PipelineJobLogSerializer(job).data)

    @action(detail=True, methods=["post"])
    def reprocess(self, request, pk=None):
        """REQ-PIPE-005: reprocess a failed job."""
        job = self.get_object()
        if job.status != PipelineJobStatus.FAILED:
            return Response(
                {"detail": "Only failed jobs can be reprocessed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        job.status = PipelineJobStatus.QUEUED
        job.progress_percent = 0
        job.started_at = None
        job.finished_at = None
        job.execution_log += f"\n[{timezone.now().isoformat()}] Reprocess requested by {request.user.email}"
        job.save()
        return Response(PipelineJobSerializer(job).data)

    @action(detail=True, methods=["post"])
    def stop(self, request, pk=None):
        """REQ-PIPE-006: stop a running job."""
        job = self.get_object()
        if job.status != PipelineJobStatus.RUNNING:
            return Response(
                {"detail": "Only running jobs can be stopped."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        job.status = PipelineJobStatus.PAUSED
        job.finished_at = timezone.now()
        job.execution_log += f"\n[{timezone.now().isoformat()}] Stopped by {request.user.email}"
        job.save()
        return Response(PipelineJobSerializer(job).data)
