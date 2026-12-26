import json
from collections.abc import Iterator
from datetime import datetime
from io import StringIO
from uuid import UUID

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

ORIGIN = "https://dashboard.example"


@pytest.fixture
def application() -> FastAPI:
    return create_app(Settings(_env_file=None, cors_origins=[ORIGIN], log_level="INFO"))


@pytest.fixture
def client(application: FastAPI) -> Iterator[TestClient]:
    with TestClient(application) as test_client:
        yield test_client


def test_health_without_credentials(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_info_matches_public_openapi_metadata(client: TestClient) -> None:
    response = client.get("/api/v1/info")
    assert response.status_code == 200
    schema = client.get("/openapi.json").json()
    assert response.json() == {
        "name": "opsPilot AI",
        "version": schema["info"]["version"],
        "api_version": "v1",
    }
    assert "/health" in schema["paths"]
    assert "/api/v1/info" in schema["paths"]
    assert client.get("/v1/info").status_code == 404


def test_request_ids_are_unique_unless_supplied(client: TestClient) -> None:
    first = client.get("/health").headers["X-Request-ID"]
    second = client.get("/health").headers["X-Request-ID"]
    assert UUID(first).version == UUID(second).version == 4
    assert first != second
    response = client.get("/health", headers={"X-Request-ID": "client.42_A-1"})
    assert response.headers["X-Request-ID"] == "client.42_A-1"


@pytest.mark.parametrize("value", ["", "has spaces", "x" * 65])
def test_invalid_request_id_is_replaced(client: TestClient, value: str) -> None:
    response = client.get("/health", headers={"X-Request-ID": value})
    assert UUID(response.headers["X-Request-ID"]).version == 4


def test_ambiguous_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/health", headers=[("X-Request-ID", "one"), ("X-Request-ID", "two")])
    assert UUID(response.headers["X-Request-ID"]).version == 4


def test_http_errors_are_consistent_and_preserve_allow(client: TestClient) -> None:
    missing = client.get("/unknown", headers={"X-Request-ID": "test-404"})
    assert missing.status_code == 404
    assert missing.json() == {
        "error": {
            "code": "not_found",
            "message": "Not Found",
            "request_id": "test-404",
            "retryable": False,
        }
    }
    wrong_method = client.post("/health")
    assert wrong_method.status_code == 405
    assert "GET" in wrong_method.headers["Allow"]
    assert wrong_method.json()["error"]["request_id"] == wrong_method.headers["X-Request-ID"]


def test_validation_and_http_details_are_private(application: FastAPI) -> None:
    @application.get("/test-only")
    async def fail(count: int) -> None:
        raise HTTPException(status_code=403, detail="private provider detail")

    with TestClient(application) as client:
        invalid = client.get("/test-only?count=private-input")
        assert invalid.status_code == 422
        assert invalid.json()["error"]["code"] == "validation_error"
        assert invalid.json()["error"]["request_id"] == invalid.headers["X-Request-ID"]
        assert "private-input" not in invalid.text
        denied = client.get("/test-only?count=1")
        assert denied.status_code == 403
        assert "private provider detail" not in denied.text


def test_unexpected_error_is_safe_and_correlated(
    application: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    @application.get("/test-only/{item}")
    async def fail(item: str) -> None:
        raise RuntimeError("private diagnostic")

    stream = StringIO()
    monkeypatch.setattr(application.state.logger.handlers[0], "stream", stream)
    with TestClient(application) as client:
        response = client.get(
            "/test-only/private-item?token=private-query",
            headers={"Origin": ORIGIN, "Authorization": "Bearer private-token"},
        )
    assert response.status_code == 500
    assert response.headers["Access-Control-Allow-Origin"] == ORIGIN
    assert response.json() == {
        "error": {
            "code": "internal_error",
            "message": "An internal error occurred.",
            "request_id": response.headers["X-Request-ID"],
            "retryable": False,
        }
    }
    assert "private" not in stream.getvalue()
    record = json.loads(stream.getvalue())
    assert record["event"] == "request_failed"
    assert record["level"] == "ERROR"
    assert record["error_type"] == "RuntimeError"
    assert record["request_id"] == response.headers["X-Request-ID"]
    assert record["route"] == "/test-only/{item}"
    assert record["method"] == "GET"
    assert record["status_code"] == 500
    assert record["duration_ms"] >= 0
    assert datetime.fromisoformat(record["timestamp"]).tzinfo is not None


def test_cors_only_exposes_configured_origin(client: TestClient) -> None:
    allowed = client.get("/health", headers={"Origin": ORIGIN})
    assert allowed.headers["Access-Control-Allow-Origin"] == ORIGIN
    assert "X-Request-ID" in allowed.headers["Access-Control-Expose-Headers"]
    assert "Access-Control-Allow-Credentials" not in allowed.headers
    denied = client.get("/health", headers={"Origin": ORIGIN + ".invalid"})
    assert "Access-Control-Allow-Origin" not in denied.headers


def test_preflight_covers_request_ids_and_limits_methods(client: TestClient) -> None:
    headers = {
        "Origin": ORIGIN,
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "X-Request-ID",
    }
    allowed = client.options("/api/v1/info", headers=headers)
    assert allowed.status_code == 200
    assert allowed.headers["X-Request-ID"]
    assert allowed.headers["Access-Control-Allow-Origin"] == ORIGIN
    denied = client.options("/api/v1/info", headers={**headers, "Origin": "https://other.example"})
    assert denied.status_code == 400
    assert "Access-Control-Allow-Origin" not in denied.headers
    assert denied.headers["X-Request-ID"]
    headers["Access-Control-Request-Method"] = "DELETE"
    assert client.options("/api/v1/info", headers=headers).status_code == 400
