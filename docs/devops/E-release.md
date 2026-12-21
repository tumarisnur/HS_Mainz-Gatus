# Teil E – Release-Management und Versionskontrolle für Gatus

> Gruppenarbeit Software Engineering (HS Mainz, Wirtschaftsinformatik, 3. Semester) – Bereich „Build, Delivery and Deployment“.
> Aufgabe laut Brief: *„Anwendung von Best Practices für das Versionsmanagement, inklusive der Strukturierung von Git-Branching-Modellen und der Verwaltung von Releases.“*

## 0. Einordnung

Kapitel 10 („Release-Management und Versionskontrolle“) lag uns nicht als Foliensatz vor. Bezüge aus den anderen Kapiteln:
- **C06 CI/CD:** Kernschritt 1 *Code* („alle Änderungen werden in ein Versionskontrollsystem eingecheckt und versioniert“), Kernschritt 4 *Deliver & Release* (Freigabe nach Prüfung), Best Practice *„Versionierung der Pipeline und Konfigurationsdateien“*.
- **C07 IaC:** Infrastruktur wird „wie Software versioniert, dokumentiert und nachvollziehbar“ gemacht.

**Ziel:** Zu jedem Zeitpunkt beantworten können: *Welche Version läuft wo, was ist darin enthalten, wer hat sie freigegeben – und wie kommen wir zur vorherigen zurück?*

## 1. Git-Branching-Modell

Wir nutzen ein **vereinfachtes Git Flow** mit zwei dauerhaften Branches und kurzlebigen Feature-Branches:

```mermaid
%%{init: {'gitGraph': {'mainBranchName': 'master'}}}%%
gitGraph
    commit id: "Upstream v5.38.0+21"
    branch dev
    checkout dev
    branch "TN/ci_cd"
    commit id: "ci: Pipeline"
    checkout dev
    merge "TN/ci_cd" id: "PR #1"
    branch "AZ/IaC"
    commit id: "feat(iac)"
    checkout dev
    merge "AZ/IaC" id: "PR #2"
    branch "TN/devsecops"
    commit id: "fix(deps)"
    checkout dev
    merge "TN/devsecops" id: "PR #5"
    checkout master
    merge dev id: "Release-PR" tag: "hsm-v1.0.0"
    branch "hotfix/tls"
    commit id: "fix: ..."
    checkout master
    merge "hotfix/tls" tag: "hsm-v1.0.1"
    checkout dev
    merge master id: "Hotfix zurück nach dev"
```

| Branch | Zweck | Wer schreibt? | Umgebung / Image |
|---|---|---|---|
| `master` | freigegebener Stand, nur Release-Merges und Hotfixes | nur per Pull Request aus `dev` oder `hotfix/*` | Produktion (Image `:latest`, Releases `:X.Y.Z`) |
| `dev` | Integration aller fertigen Features | nur per Pull Request | Staging (Image `:dev`) |
| `<INITIALEN>/<thema>` (z. B. `TN/monitoring`, `AZ/IaC`) | ein Feature/Teil pro Person | Autor:in | kurzlebige Staging-Umgebung in der Pipeline |
| `hotfix/<thema>` | dringende Korrektur einer Produktionsversion | von `master` abgezweigt | wie Feature, Ziel `master` |
| `dependabot/...` | automatische Abhängigkeits-Updates | Dependabot | Ziel `dev` |

**Warum dieses Modell?**

| Modell | Eignung für uns |
|---|---|
| Trunk-based / GitHub Flow (nur `main`) | einfach, aber kein Ort, an dem mehrere Teile vor der Produktion **gemeinsam** getestet werden |
| Git Flow (mit `release/*`, `hotfix/*`, `develop`) | sehr formal, für ein kleines Team und kurze Projektzeit zu schwergewichtig |
| **Vereinfachtes Git Flow (`dev` + `master` + Feature-Branches)** | ✅ `dev` = Staging, `master` = Produktion – passt 1:1 zu unseren Umgebungen aus Teil A/B; Release-Branches ersetzen wir durch Release Candidates (Tags) |

**Fork-Regel:** Gearbeitet wird ausschließlich im Fork. Pull Requests gehen **immer** nach `tumarisnur/HS_Mainz-Gatus` (`dev` bzw. `master`) – nie an das Original `TwiN/gatus` (GitHub schlägt bei Forks standardmäßig das Original als Ziel vor!).

