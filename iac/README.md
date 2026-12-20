# Infrastructure as Code: Gatus-Demo

Docker Compose beschreibt eine lokale Umgebung aus Gatus, PostgreSQL, Prometheus
und Grafana. Die Umsetzung kombiniert die vorhandenen Beispiele
[PostgreSQL](../.examples/docker-compose-postgres-storage) und
[Prometheus/Grafana](../.examples/docker-compose-grafana-prometheus). Das
Grafana-Dashboard und die Datenquelle stammen aus letzterem Beispiel.

## Voraussetzungen

- Docker Desktop mit Docker Compose; Docker muss gestartet sein.
- Freie lokale Ports 8099, 9090 und 3000 (mit Teil C zusätzlich 9093 und 8095).
- Internetzugriff zum Herunterladen der Images.

## Start

In PowerShell im `iac`-Verzeichnis:

```powershell
Copy-Item .env.example .env
```

In `.env` beide Platzhalter durch eigene Passwörter ersetzen. Für das
PostgreSQL-Passwort nur Buchstaben und Zahlen verwenden, da es Bestandteil
einer Datenbank-URL ist. Die Datei enthält Klartext-Passwörter und darf nicht
committet oder weitergegeben werden.

```powershell
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose logs --tail 50
```

Falls `.env` bereits eingerichtet ist, nicht erneut kopieren oder überschreiben.
Wenn ein Port belegt ist, den linken Port in `compose.yaml` ändern, z. B.
`127.0.0.1:8098:8080` für Gatus.

## Überprüfung

| Dienst | Adresse | Erwartetes Ergebnis |
| --- | --- | --- |
| Gatus | http://localhost:8099 | Status der Endpoints |
| Gatus-Metriken | http://localhost:8099/metrics | Prometheus-Metriken als Text |
| Prometheus | http://localhost:9090/targets | Target `gatus` ist `UP` |
| Grafana | http://localhost:3000 | Anmeldung mit `admin` und `GRAFANA_PASSWORD` |
| Alertmanager (Teil C) | http://localhost:9093 | Gebündelte und unterdrückte Alerts |
| ntfy (Teil C) | http://localhost:8095 | Benachrichtigungen der Topics `gatus-alerts`, `ops-critical`, `ops-warning` |

`docker compose` liest zusätzlich automatisch `compose.override.yaml` ein. Diese
Datei ergänzt den Stack um Alerting (Alertmanager, ntfy) und zentrales Logging
(Loki, Alloy), siehe [Teil C – Monitoring & Logging](../docs/devops/C-monitoring.md).
Nur den Stack aus Teil B starten: `docker compose -f compose.yaml up -d`.

Die Grafana-Datenquelle und das Gatus-Dashboard werden automatisch eingerichtet.
Gatus überwacht beispielhaft Prometheus und Grafana über das interne Netzwerk.
Metriken und Dashboard-Werte können erst nach den ersten Abfragen erscheinen.
Weitere Endpoints, etwa eine externe Webseite, können in `gatus.yaml` ergänzt
werden. Deren Erreichbarkeit und TLS-Zertifikate hängen von der Umgebung ab.
In Netzwerken mit einem TLS-Proxy können externe Zertifikatsprüfungen und
Grafanas automatische Plugin- oder Update-Abfragen fehlschlagen. In diesem Fall
die Zertifikatskette und Netzwerkkonfiguration prüfen, statt TLS abzuschalten.

Zum Prüfen der Persistenz:

```powershell
docker compose down
docker compose up -d
```

PostgreSQL-, Prometheus- und Grafana-Daten liegen in benannten Docker-Volumes
und bleiben bei `down` erhalten. `docker compose down -v` löscht diese Daten.
Die initialen Passwörter von PostgreSQL und Grafana werden beim ersten Anlegen
der jeweiligen Datenbank gesetzt; eine spätere Änderung in `.env` ändert
bestehende Zugangsdaten nicht automatisch.

## Einordnung

Die Compose-Datei beschreibt Dienste, Netzwerkzugriff und persistente Volumes
deklarativ und ist in Git versionierbar. Ein erneutes `docker compose up -d`
gleicht die Container an die Konfiguration an. Docker Compose erstellt jedoch
keine VM oder Cloud-Infrastruktur und bietet keine vollständige Drift-Erkennung.
Terraform könnte eine VM ergänzend bereitstellen. Die Dienste laufen lokal;
PostgreSQL ist nicht nach außen veröffentlicht und Webports sind an localhost
gebunden. `sslmode=disable` ist nur für diese lokale Demo vorgesehen.

Das Gatus-Image wird als `stable` bezogen und nicht aus diesem Repository
gebaut. Da sich `stable` und `postgres:17` ändern können, sind Image-Versionen
für eine streng reproduzierbare Umgebung auf konkrete Versionen oder Digests
festzulegen. Ein produktiver Betrieb erfordert zusätzlich unter anderem
Secret-Management, Backups, TLS und ein geeignetes Zugriffskonzept.
