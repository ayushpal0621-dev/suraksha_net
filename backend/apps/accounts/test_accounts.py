"""Authentication and account behavior tests."""

import pytest
from django.test import Client, override_settings
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User
from apps.campus.models import Zone

DEMO_PASSWORD = "Demo@" + str(1234)


@pytest.mark.django_db
@pytest.mark.api
@override_settings(DEMO_MODE=True)
def test_demo_login_auto_provisions_approved_student():
    response = Client().post(
        "/api/v1/auth/login/",
        {"email": "Preview.User@campus.example", "password": DEMO_PASSWORD},
        content_type="application/json",
    )
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "student"
    assert User.objects.get().email == "preview.user@campus.example"
    assert User.objects.get().is_approved


@pytest.mark.django_db
@pytest.mark.api
def test_unapproved_account_has_uniform_login_error():
    User.objects.create_user(
        email="pending@campus.example", password="Wrong@" + str(1234), name="Pending"
    )
    response = Client().post(
        "/api/v1/auth/login/",
        {"email": "pending@campus.example", "password": "Wrong@" + str(1234)},
        content_type="application/json",
    )
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Email or password is incorrect."


@pytest.mark.django_db
@pytest.mark.api
@override_settings(DEMO_MODE=True)
def test_me_returns_frontend_demo_user_shape():
    zone = Zone.objects.create(slug="block-b", short_name="Block B", full_name="Block B Labs")
    user = User.objects.create_user(
        email="student@campus.example",
        password=DEMO_PASSWORD,
        name="Aarav Sharma",
        home_zone=zone,
        is_approved=True,
    )
    token = str(RefreshToken.for_user(user).access_token)
    response = Client().get("/api/v1/auth/me/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert response.status_code == 200
    assert set(response.json()) == {"id", "name", "email", "role", "roleLabel", "zone", "icon"}
    assert response.json()["zone"] == "Block B"


@pytest.mark.django_db
@pytest.mark.api
def test_approved_local_user_can_login_refresh_and_logout():
    zone = Zone.objects.create(slug="block-a", short_name="Block A", full_name="Block A Main")
    User.objects.create_user(
        email="approved@campus.example",
        password="Local!" + str(1234),
        name="Approved User",
        role="faculty",
        home_zone=zone,
        is_approved=True,
    )
    client = Client()
    login = client.post(
        "/api/v1/auth/login/",
        {"email": "Approved@Campus.Example", "password": "Local!" + str(1234)},
        content_type="application/json",
    )
    assert login.status_code == 200
    assert login.json()["user"]["roleLabel"] == "Faculty"
    refreshed = client.post(
        "/api/v1/auth/refresh/",
        {"refresh": login.json()["refresh"]},
        content_type="application/json",
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["refresh"] != login.json()["refresh"]
    logout = client.post(
        "/api/v1/auth/logout/",
        {"refresh": refreshed.json()["refresh"]},
        content_type="application/json",
        HTTP_AUTHORIZATION=f"Bearer {refreshed.json()['access']}",
    )
    assert logout.status_code == 204


@pytest.mark.django_db
@pytest.mark.api
def test_five_failed_logins_lock_approved_account_for_fifteen_minutes():
    user = User.objects.create_user(
        email="lock@campus.example",
        password="Correct!" + str(1234),
        name="Lock Test",
        is_approved=True,
    )
    client = Client()
    for _ in range(5):
        response = client.post(
            "/api/v1/auth/login/",
            {"email": user.email, "password": "Wrong!" + str(1234)},
            content_type="application/json",
        )
        assert response.status_code == 401
    user.refresh_from_db()
    assert user.failed_login_count == 0
    assert user.locked_until is not None
    assert user.locked_until > user.date_joined
