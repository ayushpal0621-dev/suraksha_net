from django.urls import path

from apps.notifications.views import NotificationAdminView, NotificationRetryView

urlpatterns = [
    path("admin/notifications/", NotificationAdminView.as_view(), name="admin-notifications"),
    path(
        "admin/notifications/<uuid:job_id>/retry/",
        NotificationRetryView.as_view(),
        name="admin-notification-retry",
    ),
]
