# Teil C – Monitoring & Logging für Gatus

> Gruppenarbeit Software Engineering (HS Mainz, Wirtschaftsinformatik, 3. Semester) – Bereich „Build, Delivery and Deployment“.
> Aufgabe laut Brief: *„Implementierung von Monitoring- und Logging-Mechanismen, die es ermöglichen, die Performance und Gesundheit des Projekts kontinuierlich zu überwachen.“*
> Baut auf **Teil B (IaC)** auf: `iac/compose.yaml` (Gatus, PostgreSQL, Prometheus, Grafana). Teil C ergänzt ihn über `iac/compose.override.yaml`.

## 0. Einordnung in die Vorlesung (C08 Monitoring & Logging)

Die drei Leitfragen der Vorlesung – und unsere Antwort für Gatus:

| Leitfrage (C08) | Antwort in unserem Stack |
|---|---|
| (1) Wie erkenne ich in Echtzeit, ob mein System unter Last steht / gestört ist? | **Metriken**: Prometheus fragt Gatus alle 10 s ab; Grafana-Dashboards zeigen Zustand und Antwortzeiten |
| (2) Was genau ist passiert, bevor ein kritischer Fehler aufgetreten ist? | **Zentrales Logging**: Alloy sammelt die Logs aller Container, Loki speichert sie, Grafana durchsucht sie (LogQL) |
| (3) Wie werde ich bei ungewöhnlichem Verhalten sofort benachrichtigt? | **Alerting** auf zwei Ebenen: Gatus → ntfy und Prometheus-Regeln → Alertmanager → ntfy |

**Monitoring vs. Logging vs. Tracing – angewandt auf Gatus**

| | Monitoring | Logging | Tracing |
|---|---|---|---|
| Was bei uns | Metriken `gatus_results_*`, `up` | Container-Logs aller 8 Dienste | – (Gatus bietet kein OpenTelemetry) |
| Werkzeug | Prometheus, Grafana, Alertmanager | Grafana Alloy, Loki, Grafana | Ausblick: OpenTelemetry / Tempo |
| Frage | *Was* ist passiert? | *Warum* ist es passiert? | *Wie* ist es passiert? |

**Der Monitoring-Prozess (C08) – Schritt für Schritt**

| Schritt (C08) | Umsetzung |
|---|---|
| 1. Metriken erfassen | Gatus prüft Endpoints (HTTP, TCP) und stellt Ergebnisse unter `/metrics` bereit (`metrics: true`, Teil B) |
| 2. Daten sammeln und speichern | Prometheus (Pull-Modell, Zeitreihendatenbank, Aufbewahrung 15 Tage) |
| 3. Analyse und Visualisierung | Grafana: Dashboard „Gatus – Service Monitoring“ (Teil B) + **„Gatus - Betrieb (Alerts & Logs)“** (Teil C) |
| 4. Alerting | 6 Alert-Regeln in Prometheus, Routing/Bündelung/Unterdrückung im **Alertmanager**, Zustellung per **ntfy** |
| 5. Feedback und Optimierung | Runbooks + Post-Incident-Review (Abschnitt 6); Beispiel: Ausfalltest deckte Fehlalarm auf → Regel verbessert |

**Der Logging-Prozess (C08) – Schritt für Schritt**

| Schritt (C08) | Umsetzung |
|---|---|
| Log-Erzeugung | Gatus schreibt strukturierte Zeilen, z. B. `[watchdog.executeEndpoint] Monitored group=…; endpoint=…; success=false` (Level über `GATUS_LOG_LEVEL`) |
| Log-Sammlung | **Grafana Alloy** liest die Container-Logs über die Docker-API (Log-Agent) |
| Speicherung | **Loki** (Labels `service`, `container`, `project`, `component`); lokal zusätzlich Log-Rotation 3 × 10 MB je Container |
| Analyse | LogQL-Abfragen, z. B. fehlgeschlagene Checks je Endpoint (Abschnitt 4) |
| Visualisierung | Grafana: Log-Panels und Log-Volumen im Dashboard „Betrieb“, frei über *Explore* |
| Fehlerbehebung und Audit | Runbooks verweisen auf die passenden Log-Abfragen |

**Klassen des Monitorings (C08)**, die wir abdecken: *Anwendungs-Monitoring* (Gatus-Metriken), *End-to-End-Monitoring* (Gatus prüft Dienste von außen wie ein Nutzer, inkl. externer Webseite und TLS-Zertifikat), *Container-Monitoring* (Zustand aller Compose-Dienste über `up`). *Host-Monitoring* (CPU/RAM) und *Distributed Tracing* sind Ausblick.

