"""Admin-only audit browsing and audited runtime controls."""

from django.conf import settings
from django.core.management import call_command
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.services import record_audit
from apps.campus.permissions import IsAdminRole
from apps.notifications.models import NotificationSetting


class AuditListView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        rows = AuditLog.objects.select_related("actor").all()
        for key in ("action", "object_type", "object_id"):
            if request.query_params.get(key):
                rows = rows.filter(**{key: request.query_params[key]})
        limit = min(max(int(request.query_params.get("limit", 100)), 1), 200)
        offset = max(int(request.query_params.get("offset", 0)), 0)
        count = rows.count()
        return Response(
            {
                "count": count,
                "next": offset + limit if offset + limit < count else None,
                "previous": max(0, offset - limit) if offset else None,
                "results": [
                    {
                        "id": str(row.pk),
                        "at": row.at.isoformat(),
                        "actorId": str(row.actor_id) if row.actor_id else None,
                        "actorRole": row.actor_role,
                        "action": row.action,
                        "objectType": row.object_type,
                        "objectId": row.object_id,
                        "before": row.before,
                        "after": row.after,
                        "reason": row.reason,
                        "requestId": row.request_id,
                    }
                    for row in rows[offset : offset + limit]
                ],
            }
        )


class RuntimeSettingsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]
    allowed = {
        "simulate_failure",
        "faculty_can_resolve",
        "receipt_timeout_seconds",
        "retention_days",
        "analytics_min_cell",
    }

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        stored = dict(
            NotificationSetting.objects.filter(key__in=self.allowed).values_list("key", "value")
        )
        stored.setdefault("faculty_can_resolve", True)
        stored.setdefault("receipt_timeout_seconds", 900)
        stored.setdefault("retention_days", None)
        stored.setdefault("analytics_min_cell", 5)
        stored.setdefault("simulate_failure", {"channel": "sms", "mode": "off", "percent": 0})
        return Response(stored)

    @extend_schema(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def patch(self, request):
        unknown = set(request.data) - self.allowed
        if unknown:
            return Response(
                {
                    "error": {
                        "code": "invalid_setting",
                        "message": "Unsupported setting.",
                        "details": {"fields": sorted(unknown)},
                    }
                },
                status=400,
            )
        for key, value in request.data.items():
            if key == "faculty_can_resolve" and not isinstance(value, bool):
                return Response(
                    {
                        "error": {
                            "code": "invalid_setting",
                            "message": "Expected a boolean.",
                            "details": {"field": key},
                        }
                    },
                    status=400,
                )
            if key in {"receipt_timeout_seconds", "analytics_min_cell"} and (
                not isinstance(value, int) or value < (1 if key == "receipt_timeout_seconds" else 2)
            ):
                return Response(
                    {
                        "error": {
                            "code": "invalid_setting",
                            "message": "Expected a valid positive integer.",
                            "details": {"field": key},
                        }
                    },
                    status=400,
                )
            if (
                key == "retention_days"
                and value is not None
                and (not isinstance(value, int) or value < 1)
            ):
                return Response(
                    {
                        "error": {
                            "code": "invalid_setting",
                            "message": "Expected null or a positive integer.",
                            "details": {"field": key},
                        }
                    },
                    status=400,
                )
            if key == "simulate_failure" and (
                not isinstance(value, dict)
                or value.get("mode") not in {"off", "always", "percent"}
                or value.get("channel") not in {"in_app", "sms"}
                or not isinstance(value.get("percent", 0), (int, float))
                or not 0 <= value.get("percent", 0) <= 100
            ):
                return Response(
                    {
                        "error": {
                            "code": "invalid_setting",
                            "message": "Invalid failure simulation configuration.",
                            "details": {"field": key},
                        }
                    },
                    status=400,
                )
        existing = dict(
            NotificationSetting.objects.filter(key__in=request.data).values_list("key", "value")
        )
        for key, value in request.data.items():
            NotificationSetting.objects.update_or_create(key=key, defaults={"value": value})
        record_audit(
            request, "runtime_settings_updated", request.user, before=existing, after=request.data
        )
        return Response(self.get(request).data)


class DemoSimulateFailureView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        if not settings.DEMO_MODE:
            return Response(
                {"error": {"code": "not_found", "message": "Not found.", "details": {}}}, status=404
            )
        payload = request.data
        config = {
            "channel": payload.get("channel", "sms"),
            "mode": payload.get("mode", "always"),
            "percent": payload.get("percent", 100),
        }
        if (
            config["channel"] not in {"sms", "in_app"}
            or config["mode"] not in {"off", "always", "percent"}
            or not isinstance(config["percent"], int)
            or not 0 <= config["percent"] <= 100
        ):
            return Response(
                {
                    "error": {
                        "code": "invalid_setting",
                        "message": "Invalid simulated failure configuration.",
                        "details": {},
                    }
                },
                status=400,
            )
        before = NotificationSetting.objects.filter(key="simulate_failure").values_list(
            "value", flat=True
        ).first() or {"mode": "off"}
        NotificationSetting.objects.update_or_create(
            key="simulate_failure", defaults={"value": config}
        )
        record_audit(
            request, "demo_failure_mode_updated", request.user, before=before, after=config
        )
        return Response({"simulate_failure": config, "simulated": True})


class DemoResetView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        if not settings.DEMO_MODE:
            return Response(
                {"error": {"code": "not_found", "message": "Not found.", "details": {}}}, status=404
            )
        call_command("seed_demo")
        record_audit(request, "demo_reset", request.user, after={"simulated": True})
        return Response({"reset": True, "simulated": True})