## 2. Regeln für Commits und Pull Requests

- **Conventional Commits:** `<typ>(<bereich>): <beschreibung>`, z. B. `feat(monitoring): …`, `fix(deps): …`, `docs(devops): …`. Typen: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`; `!` kennzeichnet einen Breaking Change.
- Alle bisherigen Commits der Gruppe folgen dem Schema (Stand Teil E: 21 Commits, davon `docs` 8, `feat` 5, `ci` 4, `fix` 2, `test` 1, `style` 1).
- **Automatisch geprüft** (`.github/workflows/pr-conventions.yml`): PR-Titel nach Conventional Commits und Branch-Name nach `<INITIALEN>/<thema>`, `hotfix/<thema>` oder `dependabot/…`.
- **Ein PR = ein Thema**, Beschreibung mit Änderungen, Nachweis (Pipeline-Lauf) und Hinweisen – wie in PR #1–#5.
- **Merge nur, wenn:** Pipeline grün (inkl. Security-Stufe, Staging-Abnahme, CodeQL) und Review durch eine zweite Person (Vier-Augen-Prinzip). Einstellen unter *Settings → Branches → Branch protection rules* für `dev` und `master`.
- **Versioniert wird alles:** Code, Pipeline, Infrastruktur, Monitoring-Regeln, Dashboards, Sicherheitsausnahmen – und welche Version in Produktion läuft (`iac/environments/prod.env`).

## 3. Versionierung (Semantic Versioning)

Versionsnummern nach **SemVer `MAJOR.MINOR.PATCH`**:

| Teil | Erhöhen bei | Beispiel |
|---|---|---|
| MAJOR | inkompatible Änderung (z. B. Konfigurationsformat, Port, Datenbank-Schema) – Commit mit `!` | 1.4.2 → 2.0.0 |
| MINOR | neue Funktion, abwärtskompatibel (`feat`) | 1.4.2 → 1.5.0 |
| PATCH | Fehlerbehebung/Sicherheitsupdate (`fix`) | 1.4.2 → 1.4.3 |
| Pre-Release | Release Candidate zur Abnahme | 1.5.0-rc.1, 1.5.0-rc.2 → 1.5.0 |

**Zwei Versionslinien:** Das Original-Projekt versioniert mit `vX.Y.Z` (aktuell v5.38.0). Wir liefern eine **eigene Distribution** (eigenes Image, eigene Pipeline, eigene Härtung) und versionieren sie unabhängig mit dem Tag-Präfix **`hsm-v`** (HS Mainz): `hsm-v1.0.0`. So gibt es keine Verwechslung mit Upstream-Tags; die **Upstream-Basis** steht in jedem Changelog-Eintrag (1.0.0 = Gatus v5.38.0 + 21 Commits).

**Image-Tags in der Registry** (`ghcr.io/tumarisnur/hs_mainz-gatus`):

| Tag | Entsteht durch | Verwendung |
|---|---|---|
| `1.0.0` | Release `hsm-v1.0.0` | **Produktion** (fest in `prod.env`), Rollback-Ziel |
| `1.0` | jedes finale Release 1.0.x | automatische Patch-Updates (optional) |
| `stable` | letztes finale Release | Demo/Ausprobieren |
| `1.0.0-rc.1` | Release Candidate | Abnahme vor dem Merge |
| `dev` | jeder Push auf `dev` | Staging-Server |
| `latest`, `sha-…` | jeder Push auf `master` | Nachverfolgung, nicht für Produktion |

## 4. Release-Prozess

```mermaid
flowchart LR
    A[Features in dev<br/>CHANGELOG: Unreleased] --> B[Release vorbereiten<br/>Version festlegen<br/>CHANGELOG-Abschnitt]
    B --> RC[Tag hsm-vX.Y.Z-rc.N<br/>→ Pre-Release + Image]
    RC --> AB{Abnahme auf<br/>Staging ok?}
    AB -->|nein| FIX[Fix in dev] --> RC
    AB -->|ja| PR[PR dev → master<br/>Review]
    PR --> T[Tag hsm-vX.Y.Z<br/>auf master]
    T --> WF[release.yml:<br/>Prüfen · Pipeline · Veröffentlichen]
    WF --> PROD[PR: prod.env auf X.Y.Z<br/>→ Ausrollen nach Freigabe]
