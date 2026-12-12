"""Load explicitly simulated demo accounts and responder roster."""

import hashlib
from datetime import datetime
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.management import BaseCommand, call_command
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import ResponderRoster, User
from apps.alerts.models import Alert, AlertReceipt
from apps.campus.models import Zone
from apps.incidents.models import Acknowledgement, Incident, IncidentCounter, IncidentEvent

IST = ZoneInfo("Asia/Kolkata")
DEMO_INCIDENTS = [
    (
        "INC-2026-0419",
        "Electrical Smoke — Chemistry Wing",
        "fire",
        "critical",
        "block-b",
        "Floor 2, Lab 204",
        "in_progress",
        "2026-12-11 02:04",
        "02:05",
        [
            (
                "reported",
                "reported",
                "Report received and assigned reference INC-2026-0419.",
                "02:04",
            ),
            (
                "alerting",
                "alerting",
                "Routed to Block B and adjacent zones (Block A, Library).",
                "02:04",
            ),
            ("acknowledged", "acknowledged", "First responder acknowledgement recorded.", "02:05"),
            (
                "in_progress",
                "in_progress",
                "Security Responder accepted assignment and is en route to Block B.",
                "02:06",
            ),
        ],
    ),
    (
        "INC-2026-0408",
        "Sprained Ankle near Hostel Gate",
        "medical",
        "medium",
        "hostel",
        "South Pedestrian Gate",
        "in_progress",
        "2026-12-10 18:22",
        "18:23",
        [
            (
                "reported",
                "reported",
                "Report received and assigned reference INC-2026-0408.",
                "18:22",
            ),
            (
                "acknowledged",
                "acknowledged",
                "Medical clinic duty desk acknowledged the request.",
                "18:23",
            ),
            (
                "in_progress",
                "in_progress",
                "Campus Medical Clinic nurse dispatched with first-aid kit and wheelchair.",
                "18:25",
            ),
        ],
    ),
    (
        "INC-2026-0391",
        "Unattended Bag at Library Entrance",
        "security",
        "high",
        "library",
        "Main Turnstile Lobby",
        "resolved",
        "2026-12-08 14:10",
        "14:11",
        [
            (
                "reported",
                "reported",
                "Report received and assigned reference INC-2026-0391.",
                "14:10",
            ),
            (
                "acknowledged",
                "acknowledged",
                "Library security responder accepted incident.",
                "14:11",
            ),
            (
                "in_progress",
                "in_progress",
                "Security patrol inspecting lobby perimeter and verifying ID.",
                "14:14",
            ),
            (
                "resolved",
                "resolved",
                "Owner verified at security desk; area cleared and normal entry resumed.",
                "14:32",
            ),
        ],
    ),
]


DEMO_ACCOUNTS = [
    ("student@suraksha.demo", "Aarav Sharma", "student", "block-b", "", False),
    ("faculty@suraksha.demo", "Dr. Priya Nair", "faculty", "block-a", "", False),
    ("responder@suraksha.demo", "Insp. Vikram Rao", "responder", None, "All Zones", False),
    ("admin@suraksha.demo", "Meera Kulkarni", "admin", None, "Safety Office", True),
    ("hostel.student@suraksha.demo", "Hostel Demo Student", "student", "hostel", "", False),
    ("responder2@suraksha.demo", "Backup Demo Responder", "responder", None, "All Zones", False),
]


