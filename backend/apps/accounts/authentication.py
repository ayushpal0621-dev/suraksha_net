"""Select local SimpleJWT or Cognito JWT authentication by configuration."""

from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from apps.accounts.cognito import cognito_provider


class ProviderJWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        if settings.AUTH_PROVIDER == "local":
            return JWTAuthentication().authenticate(request)
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if len(parts) != 2 or parts[0].lower() != b"bearer":
            raise AuthenticationFailed("Invalid authorization header.", code="invalid_token")
        try:
            token = parts[1].decode("ascii")
        except UnicodeDecodeError as exc:
            raise AuthenticationFailed("Invalid access token.", code="invalid_token") from exc
        user, claims = cognito_provider.authenticate(token)
        return user, token


class ProviderJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "apps.accounts.authentication.ProviderJWTAuthentication"
    name = "bearerAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
