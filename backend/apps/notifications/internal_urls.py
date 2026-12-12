from django.urls import path

from apps.notifications.webhooks import InternalSmsReceiptView

urlpatterns = [
    path("", InternalSmsReceiptView.as_view(), name="internal-sms-receipts"),
]
