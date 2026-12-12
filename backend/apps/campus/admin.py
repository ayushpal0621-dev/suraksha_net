"""Campus configuration administration registrations."""

from django.contrib import admin

from apps.campus.models import (
    CategoryPolicy,
    EmergencyContact,
    Zone,
    ZoneAdjacency,
    ZoneRoutingOverride,
)


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ("slug", "short_name", "display_order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("slug", "short_name", "full_name")


@admin.register(ZoneAdjacency)
class ZoneAdjacencyAdmin(admin.ModelAdmin):
    list_display = ("zone", "adjacent_zone", "created_at")
    list_filter = ("zone",)


@admin.register(CategoryPolicy)
class CategoryPolicyAdmin(admin.ModelAdmin):
    list_display = ("category", "severity", "zone_alert_enabled", "escalation_enabled")
    list_filter = ("severity", "zone_alert_enabled", "escalation_enabled")


@admin.register(ZoneRoutingOverride)
class ZoneRoutingOverrideAdmin(admin.ModelAdmin):
    list_display = ("category", "zone")
    list_filter = ("category", "zone")


@admin.register(EmergencyContact)
class EmergencyContactAdmin(admin.ModelAdmin):
    list_display = ("slug", "name", "department", "verified", "is_active")
    list_filter = ("verified", "is_active")
    search_fields = ("slug", "name", "department")
