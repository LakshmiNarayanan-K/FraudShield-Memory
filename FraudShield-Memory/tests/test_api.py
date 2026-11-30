from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_health_reports_both_services():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["db"]["ok"] is True
    assert body["meko"]["ok"] is True and body["meko"]["mode"] == "live"

def test_cases_listed_and_flagship_decided():
    r = client.get("/cases")
    assert r.status_code == 200
    assert len(r.json()) == 24
    detail = client.get("/cases/CASE-ATO-0007").json()
    assert detail["decision"]["recommended_action"] in ("hold", "block")
    assert detail["decision"]["risk_level"] in ("high", "critical")
    assert len(detail["events"]) == 4
    assert detail["edges"], "expected persisted graph edges"

def test_overview_metrics():
    r = client.get("/metrics/overview").json()
    assert r["cases_total"] == 24 and r["attack_cases"] == 12 and r["events_total"] > 900

def test_analysis_endpoint_live_memory():
    r = client.get("/cases/CASE-ATO-0007/analysis?memory_enabled=true")
    assert r.status_code == 200
    body = r.json()
    assert body["recommended_action"] in ("hold", "block")
    assert body["retrieved_memory_ids"]

def test_analysis_memory_off_contrast():
    r = client.get("/cases/CASE-ATO-0007/analysis?memory_enabled=false")
    assert r.json()["recommended_action"] == "step_up"
