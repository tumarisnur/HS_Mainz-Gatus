# Teil D – Sicherheit und DevSecOps für Gatus

> Gruppenarbeit Software Engineering (HS Mainz, Wirtschaftsinformatik, 3. Semester) – Bereich „Build, Delivery and Deployment“.
> Aufgabe laut Brief: *„Integration von Sicherheitsprüfungen und -mechanismen in den CI/CD-Prozess, um Sicherheitslücken frühzeitig zu erkennen und zu beheben.“* (Workshop-Folie: *„Nennen von Verfahren, um Lücken frühzeitig zu erkennen und zu beheben.“*)

## 0. Einordnung

Kapitel 9 („Sicherheitsaspekte und DevSecOps“) lag uns nicht als Foliensatz vor. Wir stützen uns daher auf den Aufgaben-Brief und die Sicherheitsbezüge aus den anderen Kapiteln:
- **C06 CI/CD:** statische Code-Analyse „identifiziert potenzielle Schwachstellen, Sicherheitslücken“; Werkzeuge für *Security und DevSecOps*: Snyk, Aqua Security, HashiCorp Vault, SonarQube, Clair; DevSecOps als aktueller Trend.
- **C07 IaC:** Sicherheitsressourcen (Zugangskontrollen, Zertifikate) sind Teil der Infrastruktur.
- **C08 Monitoring:** Audit-Logging und Incident Management.

**DevSecOps** bedeutet: Sicherheit ist keine Abnahme am Ende, sondern **in jedem Schritt der Pipeline automatisiert** – „**Shift Left**“: Lücken so früh wie möglich finden, wenn die Behebung am billigsten ist (beim Commit statt in Produktion).

## 1. Was schützen wir? (Angriffsfläche)

| Bereich | Risiko | Beispiel |
|---|---|---|
| Eigener Code | Programmierfehler mit Sicherheitsfolgen | Injection, unsichere TLS-Einstellungen |
| Abhängigkeiten (Supply Chain) | bekannte Lücken in Bibliotheken | 33 erreichbare Lücken in Go/Modulen (Abschnitt 4) |
| Geheimnisse | Passwörter/Tokens im Repository | Teams-Webhook in der Upstream-Historie (Abschnitt 4) |
| Container-Image | veraltete Pakete, Start als root | Dockerfile ohne `USER` |
| Infrastruktur (IaC) | offene Ports, unverschlüsselte Daten | Security Group, Festplatte, Metadaten-Dienst |
| Pipeline selbst | zu weite Rechte, kompromittierte Actions | `GITHUB_TOKEN` mit Schreibrechten |
| Laufender Betrieb | neue Lücken nach dem Release | CVEs, die erst später bekannt werden |

## 2. Sicherheit in jeder Pipeline-Stufe

```mermaid
flowchart LR
    C[Code<br/>PR-Review · Dependabot<br/>SECURITY.md] --> S1
    subgraph CI [Pipeline ci.yml]
        S1[1 Security scans<br/>govulncheck · gitleaks<br/>Trivy fs · Trivy config] --> T[2 Tests]
        T --> D4[4 Docker<br/>Trivy Image-Scan<br/>kein root · SBOM]
        D4 --> S5[5 Staging<br/>gehärteter Stack<br/>Abnahmetest]
        S5 --> DL[6 Deliver<br/>nur wenn alles grün]
    end
    Q[codeql.yml<br/>SAST: Go · JS · Actions<br/>+ wöchentlich] --> DL
    DL --> RUN[Betrieb<br/>gehärtete IaC · Monitoring<br/>Dependabot · CodeQL wöchentlich]
    RUN -.neue Lücken.-> C
```

| Kernschritt (C06) | Sicherheitsmaßnahme | Werkzeug | Bricht ab bei |
|---|---|---|---|
| **Code** | Review per Pull Request, automatische Update-PRs für alle Abhängigkeiten, Meldeweg für Lücken | GitHub, **Dependabot** (Go, npm, Actions, Docker, Compose, Terraform), `SECURITY.md` | – |
| **Build** | feste, gepatchte Go-Version (`go.mod`, Builder-Image `golang:1.26.12-alpine`), Stückliste aller Komponenten | Go-Toolchain, **SBOM** (CycloneDX, Trivy) | – |
| **Test** – Abhängigkeiten (SCA) | bekannte Lücken, **die der Code tatsächlich aufruft** | **govulncheck** | jede erreichbare Lücke |
| **Test** – Abhängigkeiten (SCA) | bekannte Lücken in Go-Modulen und npm-Laufzeitpaketen | **Trivy fs** | HIGH/CRITICAL mit verfügbarem Fix |
| **Test** – Geheimnisse | Passwörter, Tokens, Schlüssel in Dateien und in **unseren Commits** | **gitleaks** | jeder Fund (außer begründeten Ausnahmen) |
| **Test** – Code (SAST) | Sicherheitsfehler im eigenen Code (Go, JavaScript, Workflows) | **CodeQL** (`security-extended`) | Ergebnis im Reiter *Security → Code scanning* und im PR |
| **Test** – IaC | Fehlkonfiguration in Dockerfile und Terraform | **Trivy config** (+ Terraform-Tests aus Teil B) | HIGH/CRITICAL |
| **Deliver** | Image-Scan, Image darf nicht als root laufen; ausgeliefert wird nur, wenn Stufe „Security scans“ grün ist | **Trivy image** | HIGH/CRITICAL mit Fix, `USER` fehlt/root |
| **Deploy/Operate** | gehärtete Infrastruktur und Container | Terraform (Teil B), Compose-Härtung (Abschnitt 4.5) | Terraform-Tests, Abnahmetest |
| **Monitor** | neue Lücken in unverändertem Code, Zertifikatsablauf | CodeQL wöchentlich, Dependabot täglich/wöchentlich, Alert `CertificateExpiresSoon` (Teil C) | – |