## 1. Ausgangslage (aus Teil B)

Teil B lieferte bereits: Gatus mit `metrics: true`, Prometheus mit Scrape-Job `gatus`, Grafana mit Gatus-Dashboard. **Es fehlten:** Alerting, zentrales Logging, Überwachung der Monitoring-Werkzeuge selbst und ein Prozess für Störungen.

## 2. Architektur

```mermaid
flowchart LR
    subgraph Ziele [Überwachte Dienste]
        PG[(PostgreSQL)]
        EXT[example.org]
        MON[Prometheus · Grafana ·<br/>Alertmanager · Loki · ntfy]
    end
    G[Gatus<br/>Health-Checks] -->|prüft| PG & EXT & MON
    G -->|/metrics| P[Prometheus<br/>+ Alert-Regeln]
    P -->|feuernde Alerts| AM[Alertmanager<br/>Bündeln · Routen · Unterdrücken]
    AM -->|kritisch| N1[ntfy: ops-critical]
    AM -->|Warnung| N2[ntfy: ops-warning]
    G -->|Ebene 1: direkt| N0[ntfy: gatus-alerts]
    C[Container-Logs<br/>aller Dienste] --> A[Grafana Alloy] --> L[(Loki)]
    P --> GR[Grafana<br/>Dashboards]
    L --> GR
    AM --> GR
```

| Dienst | Image | Adresse (lokal) | Zweck | Datei |
|---|---|---|---|---|
| Gatus | `GATUS_IMAGE` je Umgebung: Pipeline-Image `ghcr.io/tumarisnur/hs_mainz-gatus` (Staging/Prod) oder `twinproduction/gatus:v5.38.0` | http://localhost:8099 | Health-Checks, Metriken, Alerting Ebene 1 | `iac/gatus.yaml` (B) + `iac/monitoring/gatus-monitoring.yaml` (C) |
| Prometheus | `prom/prometheus:v3.5.0` | http://localhost:9090 | Metriken speichern, Alert-Regeln auswerten | `iac/monitoring/prometheus.yml`, `alert-rules.yml` |
| Alertmanager | `prom/alertmanager:v0.35.1` | http://localhost:9093 | Alerts bündeln, routen, unterdrücken | `iac/monitoring/alertmanager.yml` |
| ntfy | `binwiederhier/ntfy:v2.38.4` | http://localhost:8095 | Benachrichtigungen (Web-App, Handy-App) | – |
| Loki | `grafana/loki:3.7.11` | nur intern | zentrale Log-Speicherung | – |
| Alloy | `grafana/alloy:v1.23.0` | nur intern | Log-Agent (Docker-Logs → Loki) | `iac/monitoring/config.alloy` |
| Grafana | `grafana/grafana:12.1.0` | http://localhost:3000 | Visualisierung von Metriken, Logs, Alerts | `iac/grafana/provisioning/…` |

**Zusammenspiel mit Teil B:** Docker Compose liest `compose.override.yaml` automatisch zusätzlich zu `compose.yaml`. Gatus bekommt `GATUS_CONFIG_PATH=/config` und führt dadurch `config.yaml` (Teil B) und `monitoring.yaml` (Teil C) zusammen – die Dateien von Teil B bleiben unverändert. Nur `prometheus.yml` wird ersetzt (der Scrape-Job `gatus` ist übernommen), weil Prometheus nur eine Konfigurationsdatei liest.

## 3. Alerting-Konzept

### Zwei Ebenen
1. **Anwendungsebene – Gatus → ntfy (`gatus-alerts`):** Gatus alarmiert nach **3 Fehlschlägen in Folge** und sendet nach **2 Erfolgen** eine Entwarnung. Die Nachricht enthält die verletzte Bedingung (z. B. `🔴 [STATUS] (0) == 200`).
2. **Plattformebene – Prometheus → Alertmanager → ntfy (`ops-critical` / `ops-warning`):** Regeln über alle Endpoints – auch die aus Teil B – und über die Monitoring-Werkzeuge selbst („Wer überwacht den Wächter?“).

### Alert-Regeln (schwellenwertbasiert, C08)