```

**Schritt für Schritt**
1. **Version festlegen** nach SemVer anhand der Commits seit dem letzten Release (`feat` → MINOR, `fix` → PATCH, `!` → MAJOR).
2. **`CHANGELOG.md` pflegen:** Einträge aus *Unreleased* in einen neuen Abschnitt `## [X.Y.Z]` verschieben (Hinzugefügt / Geändert / Behoben / Sicherheit) – per PR nach `dev`. Der Release-Workflow prüft im PR bereits, ob Version und Abschnitt gültig sind (Probelauf).
3. **Release Candidate:** `git tag hsm-vX.Y.Z-rc.1 && git push origin hsm-vX.Y.Z-rc.1` → Pre-Release mit Image `X.Y.Z-rc.1`; Abnahme auf Staging.
4. **Release-PR `dev` → `master`** mit Review.
5. **Finales Tag auf `master`:** `git tag hsm-vX.Y.Z && git push origin hsm-vX.Y.Z`.
6. **Release-Workflow** (`.github/workflows/release.yml`) läuft automatisch:

| Job | Inhalt | Bricht ab, wenn … |
|---|---|---|
| 1 Prepare | Tag gegen SemVer-Schema prüfen; finale Version nur auf `master`; Version nicht kleiner als das vorige Release; Release Notes aus `CHANGELOG.md` + Liste aller Commits seit dem vorigen Release | Schema falsch, Tag nicht auf `master`, Version zu klein, kein Changelog-Abschnitt |
| 2 Pipeline | **dieselbe Pipeline wie bei jedem Push** (`ci.yml` als wiederverwendbarer Workflow): Lint, Security-Scans, Tests, Builds, Image-Scan, SBOM, Staging-Abnahme | irgendeine Stufe rot |
| 3 Publish | Multi-Arch-Image mit Versions-Tags nach GHCR; **GitHub-Release** mit Release Notes, Binaries für 4 Plattformen, SBOM und SHA-256-Prüfsummen; finale Releases über Environment `production` (manuelle Freigabe möglich) | – |

7. **Ausrollen:** PR, der in `iac/environments/prod.env` nur die Version ändert (`…:X.Y.Z`) → nach Merge `docker compose … up -d` auf dem Prod-Server bzw. `terraform apply` (Teil B). Damit steht im Git-Verlauf, **wann welche Version in Produktion ging und wer sie freigegeben hat**.

## 5. Hotfix, Rollback und Upstream-Updates

**Hotfix** (Fehler in Produktion, `dev` enthält schon unfertige Features):
1. `hotfix/<thema>` von `master` abzweigen, Fix + Changelog-Abschnitt `X.Y.(Z+1)`.
2. PR nach `master`, Tag `hsm-vX.Y.(Z+1)` → Release-Workflow.
3. `master` zurück nach `dev` mergen, damit der Fix nicht verloren geht.

**Rollback:** In `prod.env` die vorige Version eintragen (Revert des letzten Versions-PRs) und neu ausrollen – alle Release-Images bleiben in der Registry. Weil auch Konfiguration und Infrastruktur versioniert sind, kann bei Bedarf der komplette Stand eines Releases ausgecheckt werden (`git checkout hsm-vX.Y.Z`).

**Upstream-Updates** (neue Gatus-Version im Original):
```powershell
git remote add upstream https://github.com/TwiN/gatus.git   # einmalig, nur lesend
git fetch upstream --tags
git checkout -b XY/upstream-v5.39.0 dev
git merge v5.39.0                                            # Konflikte lösen, Pipeline prüft alles
git push origin XY/upstream-v5.39.0                          # PR nach dev im Fork
```
Im Changelog als `### Geändert – Upstream-Basis Gatus v5.39.0`; je nach Upstream-Änderung MINOR- oder MAJOR-Release. **Nie** zurück an `TwiN/gatus` pushen.

## 6. Bezug zu C06 – Best Practices

