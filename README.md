# Network Observability Platform

Professional distributed network monitoring platform with central control plane, remote agents, live dashboards, alerting, and historical analysis.

## Stack

- Backend: Python 3.11+, FastAPI, asyncio, Uvicorn
- Frontend: React + TailwindCSS + Recharts
- Metrics storage: SQLite (time-series table)
- Messaging: WebSocket live updates
- Alerting: Telegram, Discord, Email (SMTP)
- Monitoring checks: ICMP ping, traceroute, HTTP health, DNS resolution

## Project Structure

```text
network-observability-platform/
  backend/
    app/
      main.py
      api/
      monitoring/
      alerts/
      database/
      services/
      utils/
  agent/
    agent.py
    ping_worker.py
    system_metrics.py
    config.yaml
  frontend/
    src/
      components/
      pages/
      services/
  requirements.txt
  Dockerfile
  docker-compose.yml
```

## Core Capabilities Implemented

- Multi-host monitoring with configurable intervals
- Connectivity, latency, jitter, packet-loss collection
- Outage detection after 3 consecutive ping failures
- Traceroute capture on outage
- DNS + HTTP health checks
- Root-cause suggestions (DNS/routing/congestion/overload heuristics)
- Prometheus endpoint (`/metrics`)
- Agent telemetry ingestion for CPU/memory/disk/network
- JWT auth with role model (`admin`, `viewer`)
- Host CRUD + threshold management
- Structured alert/event logging
- WebSocket live dashboard updates

## Quick Start (Local)

1. Install backend dependencies:

```bash
pip install -r requirements.txt
```

2. Start backend:

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

3. Start frontend:

```bash
cd frontend
npm install
npm run dev
```

4. Open dashboard:

- `http://localhost:5175`

5. Default login accounts:

- admin: `admin` / `admin123`
- viewer: `viewer` / `viewer123`

## Running Remote Agent

1. Configure `agent/config.yaml`:

- `backend_url`: `http://<controller-host>:8000/api/metrics/agent-report`
- `agent_id`: unique ID
- `host_name`: readable node name
- `interval_seconds`: collection interval
- `ping_targets`: list of test IPs/hosts

2. Start agent:

```bash
cd agent
python agent.py
```

## Alert Configuration

Set environment variables for backend:

- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `DISCORD_WEBHOOK_URL`
- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USERNAME`
- `SMTP_PASSWORD`
- `SMTP_TO`

Cooldown logic suppresses repeated alerts for the same state transition within 2 minutes.

## Host Management API

- `GET /api/hosts`
- `POST /api/hosts` (admin)
- `PATCH /api/hosts/{host_id}` (admin)
- `DELETE /api/hosts/{host_id}` (admin)

Useful fields:

- `interval_seconds`
- `packet_loss_threshold`
- `latency_threshold_ms`
- `check_http_url`
- `check_dns_name`

## Metrics and Observability Endpoints

- `GET /api/metrics/latest`
- `GET /api/metrics/series/{host_id}?window_seconds=600`
- `GET /api/metrics/agents`
- `POST /api/metrics/agent-report`
- `GET /api/alerts/logs`
- `GET /metrics` (Prometheus)
- `WS /ws/metrics`

## Docker

```bash
docker compose up --build
```

Services:

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5175`

## Notes

- Current implementation uses SQLite time-series tables.
- Platform is structured for extension to InfluxDB and richer diagnostics/ML anomaly detection.
- Windows desktop notifications can be added in alert dispatcher if required.
