"""Camel-case serializers for campus configuration APIs."""

from rest_framework import serializers

from apps.campus.models import CategoryPolicy, EmergencyContact, Zone, ZoneRoutingOverride
from apps.campus.services import adjacent_zones, routing_note


class ZoneInfoSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="slug")
    shortName = serializers.CharField(source="short_name")
    fullName = serializers.CharField(source="full_name")
    adjacentIds = serializers.SerializerMethodField()
    routingNote = serializers.SerializerMethodField()

    class Meta:
        model = Zone
        fields = ["id", "shortName", "fullName", "adjacentIds", "routingNote"]

    def get_adjacentIds(self, obj) -> list[str]:
        return [zone.slug for zone in adjacent_zones(obj)]

    def get_routingNote(self, obj) -> str:
        return routing_note(obj)


class EmergencyContactSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="slug")
    phoneDisplay = serializers.CharField(source="phone_display")
    phoneHref = serializers.SerializerMethodField()

    class Meta:
        model = EmergencyContact
        fields = ["id", "name", "department", "phoneDisplay", "phoneHref", "verified"]

    def get_phoneHref(self, obj) -> str:
        return f"tel:{obj.phone_e164}"


class ZoneAdminSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="slug", required=False)
    shortName = serializers.CharField(source="short_name")
    fullName = serializers.CharField(source="full_name")
    displayOrder = serializers.IntegerField(source="display_order", required=False)
    isActive = serializers.BooleanField(source="is_active", required=False)

    class Meta:
        model = Zone
        fields = ["id", "shortName", "fullName", "displayOrder", "isActive"]


class CategoryPolicySerializer(serializers.ModelSerializer):
    zoneAlertEnabled = serializers.BooleanField(source="zone_alert_enabled")
    includeAdjacent = serializers.BooleanField(source="include_adjacent")
    notifyRoles = serializers.ListField(source="notify_roles", child=serializers.CharField())
    smsToResponders = serializers.BooleanField(source="sms_to_responders")
    smsToZoneRecipients = serializers.BooleanField(source="sms_to_zone_recipients")
    escalationEnabled = serializers.BooleanField(source="escalation_enabled")
    escalationTimeoutSeconds = serializers.IntegerField(source="escalation_timeout_seconds")
    maxEscalationLevels = serializers.IntegerField(source="max_escalation_levels")
    defaultTitle = serializers.CharField(source="default_title")
    summaryTemplate = serializers.CharField(source="summary_template")
    bodyTemplate = serializers.CharField(source="body_template")

    class Meta:
        model = CategoryPolicy
        fields = [
            "id",
            "category",
            "severity",
            "zoneAlertEnabled",
            "includeAdjacent",
            "notifyRoles",
            "smsToResponders",
            "smsToZoneRecipients",
            "escalationEnabled",
            "escalationTimeoutSeconds",
            "maxEscalationLevels",
            "defaultTitle",
            "summaryTemplate",
            "bodyTemplate",
            "instructions",
        ]


class ZoneRoutingOverrideSerializer(serializers.ModelSerializer):
    zone = serializers.SlugRelatedField(slug_field="slug", queryset=Zone.objects.all())
    affectedZones = serializers.SlugRelatedField(
        source="affected_zones", slug_field="slug", many=True, queryset=Zone.objects.all()
    )

    class Meta:
        model = ZoneRoutingOverride
        fields = ["id", "category", "zone", "affectedZones"]


class EmergencyContactAdminSerializer(serializers.ModelSerializer):
    phoneE164 = serializers.CharField(source="phone_e164")
    phoneDisplay = serializers.CharField(source="phone_display")
    displayOrder = serializers.IntegerField(source="display_order", required=False)
    ownerName = serializers.CharField(source="owner_name", required=False, allow_blank=True)
    isActive = serializers.BooleanField(source="is_active", required=False)

    class Meta:
        model = EmergencyContact
        fields = [
            "slug",
            "name",
            "department",
            "phoneE164",
            "phoneDisplay",
            "displayOrder",
            "ownerName",
            "verified",
            "isActive",
        ]
        read_only_fields = ["verified"]
