"""Admin notification operations with honest state reporting."""

from django.db import transaction
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record_audit
from apps.campus.permissions import IsAdminRole
from apps.notifications.models import NotificationJob
from apps.notifications.queue import enqueue_on_commit


class NotificationAdminView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        jobs = (
            NotificationJob.objects.select_related("recipient", "incident")
            .prefetch_related("attempts")
            .all()
        )
        for key in ("state", "channel"):
            if request.query_params.get(key):
                jobs = jobs.filter(**{key: request.query_params[key]})
        if request.query_params.get("incident"):
            jobs = jobs.filter(incident__ref=request.query_params["incident"])
        if request.query_params.get("failed") == "true":
            jobs = jobs.filter(state=NotificationJob.State.FAILED)
        count = jobs.count()
        limit = min(max(int(request.query_params.get("limit", 100)), 1), 200)
        offset = max(int(request.query_params.get("offset", 0)), 0)
        rows = jobs[offset : offset + limit]
        return Response(
            {
                "count": count,
                "next": offset + limit if offset + limit < count else None,
                "previous": max(0, offset - limit) if offset else None,
                "results": [
                    {
                        "id": str(job.pk),
                        "incident": job.incident.ref if job.incident else None,
                        "recipientId": str(job.recipient_id),
                        "channel": job.channel,
                        "provider": job.provider,
                        "state": job.state,
                        "attemptCount": job.attempt_count,
                        "lastErrorCode": job.last_error_code,
                        "isSimulated": job.is_simulated,
                        "attempts": [
                            {
                                "number": attempt.attempt_number,
                                "outcome": attempt.outcome,
                                "errorCode": attempt.error_code,
                                "startedAt": attempt.started_at.isoformat(),
                            }
                            for attempt in job.attempts.all()
                        ],
                    }
                    for job in rows
                ],
            }
        )


class NotificationRetryView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request, job_id):
        job = NotificationJob.objects.filter(pk=job_id).first()
        if not job:
            return Response(
                {
                    "error": {
                        "code": "not_found",
                        "message": "Notification not found.",
                        "details": {},
                    }
                },
                status=404,
            )
        if job.state not in {NotificationJob.State.FAILED, NotificationJob.State.UNKNOWN}:
            return Response(
                {
                    "error": {
                        "code": "invalid_state",
                        "message": "Only failed or unknown jobs can be retried.",
                        "details": {},
                    }
                },
                status=409,
            )
        previous = job.state
        job.state = NotificationJob.State.QUEUED
        job.next_attempt_at = timezone.now()
        job.last_error_code = ""
        job.save(update_fields=["state", "next_attempt_at", "last_error_code", "updated_at"])
        transaction.on_commit(lambda: enqueue_on_commit(str(job.pk)))
        record_audit(
            request,
            "notification_retry_requested",
            job,
            before={"state": previous},
            after={"state": job.state},
        )
        return Response({"id": str(job.pk), "state": job.state}, status=202)
