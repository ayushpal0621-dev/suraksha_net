"""EVID contract and security coverage for private incident evidence."""

import base64
import io

import boto3
import pytest
from moto import mock_aws
from PIL import Image
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.campus.models import CategoryPolicy, Zone
from apps.incidents.evidence import MAX_IMAGE_BYTES, process_data_url, validate_image
from apps.incidents.models import Incident
from apps.incidents.services import create_report


def png_bytes(size=(12, 10), metadata=None):
    output = io.BytesIO()
    image = Image.new("RGB", size, color=(40, 120, 180))
    image.save(output, format="PNG", pnginfo=metadata)
    return output.getvalue()


def setup_records():
    zone = Zone.objects.create(slug="block-b", short_name="Block B", full_name="Block B")
    CategoryPolicy.objects.create(
        category="fire",
        severity="critical",
        default_title="Fire",
        summary_template="Fire at {zone}",
        body_template="Fire at {zone}",
        instructions=[],
        notify_roles=["responder"],
    )
    student = User.objects.create_user(
        email="evidence.student@example.test",
        password="LongEnough!123",  # noqa: S106 - isolated test fixture account
        name="Evidence Student",
        role="student",
        home_zone=zone,
        is_approved=True,
    )
    return zone, student


@pytest.mark.unit
def test_evid_image_validation_strips_exif_and_enforces_type_and_size():
    image = Image.new("RGB", (12, 10), color=(1, 2, 3))
    output = io.BytesIO()
    exif = Image.Exif()
    exif[37510] = b"gps-private-metadata"
    image.save(output, format="JPEG", exif=exif)
    photo = process_data_url(
        "data:image/jpeg;base64," + base64.b64encode(output.getvalue()).decode(),
        "../private/photo.jpg",
    )
    with Image.open(io.BytesIO(photo.content)) as cleaned:
        assert 37510 not in cleaned.getexif()
    assert photo.original_name == "photo.jpg"
    assert len(photo.sha256) == 64
    assert len(validate_image(png_bytes(), "image/png").content) > 0
    with pytest.raises(ValidationError):
        validate_image(b"not an image", "image/png")
    with pytest.raises(ValidationError):
        validate_image(b"x" * (MAX_IMAGE_BYTES + 1), "image/png")
    exact_boundary = png_bytes() + b"\0" * (MAX_IMAGE_BYTES - len(png_bytes()))
    assert len(exact_boundary) == MAX_IMAGE_BYTES
    assert validate_image(exact_boundary, "image/png").content
    oversized_pixels = io.BytesIO()
    Image.new("RGB", (5001, 5000), color=(0, 0, 0)).save(oversized_pixels, format="PNG")
    with pytest.raises(ValidationError):
        validate_image(oversized_pixels.getvalue(), "image/png")


@pytest.mark.django_db
@pytest.mark.api
@pytest.mark.contract
def test_evid_inline_upload_stores_private_local_object_and_returns_authorized_url(
    tmp_path, settings
):
    zone, student = setup_records()
    settings.MEDIA_ROOT = tmp_path
    client = APIClient()
    client.force_authenticate(student)
    data_url = "data:image/png;base64," + base64.b64encode(png_bytes()).decode()
    response = client.post(
        "/api/v1/reports/",
        {
            "category": "fire",
            "zoneId": zone.slug,
            "photoDataUrl": data_url,
            "photoName": "campus.png",
        },
        format="json",
    )
    assert response.status_code == 201
    incident = Incident.objects.get(ref=response.json()["id"])
    assert incident.evidence_status == Incident.EvidenceStatus.VALIDATED
    assert incident.evidence_sha256
    stored = (tmp_path / incident.evidence_key).read_bytes()
    assert stored
    assert response.json()["photoUrl"].endswith("/evidence/local/?uid=1") is False
    assert "photoDataUrl" in response.json()
    outsider = User.objects.create_user(
        email="outsider@example.test",
        password="LongEnough!123",  # noqa: S106 - isolated test fixture account
        name="Outsider",
        is_approved=True,
    )
    client.force_authenticate(outsider)
    denied = client.get(f"/api/v1/reports/{incident.ref}/evidence/")
    assert denied.status_code == 404


