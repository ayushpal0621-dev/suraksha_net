"""Zone graph helpers and frontend display formatting."""

from django.db import transaction

from apps.campus.models import Zone, ZoneAdjacency


def set_adjacency(zone: Zone, adjacent_zones: list[Zone]) -> None:
    if zone in adjacent_zones:
        raise ValueError("A zone cannot be adjacent to itself.")
    if len({item.pk for item in adjacent_zones}) != len(adjacent_zones):
        raise ValueError("Duplicate adjacent zones are not allowed.")
    with transaction.atomic():
        ZoneAdjacency.objects.filter(zone=zone).delete()
        ZoneAdjacency.objects.filter(adjacent_zone=zone).delete()
        ZoneAdjacency.objects.bulk_create(
            [ZoneAdjacency(zone=zone, adjacent_zone=target) for target in adjacent_zones]
            + [ZoneAdjacency(zone=target, adjacent_zone=zone) for target in adjacent_zones]
        )


def adjacent_zones(zone: Zone) -> list[Zone]:
    return list(
        Zone.objects.filter(reverse_adjacency_links__zone=zone, is_active=True).order_by(
            "display_order", "slug"
        )
    )


def _join_names(names: list[str]) -> str:
    if len(names) < 3:
        return " & ".join(names)
    return f"{', '.join(names[:-1])} & {names[-1]}"


def routing_note(zone: Zone) -> str:
    neighbors = adjacent_zones(zone)
    if not neighbors:
        return f"Routes to {zone.short_name} responders."
    adjacent_names = _join_names([item.short_name for item in neighbors])
    return f"Routes to {zone.short_name} and adjacent {adjacent_names} responders."
