
# ==========================================
# AWS Configuration
# ==========================================

variable "aws_region" {
  description = "AWS region for FlightOps"
  type        = string
  default     = "eu-north-1"
}

# ==========================================
# Project Configuration
# ==========================================

variable "project_name" {
  description = "Name of the FlightOps project"
  type        = string
  default     = "flightops"
}

# ==========================================
# VPC Configuration
# ==========================================

variable "vpc_cidr" {
  description = "CIDR block for the FlightOps VPC"
  type        = string
  default     = "10.0.0.0/16"
}

# ==========================================
# First Availability Zone
# ==========================================

variable "availability_zone" {
  description = "Availability Zone for the initial network"
  type        = string
  default     = "eu-north-1a"
}

variable "public_subnet_cidr" {
  description = "CIDR block for the public subnet"
  type        = string
  default     = "10.0.1.0/24"
}

variable "private_subnet_cidr" {
  description = "CIDR block for the private subnet"
  type        = string
  default     = "10.0.2.0/24"
}

# ==========================================
# Second Availability Zone
# ==========================================

variable "availability_zone_2" {
  description = "Availability Zone for the second network"
  type        = string
  default     = "eu-north-1b"
}

variable "public_subnet_2_cidr" {
  description = "CIDR block for the second public subnet"
  type        = string
  default     = "10.0.3.0/24"
}

variable "private_subnet_2_cidr" {
  description = "CIDR block for the second private subnet"
  type        = string
  default     = "10.0.4.0/24"
}

# ==========================================
# EKS Cluster Configuration
# ==========================================

variable "eks_cluster_name" {
  description = "Name of the EKS cluster"
  type        = string
  default     = "flightops-eks"
}

variable "eks_cluster_public_access_cidrs" {
  description = "Allowed public IP addresses to access EKS API"
  type        = list(string)
# Set locally in terraform.tfvars (not committed).
}

# ==========================================
# EKS Worker Nodes Configuration
# ==========================================

variable "eks_node_instance_type" {
  description = "EC2 instance type for EKS worker nodes"
  type        = string
  default     = "t3.small"
}

variable "eks_node_desired_size" {
  description = "Desired number of worker nodes"
  type        = number
  default     = 2
}

variable "eks_node_min_size" {
  description = "Minimum number of worker nodes"
  type        = number
  default     = 1
}

variable "eks_node_max_size" {
  description = "Maximum number of worker nodes"
  type        = number
  default     = 2
}
