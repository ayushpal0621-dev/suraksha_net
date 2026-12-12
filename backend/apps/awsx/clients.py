"""Configured boto3 client factory; relies exclusively on the AWS credential chain."""

import boto3
from botocore.config import Config
from django.conf import settings


def client(service: str, read_timeout: int = 5):
    return boto3.client(
        service,
        region_name=settings.AWS_REGION,
        endpoint_url=getattr(settings, "AWS_ENDPOINT_URL", "") or None,
        config=Config(
            retries={"mode": "standard", "max_attempts": 5},
            connect_timeout=3,
            read_timeout=read_timeout,
        ),
    )
