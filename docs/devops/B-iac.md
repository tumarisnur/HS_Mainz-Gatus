# Teil B – Infrastructure as Code (IaC) für Gatus

> Gruppenarbeit Software Engineering (HS Mainz, Wirtschaftsinformatik, 3. Semester) – Bereich „Build, Delivery and Deployment“.
> Aufgabe laut Brief: *„Entwicklung von Skripten, um die Infrastruktur, auf der das Open-Source-Projekt läuft, automatisch zu provisionieren und zu verwalten.“*
> Bedienung (Start, Passwörter, Ports): [iac/README.md](../../iac/README.md). Monitoring-Ergänzung: [Teil C](C-monitoring.md).

## 0. Einordnung in die Vorlesung (C07 Infrastructure as Code)

| Leitfrage (C07) | Antwort für Gatus |
|---|---|
| (1) Wie wird Infrastruktur in Dev, Stage und Prod **konsistent** bereitgestellt? | **Eine** Beschreibung (`compose.yaml`, `compose.override.yaml`, `terraform/`) für alle Umgebungen; Unterschiede nur als Parameter (`environments/*.env`, `terraform/environments/*.tfvars`) – Abschnitt 4 |
| (2) Wie lassen sich Bereitstellung und Skalierung **automatisieren**, um menschliche Fehler zu minimieren? | `terraform apply` erzeugt Server, Firewall und Festplatte; cloud-init installiert Docker und startet den Stack; die CI-Pipeline rollt jede Änderung automatisch in einer Staging-Umgebung aus und prüft sie |
| (3) Wie wird Infrastruktur wie Software **versioniert, dokumentiert und nachvollziehbar**? | Alles liegt in Git, Änderungen nur per Pull Request mit Review und CI-Prüfung, feste Versionen (Images, Terraform-Provider mit Lock-Datei) |

**Was ist bei uns „Infrastruktur“ (Kategorien aus C07)?**

| Kategorie (C07) | Umsetzung | Beschrieben in |
|---|---|---|
| Rechenressourcen | EC2-VM (Ubuntu 24.04) und 8 Container | `terraform/main.tf`, `compose.yaml`, `compose.override.yaml` |
| Netzwerkkomponenten | Security Group (nur SSH), Compose-Netzwerk, Ports nur an `127.0.0.1` gebunden | `terraform/main.tf`, `compose.yaml` |
| Speicherlösungen | verschlüsselte EBS-Festplatte, Docker-Volumes, PostgreSQL | `terraform/main.tf`, `compose.yaml` |
| Sicherheitsressourcen | SSH-Schlüssel, IMDSv2, zufällige Passwörter, Secrets-Datei nur für root lesbar | `terraform/main.tf`, `cloud-init.yaml.tftpl` |
| Orchestrierung und Middleware | Docker Compose (Abhängigkeiten, Healthchecks, Neustarts) | `compose.yaml` |

## 1. Architektur: zwei Ebenen

```mermaid
flowchart TB
    subgraph TF [Ebene 1: Terraform – Server bereitstellen]
        T[terraform apply<br/>-var-file=environments/staging.tfvars] --> VM[EC2-VM Ubuntu 24.04<br/>verschlüsselte Festplatte, IMDSv2]
        T --> SG[Security Group<br/>nur SSH von erlaubter IP]
        T --> PW[Zufällige Passwörter]
    end
    subgraph CI [cloud-init beim ersten Start]
        VM --> D[Docker installieren] --> G[Repository klonen<br/>Branch dev oder master] --> U[docker compose up -d<br/>mit environments/staging.env]
    end
    subgraph DC [Ebene 2: Docker Compose – Anwendung bereitstellen]
        U --> S1[Gatus · PostgreSQL<br/>Teil B]
        U --> S2[Prometheus · Grafana<br/>Teil B]
        U --> S3[Alertmanager · ntfy · Loki · Alloy<br/>Teil C]
    end
```

- **Ebene 1 – Terraform** provisioniert, *worauf* Gatus läuft (VM, Netzwerk, Speicher, Zugang).
- **Ebene 2 – Docker Compose** beschreibt, *was* darauf läuft (Dienste, Abhängigkeiten, Volumes).
- **cloud-init** verbindet beide: Es richtet den neuen Server einmalig ein und startet den Stack.

## 2. Werkzeugwahl (C07 „Auswahl des passenden Werkzeugs“)

| Werkzeug | Eignung für unser Projekt | Entscheidung |
|---|---|---|
| **Docker Compose** | Gatus wird als Container ausgeliefert; Compose beschreibt mehrere Container mit Netzwerk und Volumes deklarativ und läuft lokal, in CI und auf dem Server gleich | ✅ Anwendungsebene |
| **Terraform** | deklarativ, plattformunabhängig, State-Management, Drift-Erkennung (`plan`) – laut C07 ideal für die Bereitstellung von Infrastruktur | ✅ Serverebene |
| Ansible | stark im Konfigurationsmanagement bestehender Server; bei uns nicht nötig, da Server nicht gepflegt, sondern ersetzt werden (Cattle) | ❌ |
| Kubernetes | Skalierung und Selbstheilung über viele Knoten; für einen Gatus-Dienst überdimensioniert | ❌ Ausblick |
| AWS CloudFormation | nur AWS, JSON/YAML; Terraform ist anbieterunabhängig | ❌ |

