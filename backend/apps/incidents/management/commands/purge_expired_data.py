"""Purge incident records past the explicitly configured retention window."""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.incidents.models import Incident
from apps.incidents.storage import get_storage_backend
from apps.notifications.models import NotificationSetting


class Command(BaseCommand):
    help = "Remove expired incident records and their private evidence when retention is enabled."

    @transaction.atomic
    def handle(self, *args, **options):
        row = NotificationSetting.objects.filter(key="retention_days").first()
        if not row or row.value is None:
            self.stdout.write("Retention is disabled; no records were purged.")
            return
        days = int(row.value)
        if days < 1:
            raise ValueError("retention_days must be null or a positive integer")
        cutoff = timezone.now() - timedelta(days=days)
        incidents = list(
            Incident.objects.filter(submitted_at__lt=cutoff).only("id", "evidence_key")
        )
        storage = get_storage_backend()
        for incident in incidents:
            if incident.evidence_key:
                storage.delete(incident.evidence_key)
            incident.delete()
        self.stdout.write(f"Purged {len(incidents)} expired incident record(s).")
