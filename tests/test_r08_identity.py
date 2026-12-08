"""Regression for malformed bearer credentials at the identity boundary."""
import pytest

from src.core.services.chat.chat_identity_service import ChatIdentityService


TOKEN = "synthetic-r08-" + "a" * 32


class Config:
    def __init__(self, token=TOKEN):
        self.token = token

    def get(self, key, default=None):
        return {"auth.dev_enabled": True, "auth.dev_api_token": self.token}.get(key, default)


@pytest.mark.parametrize("authorization", [
    "Bearer \u00e9", "Bearer \u06cc", "Bearer " + TOKEN + "\u00e9",
])
def test_non_ascii_bearer_auth_fails_closed(monkeypatch, authorization):
    monkeypatch.setenv("ENV_TYPE", "development")
    assert ChatIdentityService(Config()).authenticate(authorization) is None


def test_non_ascii_configured_token_auth_fails_closed(monkeypatch):
    monkeypatch.setenv("ENV_TYPE", "development")
    token = TOKEN + "\u00e9"
    service = ChatIdentityService(Config(token))
    assert service.authenticate("Bearer " + token) is None
    assert service.authenticate("Bearer " + TOKEN) is None


def test_ascii_bearer_auth_preserves_public_identity(monkeypatch):
    monkeypatch.setenv("ENV_TYPE", "development")
    service = ChatIdentityService(Config())
    identity = service.authenticate("Bearer " + TOKEN)
    assert identity is not None
    assert identity.audience == "public"
    assert identity.permissions == frozenset({"knowledge:write"})
    assert service.authenticate("Bearer " + TOKEN + "x") is None
