import time

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.notifications.queue import process_sqs_batch
from apps.notifications.services import process_pending


class Command(BaseCommand):
    help = "Process pending notification outbox jobs once or continuously."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        once = options["once"]
        while True:
            count = process_sqs_batch() if settings.QUEUE_BACKEND == "sqs" else process_pending()
            self.stdout.write(f"Processed {count} notification jobs.")
            if once:
                break
            if settings.QUEUE_BACKEND == "db" and count == 0:
                time.sleep(1)
