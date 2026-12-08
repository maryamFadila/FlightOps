
# ==========================================
# VPC
# ==========================================

resource "aws_vpc" "flightops_vpc" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name    = "${var.project_name}-vpc"
    Project = var.project_name
  }
}

# ==========================================
# Public Subnet 1
# ==========================================

resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.flightops_vpc.id
  cidr_block              = var.public_subnet_cidr
  availability_zone       = var.availability_zone
  map_public_ip_on_launch = true

  tags = {
    Name                                  = "${var.project_name}-public-subnet"
    Project                               = var.project_name
    Type                                  = "Public"
    "kubernetes.io/role/elb"              = "1"
    "kubernetes.io/cluster/flightops-eks" = "shared"
  }
}

# ==========================================
# Private Subnet 1
# ==========================================

resource "aws_subnet" "private" {
  vpc_id                  = aws_vpc.flightops_vpc.id
  cidr_block              = var.private_subnet_cidr
  availability_zone       = var.availability_zone
  map_public_ip_on_launch = false

  tags = {
    Name                                  = "${var.project_name}-private-subnet"
    Project                               = var.project_name
    Type                                  = "Private"
    "kubernetes.io/role/internal-elb"     = "1"
    "kubernetes.io/cluster/flightops-eks" = "shared"
  }
}

# ==========================================
# Internet Gateway
# ==========================================

resource "aws_internet_gateway" "flightops_vpc" {
  vpc_id = aws_vpc.flightops_vpc.id

  tags = {
    Name    = "${var.project_name}-igw"
    Project = var.project_name
  }
}

# ==========================================
# Public Route Table
# ==========================================

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.flightops_vpc.id

  tags = {
    Name    = "${var.project_name}-public-rt"
    Project = var.project_name
  }
}

resource "aws_route" "public_internet" {
  route_table_id         = aws_route_table.public.id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.flightops_vpc.id
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

# ==========================================
# Elastic IP
# ==========================================

resource "aws_eip" "nat" {
  domain = "vpc"

  tags = {
    Name    = "${var.project_name}-nat-eip"
    Project = var.project_name
  }
}

# ==========================================
# NAT Gateway
# ==========================================

resource "aws_nat_gateway" "flightops_vpc" {
  allocation_id = aws_eip.nat.id
  subnet_id     = aws_subnet.public.id

  depends_on = [
    aws_internet_gateway.flightops_vpc
  ]

  tags = {
    Name    = "${var.project_name}-nat"
    Project = var.project_name
  }
}

# ==========================================
# Private Route Table
# ==========================================

resource "aws_route_table" "private" {
  vpc_id = aws_vpc.flightops_vpc.id

  tags = {
    Name    = "${var.project_name}-private-rt"
    Project = var.project_name
  }
}

resource "aws_route" "private_internet" {
  route_table_id         = aws_route_table.private.id
  destination_cidr_block = "0.0.0.0/0"
  nat_gateway_id         = aws_nat_gateway.flightops_vpc.id
}

resource "aws_route_table_association" "private" {
  subnet_id      = aws_subnet.private.id
  route_table_id = aws_route_table.private.id
}

# ==========================================
# Public Subnet 2
# ==========================================

resource "aws_subnet" "public_2" {
  vpc_id                  = aws_vpc.flightops_vpc.id
  cidr_block              = var.public_subnet_2_cidr
  availability_zone       = var.availability_zone_2
  map_public_ip_on_launch = true

  tags = {
    Name                                  = "${var.project_name}-public-subnet-2"
    Project                               = var.project_name
    Type                                  = "Public"
    "kubernetes.io/role/elb"              = "1"
    "kubernetes.io/cluster/flightops-eks" = "shared"
  }
}

# ==========================================
# Private Subnet 2
# ==========================================

resource "aws_subnet" "private_2" {
  vpc_id                  = aws_vpc.flightops_vpc.id
  cidr_block              = var.private_subnet_2_cidr
  availability_zone       = var.availability_zone_2
  map_public_ip_on_launch = false

  tags = {
    Name                                  = "${var.project_name}-private-subnet-2"
    Project                               = var.project_name
    Type                                  = "Private"
    "kubernetes.io/role/internal-elb"     = "1"
    "kubernetes.io/cluster/flightops-eks" = "shared"
  }
}

# ==========================================
# Route Table Associations - Subnet 2
# ==========================================

resource "aws_route_table_association" "public_2" {
  subnet_id      = aws_subnet.public_2.id
  route_table_id = aws_route_table.public.id
}

resource "aws_route_table_association" "private_2" {
  subnet_id      = aws_subnet.private_2.id
  route_table_id = aws_route_table.private.id
}
