"""Frontend report creation, idempotent sync, list, and detail endpoints."""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.db.models import (
    Case,
    DurationField,
    ExpressionWrapper,
    F,
    IntegerField,
    Q,
    Value,
    When,
)
from django.db.models.functions import Now
from django.http import FileResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.internal_auth import verify_internal_hmac
from apps.incidents.evidence import (
    MAX_IMAGE_BYTES,
    process_data_url,
    sanitize_photo_name,
    validate_image,
)
from apps.incidents.evidence_access import can_view_evidence, verify_local_evidence_token
from apps.incidents.models import Incident
from apps.incidents.permissions import require_staff, require_view
from apps.incidents.serializers import (
    AssignmentInputSerializer,
    AudienceOverrideSerializer,
    EvidenceConfirmSerializer,
    EvidencePresignSerializer,
    EvidenceUploadSerializer,
    FlagInputSerializer,
    IncidentReportSerializer,
    NoteInputSerializer,
    ReportCreateSerializer,
    ResponderInboxItemSerializer,
    SeverityInputSerializer,
    StatusUpdateSerializer,
    SyncInputSerializer,
)
from apps.incidents.services import IdempotencyConflict, create_report, validate_idempotency_key
from apps.incidents.storage import evidence_object_key, get_storage_backend
from apps.incidents.throttles import (
    ReportCreateRateThrottle,
    ReportHourlyRateThrottle,
    ReportSyncRateThrottle,
)
from apps.incidents.workflow import (
    accept_incident,
    acknowledge,
    add_staff_note,
    assign_incident,
    change_severity,
    close_incident,
    flag_incident,
    override_audience,
    reissue_alert,
    reopen_incident,
    tick_escalations,
    update_status,
)


def _list_bounds(request, total):
    try:
        limit = int(request.query_params.get("limit", "100"))
        offset = int(request.query_params.get("offset", "0"))
    except ValueError as exc:
        raise ValidationError({"pagination": "limit and offset must be integers."}) from exc
    if not 1 <= limit <= 200 or offset < 0:
        raise ValidationError(
            {"pagination": "limit must be 1–200 and offset must be non-negative."}
        )
    return offset, min(total, offset + limit)


def _visible_incident(request, ref):
    incident = Incident.objects.visible_to(request.user).filter(ref__iexact=ref).first()
    if incident is None:
        from rest_framework.exceptions import NotFound

        raise NotFound("Report not found.")
    return incident


def _create_report_response(request):
    serializer = ReportCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    payload = serializer.validated_data.copy()
    photo = (
        process_data_url(payload.pop("photoDataUrl"), payload.pop("photoName", "evidence"))
        if payload.get("photoDataUrl")
        else None
    )
    payload.pop("photoName", None)
    header_key = request.headers.get("Idempotency-Key")
    key = validate_idempotency_key(
        header_key if header_key is not None else payload.get("idempotencyKey")
    )
    incident, replay = create_report(request.user, payload, key, request=request, photo=photo)
    response = Response(
        IncidentReportSerializer(incident, context={"request": request}).data,
        status=status.HTTP_200_OK if replay else status.HTTP_201_CREATED,
    )
    if replay:
        response["Idempotent-Replay"] = "true"
    return response


def _list_reports_response(request):
    queryset = (
        Incident.objects.visible_to(request.user)
        .select_related("zone", "reporter")
        .prefetch_related("events")
    )
    query = request.query_params.get("q", "").strip()
    if query:
        queryset = queryset.filter(
            Q(ref__icontains=query)
            | Q(title__icontains=query)
            | Q(zone__full_name__icontains=query)
            | Q(category__icontains=query)
            | Q(status__icontains=query)
        )
    for parameter, field in (
        ("category", "category"),
        ("zoneId", "zone__slug"),
        ("status", "status"),
    ):
        value = request.query_params.get(parameter)
        if value:
            queryset = queryset.filter(**{field: value})
    sort = request.query_params.get("sort", "newest")
    if sort not in {"newest", "oldest"}:
        raise ValidationError({"sort": "Choose newest or oldest."})
    queryset = queryset.order_by("submitted_at" if sort == "oldest" else "-submitted_at", "ref")
    total = queryset.count()
    start, stop = _list_bounds(request, total)
    response = Response(
        IncidentReportSerializer(queryset[start:stop], many=True, context={"request": request}).data
    )
    response["X-Total-Count"] = str(total)
    return response


