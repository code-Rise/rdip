from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.ai_support.models import AIAlert
from apps.compliance.models import Incident
from apps.integrations.models import Integration, IntegrationStatus

from .services import notify_ai_alert_generated, notify_incident_created, notify_integration_failed


@receiver(post_save, sender=Incident)
def on_incident_created(sender, instance, created, **kwargs):
    if created:
        notify_incident_created(instance)


@receiver(post_save, sender=Integration)
def on_integration_status_changed(sender, instance, created, **kwargs):
    if not created and instance.status == IntegrationStatus.DISCONNECTED:
        notify_integration_failed(instance)


@receiver(post_save, sender=AIAlert)
def on_ai_alert_generated(sender, instance, created, **kwargs):
    if created:
        notify_ai_alert_generated(instance)