| Alert | Auslöser | Dauer (`for`) | Schweregrad → Kanal |
|---|---|---|---|
| `GatusDown` | Prometheus erreicht Gatus nicht (`up{job="gatus"} == 0`) | 1 min | critical → `ops-critical` |
| `MonitoringComponentDown` | Prometheus, Alertmanager, Loki oder Alloy nicht erreichbar | 2 min | warning → `ops-warning` |
| `EndpointDown` | Health-Check eines Endpoints schlägt fehl | 2 min | critical → `ops-critical` |
| `EndpointSlow` | Antwortzeit > 1 s | 5 min | warning → `ops-warning` |
| `EndpointFlapping` | ≥ 4 Zustandswechsel in 15 min (Instabilität) | 1 min | warning → `ops-warning` |
| `CertificateExpiresSoon` | TLS-Zertifikat läuft in < 14 Tagen ab | 10 min | warning → `ops-warning` |

### Benachrichtigungsstrategien (C08) im Alertmanager
- **Kanalspezifisch:** kritische Alerts in eigenes Topic mit Priorität *urgent* (🚨), Warnungen mit Priorität *default*.
- **Deduplizierung:** `group_by: [alertname, key]` bündelt gleiche Alerts; Wiederholung erst nach 1 h (kritisch) bzw. 4 h (Warnung).
- **Unterdrückung redundanter Alerts:** Ist ein Endpoint `EndpointDown`, werden `EndpointSlow`/`EndpointFlapping` desselben Endpoints unterdrückt (*inhibit rule*) – im Test nachgewiesen.
- **Kontextbasiert:** jede Nachricht enthält Zusammenfassung, Beschreibung, Link zur Prometheus-Abfrage und einen **Runbook-Link** (Abschnitt 6).

### Maßnahmen gegen „Alert Fatigue“
- Wartezeiten (`for`) und Gatus-Schwellen (`failure-threshold: 3`) – ein einzelner Fehlschlag, z. B. beim Start (Grafana ist noch nicht bereit), löst keinen Alarm aus.
- Flapping-Erkennung statt Fehlerquote (siehe Abschnitt 5, Befund aus dem Ausfalltest).

## 4. Logging-Konzept

- **Erzeugung:** Gatus loggt jeden Check: `… [watchdog.executeEndpoint] Monitored group=external; endpoint=example-website; …; success=false; errors=1; duration=133ms`. Log-Level per `GATUS_LOG_LEVEL` (Standard `INFO`, zur Fehlersuche `DEBUG`).
- **Sammlung:** Alloy erkennt alle Container des Compose-Projekts `gatus-iac` automatisch und vergibt Labels `service`, `container`, `project`; bei Gatus zusätzlich `component` (z. B. `watchdog.executeEndpoint`).
- **Speicherung:** Loki (Volume `loki_data`); lokal begrenzt die Log-Rotation von Docker die Größe auf 3 × 10 MB je Container.
- **Nützliche LogQL-Abfragen** (Grafana → *Explore* → Loki):

| Zweck | Abfrage |
|---|---|
| Alle Gatus-Logs | `{service="gatus"}` |
| Fehlgeschlagene Checks | `{service="gatus", component="watchdog.executeEndpoint"} \|= "success=false"` |
| Fehlschläge je Endpoint (5 min) | `sum by (endpoint) (count_over_time({service="gatus"} \|= "success=false" \| regexp "endpoint=(?P<endpoint>[^;]+);" [5m]))` |
| Fehler/Warnungen aller Dienste | `{project="gatus-iac"} \|~ "(?i)(error\|warn\|fail)"` |
| Versendete Gatus-Alerts | `{service="gatus", component="watchdog.handleAlertsToTrigger"}` |

## 5. Tests und Nachweise

### Unit-Tests der Alert-Regeln (`iac/monitoring/alert-rules.test.yml`)
Mit `promtool test rules` werden Zeitreihen simuliert und geprüft, ob genau die erwarteten Alerts feuern – **7 Szenarien**, u. a.: Gatus fällt aus → `GatusDown` nach 1 min; kurzer Fehlschlag beim Start → **kein** Alarm; Zertifikat in 7 Tagen → Warnung, in 30 Tagen → keine; Flapping → Warnung; einzelner Ausfall mit Erholung → **kein** Flapping (Regressionstest). Läuft automatisch in der CI-Pipeline (Teil A, Job „IaC & monitoring config“) zusammen mit `promtool check config`, `amtool check-config`, `alloy validate` und `docker compose config`.

### Abnahmetest in jeder Pipeline (Stufe 5 „Staging“)
Der komplette Monitoring-Stack wird bei **jedem Push** mit dem neu gebauten Gatus-Image gestartet und von außen geprüft ([`iac/tests/acceptance_test.py`](../../iac/tests/acceptance_test.py)): alle 5 Prometheus-Ziele `up`, 6 Alert-Regeln fehlerfrei, Alertmanager und ntfy bereit, Grafana-Datenquellen (Prometheus, Loki, Alertmanager) und Dashboards eingerichtet, Gatus-Logs in Loki abrufbar – und ein **echter Alarm-Durchlauf**: Loki wird gestoppt, Gatus muss über ntfy alarmieren; nach dem Neustart muss die Entwarnung kommen. Damit ist der Ausfalltest aus diesem Abschnitt automatisiert und läuft als Regressionstest bei jeder Änderung.

