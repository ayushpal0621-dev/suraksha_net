"""Root URL configuration."""

from apps.core import views
from apps.incidents import views as incident_views
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", views.healthz, name="healthz"),
    path("readyz", views.readyz, name="readyz"),
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.campus.urls")),
    path("api/v1/", include("apps.incidents.urls")),
    path("api/v1/", include("apps.alerts.urls")),
    path("api/v1/", include("apps.analytics.urls")),
    path("api/v1/", include("apps.audit.urls")),
    path("api/v1/", include("apps.notifications.admin_urls")),
    path("internal/sms-receipts/", include("apps.notifications.internal_urls")),
    path("webhooks/sns/", include("apps.notifications.webhook_urls")),
    path(
        "internal/escalations/tick/",
        incident_views.InternalEscalationTickView.as_view(),
        name="internal-escalation-tick",
    ),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
