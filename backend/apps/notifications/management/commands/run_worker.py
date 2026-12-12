from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Compatibility command used by the Makefile worker target."""

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        call_command("process_pending", once=options["once"])