### Ausfalltest 1 (Loki gestoppt, 20.12.2026)

| Zeit | Ereignis |
|---|---|
| 16:44:44 | `docker compose stop loki` |
| 16:46:17 | **Gatus → ntfy** `gatus-alerts`: „Gatus: monitoring/loki – failed 3 time(s) in a row“ |
| 16:47:46 | **Alertmanager → ntfy** `ops-warning`: `MonitoringComponentDown` (job loki) |
| 16:48:16 | **Alertmanager → ntfy** `ops-critical` (🚨, Priorität 5): `EndpointDown` loki |
| 16:48:19 | `docker compose start loki` |
| 16:49:39 | **Gatus → ntfy**: „alert has been resolved after passing successfully 2 time(s)“ |
| 16:52:16 | ❌ **Fehlalarm** `ops-warning`: `EndpointHighFailureRate` loki – *nach* der Erholung |
| 16:52:46 | ✅ `ops-warning`: Resolved `MonitoringComponentDown` |

**Befund:** Die damalige Regel „Fehlerquote > 20 % in 10 min“ feuerte noch Minuten nach der Erholung, weil der Ausfall im Zeitfenster lag → klassische *Alert Fatigue*. **Maßnahme:** Regel ersetzt durch `EndpointFlapping` (zählt Zustandswechsel; ein Ausfall + Erholung = 2 Wechsel = kein Alarm) und als Regressionstest aufgenommen.

Außerdem sichtbar: `example-website` scheitert im Firmennetz mit `x509: certificate signed by unknown authority` (TLS-Proxy) → `EndpointDown` feuert korrekt; das gleichzeitig ausgelöste „instabil“ für denselben Endpoint wurde vom Alertmanager **unterdrückt** (`inhibitedBy=1`).

### Ausfalltest 2 – nach der Korrektur (Loki gestoppt, 20.12.2026)

| Zeit | Ereignis |
|---|---|
| 16:54:39 | `docker compose stop loki` |
| 16:56:17 | **Gatus → ntfy** `gatus-alerts`: Alarm monitoring/loki |
| 16:57:41 | `docker compose start loki` |
| 16:57:46 | `ops-warning`: 🚨 `MonitoringComponentDown` |
| 16:59:09 | **Gatus → ntfy**: Entwarnung monitoring/loki |
| 17:02:46 | `ops-warning`: ✅ Resolved `MonitoringComponentDown` |
| 17:03:16 | `ops-critical`: ✅ Resolved `EndpointDown` |

**Ergebnis:** kein Fehlalarm mehr nach der Erholung. Alarm über Gatus nach ~1,5 min, Entwarnungen über beide Ebenen. Die erneute `EndpointDown`-Meldung für Loki wurde vom Alertmanager **dedupliziert**: Derselbe Alert war um 16:48 schon gemeldet worden und das Wiederholungsintervall (1 h) lief noch, weil die damalige Entwarnung durch einen Neustart des Alertmanagers verloren ging (siehe Abschnitt 8). Konfigurationsänderungen deshalb per `POST http://localhost:9093/-/reload` laden statt neu zu starten.

## 6. Incident Management (C08)

**Ablauf bei einer Benachrichtigung:** Erkennen (ntfy) → Runbook öffnen → Ursache über Dashboard „Betrieb“ und Logs eingrenzen → beheben → Entwarnung abwarten (✅ Resolved) → bei kritischen Alerts kurzer **Post-Incident-Review** (Chronologie aus ntfy/Loki, Ursache per *5-Why*, Maßnahmen).

### Runbook: GatusDown
Gatus selbst ist nicht erreichbar – **keine** Endpoint-Überwachung mehr.
1. `docker compose ps gatus` und `docker compose logs --tail 50 gatus` (oder Loki: `{service="gatus"}`).
2. Häufige Ursachen: Konfigurationsfehler nach Änderung (Gatus beendet sich bei ungültiger Config), PostgreSQL nicht erreichbar.
3. Beheben, `docker compose up -d gatus`, prüfen: http://localhost:8099/health.

