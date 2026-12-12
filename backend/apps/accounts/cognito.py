"""Amazon Cognito password, refresh, sign-out, and JWT verification adapter."""

from __future__ import annotations

import threading
import time
from typing import Any

import boto3
import jwt
import requests
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.response import Response

from apps.accounts.models import User
from apps.accounts.serializers import demo_user_payload

_JWKS_TTL_SECONDS = 3600
_jwks_lock = threading.Lock()
_jwks_cache: dict[str, tuple[float, dict[str, Any]]] = {}


class CognitoAuthProvider:
    """Isolated Cognito integration selected by `AUTH_PROVIDER=cognito`."""

    @property
    def region(self) -> str:
        return settings.COGNITO_REGION

    @property
    def pool_id(self) -> str:
        return settings.COGNITO_USER_POOL_ID

    @property
    def client_id(self) -> str:
        return settings.COGNITO_CLIENT_ID

    @property
    def issuer(self) -> str:
        return f"https://cognito-idp.{self.region}.amazonaws.com/{self.pool_id}"

    def _client(self):
        if not self.pool_id or not self.client_id:
            raise AuthenticationFailed(
                "Cognito is not configured.", code="auth_provider_unavailable"
            )
        return boto3.client(
            "cognito-idp",
            region_name=self.region,
            config=Config(
                retries={"mode": "standard", "max_attempts": 5}, connect_timeout=3, read_timeout=5
            ),
        )

    def _fetch_jwks(self, force: bool = False) -> dict[str, Any]:
        url = f"{self.issuer}/.well-known/jwks.json"
        now = time.monotonic()
        with _jwks_lock:
            cached = _jwks_cache.get(url)
            if not force and cached and now - cached[0] < _JWKS_TTL_SECONDS:
                return cached[1]
        response = requests.get(url, timeout=(3, 5))
        response.raise_for_status()
        keys = response.json()
        if not isinstance(keys.get("keys"), list) or not keys["keys"]:
            raise AuthenticationFailed(
                "Cognito signing keys are unavailable.", code="invalid_token"
            )
        with _jwks_lock:
            _jwks_cache[url] = (now, keys)
        return keys

    def verify_access_token(self, encoded_token: str) -> dict[str, Any]:
        try:
            header = jwt.get_unverified_header(encoded_token)
            if header.get("alg") != "RS256" or not header.get("kid"):
                raise AuthenticationFailed("Invalid access token.", code="invalid_token")
            jwks = self._fetch_jwks()
            key_data = next(
                (item for item in jwks["keys"] if item.get("kid") == header["kid"]), None
            )
            if key_data is None:
                jwks = self._fetch_jwks(force=True)
                key_data = next(
                    (item for item in jwks["keys"] if item.get("kid") == header["kid"]), None
                )
            if key_data is None:
                raise AuthenticationFailed("Unknown Cognito signing key.", code="invalid_token")
            public_key = jwt.algorithms.RSAAlgorithm.from_jwk(key_data)
            claims = jwt.decode(
                encoded_token,
                public_key,
                algorithms=["RS256"],
                issuer=self.issuer,
                options={
                    "verify_aud": False,
                    "require": ["exp", "iss", "token_use", "sub", "client_id"],
                },
            )
            if claims["token_use"] != "access" or claims["client_id"] != self.client_id:  # noqa: S105
                raise AuthenticationFailed(
                    "Invalid Cognito token audience or use.", code="invalid_token"
                )
            return claims
        except AuthenticationFailed:
            raise
        except (jwt.PyJWTError, requests.RequestException, ValueError, KeyError) as exc:
            raise AuthenticationFailed(
                "Invalid Cognito access token.", code="invalid_token"
            ) from exc

    def _role_from_claims(self, claims: dict[str, Any]) -> tuple[str, bool]:
        groups = claims.get("cognito:groups", [])
        if not isinstance(groups, list):
            raise AuthenticationFailed("Cognito groups are invalid.", code="invalid_token")
        valid = {"student", "faculty", "responder", "admin"}
        roles = [group for group in groups if group in valid]
        if len(roles) != 1:
            raise AuthenticationFailed(
                "Cognito account has no unique application role.", code="invalid_role"
            )
        return roles[0], "confidential_authority" in groups

    def user_from_claims(self, claims: dict[str, Any]) -> User:
        email = str(claims.get("email", "")).strip().lower()
        subject = str(claims["sub"])
        role, confidential_authority = self._role_from_claims(claims)
        user = User.objects.filter(cognito_sub=subject).first()
        if user is None and email:
            user = User.objects.filter(email=email).first()
        if user is None and settings.COGNITO_AUTO_PROVISION:
            user = User.objects.create_user(
                email=email,
                password=None,
                name=str(claims.get("name") or email.partition("@")[0]),
                role=role,
                cognito_sub=subject,
                is_approved=True,
                is_confidential_authority=confidential_authority,
            )
        if user is None or not user.is_active or not user.is_approved:
            raise AuthenticationFailed("Account is not approved.", code="account_not_approved")
        user.cognito_sub = subject
        user.role = role
        user.is_confidential_authority = confidential_authority
        user.save(update_fields=["cognito_sub", "role", "is_confidential_authority", "updated_at"])
        return user

    def authenticate(self, encoded_token: str) -> tuple[User, dict[str, Any]]:
        claims = self.verify_access_token(encoded_token)
        user = self.user_from_claims(claims)
        return user, claims

    def login(self, email: str, password: str) -> Response:
        try:
            result = self._client().initiate_auth(
                AuthFlow="USER_PASSWORD_AUTH",
                ClientId=self.client_id,
                AuthParameters={"USERNAME": email, "PASSWORD": password},
            )
        except (BotoCoreError, ClientError) as exc:
            code = exc.response.get("Error", {}).get("Code", "") if hasattr(exc, "response") else ""
            if code == "PasswordResetRequiredException":
                return Response(
                    {
                        "error": {
                            "code": "password_change_required",
                            "message": "Password change is required.",
                            "details": {},
                        }
                    },
                    status=status.HTTP_409_CONFLICT,
                )
            return Response(
                {
                    "error": {
                        "code": "invalid_credentials",
                        "message": "Email or password is incorrect.",
                        "details": {},
                    }
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if result.get("ChallengeName") == "NEW_PASSWORD_REQUIRED":
            return Response(
                {
                    "error": {
                        "code": "password_change_required",
                        "message": "Password change is required.",
                        "details": {},
                    }
                },
                status=status.HTTP_409_CONFLICT,
            )
        auth_result = result.get("AuthenticationResult", {})
        access = auth_result.get("AccessToken")
        refresh = auth_result.get("RefreshToken")
        if not access or not refresh:
            return Response(
                {
                    "error": {
                        "code": "authentication_failed",
                        "message": "Authentication failed.",
                        "details": {},
                    }
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )
        user, _ = self.authenticate(access)
        return Response({"access": access, "refresh": refresh, "user": demo_user_payload(user)})

    def refresh(self, refresh_token: str) -> Response:
        try:
            result = self._client().initiate_auth(
                AuthFlow="REFRESH_TOKEN_AUTH",
                ClientId=self.client_id,
                AuthParameters={"REFRESH_TOKEN": refresh_token},
            )
        except (BotoCoreError, ClientError):
            return Response(
                {
                    "error": {
                        "code": "invalid_token",
                        "message": "Refresh token is invalid.",
                        "details": {},
                    }
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )
        auth_result = result.get("AuthenticationResult", {})
        payload = {"access": auth_result.get("AccessToken", "")}
        if auth_result.get("RefreshToken"):
            payload["refresh"] = auth_result["RefreshToken"]
        if not payload["access"]:
            return Response(
                {
                    "error": {
                        "code": "invalid_token",
                        "message": "Refresh token is invalid.",
                        "details": {},
                    }
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return Response(payload)

    def logout(self, access_token: str) -> None:
        if access_token:
            self._client().global_sign_out(AccessToken=access_token)


cognito_provider = CognitoAuthProvider()
