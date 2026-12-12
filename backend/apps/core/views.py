"""Public liveness, readiness, and metadata endpoints."""

from django.conf import settings
from django.db import connections
from django.db.utils import DatabaseError
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


class MetaCategorySerializer(serializers.Serializer):
    id = serializers.CharField()
    label = serializers.CharField()
    severity = serializers.CharField()
    defaultTitle = serializers.CharField()


class MetaZoneSerializer(serializers.Serializer):
    id = serializers.CharField()
    shortName = serializers.CharField()
    fullName = serializers.CharField()


class MetaSerializer(serializers.Serializer):
    categories = MetaCategorySerializer(many=True)
    statuses = serializers.ListField(child=serializers.CharField())
    zones = MetaZoneSerializer(many=True)
    demoMode = serializers.BooleanField()
    authProvider = serializers.CharField()
    smsEnabled = serializers.BooleanField()
    version = serializers.CharField()
    prototypeNotice = serializers.CharField()


@require_GET
def healthz(request):
    return JsonResponse({"status": "ok"})


@require_GET
def readyz(request):
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return JsonResponse({"status": "not_ready", "database": "unavailable"}, status=503)
    return JsonResponse({"status": "ready", "database": "ok", "queue": settings.QUEUE_BACKEND})


@extend_schema(responses={204: OpenApiResponse(description="No content")})
@api_view(["GET"])
@permission_classes([AllowAny])
def ping(request):
    return Response(status=204)


@extend_schema(responses={200: MetaSerializer})
@api_view(["GET"])
@permission_classes([AllowAny])
def meta(request):
    return Response(
        {
            "categories": [
                {
                    "id": "fire",
                    "label": "Fire",
                    "severity": "critical",
                    "defaultTitle": "Fire / Smoke Hazard Reported",
                },
                {
                    "id": "medical",
                    "label": "Medical",
                    "severity": "medium",
                    "defaultTitle": "Medical Assistance Requested",
                },
                {
                    "id": "sos",
                    "label": "SOS",
                    "severity": "critical",
                    "defaultTitle": "Immediate SOS Distress Call",
                },
                {
                    "id": "security",
                    "label": "Security",
                    "severity": "high",
                    "defaultTitle": "Security Concern Reported",
                },
                {
                    "id": "confidential",
                    "label": "Confidential",
                    "severity": "high",
                    "defaultTitle": "Confidential Safety Report",
                },
            ],
            "statuses": ["alerting", "acknowledged", "in_progress", "resolved"],
            "zones": [
                {"id": "block-a", "shortName": "Block A", "fullName": "Block A — Main Academic"},
                {"id": "block-b", "shortName": "Block B", "fullName": "Block B — Science & Labs"},
                {
                    "id": "library",
                    "shortName": "Library",
                    "fullName": "Library — Central Reading Hall",
                },
                {"id": "hostel", "shortName": "Hostel", "fullName": "Hostel — Residential Wings"},
                {"id": "canteen", "shortName": "Canteen", "fullName": "Canteen — Dining Plaza"},
                {
                    "id": "playground",
                    "shortName": "Playground",
                    "fullName": "Playground — Sports Complex",
                },
            ],
            "demoMode": settings.DEMO_MODE,
            "authProvider": settings.AUTH_PROVIDER,
            "smsEnabled": settings.SMS_ENABLED,
            "version": "1.0.0",
            "prototypeNotice": (
                "SURAKSHA NET is a prototype that does not replace official emergency services."
            ),
        }
    )
