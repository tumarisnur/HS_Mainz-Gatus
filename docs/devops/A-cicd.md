# Teil A – CI/CD-Pipeline für Gatus

> Gruppenarbeit Software Engineering (HS Mainz, Wirtschaftsinformatik, 3. Semester) – Bereich „Build, Delivery and Deployment“.
> Aufgabe laut Brief: *„Beschreiben einer CI/CD-Pipeline, die automatisierte Tests, Builds und Deployments für das Projekt ermöglicht.“*

## 1. Ist-Analyse: Was Gatus bereits mitbringt

Gatus nutzt **GitHub Actions** (`.github/workflows/`). Die Pipeline ist auf mehrere Workflows verteilt, die über Events verkettet sind:

| Workflow | Auslöser | Was passiert |
|---|---|---|
| `test.yml` | Pull Request, Push auf `master` | `go build` + `go test ./... -race` (mit `sudo` wegen ICMP-Ping-Test) |
| `test-ui.yml` | Änderungen unter `web/**` | Frontend bauen (`npm install` + `npm run build`) |
| `publish-latest.yml` | `workflow_run`: nach **erfolgreichem** `test` auf `master` | Multi-Arch-Docker-Image (amd64, arm/v7, arm64) → Docker Hub + GHCR, Tag `latest` |
| `publish-release.yml` | GitHub-Release veröffentlicht | Image mit Tags `vX.Y.Z`, `stable`, `latest` |
| `publish-experimental.yml` / `publish-custom.yml` | manuell (`workflow_dispatch`) | Image mit Tag `experimental` bzw. frei wählbarem Tag |
| `benchmark.yml` | nach `publish-latest` / manuell | Benchmarks für `storage/store` |
| `labeler.yml` | neues Issue/PR | Labels anhand des Titels (Conventional Commits: `feat`, `fix`, `docs`) |
| `regenerate-static-assets.yml` | Kommentar `/regenerate-static-assets` im PR | Frontend neu bauen und committen (ChatOps) |
| `dependabot.yml` | täglich | Updates für Go-Module und GitHub Actions |

```mermaid
flowchart LR
    dev([Entwickler]) -->|Pull Request| T[test.yml<br/>build + test -race]
    dev -->|Merge auf master| T
    T -->|success, workflow_run| PL[publish-latest.yml<br/>Docker-Image :latest]
    PL --> REG[(Docker Hub + GHCR)]
    PL -->|workflow_run| B[benchmark.yml]
    rel([GitHub Release]) --> PR[publish-release.yml<br/>:vX.Y.Z / :stable]
    PR --> REG
    REG -->|docker pull| user([Betreiber / Nutzer])
```

### Bewertung

**Stärken**
- Tests als Gate: Images werden nur gebaut, wenn `test` grün ist (`workflow_run` + `conclusion == 'success'`).
- Race-Detector (`-race`) findet Nebenläufigkeitsfehler – wichtig, weil der Watchdog pro Endpoint eine Goroutine startet.
- Multi-Arch-Images (auch Raspberry Pi) und minimales Laufzeit-Image (`FROM scratch`).
- Getrennte Kanäle: `latest` (jeder master-Stand), `stable`/Version (Releases), `experimental`.

**Befunde / Lücken** (selbst gefunden beim Bauen und Testen)
1. **Kein Lint/Format-Gate:** `gofmt -l` meldete **16 nicht formatierte Dateien** im Upstream-Code – ohne Prüfung im CI schleicht sich so etwas ein.
2. **Kein Coverage-Gate:** Coverage wird nirgends gemessen oder erzwungen. Lokal gemessen: **76,1 %** gesamt, aber z. B. `watchdog` nur 28 %.
3. **Kein Smoke-Test des Docker-Images:** Das Image wird gebaut und sofort veröffentlicht, ohne es einmal zu starten.
4. **Kein Deployment (CD) im engeren Sinn:** Die Pipeline endet in der Registry („Continuous Delivery“); ausgerollt wird manuell beim Betreiber.
5. **Bug in `benchmark.yml`:** `repository`/`ref` standen unter `setup-go` statt unter `checkout` → das Benchmarken eines Forks (laut Beschreibung der Inputs) funktionierte nicht.
6. **Feature-Branches ohne CI:** `test.yml` läuft bei Push nur auf `master`; Pushes auf eigene Branches (z. B. `TN/test`) werden erst im PR getestet.
7. **Instabiler Test:** `watchdog`-Tests schlugen lokal einmal fehl und liefen bei Wiederholung grün (netzwerkabhängig, „flaky“).
8. **Plattformabhängiger Test:** `TestLoadConfiguration` legt Symlinks an und scheitert unter Windows ohne Admin-/Entwicklermodus.