class ReportCollectionView(APIView):
    def get_throttles(self):
        if self.request.method == "POST":
            return [ReportCreateRateThrottle(), ReportHourlyRateThrottle()]
        return super().get_throttles()

    @extend_schema(
        request=ReportCreateSerializer,
        responses={201: IncidentReportSerializer, 200: IncidentReportSerializer},
    )
    def post(self, request):
        return _create_report_response(request)

    @extend_schema(responses={200: IncidentReportSerializer(many=True)})
    def get(self, request):
        return _list_reports_response(request)


@extend_schema(request=SyncInputSerializer, responses={200: dict})
@api_view(["POST"])
@throttle_classes([ReportSyncRateThrottle])
def sync(request):
    serializer = SyncInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    results = []
    for item in serializer.validated_data["items"]:
        key = item.get("idempotencyKey")
        try:
            item = item.copy()
            photo = (
                process_data_url(item.pop("photoDataUrl"), item.pop("photoName", "evidence"))
                if item.get("photoDataUrl")
                else None
            )
            item.pop("photoName", None)
            incident, replay = create_report(request.user, item, key, request=request, photo=photo)
            results.append(
                {
                    "idempotencyKey": key or "",
                    "outcome": "duplicate" if replay else "created",
                    "report": IncidentReportSerializer(incident, context={"request": request}).data,
                }
            )
        except (ValidationError, IdempotencyConflict) as exc:
            detail = getattr(exc, "detail", str(exc))
            results.append(
                {
                    "idempotencyKey": key or "",
                    "outcome": "rejected",
                    "error": {
                        "code": getattr(exc, "default_code", "validation_error"),
                        "message": str(detail),
                    },
                }
            )
    return Response({"results": results})


@extend_schema(responses={200: IncidentReportSerializer})
@api_view(["GET"])
def detail(request, ref):
    incident = _visible_incident(request, ref)
    return Response(IncidentReportSerializer(incident, context={"request": request}).data)


def _owned_incident(request, ref):
    incident = Incident.objects.filter(ref__iexact=ref).first()
    if incident is None or incident.reporter_id != request.user.pk:
        raise NotFound("Report not found.")
    return incident


class EvidencePresignView(APIView):
    @extend_schema(request=EvidencePresignSerializer, responses={200: dict})
    def post(self, request, ref):
        incident = _owned_incident(request, ref)
        serializer = EvidencePresignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        backend = get_storage_backend()
        if backend.__class__.__name__ == "LocalStorageBackend":
            token = signing.dumps(
                {
                    "ref": incident.ref,
                    "uid": request.user.pk,
                    "type": data["contentType"],
                    "size": data["size"],
                },
                salt="evidence-upload",
            )
            return Response(
                {
                    "uploadUrl": request.build_absolute_uri(
                        f"/api/v1/reports/{incident.ref}/evidence/upload/"
                    ),
                    "fields": {"token": token},
                    "expiresIn": 300,
                }
            )
        key = evidence_object_key(incident, data["contentType"])
        result = backend.presign_post(key, data["contentType"], MAX_IMAGE_BYTES)
        result["expiresIn"] = 300
        result["key"] = key
        return Response(result)


class EvidenceUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(request=EvidenceUploadSerializer, responses={201: dict})
    def post(self, request, ref):
        incident = _owned_incident(request, ref)
        token = request.data.get("token", "")
        try:
            claims = signing.loads(token, salt="evidence-upload", max_age=300)
        except signing.BadSignature as exc:
            raise ValidationError({"token": "Upload authorization is invalid or expired."}) from exc
        if claims.get("ref") != incident.ref or claims.get("uid") != request.user.pk:
            raise PermissionDenied("Upload authorization does not match this report.")
        content = request.FILES.get("file")
        if not content or content.size != claims.get("size") or content.size > MAX_IMAGE_BYTES:
            raise ValidationError({"file": "Uploaded file size does not match the authorization."})
        photo = validate_image(content.read(), claims.get("type"), content.name)
        backend = get_storage_backend()
        key = backend.store(incident, photo)
        _save_evidence(incident, key, photo, validated=True)
        return Response({"key": key, "status": "validated"}, status=201)


