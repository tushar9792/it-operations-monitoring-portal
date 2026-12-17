
import os
from datetime import datetime, timezone

import psycopg
from flask import Flask, jsonify
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST

DATABASE_UP = Gauge(
    "itops_database_up",
    "PostgreSQL database availability (1=up, 0=down)"
)

DATABASE_UP.set(0)

app = Flask(__name__)
REQUESTS = Counter("itops_http_requests_total", "Total HTTP requests", ["method", "endpoint"])
DATABASE_URL = os.getenv("DATABASE_URL", "")


@app.before_request
def count_request():
    from flask import request
    REQUESTS.labels(request.method, request.endpoint or "unknown").inc()


@app.get("/")
def index():
    return """
    <!doctype html>
    <html lang="en">
      <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
        <title>IT Operations Monitoring Portal</title>
        <style>
          body{font-family:Arial,sans-serif;margin:0;background:#f3f6fa;color:#182230}
          main{max-width:850px;margin:8vh auto;padding:32px;background:white;border-radius:14px}
          h1{margin-top:0} .tag{display:inline-block;padding:6px 10px;background:#e8f3ff;border-radius:20px}
          a{color:#1459a6}
        </style>
      </head>
      <body><main>
        <span class="tag">Development milestone 1</span>
        <h1>IT Operations Monitoring Portal</h1>
        <p>The application is running. This project will grow into an IT operations dashboard
        with asset inventory, service desk workflows, health checks, and security alerts.</p>
        <ul>
          <li><a href="/health">Application health</a></li>
          <li><a href="/metrics">Prometheus metrics</a></li>
        </ul>
      </main></body>
    </html>
    """


@app.get("/health")
def health():
    db_status = "not_configured"
    status_code = 200
    if DATABASE_URL:
        try:
            with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
                conn.execute("SELECT 1")
            db_status = "ok"
        except Exception:
            db_status = "unavailable"
            status_code = 503

    DATABASE_UP.set(1 if db_status == "ok" else 0)

    payload = {
        "status": "ok" if status_code == 200 else "degraded",
        "database": db_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    return jsonify(payload), status_code


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
