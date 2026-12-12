"""Report request and frontend contract response serializers."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.incidents.models import Incident, IncidentEvent
from apps.incidents.state_machine import format_submitted_at, format_time


class TimelineEntrySerializer(serializers.ModelSerializer):
    id = serializers.CharField()
    status = serializers.SerializerMethodField()
    time = serializers.SerializerMethodField()

    class Meta:
        model = IncidentEvent
        fields = ["id", "status", "label", "description", "time"]

    def get_status(self, obj) -> str:
        return "resolved" if obj.status_after == "closed" else obj.status_after

    def get_time(self, obj) -> str:
        return format_time(obj.created_at)


class IncidentReportSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="ref")
    severity = serializers.SerializerMethodField()
    zoneId = serializers.CharField(source="zone.slug")
    zoneLabel = serializers.CharField(source="zone.full_name")
    locationDetail = serializers.CharField(source="location_detail", required=False)
    submittedAt = serializers.SerializerMethodField()
    submittedAtIso = serializers.DateTimeField(source="submitted_at", format="iso-8601")
    createdAtMs = serializers.SerializerMethodField()
    timeline = serializers.SerializerMethodField()
    idempotencyKey = serializers.CharField(source="idempotency_key", required=False)
    photoDataUrl = serializers.SerializerMethodField()
    photoUrl = serializers.SerializerMethodField()
    photoName = serializers.SerializerMethodField()

    class Meta:
        model = Incident
        fields = [
            "id",
            "title",
            "category",
            "severity",
            "zoneId",
            "zoneLabel",
            "locationDetail",
            "description",
            "status",
            "submittedAt",
            "submittedAtIso",
            "createdAtMs",
            "timeline",
            "idempotencyKey",
            "photoDataUrl",
            "photoUrl",
            "photoName",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_severity(self, obj) -> str:
        if obj.category == "confidential":
            return "Restricted"
        return {"critical": "Critical", "high": "High", "medium": "Urgent", "low": "Low"}[
            obj.severity
        ]

    def to_representation(self, instance):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if (
            instance.is_confidential
            and user
            and user.is_authenticated
            and user.role == "admin"
            and not user.is_confidential_authority
            and instance.reporter_id != user.pk
        ):
            return {
                "id": instance.ref,
                "category": instance.category,
                "status": "resolved" if instance.status == "closed" else instance.status,
                "submittedAt": format_submitted_at(instance.submitted_at),
                "submittedAtIso": instance.submitted_at.isoformat(),
                "createdAtMs": int(instance.submitted_at.timestamp() * 1000),
            }
        data = super().to_representation(instance)
        data["status"] = "resolved" if instance.status == "closed" else instance.status
        for name in ("locationDetail", "description", "idempotencyKey"):
            if not data.get(name):
                data.pop(name, None)
        for name in ("photoDataUrl", "photoUrl", "photoName"):
            if not data.get(name):
                data.pop(name, None)
        return data

    @extend_schema_field(OpenApiTypes.STR)
    def get_submittedAt(self, obj) -> str:
        return format_submitted_at(obj.submitted_at)

    @extend_schema_field(OpenApiTypes.INT)
    def get_createdAtMs(self, obj) -> int:
        return int(obj.submitted_at.timestamp() * 1000)

    @extend_schema_field(TimelineEntrySerializer(many=True))
    def get_timeline(self, obj) -> list[dict]:
        public_kinds = {"reported", "alerting", "acknowledged", "in_progress", "resolved"}
        events = obj.events.filter(
            visibility=IncidentEvent.Visibility.PUBLIC, kind__in=public_kinds
        ).order_by("-sequence")
        return TimelineEntrySerializer(events, many=True).data

    def get_photoDataUrl(self, obj) -> str:
        return self._photo_url(obj)

    def get_photoUrl(self, obj) -> str:
        return self._photo_url(obj)

    def get_photoName(self, obj) -> str:
        request = self.context.get("request")
        from apps.incidents.evidence_access import can_view_evidence

        if not request or not can_view_evidence(request.user, obj) or not obj.evidence_key:
            return ""
        return obj.evidence_original_name

    def _photo_url(self, obj) -> str:
        request = self.context.get("request")
        from apps.incidents.evidence_access import can_view_evidence, local_evidence_url
        from apps.incidents.storage import get_storage_backend

        if (
            not request
            or not obj.evidence_key
            or obj.evidence_status != Incident.EvidenceStatus.VALIDATED
            or not can_view_evidence(request.user, obj)
        ):
            return ""
        backend = get_storage_backend()
        if backend.__class__.__name__ == "LocalStorageBackend":
            return local_evidence_url(request, obj, request.user)
        return backend.get_url(obj.evidence_key, expires_in=300)


class ResponderInboxItemSerializer(IncidentReportSerializer):
    inboxState = serializers.ChoiceField(
        choices=["new", "acknowledged", "escalated", "awaiting_action"]
    )
    unacknowledgedForSeconds = serializers.IntegerField(min_value=0)

    class Meta(IncidentReportSerializer.Meta):
        fields = IncidentReportSerializer.Meta.fields + [
            "inboxState",
            "unacknowledgedForSeconds",
        ]


class ReportCreateSerializer(serializers.Serializer):
    category = serializers.ChoiceField(choices=Incident.Category.choices)
    zoneId = serializers.SlugField(max_length=80)
    description = serializers.CharField(
        required=False, allow_blank=True, max_length=1000, trim_whitespace=False
    )
    locationDetail = serializers.CharField(
        required=False, allow_blank=True, max_length=120, trim_whitespace=False
    )
    title = serializers.CharField(
        required=False, allow_blank=True, max_length=120, trim_whitespace=False
    )
    photoDataUrl = serializers.CharField(required=False, allow_blank=True)
    photoName = serializers.CharField(required=False, allow_blank=True, max_length=180)
    idempotencyKey = serializers.CharField(required=False, allow_blank=False, max_length=128)


class SyncInputSerializer(serializers.Serializer):
    items = ReportCreateSerializer(many=True, max_length=10)


class EvidencePresignSerializer(serializers.Serializer):
    contentType = serializers.ChoiceField(choices=["image/jpeg", "image/png"])
    photoName = serializers.CharField(required=False, allow_blank=True, max_length=180)
    size = serializers.IntegerField(min_value=1, max_value=5 * 1024 * 1024)


class EvidenceConfirmSerializer(serializers.Serializer):
    key = serializers.CharField(max_length=512)
    photoName = serializers.CharField(required=False, allow_blank=True, max_length=180)
    contentType = serializers.ChoiceField(choices=["image/jpeg", "image/png"])
    size = serializers.IntegerField(min_value=1, max_value=5 * 1024 * 1024)


class EvidenceUploadSerializer(serializers.Serializer):
    token = serializers.CharField()
    file = serializers.FileField()


class StatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["in_progress", "resolved"])
    note = serializers.CharField(required=False, allow_blank=True, max_length=500)


class AssignmentInputSerializer(serializers.Serializer):
    userId = serializers.IntegerField(min_value=1)


class SeverityInputSerializer(serializers.Serializer):
    severity = serializers.ChoiceField(choices=Incident.Severity.choices)
    reason = serializers.CharField(max_length=500)


class NoteInputSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=2000)


class FlagInputSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class AudienceOverrideSerializer(serializers.Serializer):
    zoneIds = serializers.ListField(
        child=serializers.SlugField(max_length=80), min_length=1, max_length=6
    )
    reason = serializers.CharField(max_length=500)
