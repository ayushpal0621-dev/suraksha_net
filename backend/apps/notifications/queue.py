"""Database and SQS queue adapters for the PostgreSQL-backed outbox."""

from django.conf import settings

from apps.awsx.clients import client as aws_client


def enqueue(job_id: str) -> None:
    if settings.QUEUE_BACKEND == "db":
        return
    if settings.QUEUE_BACKEND != "sqs":
        raise ValueError("QUEUE_BACKEND must be db or sqs.")
    if not settings.SQS_QUEUE_URL:
        raise ValueError("SQS_QUEUE_URL is required for the SQS queue backend.")
    client = aws_client("sqs")
    # Only the opaque job id enters the queue; no phone, message, or incident content.
    client.send_message(QueueUrl=settings.SQS_QUEUE_URL, MessageBody=str(job_id))


def enqueue_on_commit(job_id: str) -> None:
    from django.db import transaction

    transaction.on_commit(lambda: enqueue(job_id))


def process_sqs_batch() -> int:
    if not settings.SQS_QUEUE_URL:
        raise ValueError("SQS_QUEUE_URL is required for the SQS queue backend.")
    client = aws_client("sqs", read_timeout=25)
    response = client.receive_message(
        QueueUrl=settings.SQS_QUEUE_URL,
        MaxNumberOfMessages=10,
        WaitTimeSeconds=settings.SQS_LONG_POLL_SECONDS,
        VisibilityTimeout=settings.SQS_VISIBILITY_TIMEOUT,
    )
    from apps.notifications.services import process_job

    processed = 0
    for message in response.get("Messages", []):
        # Invalid messages are deliberately left for SQS redrive to the configured DLQ.
        job_id = message["Body"]
        from uuid import UUID

        UUID(job_id)
        process_job(job_id)
        client.delete_message(
            QueueUrl=settings.SQS_QUEUE_URL, ReceiptHandle=message["ReceiptHandle"]
        )
        processed += 1
    return processed