@pytest.mark.django_db
@pytest.mark.api
def test_evid_local_presign_upload_confirm_and_short_lived_get(tmp_path, settings):
    zone, student = setup_records()
    settings.MEDIA_ROOT = tmp_path
    incident, _ = create_report(
        student,
        {"category": "fire", "zoneId": zone.slug},
        None,
    )
    client = APIClient()
    client.force_authenticate(student)
    presign = client.post(
        f"/api/v1/reports/{incident.ref}/evidence/presign/",
        {"contentType": "image/png", "size": len(png_bytes()), "photoName": "proof.png"},
        format="json",
    )
    assert presign.status_code == 200
    from django.core.files.uploadedfile import SimpleUploadedFile

    upload = client.post(
        presign.json()["uploadUrl"].replace("http://testserver", ""),
        {
            "token": presign.json()["fields"]["token"],
            "file": SimpleUploadedFile("proof.png", png_bytes(), "image/png"),
        },
        format="multipart",
    )
    assert upload.status_code == 201
    confirm = client.post(
        f"/api/v1/reports/{incident.ref}/evidence/confirm/",
        {
            "key": upload.json()["key"],
            "contentType": "image/png",
            "size": len(png_bytes()),
            "photoName": "proof.png",
        },
        format="json",
    )
    assert confirm.status_code == 200
    get_url = client.get(f"/api/v1/reports/{incident.ref}/evidence/")
    assert get_url.status_code == 200
    file_response = client.get(get_url.json()["url"].replace("http://testserver", ""))
    assert file_response.status_code == 200
    assert file_response["Cache-Control"] == "private, no-store"


@pytest.mark.django_db
@pytest.mark.integration
@mock_aws
def test_evid_s3_inline_storage_uses_kms_metadata_and_presigned_read(settings):
    zone, student = setup_records()
    settings.STORAGE_BACKEND = "s3"
    settings.S3_EVIDENCE_BUCKET = "suraksha-evidence-test"
    settings.S3_EVIDENCE_KMS_KEY_ID = "alias/test-evidence"
    settings.AWS_ENDPOINT_URL = ""
    s3 = boto3.client("s3", region_name=settings.AWS_REGION)
    s3.create_bucket(
        Bucket=settings.S3_EVIDENCE_BUCKET,
        CreateBucketConfiguration={"LocationConstraint": settings.AWS_REGION},
    )
    client = APIClient()
    client.force_authenticate(student)
    data_url = "data:image/png;base64," + base64.b64encode(png_bytes()).decode()
    response = client.post(
        "/api/v1/reports/",
        {"category": "fire", "zoneId": zone.slug, "photoDataUrl": data_url},
        format="json",
    )
    assert response.status_code == 201
    incident = Incident.objects.get(ref=response.json()["id"])
    stored = s3.head_object(Bucket=settings.S3_EVIDENCE_BUCKET, Key=incident.evidence_key)
    assert stored["ServerSideEncryption"] == "aws:kms"
    assert stored["Metadata"]["sha256"] == incident.evidence_sha256
    assert stored["Metadata"]["validated"] == "true"
    assert response.json()["photoUrl"].startswith("https://")
    presigned = client.post(
        f"/api/v1/reports/{incident.ref}/evidence/presign/",
        {"contentType": "image/png", "size": len(png_bytes())},
        format="json",
    )
    assert presigned.status_code == 200
    assert presigned.json()["fields"]["Content-Type"] == "image/png"
    assert presigned.json()["fields"]["key"].startswith(
        f"evidence/{incident.submitted_at.year}/{incident.id}/"
    )