**Gate-Regel:** Die Pipeline bricht bei **HIGH/CRITICAL-Lücken ab, für die es einen Fix gibt** (`--ignore-unfixed`). Ohne verfügbaren Fix kann das Team nichts tun – solche Funde werden beobachtet statt die Pipeline dauerhaft rot zu machen (sonst gewöhnt man sich an Rot und übersieht echte Probleme).

## 3. Werkzeugwahl (Bezug zu C06)

| Kategorie | In C06 genannt | Unsere Wahl | Begründung |
|---|---|---|---|
| Abhängigkeiten (SCA) | Snyk | **govulncheck** + **Trivy** | Open Source, ohne Konto; govulncheck prüft *Erreichbarkeit* (weniger Fehlalarme) |
| Container-Scan | Aqua Security, Clair | **Trivy** (Open-Source-Werkzeug von Aqua) | ein Werkzeug für Abhängigkeiten, Images, IaC und SBOM |
| Statische Code-Analyse | SonarQube | **CodeQL** | für öffentliche Repositories kostenlos, in GitHub integriert, kein eigener Server |
| Geheimnisse | HashiCorp Vault (Verwaltung) | **gitleaks** (Erkennung), GitHub Secrets, zufällige Passwörter (Teil B) | Vault lohnt sich erst mit mehreren Servern → Ausblick |

## 4. Ergebnisse: Lücken erkannt **und** behoben

### 4.1 Abhängigkeiten – govulncheck: 33 → 0
Der erste Scan meldete **33 Schwachstellen, die der Gatus-Code tatsächlich erreicht**:

| Quelle | Lücken | Ursache | Behebung |
|---|---|---|---|
| Go-Standardbibliothek | 29 (u. a. HTTP/2-Abstürze, TLS, `html/template`) | Go 1.26.3 veraltet | **Go 1.26.12** (`go.mod`, Pipeline, Builder-Image) |
| `go-jose` | 3 (DoS beim Parsen von Schlüsseln) | v4.1.4 | **v4.1.6** |
| `golang.org/x/net` | 2 (CPU-Last, gleiche IDs wie in der Standardbibliothek) | v0.62.0 | **v0.64.0** |
| `golang.org/x/crypto/openpgp` | 1 (Paket „unsicher by design“, **kein Fix**) | eingebunden über `go-github v48` (GitHub-Alerting) | **go-github v86** – neueste Version ohne API-Änderung, nutzt kein openpgp mehr |

Ergebnis danach: **„Your code is affected by 0 vulnerabilities.“** Build, `go vet` und alle Tests grün.

*Erfahrung:* Die neueste Version `go-github v93` hätte Codeänderungen erfordert (neue API). Wir haben systematisch die **neueste kompatible Version** gesucht (v86) – kleinstmögliche Änderung bei behobener Lücke.

### 4.2 Abhängigkeiten – Trivy
| Bereich | Vorher | Nachher | Maßnahme |
|---|---|---|---|
| Go-Module | 1 HIGH (`golang.org/x/image`) | 0 | Update auf v0.45.0 |
| npm – **Laufzeit** (im Browser ausgeliefert) | 6 HIGH, u. a. **DOMPurify** (XSS-Schutz) und `@vue/server-renderer` | **0** | `npm audit fix` (nur nicht-brechende Updates), UI neu gebaut |
| npm – Build-Werkzeuge | 78 (6 kritisch, 33 hoch) | 35 (2 kritisch, 9 hoch laut `npm audit`) | Rest nur mit brechenden Updates lösbar → **Risikoakzeptanz** (Abschnitt 5) |

