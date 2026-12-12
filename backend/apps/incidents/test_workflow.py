"""STATE and ESC workflow, authorization, audit, and concurrency tests."""

import hashlib
import hmac
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from django.db import close_old_connections, connections
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import ResponderRoster, User
from apps.alerts.models import Alert
from apps.audit.models import AuditLog
from apps.campus.models import CategoryPolicy, Zone
from apps.campus.services import set_adjacency
from apps.incidents.models import (
    Acknowledgement,
    Assignment,
    EscalationTimer,
    Incident,
    IncidentEvent,
    StaffNote,
)
from apps.incidents.services import create_report
from apps.incidents.workflow import tick_escalations
from apps.notifications.models import NotificationJob


def workflow_setup(timeout=30):
    block_a = Zone.objects.create(slug="block-a", short_name="Block A", full_name="Block A")
    block_b = Zone.objects.create(slug="block-b", short_name="Block B", full_name="Block B")
    library = Zone.objects.create(slug="library", short_name="Library", full_name="Library")
    set_adjacency(block_b, [block_a, library])
    fire = CategoryPolicy.objects.create(
        category="fire",
        severity="critical",
        default_title="Approved fire title",
        summary_template="Approved alert summary for {zone}.",
        body_template="Approved alert body for {zone}.",
        instructions=["Follow campus safety instructions."],
        notify_roles=["student", "faculty", "responder", "admin"],
        sms_to_responders=True,
        escalation_enabled=True,
        escalation_timeout_seconds=timeout,
    )
    CategoryPolicy.objects.create(
        category="medical",
        severity="medium",
        default_title="Medical",
        summary_template="Medical in {zone}.",
        body_template="Medical response for {zone}.",
        instructions=[],
        notify_roles=["responder", "admin"],
        escalation_enabled=False,
    )
    return block_a, block_b, library, fire


def make_user(email, role, zone=None, **extra):
    return User.objects.create_user(
        email=email,
        password="Test!1234",  # noqa: S106 - test-only account
        name=email.split("@")[0],
        role=role,
        home_zone=zone,
        is_approved=True,
        **extra,
    )


def report(owner, zone="block-b", category="fire", text="Smoke report"):
    return create_report(
        owner,
        {"category": category, "zoneId": zone, "description": text},
        None,
    )[0]


@pytest.mark.django_db
@pytest.mark.api
def test_state_student_denied_ack_responder_ack_is_audited_and_cancels_timer():
    _, block_b, _, _ = workflow_setup()
    student = make_user("reporter@example.test", "student", block_b)
    responder = make_user("responder@example.test", "responder")
    incident = report(student)
    timer = EscalationTimer.objects.get(incident=incident)
    client = APIClient()
    client.force_authenticate(student)
    denied = client.post(f"/api/v1/reports/{incident.ref}/acknowledge/")
    assert denied.status_code == 403
    client.force_authenticate(responder)
    accepted = client.post(f"/api/v1/reports/{incident.ref}/acknowledge/")
    assert accepted.status_code == 200
    incident.refresh_from_db()
    timer.refresh_from_db()
    assert incident.status == Incident.Status.ACKNOWLEDGED
    assert incident.first_acknowledged_by == responder
    assert timer.canceled_at is not None and timer.fired_at is None
    assert Acknowledgement.objects.get(incident=incident, actor=responder).source == "explicit"
    assert (
        IncidentEvent.objects.filter(
            incident=incident, kind=IncidentEvent.Kind.ACKNOWLEDGED
        ).count()
        == 1
    )
    assert AuditLog.objects.filter(action="incident_acknowledged", object_id=incident.ref).exists()


@pytest.mark.django_db(transaction=True)
@pytest.mark.concurrency
def test_state_concurrent_acknowledgements_record_each_actor_once_and_transition_once():
    _, block_b, _, _ = workflow_setup()
    reporter = make_user("reporter@example.test", "student", block_b)
    responders = [make_user(f"responder{index}@example.test", "responder") for index in range(2)]
    incident = report(reporter)

    def acknowledge_as(user_id):
        close_old_connections()
        try:
            user = User.objects.get(pk=user_id)
            client = APIClient()
            client.force_authenticate(user)
            return client.post(f"/api/v1/reports/{incident.ref}/acknowledge/").status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(acknowledge_as, [user.pk for user in responders]))
    assert statuses == [200, 200]
    assert Acknowledgement.objects.filter(incident=incident).count() == 2
    assert (
        IncidentEvent.objects.filter(
            incident=incident, kind=IncidentEvent.Kind.ACKNOWLEDGED
        ).count()
        == 1
    )


