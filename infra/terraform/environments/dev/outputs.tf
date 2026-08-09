output "vpc_id" {
  description = "Development VPC ID."
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "Development public subnet IDs."
  value       = aws_subnet.public[*].id
}

output "app_security_group_id" {
  description = "Security group reserved for the future ECS service."
  value       = aws_security_group.app.id
}

output "ecr_repository_url" {
  description = "ECR repository URL for future development image pushes."
  value       = aws_ecr_repository.app.repository_url
}

output "ecs_cluster_name" {
  description = "Development ECS cluster name."
  value       = aws_ecs_cluster.main.name
}

output "cloudwatch_log_group" {
  description = "CloudWatch log group reserved for the future ECS task."
  value       = aws_cloudwatch_log_group.app.name
}
