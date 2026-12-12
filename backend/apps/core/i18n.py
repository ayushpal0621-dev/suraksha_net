"""Small English/Hindi string selection for API error and safety copy."""

from django.utils.translation import get_language_from_request

ERROR_COPY = {
    "en": {
        "The request could not be processed.": "The request could not be processed.",
        "Authentication credentials were not provided.": (
            "Authentication credentials were not provided."
        ),
        "You do not have permission to perform this action.": (
            "You do not have permission to perform this action."
        ),
    },
    "hi": {
        "The request could not be processed.": "अनुरोध पूरा नहीं किया जा सका।",
        "Authentication credentials were not provided.": "प्रमाणीकरण विवरण उपलब्ध नहीं हैं।",
        "You do not have permission to perform this action.": "आपको यह कार्रवाई करने की अनुमति नहीं है।",
    },
}

SAFETY_COPY = {
    "en": {"fire": "Safety alert for {zone}. Open the app for details."},
    "hi": {"fire": "{zone} के लिए सुरक्षा चेतावनी। विवरण के लिए ऐप खोलें।"},
}


def request_language(request) -> str:
    return "hi" if get_language_from_request(request, check_path=False) == "hi" else "en"


def translate_error(message: str, request) -> str:
    language = request_language(request)
    return ERROR_COPY[language].get(message, message)


def safety_message(category: str, zone: str, request=None, language: str | None = None) -> str:
    selected = language or (request_language(request) if request is not None else "en")
    template = SAFETY_COPY.get(selected, SAFETY_COPY["en"]).get(category)
    if not template:
        return "Open the app for details." if selected == "en" else "विवरण के लिए ऐप खोलें।"
    return template.format(zone=zone)
