# IT Operations Monitoring Portal

A learning and portfolio project for IT operations, DevOps, and observability.

## Planned stack
- Python + Flask application
- PostgreSQL database
- Docker Compose for local development
- Prometheus for metrics collection
- Grafana for dashboards
- GitHub Actions for CI/CD
- Azure Linux VM deployment (later stage)

## Current milestone
**Milestone 1 — Local application and monitoring foundation.**

The application exposes:
- `/` — monitoring portal
- `/health` — application and database health check
- `/events` — monitoring event API
- `/metrics` — Prometheus metrics

### Python application metrics

The Flask application uses `psutil` and the Prometheus Python client to expose:
- `itops_cpu_usage_percent` — CPU utilisation reported by psutil
- `itops_memory_usage_percent` — memory utilisation reported by psutil
- `itops_memory_used_bytes` — resident memory of the Python process
- `itops_disk_usage_percent` and `itops_disk_used_bytes` — filesystem usage
- `itops_application_uptime_seconds` — worker process uptime
- `itops_database_up` — PostgreSQL connectivity (1=up, 0=down)
- `itops_http_requests_total` — request count by method and endpoint
- `itops_http_request_duration_seconds` — request latency histogram

Example PromQL:
```promql
itops_cpu_usage_percent
itops_memory_usage_percent
itops_memory_used_bytes / 1024 / 1024
rate(itops_http_requests_total[5m])
```

Note: these are application-process and container-visible metrics, not a replacement for node_exporter or cAdvisor host/container monitoring.

## Run locally with Docker

1. Copy `.env.example` to `.env`.
2. Review the local development values. Do not commit real passwords or secrets.
3. Run:

```bash
docker compose up --build -d
```

4. Open:
   - Portal: http://localhost:5000
   - Health: http://localhost:5000/health
   - Prometheus: http://localhost:9090
   - Grafana: http://localhost:3000

Grafana's initial local credentials are set through `GRAFANA_ADMIN_USER` and `GRAFANA_ADMIN_PASSWORD` in `.env`. Change them before exposing Grafana beyond your local machine.

Stop the stack with `docker compose down`. This preserves the named PostgreSQL volume. To remove data, a separate explicit volume-removal command would be required.

## Next milestones
1. Add authentication and role-based access.
2. Add asset inventory, service desk tickets, and audit logs.
3. Add host and network monitoring agents.
4. Create Grafana dashboards and alert rules.
5. Add automated tests and GitHub Actions CI.
6. Publish a container image and deploy to Azure.

## Safety
This project is independent of your other repositories and containers. Keep credentials in the local `.env` file and never commit it.

<!-- CI/CD deployment test -->
