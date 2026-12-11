
import pytest

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from backend.security.middleware import SecurityMiddleware


@pytest.fixture
def client():

    app = FastAPI()

    @app.get("/api/test")
    def test_endpoint():

        return {"status": "ok"}

    @app.post("/api/auth/login")
    def login_endpoint():

        return {"status": "ok"}

    @app.post("/api/auth/register")
    def register_endpoint():

        return {"status": "ok"}

    @app.post("/api/auth/refresh")
    def refresh_endpoint():

        return {"status": "ok"}

    @app.post("/api/upload")
    async def upload_endpoint(request: Request):

        body = await request.body()

        return {"size": len(body)}

    app.add_middleware(SecurityMiddleware)

    with TestClient(app) as test_client:

        yield test_client


def test_security_headers(client):

    response = client.get("/api/test")

    assert response.status_code == 200

    assert response.headers[
        "x-content-type-options"
    ] == "nosniff"

    assert response.headers[
        "x-frame-options"
    ] == "DENY"

    assert response.headers[
        "referrer-policy"
    ] == "no-referrer"


def test_content_security_policy(client):

    response = client.get("/api/test")

    assert "default-src 'none'" in response.headers[
        "content-security-policy"
    ]


def test_cache_control(client):

    response = client.get("/api/test")

    assert response.headers[
        "cache-control"
    ] == "no-store"


def test_request_identifier(client):

    first = client.get("/api/test")

    second = client.get("/api/test")

    assert first.headers["x-request-id"]

    assert (
        first.headers["x-request-id"]
        != second.headers["x-request-id"]
    )


def test_login_rate_limit(client):

    for _ in range(5):

        response = client.post("/api/auth/login")

        assert response.status_code == 200

    response = client.post("/api/auth/login")

    assert response.status_code == 429

    assert int(response.headers["retry-after"]) > 0


def test_registration_rate_limit(client):

    for _ in range(3):

        response = client.post("/api/auth/register")

        assert response.status_code == 200

    response = client.post("/api/auth/register")

    assert response.status_code == 429


def test_refresh_rate_limit(client):

    for _ in range(20):

        response = client.post("/api/auth/refresh")

        assert response.status_code == 200

    response = client.post("/api/auth/refresh")

    assert response.status_code == 429


def test_general_rate_limit(client):

    for _ in range(120):

        response = client.get("/api/test")

        assert response.status_code == 200

    response = client.get("/api/test")

    assert response.status_code == 429


def test_independent_rate_limit_policies(client):

    for _ in range(5):

        client.post("/api/auth/login")

    assert client.post(
        "/api/auth/login"
    ).status_code == 429

    assert client.get(
        "/api/test"
    ).status_code == 200


def test_oversized_payload(client):

    payload = b"x" * (1024 * 1024 + 1)

    response = client.post(

        "/api/upload",

        content=payload

    )

    assert response.status_code == 413


def test_valid_payload(client):

    response = client.post(

        "/api/upload",

        content=b"valid payload"

    )

    assert response.status_code == 200

    assert response.json()["size"] == 13


def test_chunked_oversized_payload(client):

    def chunks():

        yield b"x" * (600 * 1024)

        yield b"x" * (600 * 1024)

    response = client.post(

        "/api/upload",

        content=chunks()

    )

    assert response.status_code == 413


def test_security_headers_on_rejection(client):

    for _ in range(6):

        response = client.post("/api/auth/login")

    assert response.status_code == 429

    assert response.headers[
        "x-frame-options"
    ] == "DENY"

    assert response.headers["x-request-id"]
