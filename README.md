# Self-Healing DevOps Platform

A containerized Flask-based monitoring and self-healing platform that monitors application health, records monitoring history, tracks incidents, and supports controlled Docker container recovery.

## Project Overview

The Self-Healing DevOps Platform demonstrates how DevOps practices can be used to monitor application availability, detect failures, maintain operational history, and perform controlled recovery.

The platform consists of:

- Flask REST API for health checks and monitoring data.
- Background monitoring worker for automatic health checks.
- SQLite for persistent monitoring history and incident records.
- Docker and Docker Compose for containerized deployment.
- Controlled Docker recovery with an explicit container allowlist.
- GitHub Actions for automated testing and security scanning.
- Trivy for Docker image vulnerability scanning.
- GitHub Container Registry (GHCR) for publishing verified images.

## Architecture

```mermaid
flowchart TD
    A[GitHub Push / Pull Request] --> B[GitHub Actions]
    B --> C[Automated Tests]
    C --> D[Dependency Audit - pip-audit]
    D --> E[Docker Image Build]
    E --> F[Trivy Image Scan]
    F --> G{Push to main?}
    G -->|Yes| H[Publish Image to GHCR]
    G -->|No| I[CI Complete]
    H --> I

    subgraph Runtime
        J[Docker Compose] --> K[Flask API]
        J --> L[Monitoring Worker]
        L -->|Health Checks| K
        L --> M[(Shared SQLite Volume)]
        K --> M
        L --> N[Incident Detection]
        N --> O[Recovery Policy]
        O --> P[Allowlisted Docker Recovery]
    end
```

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Application server | Gunicorn |
| Monitoring | Custom Python monitoring services |
| Database | SQLite |
| Containerization | Docker |
| Orchestration | Docker Compose |
| CI/CD | GitHub Actions |
| Dependency scanning | pip-audit |
| Container scanning | Trivy |
| Container registry | GitHub Container Registry |
| Testing | pytest |

## Features

### 1. Application Health Monitoring

- HTTP health checks.
- Configurable monitoring intervals.
- Response-time measurement.
- Healthy and unhealthy status tracking.
- Consecutive failure detection.

### 2. Automatic Monitoring Worker

A separate background worker periodically checks the configured application endpoint.

- Default monitoring interval: 30 seconds.
- Runs independently of the Flask API.
- Uses graceful shutdown handling.
- Shares persistent monitoring storage with the API.

### 3. Persistent Monitoring History

SQLite stores monitoring records across application and container restarts.

- Health-check history.
- Service names and timestamps.
- Response times and status codes.
- Latest monitoring status.

### 4. Incident Management

- Incident creation after consecutive failures.
- Incident status tracking.
- Incident resolution.
- Persistent incident records.

### 5. Controlled Self-Healing

The recovery system supports Docker container recovery through:

- Explicit container allowlisting.
- Recovery enablement policy.
- Maximum recovery attempts.
- Cooldown configuration.
- Post-recovery health verification.

**Safety:** Recovery is disabled by default. It must be explicitly enabled and configured with an approved container allowlist.

### 6. Live Monitoring API

The live dashboard endpoint provides current service health and monitoring metrics using actual monitoring records rather than demo data.

### 7. CI/CD and Security

The GitHub Actions workflow performs:

1. Repository checkout.
2. Python environment setup.
3. Dependency installation.
4. Automated pytest execution.
5. Python dependency audit using pip-audit.
6. Docker image build.
7. Trivy vulnerability scan for HIGH and CRITICAL vulnerabilities.
8. GHCR image publishing on pushes to the `main` branch.

## Project Structure

```text
self-healing-devops-platform/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── app/
│   ├── monitoring/
│   │   ├── health_checker.py
│   │   ├── history_store.py
│   │   ├── incident_manager.py
│   │   ├── metrics_service.py
│   │   ├── monitor_runner.py
│   │   ├── monitor_service.py
│   │   ├── monitoring_factory.py
│   │   ├── sqlite_history_store.py
│   │   ├── sqlite_incident_manager.py
│   │   └── worker.py
│   │
│   ├── recovery/
│   │   ├── docker_recovery_action.py
│   │   ├── recovery_coordinator.py
│   │   └── recovery_policy.py
│   │
│   ├── __init__.py
│   ├── routes.py
│   └── demo_data.py
│
├── scripts/
│   ├── run_recovery_demo.py
│   └── self_healing_demo.py
│
├── tests/
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── run.py
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.14
- Docker Engine
- Docker Compose
- Git

### 1. Clone the repository

```bash
git clone https://github.com/ManojK070603/self-healing-devops-platform.git

cd self-healing-devops-platform
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run automated tests

