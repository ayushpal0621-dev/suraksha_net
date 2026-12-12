"""Authentication routes."""

from django.urls import path

from apps.accounts import views

urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("refresh/", views.refresh, name="refresh"),
    path("logout/", views.logout, name="logout"),
    path("me/", views.me, name="me"),
    path("config/", views.auth_config, name="auth-config"),
]