### 4.3 Geheimnisse – gitleaks
- **Aktuelle Dateien:** 7 Funde. Davon **2 echte Passwörter in `iac/.env`** – korrekt in `.gitignore`, nie committet. **5 Fehlalarme**: Beispiel-Zertifikate (`.examples/docker-compose-mtls`), Testschlüssel (`testdata/`), dokumentierte Beispiel-bcrypt-Hashes (README, Tests) → einzeln geprüft und als **begründete Ausnahmen** in [`.gitleaks.toml`](../../.gitleaks.toml) eingetragen.
- **Komplette Git-Historie (1 736 Commits, 3,5 min):** 13 historische Funde aus dem Upstream-Projekt (2020–2022), darunter ein **Microsoft-Teams-Webhook in `config.yaml` (2021)**. Lehre: *Ein Geheimnis, das einmal committet wurde, bleibt in der Historie – Löschen reicht nicht, es muss ungültig gemacht (rotiert) werden.*
- In der Pipeline: Scan aller aktuellen Dateien **und aller Commits, die wir auf Upstream gesetzt haben** (`origin/master..HEAD`) – schnell und fängt auch Geheimnisse, die in einem späteren Commit wieder gelöscht wurden.

### 4.4 Fehlkonfiguration – Trivy config
| Datei | Fund | Maßnahme |
|---|---|---|
| Dockerfile | HIGH: Image läuft als **root** | `USER 65534:65534` („nobody“); Gatus erkennt das und nutzt unprivilegiertes ICMP (`client.ShouldRunPingerAsPrivileged`) |
| Dockerfile | HIGH: `apk add` ohne `--no-cache` | `apk --no-cache add` |
| Dockerfile | – (Drift) | Builder-Image von `golang:alpine` (wechselnde Version) auf `golang:1.26.12-alpine` festgelegt |
| Dockerfile | LOW: kein `HEALTHCHECK` | nicht möglich im `scratch`-Image (keine Shell/kein curl) – Überwachung über Gatus/Prometheus (Teil C) |
| Terraform | **70 Prüfungen bestanden** | – |
| Terraform | CRITICAL: ausgehender Verkehr unbeschränkt | **Risikoakzeptanz** (Abschnitt 5) mit Kommentar direkt im Code |

### 4.5 Härtung zur Laufzeit (Defense in Depth)
In [`iac/compose.yaml`](../../iac/compose.yaml) läuft Gatus zusätzlich mit `user: 65534`, `read_only: true` (Dateisystem schreibgeschützt), `cap_drop: [ALL]` (keine Linux-Capabilities) und `no-new-privileges`. Das schützt auch dann, wenn ein Upstream-Image ohne `USER` verwendet wird (DEV-Umgebung). **Nachweis:** Abnahmetest aus Teil B/C mit gehärtetem Gatus – alle Prüfungen inkl. Alarm-Durchlauf bestanden.

Bereits aus Teil A–C vorhanden: Least-Privilege-Rechte in der Pipeline (`contents: read`, Schreibrechte nur im Deliver-Job), Wegwerf-Passwörter je Pipeline-Lauf (im Log maskiert), Web-Oberflächen nur an `127.0.0.1`, Server nur per SSH aus erlaubtem IP-Bereich, verschlüsselte Festplatte, IMDSv2 (Teil B), Alarm bei ablaufenden TLS-Zertifikaten (Teil C).