```bash
python -m pytest -q
```

### 5. Run the application locally

```bash
python run.py
```

The local Flask development server runs at:

`http://127.0.0.1:5001`

Health endpoint:

`http://127.0.0.1:5001/health`

## Docker Compose Deployment

Build and start the API and monitoring worker:

```bash
docker compose up -d --build
```

Check running containers:

```bash
docker compose ps
```

View monitoring worker logs:

```bash
docker compose logs -f monitor
```

View API logs:

```bash
docker compose logs -f api
```

Stop the services:

```bash
docker compose down
```

The SQLite database is stored in a named Docker volume called `monitoring-data`, allowing monitoring records to persist when containers are recreated.

**Important:** Do not use `docker compose down -v` if you want to preserve the monitoring database.

The API is available at:

`http://127.0.0.1:5002`

## API Endpoints

### Application endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API welcome response |
| GET | `/health` | Application health check |

### Live monitoring endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/dashboard/live` | Live service status and metrics |
| GET | `/api/monitoring/metrics?service=platform-api` | Metrics for a specific service |
| GET | `/api/incidents` | Persistent incident records |
| POST | `/api/monitoring/check` | Trigger an immediate monitoring check |

### Demo-data endpoints

The following endpoints currently return sample data from `app/demo_data.py`:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/dashboard` | Sample dashboard summary |
| GET | `/api/deployments` | Sample deployment information |
| GET | `/api/metrics` | Sample metrics |
| GET | `/api/security-scans` | Sample security scan information |

### Example requests

Check application health:

```bash
curl http://127.0.0.1:5002/health
```

Get live dashboard information:

```bash
curl http://127.0.0.1:5002/api/dashboard/live
```

Get monitoring metrics:

```bash
curl "http://127.0.0.1:5002/api/monitoring/metrics?service=platform-api"
```

Get incidents:

```bash
curl http://127.0.0.1:5002/api/incidents
```

Trigger an immediate monitoring check:

```bash
curl -X POST http://127.0.0.1:5002/api/monitoring/check
```

## Self-Healing Demonstration

The recovery demonstration intentionally stops an approved Nginx test container, detects consecutive health-check failures, and attempts to restart that container.

**Run this only with the dedicated test container. Do not use production containers.**

### 1. Start the Nginx test container

```bash
docker run -d \
  --name self-healing-test-container \
  -p 8088:80 \
  nginx:alpine
```

### 2. Verify Nginx

```bash
curl http://127.0.0.1:8088/
```

### 3. Run the recovery demonstration

From the project root, with the Python environment activated:

```bash
python -m scripts.run_recovery_demo
```

### 4. Expected demonstration flow

1. Verify that Nginx is healthy.
2. Stop the approved Nginx test container.
3. Perform three consecutive health checks.
4. Create an incident after the failure threshold is reached.
5. Execute the configured Docker recovery action.
6. Verify the recovered container through HTTP health checks.
7. Display incident and monitoring history.

### 5. Clean up the test container

```bash
docker rm -f self-healing-test-container
```

The demonstration uses a separate in-memory incident manager and monitoring history store. It is independent of the Compose deployment's persistent monitoring database.

## Testing

Run the complete test suite:

```bash
python -m pytest -v
```

The project has **87 passing automated tests** at the time of this documentation update.

Tests cover:

- Health checking.
- Monitoring services.
- Monitoring history.
- SQLite history persistence.
- Incident management.
- SQLite incident persistence.
- Monitoring metrics.
- Monitoring runner.
- Recovery policy.
- Recovery coordinator.
- Docker recovery action.
- API routes.

## Security Considerations

- Docker image runs as a non-root application user.
- Python dependencies are audited using pip-audit.
- Container images are scanned using Trivy.
- HIGH and CRITICAL vulnerability findings can fail the CI pipeline.
- Docker recovery requires an explicit container allowlist.
- Recovery is disabled by default.
- SQLite database files are excluded from Git.

## Container Image

The CI workflow publishes verified images to GitHub Container Registry on successful pushes to `main`.

```text
ghcr.io/manojk070603/self-healing-devops-platform:latest
```

Run the Compose deployment from the repository to build and start the complete API and monitoring worker setup.

## Future Improvements

- Interactive web-based monitoring dashboard.
- Authentication and role-based access control.
- Alert notifications through email or messaging services.
- Additional monitored services.
- Improved monitoring worker health reporting.
- Deployment history and richer operational analytics.
- Configurable monitoring and recovery policies.

## Author

**Manoj Khandekar**

GitHub: https://github.com/ManojK070603/

Project: [Self-Healing DevOps Platform](https://github.com/ManojK070603/self-healing-devops-platform)
