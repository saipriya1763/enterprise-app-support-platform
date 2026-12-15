import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "support_ops.db"
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "sql" / "schema_and_rca.sql"
SLA_MAP = {"P1": 30, "P2": 120, "P3": 480, "P4": 1440}

def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()

def next_incident_id(conn):
    count = conn.execute("SELECT COUNT(*) AS cnt FROM incidents").fetchone()["cnt"] + 1
    return f"INC-{datetime.now(timezone.utc).strftime('%Y%m')}-{count:04d}"

def create_incident(title, service_name, severity, error_code, root_cause="Under L2 Investigation"):
    conn = get_conn()
    inc_id = next_incident_id(conn)
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO incidents (incident_id, title, service_name, severity, status, error_code, root_cause, sla_minutes, created_at) VALUES (?, ?, ?, ?, 'OPEN', ?, ?, ?, ?)",
        (inc_id, title, service_name, severity, error_code, root_cause, SLA_MAP.get(severity, 480), now)
    )
    conn.commit()
    conn.close()
    return inc_id

def resolve_incident(incident_id, root_cause, corrective_action):
    conn = get_conn()
    row = conn.execute("SELECT created_at, sla_minutes FROM incidents WHERE incident_id = ?", (incident_id,)).fetchone()
    if not row:
        conn.close()
        return False
    now_dt = datetime.now(timezone.utc)
    elapsed_mins = (now_dt - datetime.fromisoformat(row["created_at"])).total_seconds() / 60.0
    breached = 1 if elapsed_mins > row["sla_minutes"] else 0
    conn.execute(
        "UPDATE incidents SET status = 'RESOLVED', root_cause = ?, corrective_action = ?, resolved_at = ?, sla_breached = ? WHERE incident_id = ?",
        (root_cause, corrective_action, now_dt.isoformat(), breached, incident_id)
    )
    conn.commit()
    conn.close()
    return True
