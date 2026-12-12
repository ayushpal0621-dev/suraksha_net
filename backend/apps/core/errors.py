"""Consistent API error response helpers."""

from rest_framework.views import exception_handler as drf_exception_handler

from apps.core.i18n import translate_error


def exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(response.data, dict) and "detail" in response.data:
        detail = str(response.data["detail"])
        code = str(getattr(exc, "default_code", "request_error"))
        details = {}
    else:
        detail = "The request could not be processed."
        code = "validation_error"
        details = response.data if isinstance(response.data, dict) else {"errors": response.data}
    request = context.get("request")
    if request is not None:
        detail = translate_error(detail, request)
    response.data = {"error": {"code": code, "message": detail, "details": details}}
    return response
