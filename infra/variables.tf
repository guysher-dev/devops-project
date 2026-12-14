variable "region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "cluster_name" {
  description = "Name of the EKS cluster"
  type        = string
  default     = "devops-project"
}

variable "cluster_version" {
  description = "Kubernetes version of the cluster"
  type        = string
  default     = "1.37"
}

variable "node_type" {
  description = "EC2 type of the worker nodes"
  type        = string
  default     = "t3.medium"
}

variable "node_count" {
  description = "Number of worker nodes"
  type        = number
  default     = 2
}

variable "github_repo" {
  description = "The repository as it appears in GitHub's ID token: owner@id/repo@id"
  type        = string
  default     = "guysher-dev@161312826/devops-project@1425915924"
}

variable "namespaces" {
  description = "The namespaces the pipeline may change: staging and production"
  type        = list(string)
  default     = ["web-staging", "web"]
}

variable "create_github_oidc_provider" {
  description = "false when the account already has the GitHub identity provider"
  type        = bool
  default     = false
}

variable "budget_email" {
  description = "E-mail that gets the budget alert"
  type        = string
}
