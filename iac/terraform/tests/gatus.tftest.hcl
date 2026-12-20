# Teil B: Tests der Infrastruktur-Beschreibung mit Mock-Providern –
# laufen ohne AWS-Konto und ohne Kosten (terraform test).
mock_provider "aws" {
  mock_data "aws_ami" {
    defaults = {
      id = "ami-0123456789abcdef0"
    }
  }

  mock_data "aws_vpc" {
    defaults = {
      id = "vpc-0123456789abcdef0"
    }
  }
}

mock_provider "random" {}

variables {
  environment      = "staging"
  git_ref          = "dev"
  allowed_ssh_cidr = "203.0.113.10/32"
  ssh_public_key   = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAITestKey test@example"
}

run "staging_server_is_hardened" {
  command = apply

  assert {
    condition     = length(aws_security_group.gatus.ingress) == 1
    error_message = "Es darf genau eine eingehende Regel geben (SSH)."
  }

  assert {
    condition     = one(aws_security_group.gatus.ingress).from_port == 22 && one(aws_security_group.gatus.ingress).to_port == 22
    error_message = "Eingehend darf nur Port 22 offen sein."
  }

  assert {
    condition     = one(aws_security_group.gatus.ingress).cidr_blocks == tolist(["203.0.113.10/32"])
    error_message = "SSH darf nur aus dem erlaubten IP-Bereich möglich sein."
  }

  assert {
    condition     = aws_instance.gatus.metadata_options[0].http_tokens == "required"
    error_message = "IMDSv2 muss erzwungen sein."
  }

  assert {
    condition     = aws_instance.gatus.root_block_device[0].encrypted
    error_message = "Die Festplatte muss verschlüsselt sein."
  }

  assert {
    condition     = aws_instance.gatus.user_data_replace_on_change
    error_message = "Änderungen an der Einrichtung müssen den Server ersetzen (Cattle statt Pets)."
  }
}

run "staging_deploys_staging_environment" {
  command = apply

  assert {
    condition     = strcontains(local.cloud_init, "--branch dev ")
    error_message = "Staging muss den Branch dev ausrollen."
  }

  assert {
    condition     = strcontains(local.cloud_init, "--env-file environments/staging.env up -d")
    error_message = "Staging muss environments/staging.env verwenden."
  }

  assert {
    condition     = strcontains(local.cloud_init, "permissions: \"0600\"")
    error_message = "Die Datei mit den Passwörtern muss nur für root lesbar sein."
  }
}

run "prod_deploys_prod_environment" {
  command = apply

  variables {
    environment = "prod"
    git_ref     = "master"
  }

  assert {
    condition     = strcontains(local.cloud_init, "--env-file environments/prod.env up -d")
    error_message = "Prod muss environments/prod.env verwenden."
  }

  assert {
    condition     = aws_instance.gatus.tags["Name"] == "gatus-prod"
    error_message = "Der Server muss nach der Umgebung benannt sein."
  }
}

run "rejects_ssh_open_to_the_internet" {
  command = plan

  variables {
    allowed_ssh_cidr = "0.0.0.0/0"
  }

  expect_failures = [var.allowed_ssh_cidr]
}

run "rejects_unknown_environment" {
  command = plan

  variables {
    environment = "test"
  }

  expect_failures = [var.environment]
}
