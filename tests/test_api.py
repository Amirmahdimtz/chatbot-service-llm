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


def test_openapi_documents_actual_error_envelopes_and_statuses(app):
    schema = app.openapi()
    expected = {
        ("/health", "get"): {"200"},
        ("/chat/stream", "post"): {"200", "404"},
        ("/conversation/", "post"): {"201"},
        ("/conversation/", "get"): {"200"},
        ("/conversation/{conversation_id}", "get"): {"200", "404"},
        ("/feedback/", "post"): {"201", "404", "409"},
        ("/knowledge/", "post"): {"201"},
        ("/knowledge/", "get"): {"200"},
        ("/knowledge/search", "post"): {"200"},
        ("/knowledge/{document_id}", "get"): {"200", "404"},
        ("/knowledge/{document_id}/upload", "post"): {"200", "404", "409", "413"},
        ("/knowledge/{document_id}/replace", "post"): {"200", "404", "409", "413"},
        ("/knowledge/{document_id}/retry", "post"): {"200", "404", "409", "413"},
        ("/knowledge/{document_id}/reindex", "post"): {"200", "404", "409", "413"},
        ("/knowledge/{document_id}/publish", "post"): {"200", "404", "409"},
        ("/scenario/records/{kind}/{key}", "put"): {"200"},
        ("/scenario/records/{kind}/{key}", "get"): {"200", "404"},
        ("/scenario/progress", "post"): {"200"},
        ("/scenario/pending/{pending_id}", "get"): {"200", "404"},
    }
    paths = schema["paths"]
    operations = {(path, method) for path, methods in paths.items() for method in methods}
    assert operations == {("/api/v1" + path, method) for path, method in expected}
    for (path, method), statuses in expected.items():
        operation = paths["/api/v1" + path][method]
        responses = operation["responses"]
        if path == "/health":
            assert set(responses) == statuses
            assert "security" not in operation
            continue
        assert operation["security"] == [{"ChatBearer": []}]
        assert set(responses) == statuses | {"401", "403", "422", "503"}
        for status, response in responses.items():
            if not status.startswith(("4", "5")):
                continue
            assert response["headers"]["X-Request-ID"]["schema"]["format"] == "uuid"
            error_schema = response["content"]["application/json"]["schema"]
            if status == "422":
                assert {item["$ref"].split("/")[-1] for item in error_schema["anyOf"]} == {
                    "ApiErrorResponseDto", "ApiValidationErrorResponseDto",
                }
            else:
                assert error_schema["$ref"].endswith("/ApiErrorResponseDto")
    assert "HTTPValidationError" not in schema["components"]["schemas"]
    chat = paths["/api/v1/chat/stream"]["post"]["responses"]["200"]
    assert set(chat["content"]) == {"text/event-stream"}
    assert "scenario_result" in chat["description"]
    assert "status=failed" in chat["description"]
    assert set(chat["headers"]) == {"X-Request-ID", "Cache-Control", "X-Accel-Buffering"}


def test_openapi_error_dtos_match_real_http_responses(app):
    from src.application.error_contract import ApiErrorResponseDto, ApiValidationErrorResponseDto

    with TestClient(app) as client:
        unauthorized = client.get("/api/v1/conversation/")
        invalid = client.get("/api/v1/conversation/?limit=0")
    assert unauthorized.status_code == 401
    error = ApiErrorResponseDto.model_validate(unauthorized.json()).error
    assert error.code == "UNAUTHENTICATED"
    assert str(error.request_id) == unauthorized.headers["X-Request-ID"]
    assert invalid.status_code == 422
    validation = ApiValidationErrorResponseDto.model_validate(invalid.json()).error
    assert str(validation.request_id) == invalid.headers["X-Request-ID"]
    assert any(field.field == "query.limit" for field in validation.fields)
