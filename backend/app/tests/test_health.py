from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root() -> None:
    """Test the API root endpoint."""

    response = client.get("/")

    assert response.status_code == 200

    assert response.json() == {
        "message": "Welcome to DevPilot API",
    }


def test_health_check() -> None:
    """Test the API health endpoint."""

    response = client.get("/api/v1/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ok",
        "service": "DevPilot API",
    }


def test_docs() -> None:
    """Test that Swagger UI is available."""

    response = client.get("/docs")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_openapi_schema() -> None:
    """Test that the health endpoint is included in OpenAPI."""

    response = client.get("/openapi.json")

    assert response.status_code == 200

    openapi_schema = response.json()

    assert "/api/v1/health" in openapi_schema["paths"]