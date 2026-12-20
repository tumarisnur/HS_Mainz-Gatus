"""Abnahmetest (Acceptance Test) für den laufenden Gatus-Stack (Teil B + C).

Prüft von außen über die lokalen Ports, ob die Umgebung vollständig und korrekt läuft.
Wird in der CI-Pipeline (Teil A, Stufe "Staging") gegen das frisch gebaute Image ausgeführt
und kann lokal genauso gestartet werden (im Ordner iac/, Stack läuft):

    python tests/acceptance_test.py                     # Basisprüfungen
    python tests/acceptance_test.py --alert-test        # zusätzlich echter Alarm-Durchlauf (~4 min)
    python tests/acceptance_test.py --expect-image gatus:ci

Das Grafana-Passwort wird aus der Umgebungsvariable GRAFANA_PASSWORD oder aus iac/.env gelesen.
"""

import argparse
import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

IAC_DIR = Path(__file__).resolve().parent.parent
GATUS = "http://127.0.0.1:8099"
PROMETHEUS = "http://127.0.0.1:9090"
ALERTMANAGER = "http://127.0.0.1:9093"
GRAFANA = "http://127.0.0.1:3000"
NTFY = "http://127.0.0.1:8095"

INTERNAL_ENDPOINTS = {"postgres", "prometheus", "grafana", "alertmanager", "loki", "ntfy"}
PROMETHEUS_JOBS = {"gatus", "prometheus", "alertmanager", "loki", "alloy"}
EXPECTED_RULES = {
    "GatusDown",
    "MonitoringComponentDown",
    "EndpointDown",
    "EndpointSlow",
    "EndpointFlapping",
    "CertificateExpiresSoon",
}

failures = []


def http_get(url, headers=None, timeout=10):
    request = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, response.read().decode("utf-8")


def get_json(url, headers=None):
    return json.loads(http_get(url, headers)[1])


def eventually(description, check, timeout, interval=5):
    """Wiederholt check(), bis es True liefert oder die Zeit abläuft."""
    deadline = time.monotonic() + timeout
    last_error = "Bedingung nicht erfüllt"
    while True:
        try:
            result = check()
            if result is True:
                print(f"[OK]   {description}")
                return True
            last_error = result or last_error
        except (urllib.error.URLError, OSError, ValueError, KeyError) as error:
            last_error = str(error)
        if time.monotonic() >= deadline:
            print(f"[FAIL] {description}: {last_error}")
            failures.append(description)
            return False
        time.sleep(interval)


