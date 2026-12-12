"""Student alert feed and dashboard endpoints."""

from django.urls import path

from apps.alerts import views

urlpatterns = [
    path("alerts/", views.AlertListView.as_view(), name="alert-list"),
    path("alerts/read-all/", views.AlertReadAllView.as_view(), name="alert-read-all"),
    path("alerts/unread-count/", views.AlertUnreadCountView.as_view(), name="alert-unread-count"),
    path("alerts/<str:alert_id>/", views.AlertDetailView.as_view(), name="alert-detail"),
    path("alerts/<str:alert_id>/read/", views.AlertReadView.as_view(), name="alert-read"),
    path("dashboard/summary/", views.DashboardSummaryView.as_view(), name="dashboard-summary"),
]
