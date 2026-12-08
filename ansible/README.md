# FlightOps - Ansible Automation

## Overview
Ansible automates the preparation of the control node,
connection to AWS EKS, and deployment of the FlightOps application.

## Requirements
- AWS CLI
- Terraform
- kubectl
- Ansible
- Python Kubernetes client
- kubernetes.core Ansible collection

## Configuration
Shared variables are stored in:
group_vars/control.yml

## Playbooks
- setup.yml: Checks the control node prerequisites.
- connect.yml: Configures kubectl access to AWS EKS.
- deploy.yml: Creates the application namespace and deploys Kubernetes manifests.

## Execution Order

### 1. Verify prerequisites
ansible-playbook playbooks/setup.yml

### 2. Connect to EKS
ansible-playbook playbooks/connect.yml

### 3. Deploy the application
ansible-playbook playbooks/deploy.yml

## Full Execution
ansible-playbook site.yml

Note: AWS infrastructure must exist before connecting to EKS.
Kubernetes manifests must exist before deployment.
