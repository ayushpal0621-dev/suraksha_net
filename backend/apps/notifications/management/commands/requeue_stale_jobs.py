from django.core.management.base import BaseCommand

from apps.notifications.services import requeue_stale_jobs


class Command(BaseCommand):
    help = "Re-enqueue queued outbox jobs older than one minute."

    def handle(self, *args, **options):
        self.stdout.write(f"Re-enqueued {requeue_stale_jobs()} stale jobs.")
