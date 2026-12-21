# Präsentation „DevOps-Umgebung für Gatus“

- **Folien:** [Gatus-DevOps-Praesentation.pptx](Gatus-DevOps-Praesentation.pptx) – 22 Folien, 16:9, mit **Sprechernotizen** zu jeder Folie (PowerPoint: *Ansicht → Notizen*).
- **Quelle:** [build_slides.py](build_slides.py) erzeugt die Datei aus Texten im Skript und Bildern in [`img/`](img/). Inhalte bitte im Skript ändern und neu erzeugen:
  ```powershell
  pip install python-pptx
  python docs/presentation/build_slides.py
  ```
  Kleine optische Anpassungen (Namen, Farben) können danach auch direkt in PowerPoint erfolgen.
- **Bilder:** Screenshots der laufenden Umgebung (Gatus, Grafana, GitHub Actions) und Diagramme, die aus den Mermaid-Blöcken in `docs/devops/*.md` gerendert wurden.

## Vorschlag: Aufteilung und Zeit (ca. 25 Minuten)

| Folien | Inhalt | Zeit | Wer |
|---|---|---|---|
| 1–6 | Aufgabe, Gatus, Überblick, Vorgehen | 4 min | *eintragen* |
| 7–9 | A – CI/CD | 3 min | TN |
| 10–11 | B – IaC | 3 min | AZ |
| 12–14 | C – Monitoring & Logging | 4 min | TN |
| 15–16 | D – DevSecOps | 3 min | *eintragen* |
| 17–18 | E – Release-Management | 3 min | *eintragen* |
| 19 | Live-Demo | 4 min | *eintragen* |
| 20–22 | Herausforderungen, Fazit, Fragen | 2 min + Fragen | alle |

Dauer und Bewertungskriterien standen nicht im Brief – bitte bei Prof. Geib klären und die Zeiten anpassen.

## Vor dem Vortrag
1. Auf Folie 1 die Namen der Gruppe eintragen.
2. Demo vorbereiten: `cd iac; docker compose up -d`, nach 2 Minuten `python tests/acceptance_test.py`; im Browser Gatus (8099), Grafana (3000, Dashboard „Betrieb“), ntfy (8095, Topics `gatus-alerts`, `ops-critical`) und den GitHub-Actions-Lauf öffnen.
3. Fragen üben (siehe Sprechernotiz der letzten Folie): Delivery vs. Deployment, Flapping statt Fehlerquote, eigene Versionslinie `hsm-v`, Idempotenz, `--ignore-unfixed`.
