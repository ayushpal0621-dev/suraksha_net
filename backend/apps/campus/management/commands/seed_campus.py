"""Idempotently load explicitly simulated campus demonstration configuration."""

import json
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.campus.models import CategoryPolicy, EmergencyContact, Zone
from apps.campus.services import set_adjacency


class Command(BaseCommand):
    help = "Load simulated campus zones, adjacency, contacts, and category policies."

    @transaction.atomic
    def handle(self, *args, **options):
        fixture_dir = Path(__file__).resolve().parents[4] / "fixtures"
        zones_data = json.loads((fixture_dir / "zones.json").read_text(encoding="utf-8"))
        contacts_data = json.loads((fixture_dir / "contacts.json").read_text(encoding="utf-8"))
        policies_data = json.loads(
            (fixture_dir / "category_policies.json").read_text(encoding="utf-8")
        )

        zones = {}
        for item in zones_data:
            values = {
                key: value for key, value in item.items() if key not in {"slug", "adjacent_slugs"}
            }
            zone, _ = Zone.objects.update_or_create(slug=item["slug"], defaults=values)
            zones[zone.slug] = zone
        for item in zones_data:
            targets = [zones[slug] for slug in item["adjacent_slugs"]]
            set_adjacency(zones[item["slug"]], targets)

        for item in contacts_data:
            values = dict(item)
            values["verified_at"] = datetime.fromisoformat(values["verified_at"])
            slug = values.pop("slug")
            EmergencyContact.objects.update_or_create(slug=slug, defaults=values)

        for item in policies_data:
            values = {key: value for key, value in item.items() if key != "category"}
            CategoryPolicy.objects.update_or_create(category=item["category"], defaults=values)

        self.stdout.write(
            self.style.SUCCESS(
                "Loaded simulated campus fixtures (6 zones, 8 test contacts, 5 policies)."
            )
        )
