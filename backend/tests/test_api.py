"""Integration tests for FastAPI REST and WebSocket endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from pc_dashboard.config import Settings
from pc_dashboard.main import create_app


def test_rest_endpoints_end_to_end(test_settings: Settings) -> None:
    app = create_app(settings=test_settings, start_collector=False)
    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == 200
        assert root.json()["metrics"] == "/api/v1/metrics"

        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert health.json()["local_only_telemetry"] is True

        snapshot_resp = client.get("/api/v1/metrics?refresh=true")
        assert snapshot_resp.status_code == 200
        snapshot = snapshot_resp.json()
        assert snapshot["cpu"]["status"] in {"available", "unavailable"}
        assert snapshot["memory"]["status"] in {"available", "unavailable"}
        assert snapshot["disk"]["status"] in {"available", "unavailable"}

        assert client.get("/api/v1/metrics/cpu").status_code == 200
        assert client.get("/api/v1/metrics/memory").status_code == 200
        assert client.get("/api/v1/metrics/disk").status_code == 200
        assert client.get("/api/v1/metrics/system").status_code == 200
        assert client.get("/api/v1/metrics/warnings").status_code == 200

        history = client.get("/api/v1/metrics/history?limit=5")
        assert history.status_code == 200
        assert len(history.json()) >= 1

        advisories = client.get("/api/v1/advisories")
        assert advisories.status_code == 200
        assert advisories.json()["source"] == "fallback"
        assert len(advisories.json()["items"]) == 3


def test_settings_update_and_validation(test_settings: Settings) -> None:
    app = create_app(settings=test_settings, start_collector=False)
    with TestClient(app) as client:
        # Ensure we have a snapshot first
        assert client.get("/api/v1/metrics?refresh=true").status_code == 200

        updated = client.patch(
            "/api/v1/settings",
            json={"cpu_warning_percent": 70.0, "refresh_interval_seconds": 3.0},
        )
        assert updated.status_code == 200
        body = updated.json()
        assert body["thresholds"]["cpu_warning_percent"] == 70.0
        assert body["refresh_interval_seconds"] == 3.0

        invalid = client.patch(
            "/api/v1/settings",
            json={"cpu_warning_percent": 99.0, "cpu_critical_percent": 50.0},
        )
        assert invalid.status_code == 422
        assert invalid.json()["error"] == "http_error"

        bad_query = client.get("/api/v1/metrics/history?limit=0")
        assert bad_query.status_code == 422
        assert bad_query.json()["error"] == "validation_error"


def test_websocket_sends_initial_snapshot(test_settings: Settings) -> None:
    app = create_app(settings=test_settings, start_collector=False)
    with TestClient(app) as client:
        with client.websocket_connect("/ws/metrics") as ws:
            frame = ws.receive_json()
            assert "timestamp" in frame
            assert "cpu" in frame
            assert "memory" in frame
            assert "disk" in frame
            assert "warnings" in frame