@pytest.mark.django_db
@pytest.mark.api
def test_state_skip_ack_status_change_creates_implicit_ack_and_accept_assignment():
    _, block_b, _, _ = workflow_setup()
    student = make_user("student@example.test", "student", block_b)
    responder = make_user("responder@example.test", "responder")
    incident = report(student)
    client = APIClient()
    client.force_authenticate(responder)
    response = client.post(f"/api/v1/reports/{incident.ref}/accept/", {}, format="json")
    assert response.status_code == 200
    incident.refresh_from_db()
    assert incident.status == Incident.Status.IN_PROGRESS
    assert incident.assigned_to == responder
    assert Acknowledgement.objects.get(incident=incident, actor=responder).source == "implicit"
    assignment = Assignment.objects.get(incident=incident, is_active=True)
    assert assignment.accepted_at is not None


@pytest.mark.django_db
@pytest.mark.api
def test_state_workflow_notes_flag_severity_resolve_close_reopen_and_all_clear():
    _, block_b, _, _ = workflow_setup()
    student = make_user("student@example.test", "student", block_b)
    responder = make_user("responder@example.test", "responder")
    admin = make_user("admin@example.test", "admin")
    incident = report(student)
    original = Alert.objects.get(incident=incident)
    client = APIClient()
    client.force_authenticate(responder)
    note = client.post(
        f"/api/v1/reports/{incident.ref}/notes/", {"body": "  Private staff note\n"}, format="json"
    )
    assert note.status_code == 201
    assert StaffNote.objects.get(incident=incident).body == "Private staff note"
    changed = client.post(
        f"/api/v1/reports/{incident.ref}/severity/",
        {"severity": "high", "reason": "Responder review"},
        format="json",
    )
    assert changed.status_code == 200
    flagged = client.post(
        f"/api/v1/reports/{incident.ref}/flag/", {"reason": "Duplicate report"}, format="json"
    )
    assert flagged.status_code == 200
    updated = client.post(
        f"/api/v1/reports/{incident.ref}/status/", {"status": "resolved"}, format="json"
    )
    assert updated.status_code == 200
    incident.refresh_from_db()
    original.refresh_from_db()
    all_clear = Alert.objects.get(incident=incident, category=Alert.Category.RESOLVED)
    assert incident.status == Incident.Status.RESOLVED
    assert incident.flagged_misuse
    assert original.is_active is False
    assert all_clear.audience_zone_slugs == original.audience_zone_slugs
    assert set(all_clear.receipts.values_list("user_id", flat=True)) == set(
        original.receipts.values_list("user_id", flat=True)
    )
    client.force_authenticate(responder)
    assert client.post(f"/api/v1/reports/{incident.ref}/close/").status_code == 403
    client.force_authenticate(admin)
    assert client.post(f"/api/v1/reports/{incident.ref}/close/").status_code == 200
    assert client.post(f"/api/v1/reports/{incident.ref}/reopen/").status_code == 200
    incident.refresh_from_db()
    assert incident.status == Incident.Status.IN_PROGRESS
    assert AuditLog.objects.filter(object_id=incident.ref).count() >= 5


@pytest.mark.django_db
@pytest.mark.api
def test_state_assignment_requires_valid_responder_and_staff_detail_hides_student_idor():
    _, block_b, _, _ = workflow_setup()
    student = make_user("student@example.test", "student", block_b)
    responder = make_user("responder@example.test", "responder")
    other_student = make_user("other@example.test", "student", block_b)
    incident = report(student)
    client = APIClient()
    client.force_authenticate(responder)
    invalid = client.post(
        f"/api/v1/reports/{incident.ref}/assign/", {"userId": other_student.pk}, format="json"
    )
    assert invalid.status_code == 400
    assigned = client.post(
        f"/api/v1/reports/{incident.ref}/assign/", {"userId": responder.pk}, format="json"
    )
    assert assigned.status_code == 200
    assert (
        client.get(f"/api/v1/reports/{incident.ref}/staff/").json()["reporter"]["email"]
        == student.email
    )
    client.force_authenticate(other_student)
    assert client.get(f"/api/v1/reports/{incident.ref}/staff/").status_code == 404
    assert (
        client.post(f"/api/v1/reports/{incident.ref}/assign/", {"userId": responder.pk}).status_code
        == 403
    )


@pytest.mark.django_db
@pytest.mark.api
def test_state_audience_override_requires_admin_reason_and_audits_new_audience():
    _, block_b, _, _ = workflow_setup()
    student = make_user("student@example.test", "student", block_b)
    hostel = Zone.objects.create(slug="hostel", short_name="Hostel", full_name="Hostel")
    hostel_student = make_user("hostel@example.test", "student", hostel)
    responder = make_user("responder@example.test", "responder")
    admin = make_user("admin@example.test", "admin")
    incident = report(student)
    original = Alert.objects.get(incident=incident)
    client = APIClient()
    client.force_authenticate(responder)
    denied = client.post(
        f"/api/v1/reports/{incident.ref}/override-audience/",
        {"zoneIds": ["hostel"], "reason": "Testing"},
        format="json",
    )
    assert denied.status_code == 403
    client.force_authenticate(admin)
    missing_reason = client.post(
        f"/api/v1/reports/{incident.ref}/override-audience/",
        {"zoneIds": ["hostel"]},
        format="json",
    )
    assert missing_reason.status_code == 400
    changed = client.post(
        f"/api/v1/reports/{incident.ref}/override-audience/",
        {"zoneIds": ["hostel"], "reason": "Hostel is directly affected"},
        format="json",
    )
    assert changed.status_code == 201
    original.refresh_from_db()
    incident.refresh_from_db()
    new_alert = Alert.objects.get(pk=changed.json()["id"])
    assert not original.is_active
    assert incident.audience_overridden
    assert new_alert.audience_zone_slugs == ["hostel"]
    assert set(new_alert.receipts.values_list("user_id", flat=True)) == {
        hostel_student.pk,
        admin.pk,
        responder.pk,
    }
    audit = AuditLog.objects.get(action="incident_audience_overridden", object_id=incident.ref)
    assert audit.reason == "Hostel is directly affected"


