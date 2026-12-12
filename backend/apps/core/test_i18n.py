import pytest
from django.test import RequestFactory

from apps.core.i18n import request_language, safety_message, translate_error


@pytest.mark.unit
def test_accept_language_selects_hindi_core_copy_and_english_fallback():
    factory = RequestFactory()
    hindi = factory.get("/api/v1/ping/", HTTP_ACCEPT_LANGUAGE="hi")
    english = factory.get("/api/v1/ping/", HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9")
    assert request_language(hindi) == "hi"
    assert "चेतावनी" in safety_message("fire", "ब्लॉक बी", request=hindi)
    assert safety_message("fire", "Block B", request=english).startswith("Safety alert")
    assert (
        translate_error("The request could not be processed.", hindi)
        != "The request could not be processed."
    )
