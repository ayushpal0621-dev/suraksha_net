"""Signed SNS and internal SMS delivery receipt endpoints."""

import json

import boto3
from django.conf import settings
from django.http import JsonResponse
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.internal_auth import verify_internal_hmac
from apps.notifications.models import NotificationJob
from apps.notifications.services import apply_receipt
from apps.notifications.sns_webhook import verify_sns_message


class ReceiptInputSerializer(serializers.Serializer):
    jobId = serializers.UUIDField(required=False)
    delivered = serializers.BooleanField()
    providerMessageId = serializers.CharField(required=False, allow_blank=True, max_length=160)
    errorCode = serializers.CharField(required=False, allow_blank=True, max_length=80)


class InternalSmsReceiptView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(request=ReceiptInputSerializer, responses={200: dict})
    def post(self, request):
        if not settings.INTERNAL_HMAC_SECRET:
            return Response({"error": "receipt_auth_not_configured"}, status=503)
        if not verify_internal_hmac(request, settings.INTERNAL_HMAC_SECRET):
            return Response({"error": "invalid_signature"}, status=401)
        serializer = ReceiptInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        job_id = data.get("jobId")
        if not job_id and data.get("providerMessageId"):
            job_id = (
                NotificationJob.objects.filter(
                    provider_message_id=data["providerMessageId"],
                    channel=NotificationJob.Channel.SMS,
                )
                .values_list("pk", flat=True)
                .first()
            )
        if not job_id:
            return Response({"updated": False})
        updated = apply_receipt(
            job_id,
            data["delivered"],
            data.get("providerMessageId", ""),
            data.get("errorCode", ""),
        )
        return Response({"updated": updated})


class SnsWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(request=dict, responses={200: dict})
    def post(self, request):
        try:
            message = json.loads(request.body)
        except (TypeError, ValueError):
            return JsonResponse({"error": "invalid_sns_payload"}, status=400)
        if not isinstance(message, dict) or not verify_sns_message(message):
            return JsonResponse({"error": "invalid_sns_signature"}, status=403)
        expected_topic = settings.SNS_TOPIC_ARN
        if not expected_topic or message.get("TopicArn") != expected_topic:
            return JsonResponse({"error": "unconfigured_sns_topic"}, status=403)
        if message.get("Type") == "SubscriptionConfirmation":
            token = message.get("Token", "")
            if not token:
                return JsonResponse({"error": "missing_subscription_token"}, status=400)
            boto3.client(
                "sns",
                region_name=settings.AWS_REGION,
                endpoint_url=getattr(settings, "AWS_ENDPOINT_URL", "") or None,
            ).confirm_subscription(TopicArn=expected_topic, Token=token)
            return JsonResponse({"confirmed": True})
        if message.get("Type") != "Notification":
            return JsonResponse({"error": "unsupported_sns_type"}, status=400)
        try:
            payload = json.loads(message.get("Message", "{}"))
        except ValueError:
            payload = {}
        provider_id = payload.get("notification", {}).get("messageId", "")
        status_code = payload.get("delivery", {}).get("status", "").lower()
        job = NotificationJob.objects.filter(provider_message_id=provider_id).first()
        updated = False
        if job and status_code:
            delivered = status_code in {"success", "delivered"}
            updated = apply_receipt(
                job.pk,
                delivered,
                provider_message_id=provider_id,
                error_code="sns_delivery_failed" if not delivered else "",
            )
        return JsonResponse({"updated": updated})
