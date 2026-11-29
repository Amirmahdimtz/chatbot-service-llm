"""Controller discovery smoke checks with the required Stage 4 database config."""
from fastapi.testclient import TestClient
import pytest
from src.application.web import WebService
from src.infrastructure.di.inject import install_providers
from src.infrastructure.di.reflection import discover_providers
from src.infrastructure.utils.config_reader import ConfigReader


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setenv("ENV_TYPE", "development")
    monkeypatch.setenv("CHATBOT_DATABASE_URL", f"sqlite+aiosqlite:///{(tmp_path / 'health.sqlite').as_posix()}")
    install_providers(discover_providers())
    return WebService(ConfigReader()).create_app()


def test_health_discovered_without_queries(app):
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "/api/v1/health" in app.openapi()["paths"]


def test_openapi_health_route(app):
    assert "/api/v1/health" in app.openapi()["paths"]


def test_swagger_bearer_is_documented_only_on_protected_routes(app):
    """Swagger must send Bearer without changing the existing auth boundary."""
    schema = app.openapi()
    bearer = schema["components"]["securitySchemes"]["ChatBearer"]
    assert bearer["type"] == "http"
    assert bearer["scheme"] == "bearer"
    assert schema["paths"]["/api/v1/chat/stream"]["post"]["security"] == [
        {"ChatBearer": []}
    ]
    for path, method in (
        ("/api/v1/conversation/", "get"),
        ("/api/v1/knowledge/", "post"),
        ("/api/v1/knowledge/search", "post"),
        ("/api/v1/scenario/records/{kind}/{key}", "put"),
        ("/api/v1/feedback/", "post"),
    ):
        assert schema["paths"][path][method]["security"] == [{"ChatBearer": []}]
    assert "security" not in schema["paths"]["/api/v1/health"]["get"]


def test_swagger_documentation_does_not_authenticate_missing_bearer(app):
    """Optional OpenAPI dependency must never override Controller 401 behavior."""
    with TestClient(app) as client:
        response = client.get("/api/v1/conversation/")
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHENTICATED"
        response = client.get(
            "/api/v1/conversation/",
            headers={"Authorization": "Bearer wrong-synthetic-token"},
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHENTICATED"
        assert client.get("/api/v1/health").status_code == 200
