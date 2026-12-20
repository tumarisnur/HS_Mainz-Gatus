output "instance_id" {
  description = "ID der EC2-Instanz"
  value       = aws_instance.gatus.id
}

output "public_ip" {
  description = "Öffentliche IP des Servers (nur SSH erreichbar)"
  value       = aws_instance.gatus.public_ip
}

output "ssh_tunnel" {
  description = "SSH-Tunnel zu Gatus (8099), Grafana (3000), Prometheus (9090), Alertmanager (9093) und ntfy (8095)"
  value       = "ssh -L 8099:localhost:8099 -L 3000:localhost:3000 -L 9090:localhost:9090 -L 9093:localhost:9093 -L 8095:localhost:8095 ubuntu@${aws_instance.gatus.public_ip}"
}

output "grafana_admin_password" {
  description = "Grafana-Passwort für den Benutzer admin"
  value       = random_password.grafana.result
  sensitive   = true
}