class Command(BaseCommand):
    help = "Create simulated demo users and roster; no real emergency is triggered."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEMO_MODE:
            raise ValueError("seed_demo is available only when DEMO_MODE=true")
        call_command("seed_campus", stdout=self.stdout)
        zones = {zone.slug: zone for zone in Zone.objects.all()}
        users = {}
        for index, (email, name, role, zone_slug, zone_label, authority) in enumerate(
            DEMO_ACCOUNTS
        ):
            user, _ = User.objects.update_or_create(
                email=email,
                defaults={
                    "name": name,
                    "role": role,
                    "home_zone": zones.get(zone_slug),
                    "zone_label": zone_label,
                    "is_active": True,
                    "is_approved": True,
                    "is_confidential_authority": authority,
                    "phone_e164": f"+9198000000{index + 1:02d}",
                    "sms_opt_in": False,
                },
            )
            user.set_password(settings.DEMO_PASSWORD)
            user.save(
                update_fields=[
                    "password",
                    "name",
                    "role",
                    "home_zone",
                    "zone_label",
                    "is_active",
                    "is_approved",
                    "is_confidential_authority",
                    "phone_e164",
                    "sms_opt_in",
                    "updated_at",
                ]
            )
            users[email] = user
        primary = users["responder@suraksha.demo"]
        backup = users["responder2@suraksha.demo"]
        for user, tier in ((primary, "primary"), (backup, "backup")):
            ResponderRoster.objects.update_or_create(
                user=user,
                tier=tier,
                zone=None,
                defaults={
                    "categories": ["fire", "medical", "sos", "security", "confidential"],
                    "is_active": True,
                },
            )
        refs = [item[0] for item in DEMO_INCIDENTS]
        AlertReceipt.objects.filter(
            alert__id__in=["alt-fire-block-b", "alt-ann-fire-drill", "alt-clear-library"]
        ).delete()
        Alert.objects.filter(
            id__in=["alt-fire-block-b", "alt-ann-fire-drill", "alt-clear-library"]
        ).delete()
        Incident.objects.filter(ref__in=refs).delete()
        student = users["student@suraksha.demo"]
        for (
            ref,
            title,
            category,
            severity,
            zone_slug,
            location,
            status,
            submitted_text,
            ack_text,
            timeline,
        ) in DEMO_INCIDENTS:
            submitted = datetime.strptime(submitted_text, "%Y-%m-%d %H:%M").replace(tzinfo=IST)
            incident = Incident.objects.create(
                ref=ref,
                reporter=student,
                category=category,
                severity=severity,
                zone=zones[zone_slug],
                location_detail=location,
                description="Simulated demonstration report.",
                title=title,
                status=status,
                payload_fingerprint=hashlib.sha256(ref.encode()).hexdigest(),
                submitted_at=submitted,
                is_simulated=True,
                resolved_at=submitted.replace(hour=14, minute=32) if status == "resolved" else None,
            )
            labels = {
                "reported": "Reported",
                "alerting": "Alerting",
                "acknowledged": "Acknowledged",
                "in_progress": "Response In Progress",
                "resolved": "Resolved",
            }
            for sequence, (kind, status_after, description, clock) in enumerate(timeline, start=1):
                hour, minute = map(int, clock.split(":"))
                IncidentEvent.objects.create(
                    incident=incident,
                    sequence=sequence,
                    kind=kind,
                    visibility="public",
                    status_after=status_after,
                    label=labels[status_after],
                    description=description,
                    actor=primary
                    if status_after in {"acknowledged", "in_progress", "resolved"}
                    else None,
                    actor_role="responder"
                    if status_after in {"acknowledged", "in_progress", "resolved"}
                    else "student",
                    created_at=submitted.replace(hour=hour, minute=minute),
                )
            ack_hour, ack_minute = map(int, ack_text.split(":"))
            Acknowledgement.objects.create(
                incident=incident,
                actor=primary,
                acknowledged_at=submitted.replace(hour=ack_hour, minute=ack_minute),
                source="explicit",
            )
        IncidentCounter.objects.update_or_create(year=2026, defaults={"last_seq": 419})
        alerts = [
            Alert(
                id="alt-fire-block-b",
                category="fire",
                incident=Incident.objects.get(ref="INC-2026-0419"),
                zone=zones["block-b"],
                title="Evacuate Block B Lab 2 Corridor",
                dashboard_title="Electrical Smoke — Chemistry Wing",
                summary="Electrical smoke reported. Use Stairwell East toward Block A lawn.",
                dashboard_summary="Status: Response In Progress · Avoid Lab 2 corridor.",
                full_body=(
                    "Electrical smoke has been reported in Block B, Floor 2. "
                    "Security responders and the Campus Fire Safety Officer are on site."
                ),
                badge_label="Fire · Block B",
                detail_badge_label="Fire Advisory",
                status_badge="Active",
                instructions=[
                    "Exit Block B Floor 2 calmly via Stairwell East.",
                    "Do not use elevators while fire alarm is active.",
                    "Assemble at the Block A North Lawn until All Clear is issued.",
                ],
                audience_zone_slugs=["block-b", "block-a", "library"],
                affected_zones=["Block B", "Block A (Adjacent)", "Library (Adjacent)"],
                created_by=users["admin@suraksha.demo"],
                created_at=datetime(2026, 12, 11, 2, 4, tzinfo=IST),
                is_simulated=True,
            ),
            Alert(
                id="alt-ann-fire-drill",
                category="announcement",
                zone=zones["block-a"],
                audience_all=True,
                title="Block A Scheduled Fire Drill at 16:00",
                dashboard_title="Block A Scheduled Fire Drill at 16:00",
                summary="Campus-wide advisory from Campus Safety Office.",
                dashboard_summary="Campus-wide advisory · No action required unless in Block A.",
                full_body=(
                    "A routine evacuation and alarm verification drill will be conducted "
                    "in Block A (Main Academic) at 16:00 today. Expected duration is 20 minutes."
                ),
                badge_label="Announcement",
                detail_badge_label="Campus Announcement",
                status_badge="Advisory",
                instructions=[
                    "Occupants in Block A should follow floor marshal directions during the bell.",
                    "Classes in Block B, Library, and other zones will continue uninterrupted.",
                    "If a real emergency occurs during the drill, submit a report immediately.",
                ],
                affected_zones=["Block A", "All Zones (Advisory)"],
                created_by=users["admin@suraksha.demo"],
                created_at=datetime(2026, 12, 10, 11, 30, tzinfo=IST),
                is_simulated=True,
            ),
            Alert(
                id="alt-clear-library",
                category="resolved",
                incident=Incident.objects.get(ref="INC-2026-0391"),
                zone=zones["library"],
                title="Library Entrance Cleared",
                summary="Security inspection completed; normal access resumed.",
                full_body=(
                    "Campus Security has completed inspection of the unattended bag reported "
                    "near the Central Reading Hall turnstiles. No hazard was found and "
                    "normal access has resumed."
                ),
                badge_label="All Clear · Library",
                detail_badge_label="All Clear Notice",
                status_badge="Resolved",
                instructions=[
                    "Main reading hall turnstiles are now fully open.",
                    "Keep personal belongings attended in shared campus spaces.",
                ],
                audience_zone_slugs=["library"],
                affected_zones=["Library"],
                show_on_dashboard=False,
                created_by=users["admin@suraksha.demo"],
                created_at=datetime(2026, 12, 8, 14, 32, tzinfo=IST),
                is_simulated=True,
            ),
        ]
        Alert.objects.bulk_create(alerts)
        for alert in alerts:
            if alert.audience_all:
                recipients = User.objects.filter(is_active=True, is_approved=True)
            else:
                recipients = User.objects.filter(
                    home_zone__slug__in=alert.audience_zone_slugs, is_active=True, is_approved=True
                ) | User.objects.filter(
                    role__in=["responder", "admin"], is_active=True, is_approved=True
                )
            AlertReceipt.objects.bulk_create(
                [
                    AlertReceipt(
                        alert=alert,
                        user=user,
                        read_at=timezone.now()
                        if alert.id == "alt-clear-library" and user == student
                        else None,
                    )
                    for user in recipients.distinct()
                ],
                ignore_conflicts=True,
            )
        self.stdout.write(
            self.style.SUCCESS(
                "Loaded 6 simulated demo accounts, responder roster, "
                "and 3 report records; "
                "no real emergency is triggered."
            )
        )
