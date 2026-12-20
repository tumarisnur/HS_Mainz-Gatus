environment   = "staging"
git_ref       = "dev"
instance_type = "t3.small"

# Vor "terraform apply" eintragen:
allowed_ssh_cidr = "203.0.113.10/32" # eigene öffentliche IP/32
ssh_public_key   = "ssh-ed25519 AAAA... ersetzen"
