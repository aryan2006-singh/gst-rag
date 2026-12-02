variable "region" {
  description = "AWS region. ap-south-1 is Mumbai."
  type        = string
  default     = "ap-south-1"
}

variable "name" {
  description = "Prefix for resource names."
  type        = string
  default     = "gst-rag"
}

variable "alert_email" {
  description = "Email that receives budget and error alerts. AWS sends a confirmation link you must click."
  type        = string
}

variable "monthly_budget_usd" {
  description = "Monthly cost limit for the whole account that the budget alerts on."
  type        = number
  default     = 5
}

variable "github_repo" {
  description = "GitHub repository (owner/name) allowed to deploy through OIDC."
  type        = string
  default     = "aryan2006-singh/gst-rag"
}

variable "github_deploy_branch" {
  description = "Only workflow runs on this branch may assume the deploy role."
  type        = string
  default     = "master"
}

variable "create_github_oidc_provider" {
  description = "Set to false if the account already has the token.actions.githubusercontent.com OIDC provider (there can be only one)."
  type        = bool
  default     = true
}

variable "image_tag" {
  description = "ECR image tag for the first deploy. Later deploys are done by GitHub Actions, which ignores this."
  type        = string
  default     = "latest"
}

variable "memory_mb" {
  description = "Lambda memory. The torch models need a few GB; CPU scales with memory."
  type        = number
  default     = 4096
}

variable "timeout_s" {
  description = "Lambda timeout. Covers the slow first request while the models load."
  type        = number
  default     = 60
}

variable "reserved_concurrency" {
  description = "Cap on simultaneous executions, which caps worst-case spend if the public URL is hammered. Use -1 for no cap. New accounts often have a low account limit; AWS requires 10 unreserved, so a cap only works above that."
  type        = number
  default     = -1
}

variable "log_retention_days" {
  type    = number
  default = 14
}
