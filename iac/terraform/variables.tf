variable "environment" {
  description = "Umgebung (staging oder prod); wählt iac/environments/<environment>.env auf dem Server"
  type        = string

  validation {
    condition     = contains(["staging", "prod"], var.environment)
    error_message = "environment muss \"staging\" oder \"prod\" sein."
  }
}

variable "aws_region" {
  description = "AWS-Region"
  type        = string
  default     = "eu-central-1"
}

variable "instance_type" {
  description = "EC2-Instanztyp"
  type        = string
  default     = "t3.small"
}

variable "allowed_ssh_cidr" {
  description = "IP-Bereich, der per SSH zugreifen darf (z. B. eigene IP/32). Alle Web-Oberflächen sind nur über einen SSH-Tunnel erreichbar."
  type        = string

  validation {
    condition     = can(cidrhost(var.allowed_ssh_cidr, 0)) && var.allowed_ssh_cidr != "0.0.0.0/0"
    error_message = "allowed_ssh_cidr muss ein gültiger, eingeschränkter CIDR-Bereich sein (nicht 0.0.0.0/0)."
  }
}

variable "ssh_public_key" {
  description = "Öffentlicher SSH-Schlüssel für den Benutzer ubuntu"
  type        = string
}

variable "repository_url" {
  description = "Git-Repository mit der IaC-Beschreibung (Fork)"
  type        = string
  default     = "https://github.com/tumarisnur/HS_Mainz-Gatus.git"
}

variable "git_ref" {
  description = "Branch oder Tag, der auf dem Server ausgerollt wird (staging: dev, prod: master)"
  type        = string
}
