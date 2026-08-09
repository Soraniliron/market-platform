# IDB PRIME

[![CI](https://github.com/Soraniliron/market-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Soraniliron/market-platform/actions/workflows/ci.yml)
[![Security](https://github.com/Soraniliron/market-platform/actions/workflows/security.yml/badge.svg)](https://github.com/Soraniliron/market-platform/actions/workflows/security.yml)
[![Terraform Check](https://github.com/Soraniliron/market-platform/actions/workflows/terraform-check.yml/badge.svg)](https://github.com/Soraniliron/market-platform/actions/workflows/terraform-check.yml)

A modular, production-oriented financial market analytics platform built with Python, FastAPI, PostgreSQL, Docker and Infrastructure as Code.

> **Status:** Active Development

## Overview

IDB PRIME is a modular backend platform for collecting, processing and analyzing financial market data.

The system is designed around independently testable components for market-data ingestion, analytics, decision logic, scheduling, execution workflows, health monitoring and operational observability.

The repository also demonstrates DevOps practices including automated CI validation, container build verification, dependency auditing, secret scanning and Terraform-based AWS development infrastructure.

## Architecture

```text
Market Data
    |
Providers / Importer
    |
PostgreSQL
    |
Analytics / Engines
    |
Decision / Signals
    |
Execution / API

Supporting services:
Scheduler | Tracking | Health | Metrics | Logging | Notifications
```

Infrastructure and operational concerns are kept separate from application logic.

## Core Components

| Component | Responsibility |
| --- | --- |
| `api/` | FastAPI application layer |
| `providers/` | External market-data providers |
| `importer/` | Data ingestion workflows |
| `database/` | Persistence layer |
| `engines/` | Market-analysis engines |
| `earnings/` | Earnings-related processing |
| `decision/` | Decision and ranking logic |
| `signals/` | Signal generation |
| `scanner/` | Market scanning workflows |
| `scheduler/` | Scheduled/background jobs |
| `execution/` | Execution workflow components |
| `tracking/` | State and result tracking |
| `notifications/` | Notification workflows |
| `health/` | Application health checks |
| `metrics/` | Operational metrics |
| `logs/` | Structured logging support |
| `integration/` | Integration components |
| `tests/` | Automated test suites |

## Tech Stack

| Technology | Purpose |
| --- | --- |
| Python | Backend and analytics |
| FastAPI | REST API |
| PostgreSQL | Persistent data storage |
| Docker | Application containerization |
| Docker Compose | Local service orchestration |
| GitHub Actions | CI and automated validation |
| Terraform | Infrastructure as Code |
| AWS | Development cloud infrastructure target |
| Polygon.io | Market-data provider |
| Git / GitHub | Version control and collaboration |

## DevOps & CI

Pull requests can be automatically validated before merge. Current checks include Python validation, Docker build validation, dependency security auditing, secret scanning, and Terraform format/validation.

The workflows perform validation only. They do not automatically deploy the application or run `terraform apply`.

```text
.github/workflows/
├── ci.yml
├── security.yml
└── terraform-check.yml
```

## Infrastructure as Code

AWS development infrastructure is defined with Terraform under:

```text
infra/
└── terraform/
    └── environments/
        └── dev/
```

The current DEV foundation defines networking, an ECR container registry, an ECS cluster foundation, CloudWatch logging and security controls. Terraform changes are validated automatically in CI; automatic infrastructure deployment is intentionally disabled.

See [`docs/architecture/AWS_DEV_FOUNDATION.md`](docs/architecture/AWS_DEV_FOUNDATION.md) for details.

## Security

Repository safeguards include dependency security auditing, secret scanning, environment configuration kept outside source control, Terraform validation, and no automatic production deployment.

Secrets and credentials must never be committed. Use `.env.example` as the configuration template.

## Local Development

Requirements: Docker, Docker Compose and Git.

```bash
git clone https://github.com/Soraniliron/market-platform.git
cd market-platform
cp .env.example .env
docker compose up --build
```

## Testing

Automated tests are organized by platform component:

```text
tests/
├── earnings/
├── execution/
├── health/
├── integration/
├── logs/
├── metrics/
├── notifications/
├── providers/
├── scanner/
├── scheduler/
└── tracking/
```

## Repository Structure

```text
market-platform/
├── .github/workflows/       # CI and security automation
├── api/                     # FastAPI layer
├── config/                  # Application configuration
├── database/                # Persistence
├── decision/                # Decision logic
├── docs/                    # Architecture and DevOps documentation
├── earnings/                # Earnings workflows
├── engines/                 # Analytics engines
├── execution/               # Execution workflows
├── health/                  # Health checks
├── importer/                # Data ingestion
├── infra/terraform/         # Infrastructure as Code
├── integration/             # Integrations
├── logs/                    # Logging
├── metrics/                 # Metrics
├── notifications/           # Notifications
├── providers/               # Market-data providers
├── scanner/                 # Market scanner
├── scheduler/               # Scheduled jobs
├── signals/                 # Signal generation
├── tests/                   # Automated tests
├── tracking/                # Tracking workflows
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Engineering Principles

- Modular architecture
- Automated validation before merge
- Infrastructure as Code
- Reproducible containerized environments
- Separation of application and infrastructure concerns
- Security checks as part of CI
- Health, logging and metrics components
- Incremental infrastructure changes isolated from application logic

## Roadmap

- [x] Docker environment
- [x] FastAPI backend
- [x] PostgreSQL
- [x] Background scheduler
- [x] Structured logging
- [x] Market-data provider integration
- [x] Modular analytics architecture
- [x] Automated test structure
- [x] GitHub Actions CI
- [x] Docker build validation
- [x] Dependency security auditing
- [x] Secret scanning
- [x] Terraform validation
- [x] AWS DEV infrastructure foundation
- [ ] DEV cloud deployment
- [ ] Container registry deployment pipeline
- [ ] Centralized cloud monitoring
- [ ] Staging environment
- [ ] Controlled CD pipeline

## Documentation

Additional engineering documentation is available under [`docs/`](docs/). The DevOps roadmap is documented in [`docs/DEVOPS_ROADMAP.md`](docs/DEVOPS_ROADMAP.md).

## Project Status

IDB PRIME is under active development. Infrastructure and deployment capabilities are introduced incrementally so operational improvements can be validated without disrupting existing application behavior.

## License

Copyright © 2026. All rights reserved.

This repository is publicly visible for portfolio and development purposes. No open-source license is granted unless explicitly stated otherwise.
