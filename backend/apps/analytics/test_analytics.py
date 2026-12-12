import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import AuditLog


@pytest.mark.django_db(transaction=True)
def test_analytics_small_cell_suppression_and_admin_scope():
    from django.db import DatabaseError, connection

    admin = User.objects.create_user(
        email="analytics-admin@test.invalid",
        name="Analytics",
        role="admin",
        password="pw",  # noqa: S106
    )
    student = User.objects.create_user(
        email="analytics-student@test.invalid",
        name="Student",
        role="student",
        password="pw",  # noqa: S106
    )
    client = APIClient()
    client.force_authenticate(student)
    assert client.get("/api/v1/admin/analytics/").status_code == 403
    client.force_authenticate(admin)
    response = client.get("/api/v1/admin/analytics/")
    assert response.status_code == 200
    assert "byCategory" in response.json() and "timeToResolveSeconds" in response.json()
    log = AuditLog.objects.create(action="test", object_type="test", object_id="1")
    with pytest.raises(DatabaseError), connection.cursor() as cursor:
        cursor.execute("UPDATE audit_auditlog SET action = 'changed' WHERE id = %s", [str(log.pk)])


@pytest.mark.django_db
def test_runtime_settings_validates_and_audits_changes():
    admin = User.objects.create_user(
        email="settings-admin@test.invalid",
        name="Admin",
        role="admin",
        password="pw",  # noqa: S106
    )
    client = APIClient()
    client.force_authenticate(admin)
    response = client.patch(
        "/api/v1/admin/settings/", data='{"analytics_min_cell":3}', content_type="application/json"
    )
    assert response.status_code == 200
    assert response.json()["analytics_min_cell"] == 3
    assert AuditLog.objects.filter(action="runtime_settings_updated").exists()
    assert (
        client.patch(
            "/api/v1/admin/settings/",
            data='{"analytics_min_cell":1}',
            content_type="application/json",
        ).status_code
        == 400
    )
