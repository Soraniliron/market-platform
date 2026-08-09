# IDB PRIME — Terraform Development Environment

This directory introduces an isolated **development-only** AWS foundation for the market platform.

## Safety boundary

This phase intentionally does **not** create:

- an ECS service or running application task
- an Application Load Balancer
- RDS/PostgreSQL
- NAT gateways
- Route 53 records
- production resources
- GitHub-to-AWS deployment credentials
- any automatic `terraform apply`

The existing application runtime and business logic remain untouched.

## Resources defined

- VPC
- two public subnets across availability zones
- internet gateway and public route table
- application security group with **no inbound rule**
- private ECR repository with image scanning and immutable tags
- ECS cluster with Container Insights
- CloudWatch log group with finite retention

## Validation only

The accompanying GitHub Actions workflow runs:

```bash
terraform fmt -check
terraform init -backend=false
terraform validate
```

It never runs `terraform plan` against an AWS account and never runs `terraform apply`.

## Local review

```bash
cd infra/terraform/environments/dev
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform fmt -check
terraform validate
```

Only after reviewing the plan and AWS costs should a human intentionally run:

```bash
terraform plan
```

Do not run `terraform apply` as part of Phase 2.
