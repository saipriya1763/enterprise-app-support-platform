import pytest
from app.main import app
from app.db import init_db, DB_PATH

@pytest.fixture(autouse=True)
def clean_db():
    if DB_PATH.exists():
        DB_PATH.unlink()
    init_db()
    yield

def test_health():
    res = app.test_client().get("/health")
    assert res.status_code == 200 and res.get_json()["status"] == "UP"

def test_incident_resolve():
    c = app.test_client()
    inc_id = c.post("/simulate/incident", json={"scenario": "DB_POOL_EXHAUSTED"}).get_json()["incident_id"]
    res = c.post(f"/incidents/{inc_id}/resolve", json={"root_cause": "Cursor leak", "corrective_action": "Patched pool"})
    assert res.status_code == 200 and res.get_json()["status"] == "RESOLVED"

def test_batch_retry_and_fail():
    c = app.test_client()
    assert c.post("/simulate/batch", json={"simulate_failure": "TRANSIENT_LOCK"}).get_json()["status"] == "RETRIED_SUCCESS"
    fail_res = c.post("/simulate/batch", json={"simulate_failure": "MISSING_INPUT_FILE"})
    assert fail_res.status_code == 500 and fail_res.get_json()["incident_id"].startswith("INC-")
