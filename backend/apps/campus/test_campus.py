"""Campus API contract, adjacency, visibility, and audit tests."""

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.campus.models import EmergencyContact, Zone, ZoneAdjacency
from apps.campus.services import routing_note, set_adjacency


@pytest.mark.unit
@pytest.mark.django_db
def test_adjacency_is_symmetric_and_rejects_self_links():
    block_a = Zone.objects.create(slug="block-a", short_name="Block A", full_name="Block A Main")
    block_b = Zone.objects.create(slug="block-b", short_name="Block B", full_name="Block B Labs")
    set_adjacency(block_b, [block_a])
    assert ZoneAdjacency.objects.filter(zone=block_a, adjacent_zone=block_b).exists()
    assert ZoneAdjacency.objects.filter(zone=block_b, adjacent_zone=block_a).exists()
    with pytest.raises(ValueError, match="cannot be adjacent to itself"):
        set_adjacency(block_a, [block_a])


@pytest.mark.unit
@pytest.mark.django_db
def test_routing_note_uses_display_order_and_frontend_join_style():
    block_b = Zone.objects.create(
        slug="block-b", short_name="Block B", full_name="Block B Labs", display_order=2
    )
    library = Zone.objects.create(
        slug="library", short_name="Library", full_name="Library Hall", display_order=3
    )
    block_a = Zone.objects.create(
        slug="block-a", short_name="Block A", full_name="Block A Main", display_order=1
    )
    set_adjacency(block_b, [library, block_a])
    assert routing_note(block_b) == "Routes to Block B and adjacent Block A & Library responders."


@pytest.mark.django_db
@pytest.mark.api
def test_public_contacts_only_include_verified_active_entries_and_exact_shape():
    EmergencyContact.objects.create(
        slug="cnt-1",
        name="Campus Security Control",
        department="Security Department",
        phone_e164="+911126590100",
        phone_display="+91 11 2659 0100",
        verified=True,
        is_active=True,
    )
    EmergencyContact.objects.create(
        slug="cnt-2",
        name="Unverified desk",
        department="Security Department",
        phone_e164="+911126590101",
        phone_display="+91 11 2659 0101",
        verified=False,
    )
    client = APIClient()
    client.force_authenticate(
        User.objects.create_user(email="viewer@test.example", name="Viewer", is_approved=True)
    )
    response = client.get("/api/v1/contacts/")
    assert response.status_code == 200
    assert response["X-Total-Count"] == "1"
    assert response.json() == [
        {
            "id": "cnt-1",
            "name": "Campus Security Control",
            "department": "Security Department",
            "phoneDisplay": "+91 11 2659 0100",
            "phoneHref": "tel:+911126590100",
            "verified": True,
        }
    ]


@pytest.mark.django_db
@pytest.mark.api
def test_admin_only_zone_creation_is_audited():
    client = APIClient()
    student = User.objects.create_user(
        email="student@test.example", name="Student", is_approved=True
    )
    client.force_authenticate(student)
    payload = {"id": "north-lawn", "shortName": "North Lawn", "fullName": "North Lawn Grounds"}
    denied = client.post("/api/v1/admin/zones/", payload, format="json")
    assert denied.status_code == 403
    admin = User.objects.create_user(
        email="admin@test.example", name="Admin", role="admin", is_approved=True
    )
    client.force_authenticate(admin)
    created = client.post("/api/v1/admin/zones/", payload, format="json")
    assert created.status_code == 201
    assert Zone.objects.get(slug="north-lawn").is_active
    audit = AuditLog.objects.get(object_id="north-lawn", action="created")
    assert audit.actor_id == admin.pk


@pytest.mark.django_db
@pytest.mark.api
def test_admin_adjacency_action_writes_symmetric_links_and_audit():
    user = User.objects.create_user(
        email="admin@test.example", name="Admin", role="admin", is_approved=True
    )
    block_a = Zone.objects.create(slug="block-a", short_name="Block A", full_name="Block A Main")
    block_b = Zone.objects.create(slug="block-b", short_name="Block B", full_name="Block B Labs")
    client = APIClient()
    client.force_authenticate(user)
    response = client.post(
        "/api/v1/admin/zones/block-b/adjacency/", {"adjacentIds": ["block-a"]}, format="json"
    )
    assert response.status_code == 200
    assert ZoneAdjacency.objects.filter(zone=block_a, adjacent_zone=block_b).exists()
    assert AuditLog.objects.filter(action="adjacency_updated").exists()


@pytest.mark.django_db
@pytest.mark.contract
def test_seed_campus_is_idempotent_and_zone_contract_matches_frontend():
    call_command("seed_campus", verbosity=0)
    call_command("seed_campus", verbosity=0)
    assert Zone.objects.count() == 6
    assert EmergencyContact.objects.count() == 8
    assert Zone.objects.count() == len(set(Zone.objects.values_list("slug", flat=True)))
    client = APIClient()
    client.force_authenticate(
        User.objects.create_user(email="viewer@test.example", name="Viewer", is_approved=True)
    )
    response = client.get("/api/v1/zones/")
    assert response.status_code == 200
    assert response["X-Total-Count"] == "6"
    block_b = next(zone for zone in response.json() if zone["id"] == "block-b")
    assert block_b["adjacentIds"] == ["block-a", "library"]
    assert block_b["routingNote"] == "Routes to Block B and adjacent Block A & Library responders."
    contacts = client.get("/api/v1/contacts/")
    assert contacts.status_code == 200
    assert contacts["X-Total-Count"] == "8"