def grafana_headers():
    password = os.environ.get("GRAFANA_PASSWORD")
    env_file = IAC_DIR / ".env"
    if not password and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("GRAFANA_PASSWORD="):
                password = line.split("=", 1)[1].strip()
    if not password:
        raise SystemExit("GRAFANA_PASSWORD fehlt (Umgebungsvariable oder iac/.env)")
    token = base64.b64encode(f"admin:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def compose(*args):
    subprocess.run(["docker", "compose", *args], cwd=IAC_DIR, check=True, capture_output=True)


def ntfy_messages(topic, since):
    _, body = http_get(f"{NTFY}/{topic}/json?poll=1&since={since}")
    return [json.loads(line) for line in body.splitlines() if line.strip()]


def check_gatus_endpoints():
    statuses = get_json(f"{GATUS}/api/v1/endpoints/statuses")
    latest = {s["name"]: s["results"][-1]["success"] for s in statuses if s.get("results")}
    missing = INTERNAL_ENDPOINTS - latest.keys()
    unhealthy = sorted(name for name in INTERNAL_ENDPOINTS & latest.keys() if not latest[name])
    if missing or unhealthy:
        return f"fehlend={sorted(missing)} gestört={unhealthy}"
    return True


def check_prometheus_targets():
    targets = get_json(f"{PROMETHEUS}/api/v1/targets")["data"]["activeTargets"]
    health = {t["labels"]["job"]: t["health"] for t in targets}
    not_up = sorted(job for job in PROMETHEUS_JOBS if health.get(job) != "up")
    return True if not not_up else f"nicht up: {not_up}"


def check_prometheus_rules():
    groups = get_json(f"{PROMETHEUS}/api/v1/rules")["data"]["groups"]
    rules = {r["name"]: r["health"] for g in groups for r in g["rules"]}
    missing = EXPECTED_RULES - rules.keys()
    broken = sorted(name for name, health in rules.items() if health != "ok")
    return True if not missing and not broken else f"fehlend={sorted(missing)} fehlerhaft={broken}"


def check_grafana(headers):
    datasources = {d["type"] for d in get_json(f"{GRAFANA}/api/datasources", headers)}
    dashboards = {d["uid"] for d in get_json(f"{GRAFANA}/api/search?type=dash-db", headers)}
    missing = {"prometheus", "loki", "alertmanager"} - datasources
    if missing:
        return f"Datenquellen fehlen: {sorted(missing)}"
    if "gatus-operations" not in dashboards or len(dashboards) < 2:
        return f"Dashboards: {sorted(dashboards)}"
    return True


def check_loki_logs(headers):
    query = urllib.parse.quote('{service="gatus", component="watchdog.executeEndpoint"}')
    url = f"{GRAFANA}/api/datasources/proxy/uid/loki/loki/api/v1/query_range?query={query}&limit=5"
    result = get_json(url, headers)["data"]["result"]
    return True if result else "noch keine Gatus-Logs in Loki"


def run_alert_test():
    """Echter Durchlauf: Loki stoppen -> Gatus alarmiert über ntfy -> Loki starten -> Entwarnung."""
    since = int(time.time())
    compose("stop", "loki")
    try:
        eventually(
            "Alarm: Gatus meldet Ausfall von Loki über ntfy (gatus-alerts)",
            lambda: any("loki" in m.get("title", "") and "triggered" in m.get("message", "")
                        for m in ntfy_messages("gatus-alerts", since)) or "noch kein Alarm",
            timeout=240,
            interval=10,
        )
    finally:
        compose("start", "loki")
    eventually(
        "Entwarnung: Gatus meldet Erholung von Loki über ntfy",
        lambda: any("loki" in m.get("title", "") and "resolved" in m.get("message", "")
                    for m in ntfy_messages("gatus-alerts", since)) or "noch keine Entwarnung",
        timeout=240,
        interval=10,
    )


def main():
    sys.stdout.reconfigure(line_buffering=True)  # Fortschritt sofort im CI-Log anzeigen
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--expect-image", help="erwartetes Gatus-Image, z. B. gatus:ci")
    parser.add_argument("--alert-test", action="store_true", help="echten Alarm-Durchlauf ausführen (~4 min)")
    args = parser.parse_args()

    eventually("Gatus antwortet auf /health mit UP",
               lambda: json.loads(http_get(f"{GATUS}/health")[1])["status"] == "UP" or "nicht UP",
               timeout=180)
    if args.expect_image:
        def check_image():
            output = subprocess.run(["docker", "compose", "ps", "--format", "{{.Image}}", "gatus"],
                                    cwd=IAC_DIR, check=True, capture_output=True, text=True).stdout.strip()
            return output == args.expect_image or f"läuft mit {output}"
        eventually(f"Gatus läuft mit dem erwarteten Image {args.expect_image}", check_image, timeout=10)
    eventually("Gatus: alle internen Health-Checks sind gesund", check_gatus_endpoints, timeout=240)
    eventually("Gatus stellt Prometheus-Metriken bereit",
               lambda: "gatus_results_endpoint_success" in http_get(f"{GATUS}/metrics")[1] or "Metrik fehlt",
               timeout=60)
    eventually("Prometheus: alle 5 Scrape-Ziele sind up", check_prometheus_targets, timeout=120)
    eventually("Prometheus: 6 Alert-Regeln geladen und fehlerfrei", check_prometheus_rules, timeout=60)
    eventually("Alertmanager ist bereit",
               lambda: http_get(f"{ALERTMANAGER}/-/ready")[0] == 200 or "nicht bereit", timeout=60)
    eventually("ntfy ist bereit",
               lambda: json.loads(http_get(f"{NTFY}/v1/health")[1])["healthy"] is True or "nicht gesund",
               timeout=60)
    headers = grafana_headers()
    eventually("Grafana: Datenquellen und Dashboards sind eingerichtet", lambda: check_grafana(headers), timeout=120)
    eventually("Loki: Gatus-Logs sind zentral abrufbar", lambda: check_loki_logs(headers), timeout=180)
    if args.alert_test:
        run_alert_test()

    print()
    if failures:
        print(f"Abnahmetest FEHLGESCHLAGEN: {len(failures)} Prüfung(en): {failures}")
        return 1
    print("Abnahmetest BESTANDEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