### Runbook: MonitoringComponentDown
Eine Monitoring-Komponente (Prometheus, Alertmanager, Loki, Alloy) antwortet nicht.
1. Label `job` in der Nachricht zeigt die Komponente; `docker compose ps` / `docker compose logs <dienst>`.
2. `docker compose up -d <dienst>`; Prometheus → *Status → Targets* muss wieder `UP` zeigen.

### Runbook: EndpointDown
Ein überwachter Dienst ist ausgefallen.
1. Gatus-UI (http://localhost:8099) → Endpoint öffnen → welche Bedingung ist rot (Status, Verbindung, Zertifikat)?
2. Logs: `{service="gatus"} |= "endpoint=<name>"` und Logs des Dienstes selbst (`{service="<name>"}`).
3. Interner Dienst: `docker compose ps` / `logs`; externer Dienst: Erreichbarkeit/Proxy/TLS prüfen (siehe Befund `x509` oben).

### Runbook: EndpointSlow
Antwortzeit dauerhaft > 1 s. Dashboard „Betrieb“ → „Antwortzeit je Endpoint“: einzelner Dienst oder alle (dann Netzwerk/Host)? Bei einzelnem Dienst dessen Logs und Last prüfen.

### Runbook: EndpointFlapping
Endpoint wechselt ständig zwischen gesund und gestört. Ursachen: Zeitüberschreitungen knapp an der Grenze, instabiles Netz, Neustart-Schleife (`docker compose ps` → Restart-Zähler). Bedingung/Intervall in `gatus-monitoring.yaml` überprüfen.

### Runbook: CertificateExpiresSoon
TLS-Zertifikat läuft in < 14 Tagen ab: Zertifikat erneuern (z. B. Let's Encrypt/Betreiber der Seite informieren); Ablaufdatum in der Gatus-UI prüfen.

## 7. Bedienung und Demo

```powershell
cd iac
Copy-Item .env.example .env        # einmalig, Passwörter eintragen (siehe iac/README.md)
docker compose up -d               # startet Teil B + Teil C
docker compose ps                  # 8 Dienste "running"
```

| Was zeigen | Wo |
|---|---|
| Status aller Endpoints | http://localhost:8099 |
| Dashboard „Gatus - Betrieb (Alerts & Logs)“ | http://localhost:3000 → Dashboards |
| Alert-Regeln und Zustand | http://localhost:9090/alerts |
| Gebündelte/unterdrückte Alerts | http://localhost:9093 |
| Benachrichtigungen | http://localhost:8095 → Topics `gatus-alerts`, `ops-critical`, `ops-warning` abonnieren |

**Live-Demo (ca. 5 min):** ntfy-Topics im Browser abonnieren → `docker compose stop loki` → nach ~1,5 min Gatus-Alarm, nach ~3,5 min 🚨 `EndpointDown` → im Dashboard und in Loki die Fehlschläge zeigen → `docker compose start loki` → Entwarnungen.

## 8. Herausforderungen und Erfahrungen

| Herausforderung | Lösung |
|---|---|
| Fehlalarm nach Erholung (Fehlerquote-Regel) | durch Ausfalltest entdeckt → Flapping-Regel + Regressionstest |
| Firmennetz mit TLS-Proxy: externe HTTPS-Checks scheitern (`x509`) | bewusst **nicht** TLS-Prüfung abgeschaltet; dokumentiert, im Uni-/Heimnetz grün |
| Belegte lokale Ports (8090, 3100 durch andere Programme) | ntfy auf 8095; Loki ohne Port nach außen (nur intern nötig) |
| Startreihenfolge: Gatus prüft Grafana, bevor es bereit ist | Schwellen/Wartezeiten statt sofortigem Alarm |
| Konfiguration aus Teil B nicht doppelt pflegen | Compose-Override + Gatus-Konfigurationsverzeichnis (Dateien werden zusammengeführt) |
| Alertmanager-Zustand liegt im Speicher – ein Neustart verwirft offene Entwarnungen | Konfiguration per `/-/reload` laden statt Neustart; produktiv: Alertmanager-Cluster |

## 9. Ausblick
- **Zweiter Benachrichtigungskanal** (E-Mail/Teams): ntfy ist derzeit ein *Single Point of Failure* für Alerts; Gatus und Alertmanager unterstützen beide Teams/E-Mail.
- **Host-/Container-Metriken** (CPU, RAM) mit node-exporter/cAdvisor.
- **Tracing/Observability** mit OpenTelemetry (LGTM-Stack: Loki, Grafana, Tempo, Prometheus) – Gatus bietet dafür noch keine Instrumentierung.
- **Kaskadierende Eskalation** (z. B. PagerDuty/Opsgenie) für produktiven Betrieb.
