from django.core.management.base import BaseCommand

from apps.incidents.workflow import tick_escalations


class Command(BaseCommand):
    help = "Fire due, unacknowledged incident escalation timers."

    def handle(self, *args, **options):
        self.stdout.write(f"Escalated {tick_escalations()} incidents.")
