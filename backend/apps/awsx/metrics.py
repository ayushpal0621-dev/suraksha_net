"""Log-first metrics with optional CloudWatch emission."""

import logging

from django.conf import settings

from apps.awsx.clients import client

logger = logging.getLogger("suraksha.metrics")


def emit_metric(name: str, value: float = 1, unit: str = "Count") -> None:
    allowed = {
        "IncidentsCreated",
        "NotificationFailed",
        "NotificationUnknown",
        "UnacknowledgedCritical",
        "EscalationsFired",
        "QueueLagSeconds",
        "AuditMirrorFailures",
        "WorkerHeartbeat",
    }
    if name not in allowed:
        raise ValueError("Unregistered SurakshaNet metric.")
    logger.info("metric", extra={"metric": name, "value": value, "unit": unit})
    if settings.METRICS_BACKEND == "cloudwatch":
        try:
            client("cloudwatch").put_metric_data(
                Namespace="SurakshaNet",
                MetricData=[{"MetricName": name, "Value": value, "Unit": unit}],
            )
        except Exception:
            logger.exception("cloudwatch_metric_failed", extra={"metric": name})
