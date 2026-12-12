"""Incident contract, visibility, idempotency, and concurrency tests."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import close_old_connections, connections
from django.utils import timezone
from freezegun import freeze_time
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.campus.models import CategoryPolicy, Zone
from apps.campus.services import set_adjacency
from apps.incidents.models import Incident, IncidentCounter, IncidentEvent
from apps.incidents.services import create_report


def prepare_campus():
    block_a = Zone.objects.create(
        slug="block-a", short_name="Block A", full_name="Block A — Main Academic", display_order=1
    )
    block_b = Zone.objects.create(
        slug="block-b", short_name="Block B", full_name="Block B — Science & Labs", display_order=2
    )
    library = Zone.objects.create(
        slug="library",
        short_name="Library",
        full_name="Library — Central Reading Hall",
        display_order=3,
    )
    set_adjacency(block_b, [block_a, library])
    CategoryPolicy.objects.create(
        category="fire",
        severity="critical",
        default_title="Fire / Smoke Hazard Reported",
        summary_template="Safety alert for {zone}.",
        body_template="Check the app for authorized responder updates in {zone}.",
        instructions=["Follow instructions from authorized responders."],
        notify_roles=["responder", "admin", "faculty", "student"],
        escalation_enabled=True,
    )
    CategoryPolicy.objects.create(
        category="confidential",
        severity="high",
        default_title="Confidential Safety Report",
        summary_template="Confidential report awaiting review.",
        body_template="Designated authorities can review this in the app.",
        instructions=["A designated authority will review this report."],
        zone_alert_enabled=False,
        include_adjacent=False,
        notify_roles=["admin"],
    )
    return block_a, block_b, library


def create_user(email, role="student", home_zone=None, **extra):
    return User.objects.create_user(
        email=email,
        password="Test!" + str(1234),
        name=email.split("@")[0].title(),
        role=role,
        home_zone=home_zone,
        is_approved=True,
        **extra,
    )


def create_payload(key=None, **overrides):
    payload = {"category": "fire", "zoneId": "block-b", "description": "", "locationDetail": ""}
    if key:
        payload["idempotencyKey"] = key
    payload.update(overrides)
    return payload


@pytest.mark.django_db
@pytest.mark.api
@pytest.mark.contract
@freeze_time("2026-12-10 20:34:00+00:00")
def test_report_create_matches_contract_and_allocates_first_reference():
    prepare_campus()
    student = create_user("aarav@campus.example")
    client = APIClient()
    client.force_authenticate(student)
    response = client.post(
        "/api/v1/reports/",
        create_payload("idem-901a-7f2c", description="Smoke near lab"),
        format="json",
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["id"] == "INC-2026-0420"
    assert payload["title"] == "Smoke near lab"
    assert payload["severity"] == "Critical"
    assert payload["zoneId"] == "block-b"
    assert payload["zoneLabel"] == "Block B — Science & Labs"
    assert payload["status"] == payload["timeline"][0]["status"] == "alerting"
    assert payload["submittedAt"] == "11 Dec, 02:04"
    assert payload["createdAtMs"] == int(Incident.objects.get().submitted_at.timestamp() * 1000)
    assert [item["status"] for item in payload["timeline"]] == ["alerting", "reported"]
    assert (
        payload["timeline"][0]["description"]
        == "Routed to Block B and adjacent zones (Block A, Library)."
    )
    assert (
        payload["timeline"][1]["description"]
        == "Report received and assigned reference INC-2026-0420."
    )
    assert "locationDetail" not in payload and "photoDataUrl" not in payload
    assert AuditLog.objects.filter(action="incident_reported", object_id="INC-2026-0420").exists()


@pytest.mark.django_db
@pytest.mark.api
def test_idempotent_replay_and_payload_conflict_are_distinguished():
    prepare_campus()
    student = create_user("student@campus.example")
    client = APIClient()
    client.force_authenticate(student)
    payload = create_payload("idem-901a-7f2c", description="Smoke at chemistry lab")
    first = client.post("/api/v1/reports/", payload, format="json")
    replay = client.post("/api/v1/reports/", payload, format="json")
    assert first.status_code == 201
    assert replay.status_code == 200
    assert replay["Idempotent-Replay"] == "true"
    assert first.json()["id"] == replay.json()["id"]
    assert Incident.objects.count() == 1
    conflict = client.post(
        "/api/v1/reports/",
        create_payload("idem-901a-7f2c", description="Different report body"),
        format="json",
    )
    assert conflict.status_code == 422
    assert conflict.json()["error"]["code"] == "idempotency_key_conflict"


@pytest.mark.django_db
@pytest.mark.api
def test_idempotency_header_wins_and_scope_is_per_reporter():
    prepare_campus()
    first_user = create_user("first@campus.example")
    second_user = create_user("second@campus.example")
    client = APIClient()
    client.force_authenticate(first_user)
    first = client.post(
        "/api/v1/reports/",
        create_payload("idem-body-001", description="Same normalized text"),
        format="json",
        HTTP_IDEMPOTENCY_KEY="idem-header-001",
    )
    replay = client.post(
        "/api/v1/reports/",
        create_payload("idem-body-999", description="Same normalized text"),
        format="json",
        HTTP_IDEMPOTENCY_KEY="idem-header-001",
    )
    assert first.status_code == 201
    assert replay.status_code == 200
    client.force_authenticate(second_user)
    independent = client.post(
        "/api/v1/reports/",
        create_payload("idem-header-001", description="Same normalized text"),
        format="json",
    )
    assert independent.status_code == 201
    assert Incident.objects.count() == 2


@pytest.mark.django_db
@pytest.mark.api
def test_sync_handles_created_duplicate_and_rejected_items_independently():
    prepare_campus()
    student = create_user("student@campus.example")
    client = APIClient()
    client.force_authenticate(student)
    item = create_payload("idem-sync-001", description="Queued report")
    response = client.post(
        "/api/v1/reports/sync/",
        {"items": [item, item, create_payload("bad", description="Rejected key")]},
        format="json",
    )
    assert response.status_code == 200
    assert [item["outcome"] for item in response.json()["results"]] == [
        "created",
        "duplicate",
        "rejected",
    ]
    assert Incident.objects.count() == 1


@pytest.mark.django_db
@pytest.mark.api
def test_report_visibility_and_confidential_admin_redaction():
    _, block_b, _ = prepare_campus()
    reporter = create_user("reporter@campus.example", home_zone=block_b)
    confidential = create_user(
        "confidential@campus.example", home_zone=block_b, is_confidential_authority=True
    )
    admin = create_user("admin@campus.example", role="admin")
    report, _ = create_report(
        reporter,
        {"category": "confidential", "zoneId": "block-b", "description": "private details"},
        None,
    )
    client = APIClient()
    client.force_authenticate(create_user("other@campus.example"))
    assert client.get(f"/api/v1/reports/{report.ref}/").status_code == 404
    client.force_authenticate(admin)
    redacted = client.get(f"/api/v1/reports/{report.ref}/")
    assert redacted.status_code == 200
    assert set(redacted.json()) == {
        "id",
        "category",
        "status",
        "submittedAt",
        "submittedAtIso",
        "createdAtMs",
    }
    assert "private details" not in str(redacted.json())
    client.force_authenticate(confidential)
    visible = client.get(f"/api/v1/reports/{report.ref}/")
    assert visible.status_code == 200
    assert visible.json()["description"] == "private details"


@pytest.mark.django_db(transaction=True)
@pytest.mark.concurrency
def test_ten_parallel_identical_creates_make_one_incident_and_event_set():
    prepare_campus()
    student = create_user("parallel@campus.example")
    payload = create_payload("idem-parallel-001", description="Concurrent report")

    def submit():
        close_old_connections()
        try:
            incident, replay = create_report(student, payload, payload["idempotencyKey"])
            return incident.ref, replay
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda _: submit(), range(10)))

    assert len({reference for reference, _ in results}) == 1
    assert Incident.objects.count() == 1
    assert IncidentEvent.objects.count() == 2
    assert IncidentCounter.objects.get(year=timezone.localtime(timezone.now()).year).last_seq == 420
    assert sum(not replay for _, replay in results) == 1
