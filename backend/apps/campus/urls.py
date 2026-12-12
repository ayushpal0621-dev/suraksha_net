"""Campus directory and administrative router."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.campus import views

router = DefaultRouter()
router.register("zones", views.ZoneAdminViewSet, basename="admin-zone")
router.register(
    "category-policies", views.CategoryPolicyAdminViewSet, basename="admin-category-policy"
)
router.register(
    "routing-overrides", views.RoutingOverrideAdminViewSet, basename="admin-routing-override"
)
router.register("contacts", views.ContactAdminViewSet, basename="admin-contact")

urlpatterns = [
    path("zones/", views.zones, name="zones"),
    path("contacts/", views.contacts, name="contacts"),
    path("admin/", include(router.urls)),
]
