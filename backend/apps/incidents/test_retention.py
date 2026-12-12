import pytest
from django.core.management import call_command

from apps.notifications.models import NotificationSetting


@pytest.mark.django_db
def test_purge_is_disabled_without_explicit_retention_setting(capsys):
    call_command("purge_expired_data")
    assert "Retention is disabled" in capsys.readouterr().out


@pytest.mark.django_db
def test_purge_rejects_invalid_retention_days():
    NotificationSetting.objects.create(key="retention_days", value=0)
    with pytest.raises(ValueError, match="positive integer"):
        call_command("purge_expired_data")
