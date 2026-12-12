from django.urls import path

from apps.notifications.webhooks import SnsWebhookView

urlpatterns = [
    path("", SnsWebhookView.as_view(), name="sns-webhook"),
]
