"""Cognito JWT verification and login adapter tests."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from django.test import override_settings
from rest_framework.test import APIRequestFactory

from apps.accounts.authentication import ProviderJWTAuthentication
from apps.accounts.cognito import CognitoAuthProvider
from apps.accounts.models import User


@pytest.fixture
def cognito_keys():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key(), as_dict=True)
    public_jwk.update({"kid": "unit-key", "use": "sig", "alg": "RS256"})
    return private, public_jwk


@pytest.mark.unit
@pytest.mark.django_db
@override_settings(
    AUTH_PROVIDER="cognito",
    COGNITO_REGION="ap-south-1",
    COGNITO_USER_POOL_ID="pool-test",
    COGNITO_CLIENT_ID="client-test",
)
def test_cognito_generated_rsa_token_verifies_and_links_approved_user(monkeypatch, cognito_keys):
    private, public_jwk = cognito_keys
    now = datetime.now(UTC)
    claims = {
        "iss": "https://cognito-idp.ap-south-1.amazonaws.com/pool-test",
        "sub": "subject-1",
        "email": "approved@campus.example",
        "token_use": "access",
        "client_id": "client-test",
        "cognito:groups": ["responder", "confidential_authority"],
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
    }
    token = jwt.encode(claims, private, algorithm="RS256", headers={"kid": "unit-key"})
    user = User.objects.create_user(
        email="approved@campus.example", name="Approved", role="responder", is_approved=True
    )
    provider = CognitoAuthProvider()
    monkeypatch.setattr(provider, "_fetch_jwks", lambda force=False: {"keys": [public_jwk]})
    authenticated_user, _ = provider.authenticate(token)
    assert authenticated_user.pk == user.pk
    assert authenticated_user.cognito_sub == "subject-1"


@pytest.mark.unit
@pytest.mark.django_db
@override_settings(
    AUTH_PROVIDER="cognito",
    COGNITO_REGION="ap-south-1",
    COGNITO_USER_POOL_ID="pool-test",
    COGNITO_CLIENT_ID="client-test",
)
def test_cognito_authentication_backend_uses_verified_identity(monkeypatch, cognito_keys):
    private, public_jwk = cognito_keys
    now = datetime.now(UTC)
    claims = {
        "iss": "https://cognito-idp.ap-south-1.amazonaws.com/pool-test",
        "sub": "subject-2",
        "email": "auth@campus.example",
        "token_use": "access",
        "client_id": "client-test",
        "cognito:groups": ["student"],
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
    }
    token = jwt.encode(claims, private, algorithm="RS256", headers={"kid": "unit-key"})
    user = User.objects.create_user(email="auth@campus.example", name="Auth", is_approved=True)
    provider = CognitoAuthProvider()
    monkeypatch.setattr(provider, "_fetch_jwks", lambda force=False: {"keys": [public_jwk]})
    from apps.accounts import authentication

    monkeypatch.setattr(authentication, "cognito_provider", provider)
    request = APIRequestFactory().get("/", HTTP_AUTHORIZATION=f"Bearer {token}")
    authenticated_user, raw_token = ProviderJWTAuthentication().authenticate(request)
    assert authenticated_user.pk == user.pk
    assert raw_token == token
