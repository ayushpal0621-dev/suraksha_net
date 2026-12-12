"""Small-cell-safe incident aggregates for administrators."""

from django.db.models import Count, DurationField, ExpressionWrapper, F
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.campus.permissions import IsAdminRole
from apps.incidents.models import Incident
from apps.notifications.models import NotificationSetting


def _suppressed_groups(queryset, field, minimum):
    groups = queryset.values(field).annotate(count=Count("id")).order_by(field)
    return [
        {
            field: group[field],
            "count": group["count"] if group["count"] >= minimum else None,
            "suppressed": group["count"] < minimum,
        }
        for group in groups
    ]


def _percentiles(values):
    ordered = sorted(max(0, value.total_seconds()) for value in values)
    if not ordered:
        return {"median": None, "p90": None}
    return {
        "median": round(ordered[(len(ordered) - 1) // 2], 2),
        "p90": round(ordered[int((len(ordered) - 1) * 0.9)], 2),
    }


class AnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        setting = NotificationSetting.objects.filter(key="analytics_min_cell").first()
        minimum = int(setting.value if setting else 5)
        incidents = Incident.objects.filter(flagged_misuse=False)
        acknowledged = (
            incidents.exclude(first_acknowledged_at__isnull=True)
            .annotate(
                elapsed=ExpressionWrapper(
                    F("first_acknowledged_at") - F("submitted_at"), output_field=DurationField()
                )
            )
            .values_list("elapsed", flat=True)
        )
        resolved = (
            incidents.exclude(resolved_at__isnull=True)
            .annotate(
                elapsed=ExpressionWrapper(
                    F("resolved_at") - F("submitted_at"), output_field=DurationField()
                )
            )
            .values_list("elapsed", flat=True)
        )
        return Response(
            {
                "byCategory": _suppressed_groups(incidents, "category", minimum),
                "byZone": _suppressed_groups(incidents, "zone__slug", minimum),
                "timeToAcknowledgeSeconds": _percentiles(acknowledged),
                "timeToResolveSeconds": _percentiles(resolved),
            }
        )
