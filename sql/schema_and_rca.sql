CREATE TABLE IF NOT EXISTS incidents (
    incident_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    service_name TEXT NOT NULL,
    severity TEXT CHECK(severity IN ('P1', 'P2', 'P3', 'P4')) NOT NULL,
    status TEXT CHECK(status IN ('OPEN', 'INVESTIGATING', 'RESOLVED', 'CLOSED')) NOT NULL,
    error_code TEXT,
    root_cause TEXT,
    corrective_action TEXT,
    sla_minutes INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    resolved_at TEXT,
    sla_breached INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS batch_jobs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_name TEXT NOT NULL,
    batch_date TEXT NOT NULL,
    status TEXT CHECK(status IN ('SUCCESS', 'FAILED', 'RETRIED_SUCCESS')) NOT NULL,
    attempt_count INTEGER NOT NULL,
    records_processed INTEGER DEFAULT 0,
    error_message TEXT,
    duration_ms INTEGER NOT NULL,
    executed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS health_checks (
    check_id INTEGER PRIMARY KEY AUTOINCREMENT,
    endpoint TEXT NOT NULL,
    http_status INTEGER NOT NULL,
    response_time_ms INTEGER NOT NULL,
    db_connected INTEGER NOT NULL,
    checked_at TEXT NOT NULL
);
