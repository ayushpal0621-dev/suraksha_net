import pytest
from apps.accounts.models import User
from apps.alerts.models import AlertReceipt
from apps.incidents.models import Acknowledgement, Incident
from rest_framework.test import APIClient


@pytest.mark.e2e
@pytest.mark.django_db
def test_e2e_simulated_report_route_acknowledge_status_and_idempotent_replay(settings):
    settings.DEMO_MODE = True
    settings.NOTIFICATIONS_INLINE = True
    from django.core.management import call_command

    call_command("seed_demo")
    student_client = APIClient()
    login = student_client.post(
        "/api/v1/auth/login/",
        {"email": "student@suraksha.demo", "password": settings.DEMO_PASSWORD},
        format="json",
    )
    assert login.status_code == 200
    student_client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.json()['access']}")
    payload = {
        "category": "fire",
        "zoneId": "block-b",
        "description": "simulated smoke drill",
        "idempotencyKey": "e2e-simulated-001",
    }
    created = student_client.post("/api/v1/reports/", payload, format="json")
    assert created.status_code == 201
    ref = created.json()["id"]
    replay = student_client.post("/api/v1/reports/", payload, format="json")
    assert replay.status_code == 200
    assert replay["Idempotent-Replay"] == "true"
    incident = Incident.objects.get(ref=ref)
    hostel = User.objects.get(email="hostel.student@suraksha.demo")
    assert not AlertReceipt.objects.filter(user=hostel, alert__incident=incident).exists()
    responder_client = APIClient()
    responder_login = responder_client.post(
        "/api/v1/auth/login/",
        {"email": "responder@suraksha.demo", "password": settings.DEMO_PASSWORD},
        format="json",
    )
    responder_client.credentials(HTTP_AUTHORIZATION=f"Bearer {responder_login.json()['access']}")
    assert (
        responder_client.post(f"/api/v1/reports/{ref}/acknowledge/", {}, format="json").status_code
        == 200
    )
    assert Acknowledgement.objects.filter(
        incident=incident, actor__email="responder@suraksha.demo"
    ).exists()
    status = responder_client.post(
        f"/api/v1/reports/{ref}/status/", {"status": "in_progress"}, format="json"
    )
    assert status.status_code == 200
    assert Incident.objects.get(pk=incident.pk).status == "in_progress"
