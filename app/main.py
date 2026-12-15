import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, jsonify, request, render_template_string
from app.db import get_conn, init_db, create_incident, resolve_incident
from app.batch_runner import run_daily_settlement_batch

app = Flask(__name__)
APP_LOG = Path(__file__).resolve().parent.parent / "logs" / "application.log"
APP_LOG.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=APP_LOG, level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")

DASHBOARD_HTML = """<!DOCTYPE html><html><head><title>Enterprise Application Support Ops</title>
<style>
body { font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }
h1, h2 { color: #38bdf8; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 24px; }
.card { background: #1e293b; padding: 18px; border-radius: 8px; border-left: 4px solid #38bdf8; }
.metric { font-size: 28px; font-weight: bold; margin-top: 6px; }
table { width: 100%; border-collapse: collapse; background: #1e293b; margin-bottom: 24px; }
th, td { padding: 10px 12px; text-align: left; border-bottom: 1px solid #334155; font-size: 14px; }
th { background: #020617; color: #94a3b8; }
</style></head><body>
<h1>Enterprise Application Support & Production Operations</h1>
<div class="grid">
  <div class="card"><div>Total Incidents</div><div class="metric">{{ stats.total_incidents }}</div></div>
  <div class="card"><div>Open P1/P2 Incidents</div><div class="metric">{{ stats.open_critical }}</div></div>
  <div class="card"><div>SLA Compliance</div><div class="metric">{{ stats.sla_compliance }}%</div></div>
  <div class="card"><div>Batch Jobs Executed</div><div class="metric">{{ stats.total_batches }}</div></div>
</div>
<h2>Production Incidents</h2>
<table><tr><th>ID</th><th>Severity</th><th>Service</th><th>Title</th><th>Status</th><th>Root Cause</th></tr>
{% for inc in incidents %}
<tr><td>{{ inc.incident_id }}</td><td>{{ inc.severity }}</td><td>{{ inc.service_name }}</td><td>{{ inc.title }}</td><td>{{ inc.status }}</td><td>{{ inc.root_cause }}</td></tr>
{% endfor %}</table>
<h2>Batch Execution History</h2>
<table><tr><th>Run</th><th>Job</th><th>Date</th><th>Status</th><th>Attempts</th><th>Records</th></tr>
{% for job in batches %}
<tr><td>#{{ job.run_id }}</td><td>{{ job.job_name }}</td><td>{{ job.batch_date }}</td><td>{{ job.status }}</td><td>{{ job.attempt_count }}</td><td>{{ job.records_processed }}</td></tr>
{% endfor %}</table>
</body></html>"""

@app.route("/")
def dashboard():
    init_db()
    conn = get_conn()
    incidents = conn.execute("SELECT * FROM incidents ORDER BY created_at DESC").fetchall()
    batches = conn.execute("SELECT * FROM batch_jobs ORDER BY run_id DESC LIMIT 10").fetchall()
    total_inc = len(incidents)
    open_crit = sum(1 for i in incidents if i["status"] != "RESOLVED" and i["severity"] in ("P1", "P2"))
    breached = sum(1 for i in incidents if i["sla_breached"] == 1)
    sla_pct = round(100.0 * (total_inc - breached) / total_inc, 1) if total_inc > 0 else 100.0
    conn.close()
    return render_template_string(DASHBOARD_HTML, incidents=incidents, batches=batches, stats={
        "total_incidents": total_inc, "open_critical": open_crit, "sla_compliance": sla_pct, "total_batches": len(batches)
    })

@app.route("/health")
def health():
    init_db()
    start = time.time()
    conn = get_conn()
    conn.execute("SELECT 1").fetchone()
    latency = int((time.time() - start) * 1000)
    conn.execute("INSERT INTO health_checks (endpoint, http_status, response_time_ms, db_connected, checked_at) VALUES (?, 200, ?, 1, ?)", ("/health", latency, datetime.now(timezone.utc).isoformat()))
    conn.commit()
    conn.close()
    return jsonify({"status": "UP", "db": "CONNECTED", "latency_ms": latency}), 200

@app.route("/simulate/incident", methods=["POST"])
def simulate_incident():
    init_db()
    data = request.get_json(silent=True) or {}
    scenarios = {
        "HTTP_500_API_OUTAGE": ("Payment Gateway API returning HTTP 500", "Payment-API-Service", "P1", "HTTP-500"),
        "DB_POOL_EXHAUSTED": ("Connection pool exhaustion on Core DB", "Order-DB-Cluster", "P1", "DB-CONN-POOL"),
        "DISK_SPACE_WARNING": ("/var/log partition utilization at 92%", "Linux-App-Node-01", "P3", "DISK-92-PCT")
    }
    title, svc, sev, code = scenarios.get(data.get("scenario", "HTTP_500_API_OUTAGE"), scenarios["HTTP_500_API_OUTAGE"])
    inc_id = create_incident(title, svc, sev, code)
    return jsonify({"incident_id": inc_id, "severity": sev, "status": "OPEN"}), 201

@app.route("/incidents/<incident_id>/resolve", methods=["POST"])
def close_incident(incident_id):
    init_db()
    data = request.get_json(silent=True) or {}
    ok = resolve_incident(
        incident_id,
        data.get("root_cause", "Stale database connection pool locks identified"),
        data.get("corrective_action", "Restarted worker pool and verified health check")
    )
    return (jsonify({"incident_id": incident_id, "status": "RESOLVED"}), 200) if ok else (jsonify({"error": "Not found"}), 404)

@app.route("/simulate/batch", methods=["POST"])
def trigger_batch():
    data = request.get_json(silent=True) or {}
    result = run_daily_settlement_batch(simulate_failure=data.get("simulate_failure"))
    return jsonify(result), (500 if result["status"] == "FAILED" else 200)

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=False)
