"""Public zone/contact listings and audited campus administration APIs."""

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.audit.services import record_audit
from apps.campus.models import CategoryPolicy, EmergencyContact, Zone, ZoneRoutingOverride
from apps.campus.pagination import AdminPagination
from apps.campus.permissions import IsAdminRole
from apps.campus.serializers import (
    CategoryPolicySerializer,
    EmergencyContactAdminSerializer,
    EmergencyContactSerializer,
    ZoneAdminSerializer,
    ZoneInfoSerializer,
    ZoneRoutingOverrideSerializer,
)
from apps.campus.services import set_adjacency


def _page_bounds(request, count):
    try:
        limit = int(request.query_params.get("limit", "100"))
        offset = int(request.query_params.get("offset", "0"))
    except ValueError as exc:
        raise ValidationError({"pagination": "limit and offset must be integers."}) from exc
    if not 1 <= limit <= 200 or offset < 0:
        raise ValidationError(
            {"pagination": "limit must be 1–200 and offset must be non-negative."}
        )
    return offset, min(offset + limit, count)


def _array_response(request, queryset, serializer_class):
    total = queryset.count()
    start, stop = _page_bounds(request, total)
    items = queryset[start:stop]
    response = Response(serializer_class(items, many=True).data)
    response["X-Total-Count"] = str(total)
    return response


@extend_schema(responses={200: ZoneInfoSerializer(many=True)})
@api_view(["GET"])
def zones(request):
    return _array_response(request, Zone.objects.filter(is_active=True), ZoneInfoSerializer)


@extend_schema(responses={200: EmergencyContactSerializer(many=True)})
@api_view(["GET"])
def contacts(request):
    return _array_response(
        request,
        EmergencyContact.objects.filter(is_active=True, verified=True),
        EmergencyContactSerializer,
    )


class AuditedAdminViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminRole]
    pagination_class = AdminPagination

    def perform_create(self, serializer):
        instance = serializer.save()
        record_audit(self.request, "created", instance, after=serializer.data)

    def perform_update(self, serializer):
        instance = serializer.instance
        before = self.get_serializer(instance).data
        updated = serializer.save()
        record_audit(self.request, "updated", updated, before=before, after=serializer.data)

    def perform_destroy(self, instance):
        before = self.get_serializer(instance).data
        if hasattr(instance, "is_active"):
            instance.is_active = False
            instance.save(update_fields=["is_active", "updated_at"])
            after = self.get_serializer(instance).data
            action_name = "deactivated"
        else:
            instance.delete()
            after = {}
            action_name = "deleted"
        record_audit(self.request, action_name, instance, before=before, after=after)


class ZoneAdminViewSet(AuditedAdminViewSet):
    serializer_class = ZoneAdminSerializer
    lookup_field = "slug"
    queryset = Zone.objects.all()

    @action(detail=True, methods=["post"], url_path="adjacency")
    def adjacency(self, request, slug=None):
        zone = self.get_object()
        values = request.data.get("adjacentIds")
        if not isinstance(values, list) or any(not isinstance(item, str) for item in values):
            raise ValidationError({"adjacentIds": "Provide a list of zone slugs."})
        targets = list(Zone.objects.filter(slug__in=values, is_active=True))
        if len(targets) != len(set(values)):
            raise ValidationError({"adjacentIds": "Every adjacent zone must exist and be active."})
        try:
            set_adjacency(zone, targets)
        except ValueError as exc:
            raise ValidationError({"adjacentIds": str(exc)}) from exc
        record_audit(request, "adjacency_updated", zone, after={"adjacentIds": values})
        return Response(ZoneInfoSerializer(zone).data)


class CategoryPolicyAdminViewSet(AuditedAdminViewSet):
    serializer_class = CategoryPolicySerializer
    queryset = CategoryPolicy.objects.all()
    lookup_field = "category"


class RoutingOverrideAdminViewSet(AuditedAdminViewSet):
    serializer_class = ZoneRoutingOverrideSerializer
    queryset = ZoneRoutingOverride.objects.prefetch_related("affected_zones").all()


class ContactAdminViewSet(AuditedAdminViewSet):
    serializer_class = EmergencyContactAdminSerializer
    queryset = EmergencyContact.objects.all()
    lookup_field = "slug"

    def perform_create(self, serializer):
        instance = serializer.save(verified_by=None, verified_at=None)
        record_audit(self.request, "created", instance, after=serializer.data)

    @action(detail=True, methods=["post"])
    def verify(self, request, slug=None):
        contact = self.get_object()
        contact.verified = True
        contact.verified_by = request.user
        contact.verified_at = timezone.now()
        contact.save(update_fields=["verified", "verified_by", "verified_at", "updated_at"])
        record_audit(request, "verified", contact, after=self.get_serializer(contact).data)
        return Response(self.get_serializer(contact).data)

    def perform_update(self, serializer):
        if "verified" in serializer.validated_data:
            raise ValidationError({"verified": "Use the verify action to verify a contact."})
        super().perform_update(serializer)
