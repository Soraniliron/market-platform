# AWS Development Foundation

## Purpose

Phase 2 adds Infrastructure as Code around the existing market platform without changing application behavior.

## Proposed development path

```text
GitHub
  |
  | CI / Terraform validation only
  v
ECR (container registry)
  |
  | future phase
  v
ECS Fargate
  |
  +---- CloudWatch Logs / Container Insights
  |
  +---- PostgreSQL / RDS (future phase)
```

## Current Phase 2 boundary

The Terraform configuration defines the network foundation, ECR, an empty ECS cluster, CloudWatch logging, and a locked-down application security group.

No application is deployed and no production environment is represented by this code.

## Why this approach

1. Infrastructure is introduced independently from business logic.
2. Every addition is removable without restructuring the application.
3. CI validates Terraform syntax before cloud credentials are introduced.
4. Cost-bearing components such as NAT gateways, load balancers and RDS are intentionally deferred.
5. Production deployment remains a deliberate later decision.
