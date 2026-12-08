# GitHub Actions OIDC Provider
resource "aws_iam_openid_connect_provider" "github" {
  url = "https://token.actions.githubusercontent.com"

  client_id_list = [
    "sts.amazonaws.com"
  ]

  tags = {
    Name    = "flightops-github-oidc"
    Project = var.project_name
  }
}

# Current AWS Account
data "aws_caller_identity" "current" {}

# IAM Role assumed by GitHub Actions
resource "aws_iam_role" "github_actions_ecr" {
  name        = "flightops-github-actions-ecr"
  description = "Allow FlightOps GitHub Actions to push images to ECR"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Effect = "Allow"

      Principal = {
        Federated = aws_iam_openid_connect_provider.github.arn
      }

      Action = "sts:AssumeRoleWithWebIdentity"

      Condition = {
        StringEquals = {
          "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
          "token.actions.githubusercontent.com:sub" = "repo:maryamFadila/FlightOps:ref:refs/heads/main"
        }
      }
    }]
  })

  tags = {
    Name    = "flightops-github-actions-ecr"
    Project = var.project_name
  }
}

# Least-privilege ECR push permissions
resource "aws_iam_role_policy" "github_actions_ecr" {
  name = "flightops-ecr-push-policy"
  role = aws_iam_role.github_actions_ecr.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Effect = "Allow"

        Action = [
          "ecr:GetAuthorizationToken"
        ]

        Resource = "*"
      },
      {
        Effect = "Allow"

        Action = [
          "ecr:BatchCheckLayerAvailability",
          "ecr:BatchGetImage",
          "ecr:CompleteLayerUpload",
          "ecr:InitiateLayerUpload",
          "ecr:PutImage",
          "ecr:UploadLayerPart"
        ]

        Resource = "arn:aws:ecr:${var.aws_region}:${data.aws_caller_identity.current.account_id}:repository/flightops-ingestion"
      }
    ]
  })
}

output "github_actions_ecr_role_arn" {
  description = "IAM Role ARN for GitHub Actions ECR access"
  value       = aws_iam_role.github_actions_ecr.arn
}