## 3. IaC-Konzepte aus C07 – angewandt

### Deklarativ vs. imperativ
- **Deklarativ:** `compose.yaml` („diese 8 Dienste sollen laufen“) und `terraform/*.tf` („eine VM t3.small mit dieser Firewall soll existieren“) beschreiben den **Soll-Zustand**; die Werkzeuge ermitteln die Schritte selbst.
- **Imperativ:** nur `cloud-init.yaml.tftpl` (`runcmd`: Docker starten, klonen, starten) – bewusst klein gehalten und nur einmal beim ersten Start ausgeführt.

### Idempotenz
| Befehl | Zweiter Aufruf |
|---|---|
| `docker compose up -d` | „Running“ – nichts wird neu erstellt, solange die Beschreibung unverändert ist |
| `terraform apply` | „No changes. Your infrastructure matches the configuration.“ |
| cloud-init `runcmd` | läuft nur beim **ersten** Start – deshalb ersetzt eine Änderung den Server (siehe Cattle) |

### Pets vs. Cattle
- `user_data_replace_on_change = true`: Ändert sich die Einrichtung, ersetzt Terraform die VM, statt sie von Hand anzupassen – **Cattle**.
- Die CI-Pipeline baut für jeden Durchlauf eine **frische Staging-Umgebung** auf und wirft sie danach weg (`docker compose down -v`).
- Kein Schneeflocken-Server: Änderungen per SSH sind nicht vorgesehen (SSH nur für Tunnel und Fehlersuche).

### Configuration Drift
- `terraform plan` zeigt Abweichungen zwischen Beschreibung und tatsächlicher AWS-Infrastruktur.
- `docker compose up -d` gleicht Container an die Beschreibung an (geänderte Container werden neu erstellt).
- Feste Versionen statt `stable`/`17` (Gatus `v5.38.0`, PostgreSQL `17.12`, alle Monitoring-Images, Terraform-Provider per `.terraform.lock.hcl`) verhindern, dass sich Umgebungen mit der Zeit unbemerkt unterscheiden.
- Grenze: Daten in Volumes (z. B. PostgreSQL) sind Zustand, keine Konfiguration – Sicherung über Backups (Ausblick).

### Notationen (C07: JSON, YAML, HCL)
| Notation | Bei uns |
|---|---|
| YAML | `compose.yaml`, `compose.override.yaml`, `gatus.yaml`, `cloud-init.yaml.tftpl`, Prometheus-/Alertmanager-Konfiguration |
| HCL | `terraform/*.tf`, Tests `terraform/tests/*.tftest.hcl` |
| JSON | Grafana-Dashboards |

## 4. Umgebungen – eine Beschreibung, unterschiedliche Parameter

| Umgebung | Wo | Gatus-Image | Parameter | Start |
|---|---|---|---|---|
| **DEV** | eigener Rechner | `twinproduction/gatus:v5.38.0` (festes Upstream-Release) | `.env` | `docker compose up -d` |
| **CI-Staging** (kurzlebig) | GitHub-Actions-Runner | `gatus:ci` – frisch in Stufe 4 gebaut | Zufallspasswörter je Lauf | automatisch, Stufe 5 der Pipeline |
| **Staging** | AWS-VM | `ghcr.io/tumarisnur/hs_mainz-gatus:dev` | `environments/staging.env`, `terraform/environments/staging.tfvars` | `terraform apply` |
| **PROD** | AWS-VM | `ghcr.io/tumarisnur/hs_mainz-gatus:1.0.0` – feste Release-Version ([Teil E](E-release.md)) | `environments/prod.env`, `terraform/environments/prod.tfvars` | `terraform apply` nach Freigabe |

Damit ist die Kette aus Teil A geschlossen: **Code → Build → Test → Image (Teil A) → Ausrollen per IaC (Teil B) → Überwachen (Teil C)**. Das Image `:dev` veröffentlicht die Pipeline (Stufe 6) automatisch aus dem Branch `dev`; Versionen für die Produktion (`:1.0.0`, …) entstehen durch den Release-Workflow aus Teil E.

### Server bereitstellen (Staging oder Prod)

```powershell
cd iac/terraform
# einmalig: AWS-Zugang einrichten (z. B. aws configure) und in environments/staging.tfvars
# allowed_ssh_cidr (eigene IP/32) und ssh_public_key eintragen
terraform init
terraform plan  -var-file=environments/staging.tfvars   # zeigt, was erstellt wird
terraform apply -var-file=environments/staging.tfvars
terraform output ssh_tunnel                             # Befehl für den SSH-Tunnel zu Gatus, Grafana, ...
terraform output -raw grafana_admin_password
terraform destroy -var-file=environments/staging.tfvars # alles wieder entfernen
```