## 2. Soll-Konzept: neue Pipeline `ci.yml`

Umgesetzt in [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml). Läuft bei **jedem Push (alle Branches)**, bei Pull Requests und manuell.

```mermaid
flowchart LR
    push([Push / PR]) --> L
    subgraph CI [Continuous Integration]
        L[1 Lint<br/>gofmt · go vet · go mod tidy] --> T[2 Test & Coverage<br/>go test -race<br/>Gate ≥ 70 %]
        T --> B[3 Build<br/>Cross-Compile<br/>linux/windows/darwin]
        T --> D[4 Docker<br/>Image bauen +<br/>Smoke-Test /health]
    end
    subgraph CD [Continuous Delivery]
        B --> R{master?}
        D --> R
        R -->|ja| P[5 Deliver<br/>Push nach GHCR<br/>:sha + :latest]
        R -->|nein| S([Stopp – nur Feedback])
    end
    P --> REG[(ghcr.io)]
```

| Stufe | Job | Zweck | Bricht ab wenn … |
|---|---|---|---|
| 1 | **Lint** | Code-Qualität früh prüfen (schnellster Job zuerst = „fail fast“) | Datei nicht `gofmt`-formatiert, `go vet` meldet Fehler, `go.mod` nicht aufgeräumt |
| 2 | **Test & Coverage** | Unit-Tests mit Race-Detector, Coverage-Report als Artefakt | ein Test rot **oder** Coverage < 70 % |
| 3 | **Build** (Matrix) | Binaries für 4 Plattformen als Download-Artefakte | Kompilierung schlägt fehl |
| 4 | **Docker & Smoke-Test** | Image bauen, Container starten, `/health` und API abfragen | Container wird nicht „UP“ |
| 5 | **Deliver** | Image in GitHub Container Registry veröffentlichen (Environment `production`) | – (läuft nur auf `master`) |

**Design-Entscheidungen**
- **Fail fast:** Lint vor Tests, Tests vor Build/Docker – teure Jobs laufen nur, wenn billige grün sind.
- **Parallelisierung:** Build-Matrix und Docker laufen parallel nach den Tests.
- **Least Privilege:** global nur `contents: read`; Schreibrecht `packages: write` nur im Deliver-Job.
- **`concurrency`:** ein neuer Push bricht den alten Lauf desselben Branches ab (spart Runner-Zeit).
- **Caching:** Docker-Layer-Cache über `type=gha`, Go-Cache über `setup-go`.
- **Artefakte:** Coverage-Report und Binaries 14 Tage abrufbar; Coverage steht in der Job-Summary.
- **Environment `production`:** In den Repo-Einstellungen kann eine manuelle Freigabe (Required Reviewer) aktiviert werden → kontrolliertes Continuous *Delivery* statt blindem Deployment.

### Behobene Pipeline-Fehler
- **gofmt:** Die 16 Dateien wurden mit `gofmt -w` formatiert (reine Formatierung, keine Logikänderung) – sonst wäre Stufe 1 sofort rot.
- **`benchmark.yml`:** `repository`/`ref` an den `checkout`-Schritt verschoben.

## 3. Ausblick (nicht umgesetzt)
- **Echtes Deployment (CD):** nach Stufe 5 automatisch auf einen Server/Kubernetes ausrollen → hängt an Teil B (IaC).
- **Security-Scans** (CodeQL, `govulncheck`, Trivy) als weitere Stufe → Teil D (DevSecOps).
- **Flaky Tests** isolieren (Netzwerkzugriffe mocken) und Windows-Runner in die Test-Matrix aufnehmen.
- **Release-Automatisierung** (Changelog aus Conventional Commits, z. B. release-please) → Teil E.

## 4. Demo
1. Push auf einen Branch → GitHub → **Actions** → Workflow **ci** öffnen.
2. Graph zeigen: Stufen 1–4 grün, Stufe 5 „skipped“ (kein `master`).
3. Job-Summary von Stufe 2 → Coverage-Wert; Artefakte unten auf der Seite herunterladen.
4. Fehlerfall zeigen: eine Datei absichtlich falsch einrücken → Stufe 1 rot, alle weiteren Stufen laufen nicht.
