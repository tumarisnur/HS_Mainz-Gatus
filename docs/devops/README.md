# DevOps-Umgebung für Gatus – Überblick

> Gruppenarbeit Software Engineering (HS Mainz, Wirtschaftsinformatik, 3. Semester), Bereich „Build, Delivery and Deployment“.
> Ziel laut Brief: *„eine vollständige DevOps-Umgebung für ein existierendes Open-Source-Projekt konzipieren – und in ausgesuchten Teilen realisieren“.*
> Projekt: [Gatus](https://github.com/TwiN/gatus) – Go-Anwendung zur Überwachung von Diensten (Health-Checks, Status-Seite, Alerting). Gearbeitet wird ausschließlich im Fork `tumarisnur/HS_Mainz-Gatus`.

## Die durchgängige Kette

```mermaid
flowchart LR
    C[Code<br/>Feature-Branch → PR → dev → master] --> CI[Teil A: CI<br/>Lint · Tests · Coverage<br/>Build · Docker-Image]
    C --> SEC[Teil D: Security<br/>govulncheck · gitleaks · Trivy<br/>CodeQL · Image-Scan · SBOM]
    SEC --> ST
    CI --> ST[Teil A+B+C: Staging<br/>Stack per IaC mit neuem Image<br/>+ Abnahme- und Alarmtest]
    ST --> REG[(Teil A: Delivery<br/>GHCR :dev / :latest)]
    REG --> REL[Teil E: Release<br/>Tag hsm-vX.Y.Z → Changelog<br/>GitHub-Release · Image :X.Y.Z]
    REL --> TF[Teil B: IaC<br/>Terraform → Server<br/>Docker Compose → Dienste]
    TF --> MON[Teil C: Monitoring & Logging<br/>Prometheus · Alertmanager · ntfy<br/>Loki · Grafana]
    MON -->|Alarme, Runbooks, Feedback| C
```

## Anforderungen aus dem Brief – wo sie erfüllt sind

| Anforderung (Brief) | Stand | Umsetzung | Doku |
|---|---|---|---|
| **CI/CD:** Pipeline für automatisierte Tests, Builds und Deployments | ✅ umgesetzt | `.github/workflows/ci.yml`: 6 Stufen, Deployment in kurzlebige Staging-Umgebung, Auslieferung nach GHCR | [Teil A](A-cicd.md) |
| **IaC:** Infrastruktur automatisch provisionieren und verwalten | ✅ umgesetzt (Server-Teil ohne echtes AWS-Apply) | `iac/`: Docker Compose (Dienste), Terraform (Server), Umgebungen Dev/Staging/Prod, Terraform-Tests | [Teil B](B-iac.md) |
| **Monitoring & Logging:** Performance und Gesundheit kontinuierlich überwachen | ✅ umgesetzt | Prometheus + Alert-Regeln, Alertmanager, ntfy, Loki + Alloy, Grafana, Runbooks | [Teil C](C-monitoring.md) |
| **Sicherheit / DevSecOps:** Sicherheitsprüfungen in den CI/CD-Prozess integrieren, Lücken früh erkennen und beheben | ✅ umgesetzt | Security-Stufe in der Pipeline (govulncheck, gitleaks, Trivy), CodeQL, Image-Scan + SBOM, Härtung von Image und Container, Dependabot, `SECURITY.md`; **33 erreichbare Lücken gefunden und behoben** | [Teil D](D-devsecops.md) |
| **Release-/Versionskontrolle:** Best Practices für das Versionsmanagement, Git-Branching-Modell, Verwaltung von Releases | ✅ umgesetzt | Branch-Modell Feature → `dev` (Staging) → `master` (Produktion), Conventional Commits + automatische PR-Prüfung, SemVer mit eigener Versionslinie `hsm-vX.Y.Z`, `CHANGELOG.md`, Release-Workflow (Tag → Pipeline → Image + GitHub-Release), Hotfix/Rollback/Upstream-Updates, Produktionsversion fest in `prod.env` | [Teil E](E-release.md) |
| **Dokumentation und Präsentation:** Lösung, Erfahrungen, Herausforderungen | ✅ Doku A–E fertig, Folien-Entwurf fertig | je Teil ein Abschnitt „Herausforderungen und Erfahrungen“; 22 Folien mit Sprechernotizen | [Präsentation](../presentation/README.md) |

## Bezug zu den Vorlesungen

| Kapitel | Inhalt | Abgedeckt in |
|---|---|---|
| C05 Testen | Teststufen (Unit-, Integrations-, System-, Abnahmetest), Regressionstests, Überdeckung, Testautomatisierung | Go-Unit-Tests mit Überdeckungs-Gate ≥ 70 %; Unit-Tests der Konfiguration (Terraform, Alert-Regeln); System-/Abnahmetest der Staging-Umgebung; Regressionstest für den gefundenen Fehlalarm – alles automatisiert in der Pipeline |
| C06 CI/CD | 8 Kernschritte, Umgebungen, Delivery vs. Deployment, Best Practices | [Teil A](A-cicd.md), Abschnitt 0 |
| C07 IaC | Pets vs. Cattle, Drift, Idempotenz, deklarativ/imperativ, Notationen, Werkzeugwahl | [Teil B](B-iac.md), Abschnitte 0–4 |
| C08 Monitoring & Logging | Monitoring-/Logging-Prozess, Alerting-Strategien, Incident Management, Observability | [Teil C](C-monitoring.md), Abschnitte 0–6 |
| C09 Sicherheit & DevSecOps (Foliensatz lag nicht vor) | Shift Left, Sicherheitsprüfungen in der Pipeline, C06-Werkzeuge (Snyk, Aqua, SonarQube, Clair, Vault) | [Teil D](D-devsecops.md) |
| C10 Release-Management & Versionskontrolle (Foliensatz lag nicht vor) | Branching-Modelle, Semantic Versioning, Changelog, Release-Prozess, Hotfix/Rollback | [Teil E](E-release.md) |

## Schnellstart

```powershell
cd iac
Copy-Item .env.example .env              # Passwörter eintragen
docker compose up -d                     # Teil B + C lokal starten
python tests/acceptance_test.py          # Abnahmetest
```

Gatus: http://localhost:8099 · Grafana: http://localhost:3000 · Prometheus: http://localhost:9090 · Alertmanager: http://localhost:9093 · ntfy: http://localhost:8095
