import logging
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from app.db import get_conn, init_db, create_incident

LOG_PATH = Path(__file__).resolve().parent.parent / "logs" / "batch_monitor.log"
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=LOG_PATH, level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")

def run_daily_settlement_batch(simulate_failure=None):
    init_db()
    job_name = "DAILY_LEDGER_SETTLEMENT_JOB"
    batch_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    max_retries = 2
    attempt = 0
    start_time = time.time()

    while attempt < max_retries:
        attempt += 1
        logging.info(f"[{job_name}] Attempt {attempt}/{max_retries} started for batch {batch_date}")
        if simulate_failure == "TRANSIENT_LOCK" and attempt == 1:
            logging.warning(f"[{job_name}] ORA-00054: resource busy. Retrying...")
            time.sleep(0.2)
            continue
        if simulate_failure in ("DB_TIMEOUT", "MISSING_INPUT_FILE"):
            err_msg = (
                "SQLSTATE 08001: Connection timeout to primary transaction DB"
                if simulate_failure == "DB_TIMEOUT"
                else "ENOENT: Missing upstream feed /inbound/settlement_feed.csv"
            )
            logging.error(f"[{job_name}] Attempt {attempt} FAILED: {err_msg}")
            if attempt >= max_retries:
                duration_ms = int((time.time() - start_time) * 1000)
                conn = get_conn()
                conn.execute(
                    "INSERT INTO batch_jobs (job_name, batch_date, status, attempt_count, records_processed, error_message, duration_ms, executed_at) VALUES (?, ?, 'FAILED', ?, 0, ?, ?, ?)",
                    (job_name, batch_date, attempt, err_msg, duration_ms, datetime.now(timezone.utc).isoformat())
                )
                conn.commit()
                conn.close()
                inc_id = create_incident(
                    f"Batch Failure: {job_name} ({simulate_failure})",
                    "Batch-Settlement-Engine",
                    "P1" if simulate_failure == "DB_TIMEOUT" else "P2",
                    simulate_failure,
                    err_msg
                )
                return {"status": "FAILED", "incident_id": inc_id, "attempts": attempt, "error": err_msg}
        else:
            records = random.randint(1200, 4500)
            duration_ms = int((time.time() - start_time) * 1000)
            final_status = "RETRIED_SUCCESS" if attempt > 1 else "SUCCESS"
            conn = get_conn()
            conn.execute(
                "INSERT INTO batch_jobs (job_name, batch_date, status, attempt_count, records_processed, error_message, duration_ms, executed_at) VALUES (?, ?, ?, ?, ?, NULL, ?, ?)",
                (job_name, batch_date, final_status, attempt, records, duration_ms, datetime.now(timezone.utc).isoformat())
            )
            conn.commit()
            conn.close()
            return {"status": final_status, "attempts": attempt, "records_processed": records}
