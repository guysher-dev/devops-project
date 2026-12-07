output "AWS_ROLE_ARN" {
  value = aws_iam_role.pipeline.arn
}

output "AWS_REGION" {
  value = var.region
}

output "EKS_CLUSTER" {
  value = module.eks.cluster_name
}
