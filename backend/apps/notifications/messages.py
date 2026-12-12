"""Privacy-safe SMS templates and GSM-7 validation."""

GSM_BASIC = set(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞ\x1bÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
GSM_EXTENDED = set("^{}\\[~]|€\f")


def is_gsm7(text: str) -> bool:
    return all(char in GSM_BASIC or char in GSM_EXTENDED for char in text)


def sms_alert_body(alert) -> str:
    ref = alert.incident.ref if alert.incident_id else "campus advisory"
    text = (
        f"SURAKSHA NET: Safety alert for {alert.zone.short_name}. "
        f"Open the app for details. Ref {ref}."
    )
    if len(text) > 160 or not is_gsm7(text):
        raise ValueError("SMS template must be GSM-7 and at most 160 characters.")
    return text


def sms_escalation_body(incident) -> str:
    text = (
        f"SURAKSHA NET: Unacknowledged {incident.get_severity_display()} incident "
        f"{incident.ref} in {incident.zone.short_name}. Please open the app and acknowledge."
    )
    if len(text) > 160 or not is_gsm7(text):
        raise ValueError("SMS template must be GSM-7 and at most 160 characters.")
    return text


def sms_confidential_body() -> str:
    return "SURAKSHA NET: A new item needs your review. Open the app."
