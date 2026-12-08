output "vpc_id" {
  description = "FlightOps VPC ID"
  value       = aws_vpc.flightops_vpc.id
}

output "public_subnet_ids" {
  description = "All public subnet IDs"
  value = [
    aws_subnet.public.id,
    aws_subnet.public_2.id
  ]
}

output "private_subnet_ids" {
  description = "All private subnet IDs"
  value = [
    aws_subnet.private.id,
    aws_subnet.private_2.id
  ]
}

output "eks_cluster_name" {
  description = "EKS Cluster Name"
  value       = aws_eks_cluster.flightops.name
}

output "eks_cluster_endpoint" {
  description = "EKS Cluster API Endpoint"
  value       = aws_eks_cluster.flightops.endpoint
}

output "eks_node_group_name" {
  description = "EKS Node Group Name"
  value       = aws_eks_node_group.flightops.node_group_name
}

output "ecr_repository_url" {
  description = "FlightOps ECR Repository URL"
  value       = aws_ecr_repository.flightops.repository_url
}
