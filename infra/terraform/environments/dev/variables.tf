variable "project_name" {
  description = "Project identifier used for AWS resource names and tags."
  type        = string
  default     = "idb-prime"
}

variable "environment" {
  description = "Deployment environment. This configuration is intentionally dev-only."
  type        = string
  default     = "dev"

  validation {
    condition     = var.environment == "dev"
    error_message = "Phase 2 is intentionally restricted to the dev environment."
  }
}

variable "aws_region" {
  description = "AWS region for development resources."
  type        = string
  default     = "eu-central-1"
}

variable "vpc_cidr" {
  description = "CIDR block for the isolated development VPC."
  type        = string
  default     = "10.42.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "CIDR blocks for public development subnets."
  type        = list(string)
  default     = ["10.42.10.0/24", "10.42.20.0/24"]
}

variable "log_retention_days" {
  description = "CloudWatch retention period for development logs."
  type        = number
  default     = 14
}
