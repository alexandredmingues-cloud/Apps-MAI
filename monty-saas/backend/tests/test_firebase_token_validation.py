"""Firebase token exchange must be bound to the configured Firebase project."""
from __future__ import annotations

from dataclasses import replace
import time

import pytest

from app.api.v1.router import _verify_firebase_token_via_google
from app.core.config import load_settings


PROJECT_ID = "mon-agent-test"


def _settings(project_id: str = PROJECT_ID):
    return replace(load_settings(), firebase_project_id=project_id)


def _claims(**overrides):
    now = int(time.time())
    claims = {
        "sub": "firebase-user-123",
        "user_id": "firebase-user-123",
        "aud": PROJECT_ID,
        "iss": f"https://securetoken.google.com/{PROJECT_ID}",
        "iat": now - 60,
        "exp": now + 1800,
        "email": "user@example.test",
        "email_verified": "true",
    }
    claims.update(overrides)
    return claims


def _transport(claims):
    def get(_url: str, _timeout: float):
        return 200, claims
    return get


def test_firebase_exchange_accepts_exact_project_issuer_and_audience():
    claims = _verify_firebase_token_via_google(
        "header.payload.signature",
        settings=_settings(),
        transport=_transport(_claims()),
    )
    assert claims["sub"] == "firebase-user-123"


def test_firebase_exchange_fails_closed_without_project_configuration():
    def unexpected_call(_url: str, _timeout: float):
        pytest.fail("Google tokeninfo must not be called without a configured Firebase project")

    with pytest.raises(ValueError, match="FIREBASE_PROJECT_ID"):
        _verify_firebase_token_via_google(
            "header.payload.signature",
            settings=_settings(""),
            transport=unexpected_call,
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"aud": "another-project"},
        {"iss": "https://accounts.google.com"},
        {"iss": f"https://securetoken.google.com/{PROJECT_ID}.attacker.test"},
    ],
)
def test_firebase_exchange_rejects_wrong_audience_or_issuer(overrides):
    with pytest.raises(ValueError, match="autre projet|fournisseur"):
        _verify_firebase_token_via_google(
            "header.payload.signature",
            settings=_settings(),
            transport=_transport(_claims(**overrides)),
        )


def test_firebase_exchange_rejects_missing_or_expired_temporal_claims():
    for overrides in (
        {"exp": None},
        {"iat": None},
        {"exp": int(time.time()) - 1},
        {"iat": int(time.time()) + 120},
        {"exp": int(time.time()) + 7200, "iat": int(time.time()) - 1},
    ):
        with pytest.raises(ValueError):
            _verify_firebase_token_via_google(
                "header.payload.signature",
                settings=_settings(),
                transport=_transport(_claims(**overrides)),
            )