| Best Practice / häufiger Fehler (C06) | Umsetzung in Teil E |
|---|---|
| Versionierung von Pipeline und Konfiguration | Release-Workflow, Changelog, Branch-Regeln und die Produktionsversion liegen im Repository |
| End-to-End-Automatisierung, keine manuellen Eingriffe | Tag → automatische Prüfung, Pipeline, Image, Release; manuell nur die bewusste Freigabe |
| Getrennte Umgebungen | `dev` → Staging, Release Candidates zur Abnahme, `master`/Tags → Produktion |
| Gute Fehlermeldungen | Workflow-Fehler nennen Ursache und Lösung („Finale Releases nur von Commits auf master …“) |

## 7. Tests und Nachweise

- **Lokal (Git Bash):** Tag-Schema – gültig: `hsm-v1.0.0`, `hsm-v1.0.0-rc.1`, `hsm-v1.2.10`; abgelehnt: `v1.0.0`, `hsm-v1.0`, `hsm-v01.0.0`, `hsm-v1.0.0-beta`, `hsm-v1.0.0-rc.0`. Versionsvergleich (0.9.0 nach 1.0.0 → Fehler), Release Notes aus `CHANGELOG.md` (ohne Link-Definitionen), fehlender Abschnitt → Fehler, Commit-Liste seit Fork-Basis.
- `actionlint` für alle geänderten Workflows ohne Befund.

- **Probelauf im PR #6:** Job „Prepare release“ ermittelt `hsm-v1.0.0` aus `CHANGELOG.md` und baut die Release Notes – grün.
- **Echter Durchlauf mit Release Candidate `hsm-v1.0.0-rc.1`** ([Run](https://github.com/tumarisnur/HS_Mainz-Gatus/actions/runs/50907799346), [Release](https://github.com/tumarisnur/HS_Mainz-Gatus/releases/tag/hsm-v1.0.0-rc.1)):
  - Prepare → komplette Pipeline als Gate (Lint, Security, Tests, 4 Builds, Image-Scan, SBOM, **Staging-Abnahme**) → Publish – alles grün.
  - GitHub-Pre-Release „Gatus HS Mainz 1.0.0-rc.1“ mit Release Notes aus dem Changelog, Liste der 26 Commits seit Fork-Basis, Binaries für 4 Plattformen, SBOM und `SHA256SUMS.txt`.
  - Image `ghcr.io/tumarisnur/hs_mainz-gatus:1.0.0-rc.1` für amd64 und arm64; `stable` und `1.0` wurden – wie gewollt – für den Release Candidate **nicht** gesetzt.
  - *Erfahrung:* Der erste Versuch scheiterte im Schritt „Docker meta“ an einem kurzzeitigen Serverfehler von GitHub („No server is currently available“). Nur der fehlgeschlagene Job wurde neu gestartet (*Re-run failed jobs*) – Prepare und Pipeline mussten nicht wiederholt werden.

## 8. Herausforderungen und Erfahrungen

| Herausforderung | Lösung |
|---|---|
| Fork ohne Tags; Upstream-Versionen (`v5.x`) gehören nicht uns | eigene Versionslinie `hsm-vX.Y.Z`, Upstream-Basis im Changelog |
| Upstream-Workflows `publish-latest`/`publish-release` würden im Fork bei jedem Release an fehlenden Docker-Hub-Zugangsdaten scheitern | auf `github.repository == 'TwiN/gatus'` beschränkt; der Fork veröffentlicht über `release.yml` nach GHCR |
| Release-Pipeline darf nicht weniger prüfen als die normale Pipeline | `ci.yml` wird als wiederverwendbarer Workflow aufgerufen – eine Quelle, keine Kopie |
| Produktion mit `:latest` ist nicht reproduzierbar | feste Version in `prod.env`, Änderung nur per PR |
| `grep -P` verhält sich je nach System-Locale unterschiedlich | portables `sed` im Workflow (lokal unter Git Bash aufgefallen) |

## 9. Ausblick
- Changelog-Entwurf automatisch aus Conventional Commits erzeugen (z. B. release-please, git-cliff).
- Signierte Tags und signierte Images (cosign) für nachweisbare Herkunft.
- Automatisches Ausrollen eines Release Candidates auf den Staging-Server (Teil B, GitHub OIDC).