- **Neue Version ausrollen:** `terraform apply -replace=aws_instance.gatus -var-file=…` (neuer Server mit aktuellem Stand – Cattle) oder auf dem Server `docker compose --env-file /etc/gatus/secrets.env --env-file environments/staging.env pull && … up -d`.
- **Prod** wird nach Continuous Delivery (Teil A) nur nach manueller Freigabe ausgerollt.
- Ist das GHCR-Paket privat, muss der Server sich mit `docker login ghcr.io` anmelden oder das Paket in GitHub auf *public* gestellt werden.

## 5. Tests und Nachweise

| Was | Wie | Wo |
|---|---|---|
| Compose-Beschreibung gültig | `docker compose config` | CI-Stufe 1 |
| Terraform formatiert und gültig | `terraform fmt -check`, `terraform validate` | CI-Stufe 1 |
| **Terraform-Tests ohne Cloud** | `terraform test` mit Mock-Providern, 5 Fälle: nur Port 22 offen, SSH nur von erlaubter IP, IMDSv2, verschlüsselte Festplatte, Server wird bei Änderung ersetzt, Staging/Prod nutzen die richtige Umgebung, `0.0.0.0/0` und unbekannte Umgebungen werden abgelehnt | CI-Stufe 1 |
| **Abnahmetest der laufenden Umgebung** | `iac/tests/acceptance_test.py`: Gatus läuft mit dem Pipeline-Image, alle internen Health-Checks gesund, Prometheus-Ziele/Regeln, Alertmanager, ntfy, Grafana-Datenquellen und Dashboards, Logs in Loki, echter Alarm-Durchlauf | CI-Stufe 5 (Staging) und lokal |

Negativtest: Wird IMDSv2 in `main.tf` abgeschaltet, schlägt `terraform test` mit „IMDSv2 muss erzwungen sein.“ fehl.

**Lokaler Abnahmetest (20.12.2026, DEV-Umgebung, inkl. `--alert-test`):** 12/12 Prüfungen bestanden – Gatus `UP` mit erwartetem Image, alle 6 internen Health-Checks gesund, 5/5 Prometheus-Ziele `up`, 6 Alert-Regeln fehlerfrei, Alertmanager/ntfy bereit, Grafana-Datenquellen und Dashboards eingerichtet, Gatus-Logs in Loki, Alarm und Entwarnung über ntfy nach Stopp/Start von Loki. Ein zweites `docker compose up -d` meldet nur „Running“ (idempotent).

**Ehrliche Grenze:** Ein echtes `terraform apply` auf AWS wurde nicht ausgeführt (kein AWS-Konto in der Gruppe, Kosten). Geprüft sind Syntax, Provider, Logik (Mock-Tests) und das von cloud-init erzeugte YAML; der Compose-Teil, den cloud-init startet, läuft in jeder Pipeline in der Staging-Stufe.

## 6. Sicherheit (Details in [Teil D](D-devsecops.md))
- Keine Web-Oberfläche ist öffentlich: Ports nur an `127.0.0.1`, Zugriff per SSH-Tunnel; Security Group erlaubt nur SSH aus einem eingeschränkten Bereich (Terraform lehnt `0.0.0.0/0` ab).
- IMDSv2 erzwungen, Festplatte verschlüsselt, Passwörter zufällig erzeugt und in einer nur für root lesbaren Datei.
- Gatus-Container gehärtet: unprivilegierter Benutzer, schreibgeschütztes Dateisystem, keine Linux-Capabilities, `no-new-privileges` (`compose.yaml`).
- Dockerfile und Terraform werden in jeder Pipeline auf Fehlkonfigurationen geprüft (Trivy config: 70 Terraform-Prüfungen bestanden; unbeschränkter ausgehender Verkehr ist bewusst akzeptiert, weil Gatus beliebige externe Ziele prüfen muss).
- **Offen:** Passwörter stehen im Terraform-State und in den Instanz-Metadaten → Secrets-Manager und verschlüsselter Remote-State (S3 + Locking); Deployment aus GitHub Actions per OIDC statt gespeicherter Zugangsdaten.

## 7. Herausforderungen und Erfahrungen

| Herausforderung | Lösung |
|---|---|
| Docker Compose allein stellt keine Server bereit (laut C07 gehört Provisionierung zu IaC) | Terraform als zweite Ebene für VM, Netzwerk, Speicher |
| `stable`-/Major-Tags ändern sich unbemerkt (Drift) | feste Versionen + Provider-Lock-Datei |
| IaC und CI/CD waren getrennt (IaC startete das Upstream-Image) | Image pro Umgebung wählbar; Pipeline rollt das neue Image per IaC in Staging aus |
| Kein AWS-Konto für echte Tests | `terraform test` mit Mock-Providern, Render-Test des cloud-init-YAML |
| Firmennetz mit TLS-Proxy, belegte lokale Ports | dokumentiert; Ports konfigurierbar (siehe iac/README.md) |

## 8. Ausblick
- Remote-State mit Sperre (z. B. S3), damit mehrere Personen sicher `terraform apply` ausführen können.
- Automatisches Ausrollen auf den Staging-Server aus der Pipeline (GitHub OIDC → AWS).
- Kubernetes/Helm, falls horizontal skaliert werden soll; Backups der PostgreSQL-Daten.