### 4.6 Nachweis in der Pipeline
[Run #14](https://github.com/tumarisnur/HS_Mainz-Gatus/actions/runs/50659566045) (Branch `TN/devsecops`) – alle Stufen grün:
- **Security scans** (55 s): govulncheck 0 Lücken, gitleaks (Dateien + eigene Commits) 0 Funde, Trivy-Abhängigkeiten 0 HIGH/CRITICAL, Trivy-Konfiguration 0 HIGH/CRITICAL.
- **Docker:** Image mit neuem Dockerfile gebaut, Smoke-Test als Benutzer `65534`, Trivy-Image-Scan ohne Befund, SBOM als Artefakt.
- **Staging:** kompletter Stack mit dem gehärteten Pipeline-Image, Abnahmetest inkl. Alarm-Durchlauf bestanden.
- **CodeQL:** 161 Sicherheitsregeln (Go 35, JavaScript/TypeScript 103, GitHub Actions 23) – **0 Funde**.

## 5. Prozess: Umgang mit Funden

```mermaid
flowchart LR
    F[Fund<br/>Pipeline · Dependabot · CodeQL · Meldung] --> TR{Triage}
    TR -->|echt, Fix vorhanden| FX[Beheben<br/>Branch → PR nach dev]
    TR -->|Fehlalarm| AL[Ausnahme mit Begründung<br/>.gitleaks.toml / trivy:ignore]
    TR -->|echt, kein Fix / Fix bricht| RA[Risikoakzeptanz<br/>dokumentiert + Ausgleichsmaßnahme]
    FX --> CI[Pipeline grün<br/>→ dev → master]
    RA --> RV[Wiedervorlage<br/>Dependabot / CodeQL wöchentlich]
```

- **Fristen nach Schweregrad** – siehe [`SECURITY.md`](../../.github/SECURITY.md): kritisch 2 Werktage, hoch 7 Tage, mittel 30 Tage.
- **Ausnahmen stehen im Code, nicht im Kopf:** jede Ausnahme mit Begründung (`.gitleaks.toml`, `#trivy:ignore:AWS-0104` in `main.tf`) und damit per Pull Request reviewt und versioniert.

| Akzeptiertes Risiko | Begründung | Ausgleichsmaßnahme |
|---|---|---|
| npm-Build-Werkzeuge (vue-cli, webpack-dev-server, eslint): 2 kritisch, 9 hoch | laufen nur auf dem Entwickler-Rechner bzw. beim Build, werden **nicht** ausgeliefert; Behebung erfordert Wechsel von vue-cli auf Vite | Trivy prüft die Laufzeitpakete (0 Funde); Migration auf Vite als Ausblick |
| Unbeschränkter ausgehender Verkehr (Terraform) | Gatus ist ein Monitoring-Werkzeug und muss beliebige externe Ziele prüfen | eingehend nur SSH aus erlaubtem IP-Bereich |
| Upstream-Historie enthält alte Geheimnisse | Historie eines fremden Projekts kann/soll nicht umgeschrieben werden | Upstream informieren/Rotation; neue Commits werden lückenlos gescannt |

## 6. Geheimnisse (Secrets) im Projekt

| Wo | Wie geschützt |
|---|---|
| Lokal (`iac/.env`) | in `.gitignore`; gitleaks würde einen Commit erkennen |
| Pipeline | `GITHUB_TOKEN` mit minimalen Rechten; Staging-Passwörter pro Lauf zufällig erzeugt und maskiert (`::add-mask::`) |
| Server (Teil B) | `random_password` in Terraform, Datei nur für root lesbar (`0600`, per Test geprüft) |
| Offen | Passwörter stehen im Terraform-State → verschlüsselter Remote-State bzw. Secrets-Manager/Vault (Ausblick) |

## 7. Herausforderungen und Erfahrungen

| Herausforderung | Lösung / Erkenntnis |
|---|---|
| 33 erreichbare Lücken in einem aktiv gepflegten Projekt – fast alle durch eine **veraltete Go-Version** | Version zentral in `go.mod` statt an vier Stellen (Pipeline nutzt `go-version-file`), Dependabot für das Builder-Image |
| Eine Lücke ohne Fix (`openpgp`) | Ursache gesucht (transitive Abhängigkeit über `go-github`) und **die Abhängigkeit ersetzt** statt die Lücke zu ignorieren |
| Neueste Bibliotheksversion bricht die API | neueste *kompatible* Version (v86 statt v93) |
| Fehlalarme beim Secret-Scan | Triage jedes Funds; Ausnahmen eng gefasst (Pfad **und** Inhalt) |
| Firmen-Proxy mit eigenem TLS-Zertifikat: `docker build` konnte lokal keine Go-Module laden | Image-Bau und Image-Scan laufen in der Pipeline; lokal wurde die Härtung mit dem Upstream-Image geprüft |
| Ein netzwerkabhängiger Test (`TestCanPerformTLS`) schlug lokal einmal fehl | dreimal wiederholt grün – kein Zusammenhang mit den Updates („flaky“, siehe Teil A) |

## 8. Ausblick
- **Actions per Commit-SHA festlegen** statt per Tag (Schutz vor manipulierten Actions; Dependabot aktualisiert SHAs mit).
- **DAST** (dynamische Tests, z. B. OWASP ZAP) gegen die Staging-Umgebung aus Stufe 5.
- **Images signieren** (cosign) und Herkunftsnachweis (SLSA-Provenance) bei der Auslieferung.
- **Gatus-Dashboard schützen** (Basic Auth/OIDC, von Gatus unterstützt) und TLS vor dem Server für die Produktion.
- Frontend von vue-cli auf **Vite** migrieren → restliche Build-Werkzeug-Lücken entfallen.
- Secrets-Manager (Vault/AWS Secrets Manager) und GitHub-OIDC statt gespeicherter Cloud-Zugangsdaten.

## 9. Einstellungen im GitHub-Repository (einmalig, Admin)
- *Settings → Code security:* **Dependabot alerts + security updates**, **Secret scanning + Push protection**, **Private vulnerability reporting** aktivieren (für öffentliche Repositories kostenlos). Dependabot-Versions-Updates sind in Forks standardmäßig aus und müssen dort aktiviert werden.
- *Settings → Branches:* Schutzregel für `dev` und `master` – Merge nur nach grüner Pipeline („Security scans“, „CodeQL“) und Review.
