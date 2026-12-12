import pytest
from django.core.management import call_command

from apps.accounts.models import ResponderRoster, User
from apps.incidents.models import Incident


@pytest.mark.django_db
def test_seed_demo_is_idempotent_and_creates_simulated_roster(settings):
    settings.DEMO_MODE = True
    call_command("seed_demo")
    call_command("seed_demo")
    assert User.objects.filter(email__endswith="@suraksha.demo").count() == 6
    assert ResponderRoster.objects.filter(is_active=True).count() == 2
    assert (
        Incident.objects.filter(is_simulated=True, reporter__email="student@suraksha.demo").count()
        == 3
    )
    assert Incident.objects.get(ref="INC-2026-0419").status == "in_progress"
    assert not User.objects.filter(email__endswith="@suraksha.demo", sms_opt_in=True).exists()