def _save_evidence(incident, key, photo, validated):
    incident.evidence_key = key
    incident.evidence_original_name = photo.original_name
    incident.evidence_content_type = photo.content_type
    incident.evidence_size = len(photo.content)
    incident.evidence_sha256 = photo.sha256
    incident.evidence_status = (
        Incident.EvidenceStatus.VALIDATED if validated else Incident.EvidenceStatus.PENDING
    )
    incident.save(
        update_fields=[
            "evidence_key",
            "evidence_original_name",
            "evidence_content_type",
            "evidence_size",
            "evidence_sha256",
            "evidence_status",
            "updated_at",
        ]
    )


class EvidenceConfirmView(APIView):
    @extend_schema(request=EvidenceConfirmSerializer, responses={200: dict})
    def post(self, request, ref):
        incident = _owned_incident(request, ref)
        serializer = EvidenceConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        key = data["key"]
        if not key.startswith(
            f"evidence/{timezone.localtime(incident.submitted_at).year}/{incident.id}/"
        ):
            raise ValidationError({"key": "Evidence key does not belong to this report."})
        backend = get_storage_backend()
        if backend.__class__.__name__ == "LocalStorageBackend":
            if (
                incident.evidence_key != key
                or incident.evidence_status != Incident.EvidenceStatus.VALIDATED
            ):
                raise ValidationError({"key": "Upload must complete before confirmation."})
            return Response(
                {
                    "status": "validated",
                    "photoUrl": IncidentReportSerializer(
                        incident, context={"request": request}
                    ).data.get("photoUrl"),
                }
            )
        try:
            head = backend.client.head_object(Bucket=backend.bucket, Key=key)
        except Exception as exc:
            raise ValidationError({"key": "Uploaded evidence object was not found."}) from exc
        if (
            head.get("ContentLength", 0) != data["size"]
            or head.get("ContentType") != data["contentType"]
        ):
            raise ValidationError({"key": "Uploaded evidence metadata does not match."})
        incident.evidence_key = key
        incident.evidence_original_name = sanitize_photo_name(data.get("photoName", "evidence"))
        incident.evidence_content_type = data["contentType"]
        incident.evidence_size = data["size"]
        incident.evidence_status = Incident.EvidenceStatus.PENDING
        incident.save(
            update_fields=[
                "evidence_key",
                "evidence_original_name",
                "evidence_content_type",
                "evidence_size",
                "evidence_status",
                "updated_at",
            ]
        )
        return Response({"status": "pending_validation"}, status=202)


class EvidenceGetView(APIView):
    @extend_schema(responses={200: dict})
    def get(self, request, ref):
        incident = Incident.objects.filter(ref__iexact=ref).first()
        if incident is None or not can_view_evidence(request.user, incident):
            raise NotFound("Evidence not found.")
        if (
            incident.evidence_status != Incident.EvidenceStatus.VALIDATED
            or not incident.evidence_key
        ):
            raise NotFound("Evidence not found.")
        backend = get_storage_backend()
        if backend.__class__.__name__ == "LocalStorageBackend":
            from apps.incidents.evidence_access import local_evidence_url

            return Response(
                {"url": local_evidence_url(request, incident, request.user), "expiresIn": 300}
            )
        return Response({"url": backend.get_url(incident.evidence_key, 300), "expiresIn": 300})


