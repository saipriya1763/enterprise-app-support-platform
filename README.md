# Enterprise Application Support & Production Operations Platform

An L2 Production Application Support, ITIL Incident Management, and Automated Batch Recovery platform built with **Python, Flask, SQL, Unix Shell Scripting, and pytest**.

## Key Capabilities
- **ITIL Incident & SLA Engine:** Tracks `P1`–`P4` incidents (`30m` to `24h` SLA windows), calculates SLA compliance automatically, and requires Root Cause Analysis (RCA) and corrective actions upon closure.
- **Automated Batch Job Monitoring & Retry:** Simulates `DAILY_LEDGER_SETTLEMENT_JOB` with controlled retry recovery on transient database lock errors (`ORA-00054`) and auto-ticketing on persistent failures (`SQLSTATE 08001`, missing upstream feed files).
- **Application Health Monitoring:** Exposes `/health` telemetry endpoints checking database connectivity and latency, paired with SQL logging (`health_checks` table).
- **Unix Shell Automation:** Includes cron-ready Bash scripts (`scripts/health_check.sh`, `scripts/log_cleanup.sh`) for automated uptime checks and log rotation.
- **Live Operations Dashboard:** Web UI showing total incidents, open `P1`/`P2` issues, SLA compliance percentage, and batch execution history.

## Project Structure
- `app/main.py` — Flask API, failure simulators, and Operations Dashboard
- `app/db.py` — SQLite schema initialization, ITIL incident lifecycle, and SLA tracking
- `app/batch_runner.py` — Batch job runner with retry logic and auto-incident creation
- `sql/schema_and_rca.sql` — Relational schema for `incidents`, `batch_jobs`, and `health_checks`
- `scripts/` — Cron-ready Unix shell scripts (`health_check.sh`, `log_cleanup.sh`)
- `tests/test_support_platform.py` — Automated `pytest` verification suite

## Severity & SLA Matrix
| Severity | Definition | Target SLA |
| :--- | :--- | :--- |
| **P1** | Complete production outage or DB timeout | 30 minutes |
| **P2** | Degraded service or missing upstream batch feed | 2 hours |
| **P3** | High disk/resource warning | 8 hours |
| **P4** | Minor non-blocking issue | 24 hours |

## Quick Start
```bash
pip install -r requirements.txt
pytest -v
python -m app.main
