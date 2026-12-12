"""Request correlation middleware."""

import uuid


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = request.headers.get("X-Request-ID", "")
        request.request_id = (
            incoming[:128] if incoming and incoming.isprintable() else str(uuid.uuid4())
        )
        response = self.get_response(request)
        response["X-Request-ID"] = request.request_id
        return response


class RequestSizeLimitMiddleware:
    """Apply a small default request limit and a bounded report-upload allowance."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        raw_length = request.META.get("CONTENT_LENGTH", "0")
        try:
            content_length = int(raw_length)
        except (TypeError, ValueError):
            content_length = 0
        is_report_body = request.path in {
            "/api/v1/reports/",
            "/api/v1/reports/sync/",
        } or request.path.endswith("/evidence/confirm/")
        is_local_evidence_upload = request.path.endswith("/evidence/upload/")
        max_length = (
            9 * 1024 * 1024
            if is_report_body
            else 5 * 1024 * 1024 + 64 * 1024
            if is_local_evidence_upload
            else 64 * 1024
        )
        if content_length > max_length:
            from django.http import JsonResponse

            return JsonResponse(
                {
                    "error": {
                        "code": "request_too_large",
                        "message": "Request body exceeds the allowed size.",
                        "details": {"maxBytes": max_length},
                    }
                },
                status=413,
            )
        return self.get_response(request)
