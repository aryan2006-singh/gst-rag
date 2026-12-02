output "function_url" {
  value = aws_lambda_function_url.app.function_url
}

output "ecr_repository_url" {
  value = aws_ecr_repository.app.repository_url
}

output "github_deploy_role_arn" {
  description = "Set this as the AWS_ROLE_ARN repository variable in GitHub."
  value       = aws_iam_role.github_deploy.arn
}

output "function_name" {
  value = aws_lambda_function.app.function_name
}

output "log_group" {
  value = aws_cloudwatch_log_group.app.name
}
