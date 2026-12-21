
import os
from datetime import datetime, timezone

import psycopg
import psutil
import time
from flask import Flask, jsonify, request, g
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "")

DATABASE_UP = Gauge(
    "itops_database_up",
    "PostgreSQL database availability (1=up, 0=down)"
)
DATABASE_UP.set(0)

REQUESTS = Counter(
    "itops_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint"]
)

REQUEST_DURATION = Histogram(
    "itops_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"]
)

CPU_USAGE = Gauge(
    "itops_cpu_usage_percent",
    "CPU usage percentage of the application container"
)
MEMORY_USAGE = Gauge(
    "itops_memory_usage_percent",
    "Memory usage percentage visible to the application container"
)
MEMORY_USED = Gauge(
    "itops_memory_used_bytes",
    "Resident memory used by the Python process in bytes"
)
DISK_USAGE = Gauge(
    "itops_disk_usage_percent",
    "Disk usage percentage for the application filesystem"
)
DISK_USED = Gauge(
    "itops_disk_used_bytes",
    "Disk used by the application filesystem in bytes"
)
APPLICATION_UPTIME = Gauge(
    "itops_application_uptime_seconds",
    "Time since this application worker started"
)
PROCESS_START_TIME = time.time()


@app.before_request
def count_request():
    g.request_started_at = time.perf_counter()
    REQUESTS.labels(
        request.method,
        request.endpoint or "unknown"
    ).inc()


@app.after_request
def observe_request_duration(response):
    started = getattr(g, "request_started_at", None)
    if started is not None:
        REQUEST_DURATION.labels(
            request.method,
            request.endpoint or "unknown"
        ).observe(time.perf_counter() - started)
    return response


def collect_system_metrics():
    """Refresh process and filesystem metrics before Prometheus scrapes."""
    CPU_USAGE.set(psutil.cpu_percent(interval=None))
    memory = psutil.virtual_memory()
    MEMORY_USAGE.set(memory.percent)
    MEMORY_USED.set(psutil.Process().memory_info().rss)
    disk = psutil.disk_usage("/")
    DISK_USAGE.set(disk.percent)
    DISK_USED.set(disk.used)
    APPLICATION_UPTIME.set(time.time() - PROCESS_START_TIME)


