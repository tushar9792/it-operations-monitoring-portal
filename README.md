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

The first version exposes:
- `/` — simple portal landing page
- `/health` — application and database health check
- `/metrics` — Prometheus metrics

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
