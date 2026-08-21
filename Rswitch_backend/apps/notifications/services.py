"""
Sprint 2 item 6 — prototype webhook trigger: Django -> n8n -> Slack/Email.

trigger_n8n_webhook() POSTs a JSON event payload to the n8n webhook URL
configured via N8N_BASE_URL/N8N_WEBHOOK_PATH. n8n owns the actual
Slack/Email delivery via its own workflow (see deploy/n8n/rdip-notifications-workflow.json);
Django's job ends at "the webhook was called and the outcome logged" —
every attempt, success or failure, is recorded in WebhookDeliveryLog so the
acceptance criteria (webhook received, message delivered, execution
logged) can be verified end to end.
"""

import logging

import requests
from django.conf import settings
from django.core.mail import send_mail

from .models import Notification, NotificationEvent, WebhookDeliveryLog

logger = logging.getLogger("rdip")


def create_notification(recipient, event: str, title: str, body: str = "", link: str = "") -> Notification:
    """REQ-NOTIF-001: in-app notification."""
    return Notification.objects.create(recipient=recipient, event=event, title=title, body=body, link=link)


def trigger_n8n_webhook(event: str, payload: dict) -> WebhookDeliveryLog:
    """POST an event to n8n. Always returns a WebhookDeliveryLog, even on
    failure — the log IS the audit trail this prototype exists to prove."""
    target_url = settings.N8N_BASE_URL.rstrip("/") + settings.N8N_WEBHOOK_PATH

    if not settings.N8N_WEBHOOK_ENABLED:
        return WebhookDeliveryLog.objects.create(
            event=event,
            target_url=target_url,
            payload=payload,
            success=False,
            error="N8N_WEBHOOK_ENABLED is False; call skipped.",
        )

    headers = {"Content-Type": "application/json"}
    if settings.N8N_WEBHOOK_TOKEN:
        headers["Authorization"] = f"Bearer {settings.N8N_WEBHOOK_TOKEN}"

    body = {"event": event, **payload}

    try:
        response = requests.post(
            target_url,
            json=body,
            headers=headers,
            timeout=settings.N8N_WEBHOOK_TIMEOUT_SECONDS,
        )
        log = WebhookDeliveryLog.objects.create(
            event=event,
            target_url=target_url,
            payload=payload,
            success=response.ok,
            response_status=response.status_code,
            response_body=response.text[:2000],
        )
        if not response.ok:
            logger.warning("n8n webhook %s returned %s", event, response.status_code)
        return log
    except requests.RequestException as exc:
        logger.error("n8n webhook %s failed: %s", event, exc)
        return WebhookDeliveryLog.objects.create(
            event=event,
            target_url=target_url,
            payload=payload,
            success=False,
            error=str(exc),
        )


def send_user_invited_email(user):
    """REQ-USR-002: invitation email with a 48h registration link."""
    send_mail(
        subject="You've been invited to RDIP",
        message=(
            f"Hi {user.full_name},\n\n"
            f"You've been invited to the RSwitch Data Intelligence Platform as a {user.get_role_display()}.\n"
            f"Your invitation link expires at {user.invite_token_expires_at}.\n"
        ),
        from_email=None,
        recipient_list=[user.email],
    )
    trigger_n8n_webhook(
        NotificationEvent.USER_INVITED,
        {"email": user.email, "full_name": user.full_name, "role": user.role},
    )


def notify_incident_created(incident):
    """SRS 13: incident created -> assigned owner, Email + In-app."""
    if incident.assigned_owner:
        create_notification(
            recipient=incident.assigned_owner,
            event=NotificationEvent.INCIDENT_CREATED,
            title=f"New {incident.severity} incident — {incident.participant.name}",
            body=incident.description,
            link=f"/compliance/incidents/{incident.id}",
        )

    trigger_n8n_webhook(
        NotificationEvent.INCIDENT_CREATED,
        {
            "incident_id": incident.id,
            "participant": incident.participant.name,
            "severity": incident.severity,
            "description": incident.description,
            "assigned_owner_email": incident.assigned_owner.email if incident.assigned_owner else None,
        },
    )


def notify_integration_failed(integration):
    """SRS 13: integration fails -> Technical/Admin team, Email + In-app."""
    from apps.users.models import Role, User

    for user in User.objects.filter(role=Role.TECHNICAL, status="active"):
        create_notification(
            recipient=user,
            event=NotificationEvent.INTEGRATION_FAILED,
            title=f"Integration disconnected — {integration.participant.name}",
            body=f"{integration.source_name} status: {integration.status}",
            link=f"/integrations/{integration.id}",
        )

    trigger_n8n_webhook(
        NotificationEvent.INTEGRATION_FAILED,
        {
            "integration_id": integration.id,
            "participant": integration.participant.name,
            "source_name": integration.source_name,
            "status": integration.status,
        },
    )


def notify_ai_alert_generated(alert):
    """SRS 13: AI alert generated -> Business + Compliance users, in-app."""
    from apps.users.models import Role, User

    for user in User.objects.filter(role__in=[Role.BUSINESS, Role.COMPLIANCE], status="active"):
        create_notification(
            recipient=user,
            event=NotificationEvent.AI_ALERT_GENERATED,
            title=f"AI alert — {alert.participant.name}: {alert.indicator}",
            body=alert.recommended_investigation_area,
            link=f"/ai-decision-support/alerts/{alert.id}",
        )