def initialize_database():
    if not DATABASE_URL:
        app.logger.warning("DATABASE_URL is not configured.")
        return

    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS monitoring_events (
                id SERIAL PRIMARY KEY,
                event_name TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
            );
        """)

    app.logger.info("Monitoring events table is ready.")


# Initialize database when Gunicorn imports the application.
initialize_database()


@app.get("/")
def index():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>IT Operations Monitoring Dashboard</title>

        <style>
            * { box-sizing: border-box; }

            body {
                margin: 0;
                font-family: Arial, sans-serif;
                background: #f3f6fa;
                color: #182230;
            }

            header {
                background: #172554;
                color: white;
                padding: 22px 5%;
            }

            header h1 {
                margin: 0;
                font-size: 24px;
            }

            header p {
                margin-bottom: 0;
                color: #cbd5e1;
            }

            main {
                max-width: 1200px;
                margin: 30px auto;
                padding: 0 20px;
            }

            .cards {
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 18px;
                margin-bottom: 25px;
            }

            .card, .panel {
                background: white;
                padding: 22px;
                border-radius: 12px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.05);
            }

            .card h3 {
                margin: 0;
                color: #64748b;
                font-size: 14px;
            }

            .number {
                font-size: 30px;
                font-weight: bold;
                margin-top: 12px;
            }

            .healthy { color: #16a34a; }
            .warning { color: #d97706; }
            .critical { color: #dc2626; }

            .content {
                display: grid;
                grid-template-columns: 1fr 2fr;
                gap: 20px;
            }

            input, select, button {
                width: 100%;
                padding: 11px;
                margin-top: 12px;
                border: 1px solid #cbd5e1;
                border-radius: 7px;
                font-size: 14px;
            }

            button {
                background: #2563eb;
                color: white;
                border: none;
                cursor: pointer;
                font-weight: bold;
            }

            button:hover { background: #1d4ed8; }

            table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
            }

            th, td {
                padding: 12px 8px;
                text-align: left;
                border-bottom: 1px solid #e2e8f0;
                font-size: 14px;
            }

            th { color: #64748b; }

            .status {
                font-weight: bold;
            }

            .message {
                margin-top: 12px;
                font-size: 13px;
            }

            .links {
                margin-top: 25px;
            }

            .links a {
                margin-right: 18px;
                color: #2563eb;
                text-decoration: none;
            }

            @media (max-width: 800px) {
                .cards { grid-template-columns: repeat(2, 1fr); }
                .content { grid-template-columns: 1fr; }
            }

            @media (max-width: 450px) {
                .cards { grid-template-columns: 1fr; }
            }
        </style>
    </head>

    <body>
        <header>
            <h1>IT Operations Monitoring Portal</h1>
            <p>Infrastructure health and monitoring events</p>
        </header>

        <main>
            <section class="cards">
                <div class="card">
                    <h3>Total Events</h3>
                    <div class="number" id="total">0</div>
                </div>

                <div class="card">
                    <h3>Healthy</h3>
                    <div class="number healthy" id="healthy">0</div>
                </div>

                <div class="card">
                    <h3>Warning</h3>
                    <div class="number warning" id="warning">0</div>
                </div>

                <div class="card">
                    <h3>Critical</h3>
                    <div class="number critical" id="critical">0</div>
                </div>
            </section>

            <section class="content">
                <div class="panel">
                    <h2>Add Monitoring Event</h2>

                    <form id="eventForm">
                        <input
                            type="text"
                            id="eventName"
                            placeholder="Event name"
                            required
                        >

                        <select id="eventStatus" required>
                            <option value="Healthy">Healthy</option>
                            <option value="Warning">Warning</option>
                            <option value="Critical">Critical</option>
                        </select>

                        <button type="submit">Save Event</button>
                    </form>

                    <div class="message" id="message"></div>
                </div>

                <div class="panel">
                    <h2>Recent Monitoring Activity</h2>

                    <table>
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Event</th>
                                <th>Status</th>
                                <th>Time</th>
                            </tr>
                        </thead>
                        <tbody id="eventsTable">
                            <tr>
                                <td colspan="4">Loading events...</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>

            <div class="links">
                <a href="/health">Application Health</a>
                <a href="/metrics">Prometheus Metrics</a>
                <a href="/events">Events API</a>
            </div>
        </main>

        <script>
            async function loadEvents() {
                const response = await fetch("/events");
                if (!response.ok) {
                    throw new Error("Unable to load events");
                }

                const result = await response.json();
                const events = result.events;

                document.getElementById("total").textContent = events.length;

                document.getElementById("healthy").textContent =
                    events.filter(e => e.status.toLowerCase() === "healthy").length;

                document.getElementById("warning").textContent =
                    events.filter(e => e.status.toLowerCase() === "warning").length;

                document.getElementById("critical").textContent =
                    events.filter(e => e.status.toLowerCase() === "critical").length;

                const table = document.getElementById("eventsTable");

                if (events.length === 0) {
                    table.innerHTML =
                        '<tr><td colspan="4">No monitoring events found.</td></tr>';
                    return;
                }

                table.innerHTML = events.map(event => {
                    const status = event.status.toLowerCase();
                    const safeName = String(event.event_name).replace(
                        /[&<>"']/g,
                        char => ({
                            "&": "&amp;",
                            "<": "&lt;",
                            ">": "&gt;",
                            '"': "&quot;",
                            "'": "&#39;"
                        })[char]
                    );

                    const safeStatus = String(event.status).replace(
                        /[&<>"']/g,
                        char => ({
                            "&": "&amp;",
                            "<": "&lt;",
                            ">": "&gt;",
                            '"': "&quot;",
                            "'": "&#39;"
                        })[char]
                    );

                    return `
                        <tr>
                            <td>${event.id}</td>
                            <td>${safeName}</td>
                            <td class="status ${status}">
                                ${safeStatus}
                            </td>
                            <td>${new Date(event.created_at).toLocaleString()}</td>
                        </tr>
                    `;
                }).join("");
            }

            document.getElementById("eventForm").addEventListener(
                "submit",
                async function(event) {
                    event.preventDefault();

                    const message = document.getElementById("message");
                    const eventName = document.getElementById("eventName").value;
                    const status = document.getElementById("eventStatus").value;

                    try {
                        const response = await fetch("/events", {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json"
                            },
                            body: JSON.stringify({
                                event_name: eventName,
                                status: status
                            })
                        });

                        const result = await response.json();

                        if (!response.ok) {
                            throw new Error(result.error || "Could not save event");
                        }

                        message.style.color = "green";
                        message.textContent = "Event saved successfully.";

                        document.getElementById("eventForm").reset();
                        await loadEvents();

                    } catch (error) {
                        message.style.color = "red";
                        message.textContent = error.message;
                    }
                }
            );

            loadEvents().catch(error => {
                document.getElementById("eventsTable").innerHTML =
                    '<tr><td colspan="4">Could not load events.</td></tr>';
                document.getElementById("message").textContent = error.message;
            });
        </script>
    </body>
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

    return jsonify({
        "status": "ok" if status_code == 200 else "degraded",
        "database": db_status,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), status_code


@app.post("/events")
def create_event():
    if not DATABASE_URL:
        return jsonify({"error": "Database not configured"}), 503

    data = request.get_json(silent=True) or {}

    event_name = data.get("event_name")
    status = data.get("status")

    if not isinstance(event_name, str) or not event_name.strip():
        return jsonify({"error": "event_name is required"}), 400

    if not isinstance(status, str) or not status.strip():
        return jsonify({"error": "status is required"}), 400

    if status.strip().lower() not in {"healthy", "warning", "critical"}:
        return jsonify({"error": "Invalid status"}), 400

    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
            row = conn.execute(
                """
                INSERT INTO monitoring_events (event_name, status)
                VALUES (%s, %s)
                RETURNING id, event_name, status, created_at;
                """,
                (event_name.strip(), status.strip().title())
            ).fetchone()

        return jsonify({
            "message": "Monitoring event saved",
            "event": {
                "id": row[0],
                "event_name": row[1],
                "status": row[2],
                "created_at": row[3].isoformat()
            }
        }), 201

    except Exception:
        app.logger.exception("Could not save monitoring event")
        return jsonify({"error": "Could not save monitoring event"}), 500


@app.get("/events")
def get_events():
    if not DATABASE_URL:
        return jsonify({"error": "Database not configured"}), 503

    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
            rows = conn.execute(
                """
                SELECT id, event_name, status, created_at
                FROM monitoring_events
                ORDER BY created_at DESC
                LIMIT 100;
                """
            ).fetchall()

        events = [
            {
                "id": row[0],
                "event_name": row[1],
                "status": row[2],
                "created_at": row[3].isoformat()
            }
            for row in rows
        ]

        return jsonify({"events": events})

    except Exception:
        app.logger.exception("Could not retrieve monitoring events")
        return jsonify({"error": "Could not retrieve monitoring events"}), 500


@app.get("/metrics")
def metrics():
    collect_system_metrics()
    return generate_latest(), 200, {
        "Content-Type": CONTENT_TYPE_LATEST
    }


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000"))
    )