class EvidenceLocalFileView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(exclude=True)
    def get(self, request, ref):
        incident = Incident.objects.filter(ref__iexact=ref).first()
        if incident is None or incident.evidence_status != Incident.EvidenceStatus.VALIDATED:
            raise NotFound("Evidence not found.")
        uid = request.query_params.get("uid", "")
        if not verify_local_evidence_token(
            incident,
            uid,
            request.query_params.get("expires", ""),
            request.query_params.get("signature", ""),
        ):
            raise NotFound("Evidence not found.")
        user = get_user_model().objects.filter(pk=uid, is_active=True, is_approved=True).first()
        if not user or not can_view_evidence(user, incident):
            raise NotFound("Evidence not found.")
        response = FileResponse(
            get_storage_backend().open(incident.evidence_key),
            content_type=incident.evidence_content_type,
        )
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response


def _action_incident(request, ref, action):
    incident = Incident.objects.filter(ref__iexact=ref).first()
    if incident is None:
        raise NotFound("Report not found.")
    require_staff(request.user, incident, action)
    return incident


class IncidentStatusView(APIView):
    @extend_schema(request=StatusUpdateSerializer, responses={200: IncidentReportSerializer})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "status")
        serializer = StatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target = serializer.validated_data["status"]
        if (
            target == Incident.Status.RESOLVED
            and request.user.role == "faculty"
            and not settings.FACULTY_CAN_RESOLVE
        ):
            raise PermissionDenied("Faculty resolution is disabled by campus policy.")
        incident, _ = update_status(
            request, incident.pk, target, serializer.validated_data.get("note", "")
        )
        return Response(IncidentReportSerializer(incident, context={"request": request}).data)


class IncidentAcknowledgeView(APIView):
    @extend_schema(request=None, responses={200: IncidentReportSerializer})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "acknowledge")
        incident, _ = acknowledge(request, incident.pk)
        return Response(IncidentReportSerializer(incident, context={"request": request}).data)


class IncidentAcceptView(APIView):
    @extend_schema(request=None, responses={200: IncidentReportSerializer})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "accept")
        incident = accept_incident(request, incident.pk)
        return Response(IncidentReportSerializer(incident, context={"request": request}).data)


class IncidentAssignView(APIView):
    @extend_schema(request=AssignmentInputSerializer, responses={200: dict})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "assign")
        serializer = AssignmentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignment = assign_incident(request, incident.pk, serializer.validated_data["userId"])
        return Response({"id": str(assignment.pk), "userId": assignment.assignee_id})


class IncidentSeverityView(APIView):
    @extend_schema(request=SeverityInputSerializer, responses={200: IncidentReportSerializer})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "severity")
        serializer = SeverityInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        incident = change_severity(request, incident.pk, **serializer.validated_data)
        return Response(IncidentReportSerializer(incident, context={"request": request}).data)


class IncidentNotesView(APIView):
    @extend_schema(request=NoteInputSerializer, responses={201: dict})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "notes")
        serializer = NoteInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        note = add_staff_note(request, incident.pk, serializer.validated_data["body"])
        return Response(
            {"id": str(note.pk), "body": note.body, "createdAt": note.created_at.isoformat()},
            status=201,
        )


class IncidentFlagView(APIView):
    @extend_schema(request=FlagInputSerializer, responses={200: IncidentReportSerializer})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "flag")
        serializer = FlagInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        incident = flag_incident(request, incident.pk, serializer.validated_data["reason"])
        return Response(IncidentReportSerializer(incident, context={"request": request}).data)


class IncidentCloseView(APIView):
    @extend_schema(request=None, responses={200: IncidentReportSerializer})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "close")
        incident = close_incident(request, incident.pk)
        return Response(IncidentReportSerializer(incident, context={"request": request}).data)


class IncidentReopenView(APIView):
    @extend_schema(request=None, responses={200: IncidentReportSerializer})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "reopen")
        incident = reopen_incident(request, incident.pk)
        return Response(IncidentReportSerializer(incident, context={"request": request}).data)


class IncidentReissueView(APIView):
    @extend_schema(request=None, responses={201: dict})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "reissue")
        alert = reissue_alert(request, incident.pk)
        from apps.alerts.serializers import AlertItemSerializer

        return Response(AlertItemSerializer(alert, context={"request": request}).data, status=201)


