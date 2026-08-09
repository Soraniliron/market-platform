# IDB PRIME — DevOps Upgrade Roadmap

## Safety Rule

The market-platform repository is an active product. DevOps work must be additive and reversible.

### Do not change during the DevOps upgrade
- Trading and decision logic
- Engines and scoring logic
- Scanner behavior
- Scheduler business rules
- Market-data calculations
- Entry/exit logic
- Existing production credentials or secrets

## Phase 1 — CI & Repository Presentation
- [x] Add non-deploying CI workflow
- [x] Add Docker build validation
- [x] Add dependency security audit
- [x] Add secret scanning
- [ ] Validate test requirements in CI
- [ ] Add status badges after first successful runs
- [ ] Update main README to reflect the real repository structure

## Phase 2 — Infrastructure as Code
- [ ] Create `infra/terraform`
- [ ] Create isolated `dev` environment
- [ ] AWS networking
- [ ] Container registry
- [ ] Compute service
- [ ] Managed PostgreSQL
- [ ] IAM least-privilege roles
- [ ] Secrets management

## Phase 3 — AWS Development Deployment
- [ ] Build and tag image
- [ ] Push image to registry
- [ ] Deploy only to isolated development environment
- [ ] Add manual approval before any production path exists

## Phase 4 — Observability
- [ ] Health/readiness endpoints validation
- [ ] Centralized structured logs
- [ ] Application and infrastructure metrics
- [ ] Failure alarms
- [ ] Scanner/scheduler execution visibility

## Phase 5 — Portfolio Polish
- [ ] Architecture diagram
- [ ] CI/CD diagram
- [ ] Terraform documentation
- [ ] Deployment documentation
- [ ] Screenshots of successful Actions runs
- [ ] Final profile README

## Rollback Principle

Every DevOps change should be introduced in a dedicated commit or pull request so it can be reverted independently from product development.
