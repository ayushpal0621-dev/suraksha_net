"""Role-scoped incident query helpers."""

from django.db import models
from django.db.models import Q


class IncidentQuerySet(models.QuerySet):
    def visible_to(self, user):
        if not user or not user.is_authenticated:
            return self.none()
        owned = Q(reporter=user)
        if user.is_confidential_authority:
            return self.filter(owned | Q(is_confidential=True)).distinct()
        if user.role == "student":
            return self.filter(owned)
        if user.role == "faculty":
            zone_ids = [user.home_zone_id]
            if user.home_zone_id:
                from apps.campus.models import Zone

                zone_ids.extend(
                    Zone.objects.filter(
                        reverse_adjacency_links__zone_id=user.home_zone_id
                    ).values_list("pk", flat=True)
                )
            return self.filter(
                owned | (Q(is_confidential=False) & Q(zone_id__in=zone_ids))
            ).distinct()
        if user.role in {"responder", "admin"}:
            visible = Q(is_confidential=False)
            if user.role == "admin":
                visible |= Q(is_confidential=True)
            return self.filter(owned | visible).distinct()
        return self.filter(owned)
