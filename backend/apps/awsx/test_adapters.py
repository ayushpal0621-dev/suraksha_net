import logging
from unittest.mock import Mock

import pytest
from django.test import override_settings

from apps.awsx import metrics, secrets


@pytest.mark.unit
def test_metric_adapter_logs_by_default_and_rejects_unknown(caplog):
    caplog.set_level(logging.INFO, logger="suraksha.metrics")
    with override_settings(METRICS_BACKEND="log"):
        metrics.emit_metric("IncidentsCreated", 2)
    assert any(getattr(record, "metric", None) == "IncidentsCreated" for record in caplog.records)
    with pytest.raises(ValueError):
        metrics.emit_metric("PersonalDataCount")


@pytest.mark.unit
def test_metric_adapter_sends_registered_metric_to_cloudwatch(monkeypatch):
    cloudwatch = Mock()
    monkeypatch.setattr(metrics, "client", lambda service: cloudwatch)
    with override_settings(METRICS_BACKEND="cloudwatch"):
        metrics.emit_metric("QueueLagSeconds", 3.5, "Seconds")
    cloudwatch.put_metric_data.assert_called_once_with(
        Namespace="SurakshaNet",
        MetricData=[{"MetricName": "QueueLagSeconds", "Value": 3.5, "Unit": "Seconds"}],
    )


@pytest.mark.unit
def test_secret_adapter_caches_secrets_manager_secret_and_uses_env(monkeypatch):
    secrets.clear_secret_cache()
    manager = Mock()
    manager.get_secret_value.return_value = {"SecretString": "service-secret"}
    monkeypatch.setattr(secrets, "client", lambda service: manager)
    with override_settings(SECRETS_BACKEND="secretsmanager", SECRET_IDS={"API_KEY": "secret/path"}):
        assert secrets.get_secret("API_KEY") == "service-secret"
        assert secrets.get_secret("API_KEY") == "service-secret"
    assert manager.get_secret_value.call_count == 1
    secrets.clear_secret_cache()
    with override_settings(SECRETS_BACKEND="env", API_KEY="local-secret"):
        assert secrets.get_secret("API_KEY") == "local-secret"
