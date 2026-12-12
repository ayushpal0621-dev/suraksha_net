from django.urls import path

from apps.audit.views import (
    AuditListView,
    DemoResetView,
    DemoSimulateFailureView,
    RuntimeSettingsView,
)

urlpatterns = [
    path("admin/audit/", AuditListView.as_view(), name="admin-audit"),
    path("admin/settings/", RuntimeSettingsView.as_view(), name="admin-settings"),
    path(
        "admin/demo/simulate-failure/",
        DemoSimulateFailureView.as_view(),
        name="admin-demo-simulate-failure",
    ),
    path("admin/demo/reset/", DemoResetView.as_view(), name="admin-demo-reset"),
]