@pytest.mark.django_db
@pytest.mark.api
def test_state_responder_inbox_orders_priority_and_reports_ack_time():
    _, block_b, _, _ = workflow_setup()
    student = make_user("student@example.test", "student", block_b)
    responder = make_user("responder@example.test", "responder")
    incident = report(student)
    client = APIClient()
    client.force_authenticate(responder)
    response = client.get("/api/v1/responder/inbox/")
    assert response.status_code == 200
    assert response.json()[0]["id"] == incident.ref
    assert response.json()[0]["inboxState"] == "new"
    assert response.json()[0]["unacknowledgedForSeconds"] >= 0
    client.post(f"/api/v1/reports/{incident.ref}/acknowledge/")
    acknowledged = client.get("/api/v1/responder/inbox/").json()[0]
    assert acknowledged["inboxState"] == "awaiting_action"
    assert acknowledged["unacknowledgedForSeconds"] == 0


@pytest.mark.django_db
@pytest.mark.api
def test_escalation_timer_respects_timeout_and_notifies_backups_once():
    _, block_b, _, _ = workflow_setup(timeout=0)
    reporter = make_user("reporter@example.test", "student", block_b)
    backup = make_user(
        "backup@example.test",
        "responder",
        phone_e164="+919800000055",
        sms_opt_in=True,
    )
    admin = make_user("admin@example.test", "admin")
    ResponderRoster.objects.create(user=backup, tier="backup", zone=block_b, categories=["fire"])
    incident = report(reporter)
    timer = EscalationTimer.objects.get(incident=incident)
    assert tick_escalations(now=timer.due_at + timedelta(seconds=1)) == 1
    assert tick_escalations(now=timer.due_at + timedelta(seconds=2)) == 0
    incident.refresh_from_db()
    timer.refresh_from_db()
    assert incident.escalated is True
    assert timer.fired_at is not None
    assert (
        IncidentEvent.objects.filter(
            incident=incident, kind=IncidentEvent.Kind.ESCALATED, visibility="staff"
        ).count()
        == 1
    )
    assert NotificationJob.objects.filter(
        incident=incident, recipient=backup, channel=NotificationJob.Channel.SMS
    ).exists()
    assert NotificationJob.objects.filter(
        incident=incident, recipient=admin, channel=NotificationJob.Channel.IN_APP
    ).exists()


@pytest.mark.django_db(transaction=True)
@pytest.mark.concurrency
def test_esc_concurrent_ticks_fire_escalation_exactly_once():
    _, block_b, _, _ = workflow_setup(timeout=0)
    reporter = make_user("reporter@example.test", "student", block_b)
    backup = make_user("backup@example.test", "responder")
    ResponderRoster.objects.create(user=backup, tier="backup", zone=block_b, categories=["fire"])
    incident = report(reporter)
    timer = EscalationTimer.objects.get(incident=incident)
    now = timer.due_at + timedelta(seconds=1)

    def tick(_):
        close_old_connections()
        try:
            return tick_escalations(now=now)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(tick, range(4)))
    assert sum(results) == 1
    assert (
        IncidentEvent.objects.filter(incident=incident, kind=IncidentEvent.Kind.ESCALATED).count()
        == 1
    )


@pytest.mark.django_db
@pytest.mark.api
def test_esc_internal_tick_requires_timestamped_hmac(settings):
    _, block_b, _, _ = workflow_setup(timeout=0)
    reporter = make_user("reporter@example.test", "student", block_b)
    incident = report(reporter)
    EscalationTimer.objects.filter(incident=incident).update(
        due_at=timezone.now() - timedelta(seconds=1)
    )
    body = b"{}"
    sent_at = str(int(time.time()))
    settings.INTERNAL_HMAC_SECRET = "tick-test-secret"  # noqa: S105 - test-only key
    signature = hmac.new(
        settings.INTERNAL_HMAC_SECRET.encode(), sent_at.encode() + b"." + body, hashlib.sha256
    ).hexdigest()
    client = APIClient()
    response = client.post(
        "/internal/escalations/tick/",
        body,
        content_type="application/json",
        HTTP_X_SIGNATURE_TIMESTAMP=sent_at,
        HTTP_X_SIGNATURE=signature,
    )
    assert response.status_code == 200
    assert response.json()["fired"] == 1
