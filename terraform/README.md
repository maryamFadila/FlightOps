# FlightOps Infrastructure

Terraform configuration for AWS infrastructure.

## Resources
- VPC and networking
- Amazon EKS cluster and worker nodes
- Amazon ECR repository
- IAM roles and policies
- EBS CSI driver
- GitHub Actions OIDC authentication

## Requirements
- Terraform
- AWS CLI
- AWS credentials with required permissions

## Configuration
Copy the example variables file:

    cp terraform.tfvars.example terraform.tfvars

Edit terraform.tfvars with your own values.
Never commit credentials, terraform.tfvars, or state files.

## Validate and plan

    terraform init
    terraform validate
    terraform plan

Review the plan and its AWS cost impact before applying.

## Apply

    terraform apply
