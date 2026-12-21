# Changelog

Alle nennenswerten Änderungen der **Gatus-Distribution der HS-Mainz-Gruppe** (Fork `tumarisnur/HS_Mainz-Gatus`).
Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), Versionierung nach [Semantic Versioning](https://semver.org/lang/de/).
Unsere Releases tragen Tags `hsm-vX.Y.Z`, um sie von den Upstream-Versionen (`vX.Y.Z` im Original-Projekt TwiN/gatus) zu unterscheiden.
Ablauf: [docs/devops/E-release.md](docs/devops/E-release.md).

## [Unreleased]

## [1.0.0] - noch nicht veröffentlicht

Erstes Release der Distribution. **Upstream-Basis:** Gatus v5.38.0 + 21 Commits (Stand `e60c431f`).

### Hinzugefügt
- CI/CD-Pipeline mit Lint, Tests und Überdeckungs-Gate ≥ 70 %, Cross-Builds, Docker-Image mit Smoke-Test, Staging-Abnahme des kompletten Stacks und Auslieferung nach GHCR (`:dev`, `:latest`).
- Infrastructure as Code: Docker-Compose-Stack (Gatus, PostgreSQL, Prometheus, Grafana) mit Umgebungen Dev/Staging/Prod und Terraform für den Server (AWS) inkl. Tests mit Mock-Providern.
- Monitoring & Logging: Alertmanager, ntfy, Loki und Alloy, 6 Alert-Regeln mit Unit-Tests, Grafana-Dashboard „Betrieb“, Runbooks, Abnahmetest mit echtem Alarm-Durchlauf.
- DevSecOps: Security-Stufe (govulncheck, gitleaks, Trivy), CodeQL, Image-Scan und SBOM, Dependabot für alle Abhängigkeitsarten, `SECURITY.md`.
- Release-Management: Release-Workflow (`hsm-v*`-Tags), Prüfung von PR-Titeln und Branch-Namen, dieser Changelog.

### Geändert
- Go 1.26.3 → 1.26.12; Go-Version wird in der Pipeline aus `go.mod` gelesen.
- `go-github` v48 → v86, `go-jose` v4.1.6, `golang.org/x/net` v0.64.0, `golang.org/x/image` v0.45.0; npm-Laufzeitpakete aktualisiert.
- Docker-Image läuft als unprivilegierter Benutzer (`65534`); Builder-Image auf `golang:1.26.12-alpine` festgelegt.
- Produktion läuft mit einer festen Release-Version statt `:latest` (`iac/environments/prod.env`).

### Behoben
- `benchmark.yml`: `repository`/`ref` beim falschen Schritt.
- 16 nicht `gofmt`-formatierte Dateien.
- Fehlalarm der Alert-Regel nach Erholung eines Endpoints (Fehlerquote → Flapping-Erkennung).

### Sicherheit
- 33 vom Code erreichbare Schwachstellen behoben (u. a. 29 in der Go-Standardbibliothek, GO-2026-5932 `openpgp`), 6 HIGH-Lücken in npm-Laufzeitpaketen (u. a. DOMPurify).
- Container-Härtung: schreibgeschütztes Dateisystem, keine Linux-Capabilities, `no-new-privileges`.

[Unreleased]: https://github.com/tumarisnur/HS_Mainz-Gatus/compare/hsm-v1.0.0...dev
[1.0.0]: https://github.com/tumarisnur/HS_Mainz-Gatus/releases/tag/hsm-v1.0.0
