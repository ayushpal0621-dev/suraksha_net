from django.urls import path

from apps.analytics.views import AnalyticsView

urlpatterns = [path("admin/analytics/", AnalyticsView.as_view(), name="admin-analytics")]
