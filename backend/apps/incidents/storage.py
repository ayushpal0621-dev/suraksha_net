"""Private local and S3 evidence storage adapters."""

import os
import uuid
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone

from apps.awsx.clients import client as aws_client

IST = ZoneInfo("Asia/Kolkata")


def evidence_object_key(incident, content_type: str) -> str:
    local_year = timezone.localtime(incident.submitted_at, IST).year
    extension = ".png" if content_type == "image/png" else ".jpg"
    return f"evidence/{local_year}/{incident.id}/{uuid.uuid4()}{extension}"


class LocalStorageBackend:
    def __init__(self):
        self.root = Path(settings.MEDIA_ROOT).resolve()
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if self.root not in path.parents:
            raise ValueError("Evidence key escaped the private storage directory.")
        return path

    def store(self, incident, photo) -> str:
        key = evidence_object_key(incident, photo.content_type)
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as destination:
            destination.write(photo.content)
        return key

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def open(self, key: str):
        return self._path(key).open("rb")

    def get_url(self, key: str, expires_in: int = 300) -> str:
        return ""


class S3StorageBackend:
    def __init__(self):
        self.client = aws_client("s3")
        self.bucket = settings.S3_EVIDENCE_BUCKET
        if not self.bucket:
            raise ValueError("S3 evidence bucket is not configured.")

    def store(self, incident, photo) -> str:
        key = evidence_object_key(incident, photo.content_type)
        params = {
            "Bucket": self.bucket,
            "Key": key,
            "Body": photo.content,
            "ContentType": photo.content_type,
            "Metadata": {"sha256": photo.sha256, "validated": "true"},
            "ServerSideEncryption": "aws:kms",
        }
        if settings.S3_EVIDENCE_KMS_KEY_ID:
            params["SSEKMSKeyId"] = settings.S3_EVIDENCE_KMS_KEY_ID
        self.client.put_object(**params)
        return key

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def open(self, key: str):
        return self.client.get_object(Bucket=self.bucket, Key=key)["Body"]

    def get_url(self, key: str, expires_in: int = 300) -> str:
        return self.client.generate_presigned_url(
            "get_object", Params={"Bucket": self.bucket, "Key": key}, ExpiresIn=min(expires_in, 300)
        )

    def presign_post(self, key: str, content_type: str, maximum_size: int | None = None):
        maximum_size = maximum_size or MAX_UPLOAD_BYTES
        return self.client.generate_presigned_post(
            Bucket=self.bucket,
            Key=key,
            Fields={"Content-Type": content_type},
            Conditions=[{"Content-Type": content_type}, ["content-length-range", 1, maximum_size]],
            ExpiresIn=300,
        )


MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def get_storage_backend() -> LocalStorageBackend | S3StorageBackend:
    if settings.STORAGE_BACKEND == "local":
        return LocalStorageBackend()
    if settings.STORAGE_BACKEND == "s3":
        return S3StorageBackend()
    raise ValueError("STORAGE_BACKEND must be local or s3.")
