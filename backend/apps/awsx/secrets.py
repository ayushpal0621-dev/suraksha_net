"""Environment and Secrets Manager runtime secret resolution."""

from functools import lru_cache

from django.conf import settings

from apps.awsx.clients import client


@lru_cache(maxsize=64)
def _secret(secret_id: str) -> str:
    response = client("secretsmanager").get_secret_value(SecretId=secret_id)
    return response.get("SecretString", "")


def get_secret(name: str, default: str = "") -> str:
    if settings.SECRETS_BACKEND == "env":
        return str(getattr(settings, name, default))
    mapping = getattr(settings, "SECRET_IDS", {})
    secret_id = mapping.get(name)
    if not secret_id:
        raise RuntimeError(f"No Secrets Manager identifier configured for {name}.")
    return _secret(secret_id)


def clear_secret_cache() -> None:
    _secret.cache_clear()
