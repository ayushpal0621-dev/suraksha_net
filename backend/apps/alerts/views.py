"""Zone-scoped alert feed, detail, read receipts, and dashboard summary."""

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.alerts.models import Alert, AlertReceipt
from apps.alerts.serializers import AlertItemSerializer
from apps.audit.services import record_audit
from apps.incidents.models import Incident
from apps.incidents.serializers import IncidentReportSerializer


def _visible_alerts(user):
    return Alert.objects.filter(is_active=True, receipts__user=user).distinct()


def _get_alert(user, alert_id):
    alert = (
        _visible_alerts(user)
        .filter(pk=alert_id)
        .select_related("zone")
        .prefetch_related("receipts")
        .first()
    )
    if alert is None:
        raise NotFound("Alert not found.")
    return alert


class AlertListView(APIView):
    @extend_schema(responses={200: AlertItemSerializer(many=True)})
    def get(self, request):
        queryset = _visible_alerts(request.user).select_related("zone").prefetch_related("receipts")
        category = request.query_params.get("category", "all")
        if category != "all":
            if category not in Alert.Category.values:
                raise ValidationError({"category": "Choose a supported alert category."})
            queryset = queryset.filter(category=category)
        try:
            limit = int(request.query_params.get("limit", "100"))
            offset = int(request.query_params.get("offset", "0"))
        except ValueError as exc:
            raise ValidationError({"pagination": "limit and offset must be integers."}) from exc
        if not 1 <= limit <= 200 or offset < 0:
            raise ValidationError({"pagination": "limit must be 1–200 and offset non-negative."})
        total = queryset.count()
        response = Response(
            AlertItemSerializer(
                queryset[offset : offset + limit], many=True, context={"request": request}
            ).data
        )
        response["X-Total-Count"] = str(total)
        return response


class AlertDetailView(APIView):
    @extend_schema(responses={200: AlertItemSerializer})
    def get(self, request, alert_id):
        return Response(
            AlertItemSerializer(
                _get_alert(request.user, alert_id), context={"request": request}
            ).data
        )


class AlertReadView(APIView):
    @extend_schema(request=None, responses={200: dict})
    def post(self, request, alert_id):
        alert = _get_alert(request.user, alert_id)
        changed = AlertReceipt.objects.filter(
            alert=alert, user=request.user, read_at__isnull=True
        ).update(read_at=timezone.now())
        if changed:
            record_audit(request, "alert_read", alert, after={"userId": str(request.user.pk)})
        return Response({"id": alert.pk, "read": True})


class AlertReadAllView(APIView):
    @extend_schema(request=None, responses={200: dict})
    def post(self, request):
        unread = Alert.objects.filter(
            is_active=True, receipts__user=request.user, receipts__read_at__isnull=True
        ).distinct()
        alert_ids = list(unread.values_list("pk", flat=True))
        AlertReceipt.objects.filter(
            alert_id__in=alert_ids, user=request.user, read_at__isnull=True
        ).update(read_at=timezone.now())
        for alert in Alert.objects.filter(pk__in=alert_ids):
            record_audit(request, "alerts_read_all", alert, after={"userId": str(request.user.pk)})
        return Response({"read": True})


class AlertUnreadCountView(APIView):
    @extend_schema(responses={200: dict})
    def get(self, request):
        count = AlertReceipt.objects.filter(
            alert__is_active=True, user=request.user, read_at__isnull=True
        ).count()
        return Response({"unreadCount": count})


class DashboardSummaryView(APIView):
    @extend_schema(responses={200: dict})
    def get(self, request):
        alerts = _visible_alerts(request.user).select_related("zone").prefetch_related("receipts")
        dashboard_alerts = list(alerts.filter(show_on_dashboard=True)[:5])
        active_alert = (
            alerts.filter(
                is_active=True, category__in=["fire", "sos", "medical"], zone__is_active=True
            )
            .order_by("-created_at", "id")
            .first()
        )
        reports = (
            Incident.objects.visible_to(request.user)
            .select_related("zone", "reporter")
            .prefetch_related("events")
        )
        active_count = reports.filter(
            status__in=["alerting", "acknowledged", "in_progress"]
        ).count()
        recent = reports.order_by("-submitted_at", "ref")[:3]
        return Response(
            {
                "user": {
                    "id": str(request.user.pk),
                    "name": request.user.name,
                    "email": request.user.email,
                    "role": request.user.role,
                    "roleLabel": request.user.role_label,
                    "zone": request.user.zone,
                    "icon": request.user.icon,
                },
                "activeReportsCount": active_count,
                "unreadAlertCount": AlertReceipt.objects.filter(
                    alert__is_active=True, user=request.user, read_at__isnull=True
                ).count(),
                "dashboardAlerts": AlertItemSerializer(
                    dashboard_alerts, many=True, context={"request": request}
                ).data,
                "alertZoneId": active_alert.zone.slug if active_alert else "block-b",
                "recentReports": IncidentReportSerializer(
                    recent, many=True, context={"request": request}
                ).data,
                "serverTime": timezone.now().isoformat(),
            }
        )
