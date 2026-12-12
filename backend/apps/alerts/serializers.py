"""Frontend-compatible alert card/detail serialization."""

from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.alerts.models import Alert
from apps.incidents.state_machine import format_submitted_at


class AlertItemSerializer(serializers.ModelSerializer):
    badgeLabel = serializers.CharField(source="badge_label")
    detailBadgeLabel = serializers.CharField(source="detail_badge_label")
    statusBadge = serializers.CharField(source="status_badge")
    dashboardTitle = serializers.CharField(source="dashboard_title", allow_blank=True)
    dashboardSummary = serializers.CharField(source="dashboard_summary", allow_blank=True)
    fullBody = serializers.CharField(source="full_body")
    timeLabel = serializers.SerializerMethodField()
    dashboardTimeLabel = serializers.SerializerMethodField()
    timestampMono = serializers.SerializerMethodField()
    unread = serializers.SerializerMethodField()
    affectedZones = serializers.JSONField(source="affected_zones")
    zoneId = serializers.CharField(source="zone.slug")
    showOnDashboard = serializers.BooleanField(source="show_on_dashboard")

    class Meta:
        model = Alert
        fields = [
            "id",
            "category",
            "badgeLabel",
            "detailBadgeLabel",
            "statusBadge",
            "title",
            "dashboardTitle",
            "summary",
            "dashboardSummary",
            "fullBody",
            "timeLabel",
            "dashboardTimeLabel",
            "timestampMono",
            "unread",
            "affectedZones",
            "instructions",
            "zoneId",
            "showOnDashboard",
        ]

    def _receipt(self, obj):
        return next(
            (
                receipt
                for receipt in obj.receipts.all()
                if receipt.user_id == self.context["request"].user.pk
            ),
            None,
        )

    @extend_schema_field(OpenApiTypes.STR)
    def get_timeLabel(self, obj) -> str:
        local = timezone.localtime(obj.created_at)
        today = timezone.localdate()
        if local.date() == today:
            return local.strftime("%H:%M")
        if (today - local.date()).days == 1:
            return "Yesterday"
        return local.strftime("%d %b")

    @extend_schema_field(OpenApiTypes.STR)
    def get_dashboardTimeLabel(self, obj) -> str:
        return self.get_timeLabel(obj)

    @extend_schema_field(OpenApiTypes.STR)
    def get_timestampMono(self, obj) -> str:
        return format_submitted_at(obj.created_at)

    @extend_schema_field(OpenApiTypes.BOOL)
    def get_unread(self, obj) -> bool:
        receipt = self._receipt(obj)
        return bool(receipt and receipt.read_at is None)
