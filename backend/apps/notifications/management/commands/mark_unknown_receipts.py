from django.core.management.base import BaseCommand

from apps.notifications.services import mark_unknown_receipts


class Command(BaseCommand):
    help = "Mark SMS provider-accepted jobs unknown after the receipt timeout."

    def handle(self, *args, **options):
        self.stdout.write(f"Marked {mark_unknown_receipts()} jobs unknown.")