class IncidentAudienceOverrideView(APIView):
    @extend_schema(request=AudienceOverrideSerializer, responses={201: dict})
    def post(self, request, ref):
        incident = _action_incident(request, ref, "override")
        serializer = AudienceOverrideSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        alert = override_audience(
            request,
            incident.pk,
            zone_slugs=serializer.validated_data["zoneIds"],
            reason=serializer.validated_data["reason"],
        )
        from apps.alerts.serializers import AlertItemSerializer

        return Response(AlertItemSerializer(alert, context={"request": request}).data, status=201)


class IncidentStaffView(APIView):
    @extend_schema(responses={200: dict})
    def get(self, request, ref):
        incident = _visible_incident(request, ref)
        if request.user.role not in {"responder", "admin"}:
            raise PermissionDenied("Staff detail is restricted to responders and admins.")
        require_view(request.user, incident)
        data = IncidentReportSerializer(incident, context={"request": request}).data
        redacted = "description" not in data
        return Response(
            {
                "report": data,
                "reporter": None
                if redacted
                else {
                    "id": str(incident.reporter_id),
                    "name": incident.reporter.name,
                    "email": incident.reporter.email,
                    "phone": incident.reporter.phone_e164,
                },
                "assignedTo": incident.assigned_to_id,
                "acknowledgements": [
                    {
                        "userId": row.actor_id,
                        "source": row.source,
                        "at": row.acknowledged_at.isoformat(),
                    }
                    for row in incident.acknowledgements.select_related("actor").all()
                ],
                "notes": [
                    {
                        "id": str(row.pk),
                        "authorId": row.author_id,
                        "body": row.body,
                        "at": row.created_at.isoformat(),
                    }
                    for row in incident.staff_notes.select_related("author").all()
                ],
                "events": [
                    {
                        "kind": row.kind,
                        "visibility": row.visibility,
                        "description": row.description,
                        "at": row.created_at.isoformat(),
                    }
                    for row in incident.events.order_by("sequence")
                ],
                "escalated": incident.escalated,
            }
        )


class ResponderInboxView(APIView):
    @extend_schema(responses={200: ResponderInboxItemSerializer(many=True)})
    def get(self, request):
        if request.user.role not in {"responder", "admin"}:
            raise PermissionDenied("Responder inbox is restricted to responders and admins.")
        queryset = (
            Incident.objects.visible_to(request.user)
            .filter(status__in=["alerting", "acknowledged", "in_progress"], is_confidential=False)
            .select_related("zone", "reporter")
            .prefetch_related("events")
            .annotate(
                priority=Case(
                    When(severity="critical", then=Value(0)),
                    When(severity="high", then=Value(1)),
                    When(severity="medium", then=Value(2)),
                    default=Value(3),
                    output_field=IntegerField(),
                ),
                unacknowledged_for_seconds=Case(
                    When(
                        first_acknowledged_at__isnull=True,
                        then=ExpressionWrapper(
                            Now() - F("submitted_at"), output_field=DurationField()
                        ),
                    ),
                    default=Value(timedelta(0)),
                    output_field=DurationField(),
                ),
            )
            .order_by("priority", "submitted_at", "ref")
        )
        incidents = list(queryset)
        for incident in incidents:
            incident.inboxState = (
                "escalated"
                if incident.escalated
                else "new"
                if incident.status == Incident.Status.ALERTING
                else "awaiting_action"
                if incident.status == Incident.Status.ACKNOWLEDGED
                else "acknowledged"
            )
            incident.unacknowledgedForSeconds = max(
                0, int(incident.unacknowledged_for_seconds.total_seconds())
            )
        data = ResponderInboxItemSerializer(incidents, many=True, context={"request": request}).data
        return Response(data)


class InternalEscalationTickView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(request=None, responses={200: dict})
    def post(self, request):
        if not settings.INTERNAL_HMAC_SECRET:
            return Response({"error": "tick_auth_not_configured"}, status=503)
        if not verify_internal_hmac(request, settings.INTERNAL_HMAC_SECRET):
            return Response({"error": "invalid_signature"}, status=401)
        return Response({"fired": tick_escalations()})
