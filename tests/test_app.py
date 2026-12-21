
from app import app


def test_homepage():
    client = app.test_client()
    response = client.get("/")

    assert response.status_code == 200
    assert b"IT Operations Monitoring Portal" in response.data


def test_health_endpoint():
    client = app.test_client()
    response = client.get("/health")

    assert response.status_code == 200
    data = response.get_json()

    assert data["status"] == "ok"


def test_metrics_endpoint():
    client = app.test_client()
    response = client.get("/metrics")

    assert response.status_code == 200
    assert b"itops_http_requests_total" in response.data
    assert b"itops_database_up" in response.data
    assert b"itops_cpu_usage_percent" in response.data
    assert b"itops_memory_usage_percent" in response.data
    assert b"itops_memory_used_bytes" in response.data
    assert b"itops_disk_usage_percent" in response.data
    assert b"itops_application_uptime_seconds" in response.data
    assert b"itops_http_request_duration_seconds" in response.data
