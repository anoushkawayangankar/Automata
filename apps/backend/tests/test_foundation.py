import os
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings
from app.main import app
from app.resources import Resources


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.headers["X-Request-ID"]


@pytest.mark.parametrize(
    "database,redis,status",
    [(True, True, 200), (False, True, 503), (True, False, 503), (False, False, 503)],
)
def test_readiness(client, database, redis, status):
    app.state.resources = Mock(
        database_ping=Mock(return_value=database), redis_ping=Mock(return_value=redis)
    )
    response = client.get("/api/v1/readiness")
    assert response.status_code == status
    assert response.json()["checks"] == {"database": database, "redis": redis}


def test_probe_exception(client):
    app.state.resources = Mock(
        database_ping=Mock(side_effect=RuntimeError("secret")),
        redis_ping=Mock(return_value=True),
    )
    response = client.get("/api/v1/readiness")
    assert response.status_code == 503
    assert "secret" not in response.text


@pytest.mark.parametrize(
    "values",
    [{"database_url": "invalid"}, {"redis_url": "invalid"}, {"cors_origins": ["*"]}],
)
def test_configuration(values):
    with pytest.raises(ValidationError):
        Settings(**values)


def test_error_handler(client):
    original = app.state.resources
    del app.state.resources
    response = client.get("/api/v1/readiness")
    app.state.resources = original
    assert response.status_code == 500
    assert response.json()["error"] == "internal_server_error"


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_INTEGRATION") != "1",
    reason="Set RUN_INTEGRATION=1 with live services",
)
def test_live_connectivity():
    resources = Resources(Settings())
    try:
        assert resources.database_ping()
        assert resources.redis_ping()
    finally:
        resources.close()
