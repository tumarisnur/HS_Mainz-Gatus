# Teil B: Provisionierung des Servers, auf dem der Docker-Compose-Stack (compose.yaml + compose.override.yaml) läuft.
# Terraform beschreibt die Infrastruktur deklarativ (VM, Firewall, Speicher, SSH-Schlüssel),
# cloud-init richtet den Server beim ersten Start ein und startet den Stack.

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "hs-mainz-gatus"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# Aktuelles Ubuntu 24.04 LTS von Canonical statt fest eingetragener AMI-ID
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}

data "aws_vpc" "default" {
  default = true
}

resource "random_password" "postgres" {
  length  = 32
  special = false # Bestandteil der Datenbank-URL
}

resource "random_password" "grafana" {
  length  = 32
  special = false
}

locals {
  cloud_init = templatefile("${path.module}/cloud-init.yaml.tftpl", {
    environment       = var.environment
    repository_url    = var.repository_url
    git_ref           = var.git_ref
    postgres_password = random_password.postgres.result
    grafana_password  = random_password.grafana.result
  })
}

resource "aws_key_pair" "admin" {
  key_name   = "gatus-${var.environment}"
  public_key = var.ssh_public_key
}

resource "aws_security_group" "gatus" {
  name        = "gatus-${var.environment}"
  description = "Gatus ${var.environment}: nur SSH von erlaubter IP, Web-Oberflaechen per SSH-Tunnel"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.allowed_ssh_cidr]
  }

  # Ausgehender Verkehr muss offen sein: Gatus prüft beliebige externe Ziele (HTTP, DNS, ICMP) und lädt Images.
  # Bewusst akzeptiertes Risiko, siehe docs/devops/D-devsecops.md (Risikoakzeptanz).
  #trivy:ignore:AWS-0104
  egress {
    description = "Ausgehend: Images, Updates, Health-Checks externer Ziele"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "gatus" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  key_name               = aws_key_pair.admin.key_name
  vpc_security_group_ids = [aws_security_group.gatus.id]

  # Cattle statt Pets: jede Änderung der Einrichtung ersetzt den Server, statt ihn von Hand anzupassen
  user_data_replace_on_change = true
  user_data                   = local.cloud_init

  metadata_options {
    http_tokens = "required" # nur IMDSv2
  }

  root_block_device {
    volume_size = 20
    volume_type = "gp3"
    encrypted   = true
  }

  tags = {
    Name = "gatus-${var.environment}"
  }
}
