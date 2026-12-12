"""Health and public metadata endpoint tests."""

import pytest
from django.test import Client


@pytest.mark.django_db
@pytest.mark.api
def test_health_and_meta_endpoints_have_request_ids():
    client = Client()
    health = client.get("/healthz")
    meta = client.get("/api/v1/meta/")
    ping = client.get("/api/v1/ping/")
    assert health.status_code == 200
    assert meta.status_code == 200
    assert ping.status_code == 204
    assert health["X-Request-ID"]
    assert meta["X-Request-ID"]
    assert "does not replace official emergency services" in meta.json()["prototypeNotice"]


@pytest.mark.django_db
@pytest.mark.api
def test_readiness_requires_postgresql():
    response = Client().get("/readyz")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"
