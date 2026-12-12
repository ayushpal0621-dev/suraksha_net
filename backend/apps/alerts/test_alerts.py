"""ROUTE and AlertItem contract/security tests."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.alerts.models import Alert, AlertReceipt
from apps.campus.models import CategoryPolicy, Zone, ZoneRoutingOverride
from apps.campus.services import set_adjacency
from apps.incidents.services import create_report


def alert_campus():
    zones = {
        slug: Zone.objects.create(slug=slug, short_name=label, full_name=label, display_order=index)
        for index, (slug, label) in enumerate(
            [
                ("block-a", "Block A"),
                ("block-b", "Block B"),
                ("library", "Library"),
                ("hostel", "Hostel"),
            ],
            1,
        )
    }
    set_adjacency(zones["block-b"], [zones["block-a"], zones["library"]])
    policies = {}
    for category, severity in (
        ("fire", "critical"),
        ("medical", "medium"),
        ("sos", "critical"),
        ("security", "low"),
        ("confidential", "high"),
    ):
        policies[category] = CategoryPolicy.objects.create(
            category=category,
            severity=severity,
            default_title=f"Approved {category} template",
            summary_template=f"Approved summary for {{zone}} ({category}).",
            body_template=f"Approved response wording for {{zone}} ({category}).",
            instructions=["Follow campus safety instructions."],
            notify_roles=["student", "faculty", "responder", "admin"],
            sms_to_responders=category == "fire",
            zone_alert_enabled=category != "confidential",
            include_adjacent=True,
        )
    return zones, policies


def alert_user(email, zone, role="student", **extra):
    return User.objects.create_user(
        email=email,
        password="Test!1234",  # noqa: S106 - test fixture account
        name=email.split("@")[0],
        role=role,
        home_zone=zone,
        is_approved=True,
        **extra,
    )


@pytest.mark.django_db
@pytest.mark.api
@pytest.mark.contract
def test_route_block_b_alert_targets_only_zone_and_adjacent_users_and_uses_approved_text():
    zones, policies = alert_campus()
    student_b = alert_user("student-b@example.test", zones["block-b"])
    student_a = alert_user("student-a@example.test", zones["block-a"])
    student_library = alert_user("student-library@example.test", zones["library"])
    hostel = alert_user("student-hostel@example.test", zones["hostel"])
    responder = alert_user(
        "responder@example.test",
        None,
        role="responder",
        phone_e164="+919800000001",
        sms_opt_in=True,
    )
    description = "PRIVATE reporter free text: do not broadcast this."
    incident, _ = create_report(
        student_b,
        {"category": "fire", "zoneId": "block-b", "description": description},
        None,
    )
    alert = Alert.objects.get(incident=incident)
    recipients = set(alert.receipts.values_list("user_id", flat=True))
    assert recipients == {student_b.pk, student_a.pk, student_library.pk, responder.pk}
    assert hostel.pk not in recipients
    assert alert.audience_zone_slugs == ["block-b", "block-a", "library"]
    assert description not in " ".join([alert.title, alert.summary, alert.full_body])
    assert alert.title == policies["fire"].default_title
    from apps.notifications.models import NotificationJob

    sms_job = NotificationJob.objects.get(
        alert=alert, recipient=responder, channel=NotificationJob.Channel.SMS
    )
    assert description not in sms_job.message_body
    assert len(sms_job.message_body) <= 160


@pytest.mark.django_db
@pytest.mark.api
def test_route_confidential_and_low_severity_do_not_broadcast_to_students():
    zones, _ = alert_campus()
    student = alert_user("student@example.test", zones["block-b"])
    alert_user("responder@example.test", None, role="responder")
    confidential, _ = create_report(
        student, {"category": "confidential", "zoneId": "block-b"}, None
    )
    low, _ = create_report(student, {"category": "security", "zoneId": "block-b"}, None)
    assert not Alert.objects.filter(incident=confidential).exists()
    low_alert = Alert.objects.get(incident=low)
    assert set(low_alert.receipts.values_list("user__role", flat=True)) == {"responder"}


@pytest.mark.django_db
@pytest.mark.api
def test_route_category_override_replaces_the_default_zone_audience():
    zones, _ = alert_campus()
    source = alert_user("source@example.test", zones["block-b"])
    hostel = alert_user("hostel@example.test", zones["hostel"])
    override = ZoneRoutingOverride.objects.create(category="fire", zone=zones["block-b"])
    override.affected_zones.add(zones["hostel"])
    incident, _ = create_report(source, {"category": "fire", "zoneId": "block-b"}, None)
    alert = Alert.objects.get(incident=incident)
    assert alert.audience_zone_slugs == ["hostel"]
    assert alert.affected_zones == ["Hostel"]
    assert set(alert.receipts.values_list("user_id", flat=True)) == {hostel.pk}


@pytest.mark.django_db
@pytest.mark.api
@pytest.mark.contract
def test_alert_list_detail_read_receipt_and_dashboard_contract():
    zones, _ = alert_campus()
    student = alert_user("student@example.test", zones["block-b"])
    incident, _ = create_report(student, {"category": "fire", "zoneId": "block-b"}, None)
    alert = Alert.objects.get(incident=incident)
    client = APIClient()
    client.force_authenticate(student)
    listed = client.get("/api/v1/alerts/?category=fire")
    assert listed.status_code == 200
    item = listed.json()[0]
    assert item["id"] == alert.pk
    assert item["unread"] is True
    assert item["badgeLabel"] == "Fire · Block B"
    assert item["affectedZones"] == ["Block B", "Block A (Adjacent)", "Library (Adjacent)"]
    assert client.get(f"/api/v1/alerts/{alert.pk}/").status_code == 200
    assert client.get("/api/v1/alerts/unread-count/").json() == {"unreadCount": 1}
    assert client.post(f"/api/v1/alerts/{alert.pk}/read/").json()["read"] is True
    assert AlertReceipt.objects.get(alert=alert, user=student).read_at is not None
    assert client.get("/api/v1/alerts/unread-count/").json() == {"unreadCount": 0}
    dashboard = client.get("/api/v1/dashboard/summary/")
    assert dashboard.status_code == 200
    assert dashboard.json()["alertZoneId"] == "block-b"
    assert dashboard.json()["activeReportsCount"] == 1
