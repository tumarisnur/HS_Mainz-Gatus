"""Erzeugt die Präsentation "DevOps-Umgebung für Gatus" (PowerPoint) aus den Ergebnissen der Teile A–E.

Aufruf (im Repository-Wurzelverzeichnis):
    pip install python-pptx
    python docs/presentation/build_slides.py

Bilder liegen in docs/presentation/img/ (Screenshots der laufenden Umgebung und gerenderte Diagramme
aus docs/devops/*.md). Texte und Sprechernotizen stehen direkt in diesem Skript – Änderungen hier vornehmen
und neu erzeugen, statt die .pptx von Hand zu pflegen.
"""

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
IMG = HERE / "img"
OUT = HERE / "Gatus-DevOps-Praesentation.pptx"

GREEN = RGBColor(0x2E, 0x7D, 0x32)
GREEN_LIGHT = RGBColor(0xE8, 0xF5, 0xE9)
DARK = RGBColor(0x1F, 0x29, 0x37)
GREY = RGBColor(0x6B, 0x72, 0x80)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xC6, 0x28, 0x28)

SLIDE_W, SLIDE_H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.6)
TOP = Inches(1.35)
FOOTER = "Software Engineering · HS Mainz · DevOps-Umgebung für Gatus"

prs = Presentation()
prs.slide_width, prs.slide_height = SLIDE_W, SLIDE_H
BLANK = prs.slide_layouts[6]


def _text(frame, lines, size=20, color=DARK, bold_first=False, space=6):
    """Schreibt Zeilen in einen Textrahmen; Zeilen mit führendem '- ' werden eingerückte Unterpunkte."""
    frame.word_wrap = True
    first = True
    for i, line in enumerate(lines):
        p = frame.paragraphs[0] if first else frame.add_paragraph()
        first = False
        level = 1 if line.startswith("- ") else 0
        text = line[2:] if level else line
        p.level = level
        bullet = "–  " if level else "•  "
        run = p.add_run()
        run.text = (bullet + text) if text else ""
        run.font.size = Pt(size - 3 * level)
        run.font.color.rgb = GREY if level else color
        run.font.bold = bold_first and i == 0
        p.space_after = Pt(space)


def base(title, subtitle=None, section=None):
    s = prs.slides.add_slide(BLANK)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), SLIDE_H)
    bar.fill.solid(); bar.fill.fore_color.rgb = GREEN; bar.line.fill.background()
    tb = s.shapes.add_textbox(MARGIN, Inches(0.35), SLIDE_W - 2 * MARGIN, Inches(0.8))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run(); r.text = title; r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = DARK
    if section:
        tag = s.shapes.add_textbox(SLIDE_W - Inches(3.6), Inches(0.12), Inches(3.2), Inches(0.35))
        tp = tag.text_frame.paragraphs[0]; tp.alignment = PP_ALIGN.RIGHT
        tr = tp.add_run(); tr.text = section; tr.font.size = Pt(12); tr.font.bold = True; tr.font.color.rgb = GREEN
    if subtitle:
        st = s.shapes.add_textbox(MARGIN, Inches(0.95), SLIDE_W - 2 * MARGIN, Inches(0.4))
        sp = st.text_frame.paragraphs[0]
        sr = sp.add_run(); sr.text = subtitle; sr.font.size = Pt(16); sr.font.color.rgb = GREY
    ft = s.shapes.add_textbox(MARGIN, SLIDE_H - Inches(0.45), SLIDE_W - 2 * MARGIN, Inches(0.3))
    fp = ft.text_frame.paragraphs[0]
    fr = fp.add_run(); fr.text = f"{FOOTER}   ·   {len(prs.slides)}"; fr.font.size = Pt(10); fr.font.color.rgb = GREY
    return s


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def picture(slide, name, left, top, max_w, max_h, border=False):
    path = IMG / name
    w, h = Image.open(path).size
    scale = min(max_w / w, max_h / h)
    pw, ph = int(w * scale), int(h * scale)
    x = int(left + (max_w - pw) / 2)
    y = int(top + (max_h - ph) / 2)
    pic = slide.shapes.add_picture(str(path), Emu(x), Emu(y), Emu(pw), Emu(ph))
    if border:
        pic.line.color.rgb = RGBColor(0xD1, 0xD5, 0xDB); pic.line.width = Pt(1)
    return pic


def bullets(slide, lines, left=MARGIN, top=TOP, width=None, height=None, size=20):
    width = width or SLIDE_W - 2 * MARGIN
    height = height or SLIDE_H - top - Inches(0.7)
    tb = slide.shapes.add_textbox(left, top, width, height)
    _text(tb.text_frame, lines, size=size)
    return tb


def table(slide, rows, left=MARGIN, top=TOP, width=None, col_widths=None, size=14, row_h=Inches(0.42)):
    width = width or SLIDE_W - 2 * MARGIN
    shape = slide.shapes.add_table(len(rows), len(rows[0]), left, top, width, row_h * len(rows))
    t = shape.table
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            t.columns[i].width = int(width * cw / total)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = t.cell(r, c)
            cell.text = ""
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            run = p.add_run(); run.text = str(val)
            run.font.size = Pt(size)
            run.font.bold = r == 0
            run.font.color.rgb = WHITE if r == 0 else DARK
            cell.fill.solid()
            cell.fill.fore_color.rgb = GREEN if r == 0 else (GREEN_LIGHT if r % 2 == 0 else WHITE)
    return shape


def callout(slide, text, left, top, width, height, size=16, fill=GREEN_LIGHT, color=DARK):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    box.fill.solid(); box.fill.fore_color.rgb = fill; box.line.fill.background()
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.15)
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = text; r.font.size = Pt(size); r.font.color.rgb = color; r.font.bold = True
    return box


# ---------------------------------------------------------------- 1 Titel
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
bg.fill.solid(); bg.fill.fore_color.rgb = GREEN; bg.line.fill.background()
tb = s.shapes.add_textbox(Inches(0.9), Inches(2.1), Inches(11.5), Inches(3))
tf = tb.text_frame; tf.word_wrap = True
for i, (txt, size, bold) in enumerate([
    ("DevOps-Umgebung für Gatus", 46, True),
    ("CI/CD · Infrastructure as Code · Monitoring & Logging · DevSecOps · Release-Management", 22, False),
    ("", 12, False),
    ("Software Engineering – Gruppenarbeit „Build, Delivery and Deployment“", 18, False),
    ("Hochschule Mainz · Wirtschaftsinformatik, 3. Semester · Prof. Alexander Geib", 18, False),
    ("Gruppe: TN · AZ · [weitere Namen eintragen]", 18, True),
]):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    r = p.add_run(); r.text = txt; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = WHITE
notes(s, "Begrüßung, Vorstellung der Gruppe. Thema: Wir haben für das Open-Source-Projekt Gatus eine vollständige "
         "DevOps-Umgebung konzipiert und alle fünf Teilbereiche aus dem Aufgaben-Brief auch umgesetzt und getestet.")

# ---------------------------------------------------------------- 2 Agenda
s = base("Agenda")
bullets(s, [
    "Aufgabe und Projekt Gatus",
    "Unsere Lösung im Überblick und Vorgehen im Team",
    "A  CI/CD-Pipeline",
    "B  Infrastructure as Code",
    "C  Monitoring & Logging",
    "D  Sicherheit & DevSecOps",
    "E  Release-Management & Versionskontrolle",
    "Live-Demo",
    "Herausforderungen, Erfahrungen, Fazit",
], size=24)
notes(s, "Kurzer Überblick über den Ablauf. Jeder Teil folgt demselben Muster: Ausgangslage – Konzept nach Vorlesung – "
         "Umsetzung – Nachweis.")

# ---------------------------------------------------------------- 3 Aufgabe
s = base("Die Aufgabe", "Saturday Group Work Brief – Bereich „Build, Delivery and Deployment“ (Kapitel 6–10)")
table(s, [
    ["Bereich", "Anforderung laut Brief", "Kapitel"],
    ["A  CI/CD", "Pipeline für automatisierte Tests, Builds und Deployments", "C06"],
    ["B  IaC", "Infrastruktur automatisch provisionieren und verwalten", "C07"],
    ["C  Monitoring & Logging", "Performance und Gesundheit kontinuierlich überwachen", "C08"],
    ["D  Sicherheit/DevSecOps", "Sicherheitsprüfungen in CI/CD integrieren, Lücken früh erkennen und beheben", "C09"],
    ["E  Release-Management", "Best Practices für Versionsmanagement, Branching-Modell, Releases", "C10"],
], col_widths=[3, 8, 1], size=16, row_h=Inches(0.55))
callout(s, "Ziel: vollständige DevOps-Umgebung für ein bestehendes Open-Source-Projekt konzipieren – "
           "und in ausgesuchten Teilen realisieren.  Wir haben alle fünf Bereiche umgesetzt.",
        MARGIN, Inches(5.0), SLIDE_W - 2 * MARGIN, Inches(0.9), size=17)
notes(s, "Die fünf Pflichtbereiche aus dem Brief. Zum Bestehen reicht ein Konzept; wir haben jeden Bereich zusätzlich "
         "umgesetzt und mit automatischen Tests nachgewiesen. Die Foliensätze zu Kapitel 9 und 10 lagen uns nicht vor – "
         "dort stützen wir uns auf den Brief und die Bezüge in C06–C08.")

# ---------------------------------------------------------------- 4 Gatus
s = base("Projekt: Gatus", "Open-Source-Werkzeug zur Überwachung von Diensten – github.com/TwiN/gatus")
bullets(s, [
    "Prüft Endpunkte regelmäßig (HTTP, TCP, DNS, ICMP …)",
    "Status-Seite, Alerting (40+ Kanäle), Prometheus-Metriken",
    "Go-Backend + Vue-Frontend, ausgeliefert als Docker-Image",
    "Aktiv gepflegt, > 100 Testdateien, eigene GitHub-Actions",
    "Warum Gatus?",
    "- passende Komplexität, gut testbar",
    "- Monitoring-Werkzeug – ideal für Teil C",
    "- Arbeit nur im Fork tumarisnur/HS_Mainz-Gatus",
], width=Inches(5.2), size=18)
picture(s, "gatus-dashboard.png", Inches(6.0), TOP, Inches(6.8), Inches(5.3), border=True)
notes(s, "Gatus ist ein Health-Dashboard: Es fragt Dienste regelmäßig ab und alarmiert bei Ausfällen. Der Screenshot zeigt "
         "unsere laufende Umgebung – Gatus überwacht hier unsere eigenen Monitoring-Dienste. Wichtig: Wir arbeiten nur im "
         "Fork, nie im Original-Repository.")

# ---------------------------------------------------------------- 5 Überblick
s = base("Unsere Lösung: eine durchgängige Kette", "Vom Commit bis zur überwachten Produktion – alles als Code im Repository")
picture(s, "diag-kette.png", MARGIN, TOP, SLIDE_W - 2 * MARGIN, Inches(3.6))
table(s, [
    ["A CI/CD", "B IaC", "C Monitoring", "D DevSecOps", "E Release"],
    ["6-stufige Pipeline,\nStaging-Abnahme", "Terraform + Docker\nCompose, 3 Umgebungen", "Prometheus, Alertmanager,\nLoki, Grafana", "33 Lücken behoben,\nScans in jeder Stufe", "SemVer, Changelog,\nRelease-Workflow"],
], top=Inches(5.05), size=14, row_h=Inches(0.6))
notes(s, "Das ist der wichtigste Punkt: Die Teile hängen zusammen. Jeder Push durchläuft Pipeline und Security-Prüfungen, "
         "wird mit der Infrastruktur-Beschreibung in einer Staging-Umgebung ausgerollt und dort inklusive Monitoring und "
         "Alarm getestet. Releases entstehen aus Git-Tags; Alarme und Monitoring fließen als Feedback zurück.")

# ---------------------------------------------------------------- 6 Vorgehen
s = base("Vorgehen im Team", "Wie wir zusammengearbeitet haben")
bullets(s, [
    "Fork des Originals, Arbeit nur im Fork",
    "Ein Branch pro Teil:  TN/ci_cd · AZ/IaC · TN/monitoring · TN/devsecops · TN/release-management",
    "Jeder Teil als Pull Request nach dev – mit Beschreibung, Nachweis und grüner Pipeline",
    "Commit-Nachrichten nach Conventional Commits (feat, fix, docs, ci …)",
    "Doku je Teil in docs/devops/ (A–E) mit Bezug zur Vorlesung",
    "Transparenz: Ein KI-Assistent (GitHub Copilot) hat bei Umsetzung und Doku unterstützt – Commits sind gekennzeichnet; "
    "Entscheidungen, Prüfung und Präsentation liegen bei uns",
], size=19)
notes(s, "Der Ablauf selbst ist schon ein Teil von E: Branches, Pull Requests, Reviews und Pipeline als Qualitäts-Tor. "
         "Wir sagen offen, dass ein KI-Assistent unterstützt hat. Wichtig: Wir können jede Entscheidung begründen – "
         "Fragen gerne direkt stellen.")

# ---------------------------------------------------------------- 7 A Ist-Analyse
s = base("A · CI/CD – Ausgangslage", "Was Gatus schon mitbringt – und was fehlt", section="Teil A · C06")
bullets(s, [
    "Vorhanden: GitHub Actions – Tests mit Race-Detector, Multi-Arch-Images nach Docker Hub",
    "Gefundene Lücken:",
    "- kein Lint-/Format-Gate (16 nicht formatierte Dateien)",
    "- Testüberdeckung nie gemessen",
    "- Image wird nie gestartet, bevor es veröffentlicht wird",
    "- kein Deployment in eine Testumgebung, keine Sicherheitsprüfungen",
    "- Fehler in benchmark.yml, Feature-Branches ohne CI",
    "Entscheidung: Continuous Delivery statt Deployment",
    "- Gatus ist das Monitoring – Produktion nur nach Freigabe",
], size=19)
notes(s, "Ist-Analyse nach den 8 Kernschritten aus C06. Die Lücken sind die Begründung für unsere Pipeline. Continuous "
         "Delivery: automatisch bis Staging, Produktion nach manueller Freigabe – weil ein kaputtes Monitoring niemand bemerkt.")

# ---------------------------------------------------------------- 8 A Pipeline
s = base("A · Unsere Pipeline", ".github/workflows/ci.yml – läuft bei jedem Push und Pull Request", section="Teil A · C06")
picture(s, "diag-pipeline.png", MARGIN, TOP, SLIDE_W - 2 * MARGIN, Inches(3.9))
table(s, [
    ["1 Lint / Security / IaC", "2 Tests", "3 Build", "4 Docker", "5 Staging", "6 Deliver"],
    ["gofmt, go vet, Scans,\nTerraform-Tests", "-race, Überdeckung\n≥ 70 %", "4 Plattformen", "Smoke-Test,\nImage-Scan, SBOM", "ganzer Stack +\nAbnahmetest", "GHCR :dev\nnur nach Grün"],
], top=Inches(5.35), size=13, row_h=Inches(0.55))
notes(s, "Fail fast: billige Prüfungen zuerst, teure nur wenn alles grün ist. Stufe 5 ist das Deployment in eine "
         "kurzlebige Testumgebung: Der komplette Stack aus Teil B und C wird mit dem neuen Image gestartet und von außen "
         "abgenommen – inklusive echtem Alarm. Erst dann wird ausgeliefert.")

# ---------------------------------------------------------------- 9 A Nachweis
s = base("A · Pipeline in Aktion", "Run #14 – alle Stufen grün in ca. 13 Minuten", section="Teil A · C06")
picture(s, "github-pipeline.png", MARGIN, TOP, Inches(8.4), Inches(5.3), border=True)
bullets(s, [
    "Überdeckung 75,0 % (Gate 70 %)",
    "Docker-Image 27 MB, läuft als nobody",
    "Staging: 8 Dienste, Abnahmetest inkl. Alarm",
    "Artefakte: Binaries, Coverage, SBOM",
    "Wegwerf-Passwörter je Lauf, im Log maskiert",
], left=Inches(9.2), width=Inches(3.6), size=16)
notes(s, "Echter Lauf auf GitHub. Hier sieht man die Abhängigkeiten der Stufen. Auf Wunsch zeigen wir einen Fehlerfall: "
         "eine falsch eingerückte Datei – Stufe 1 wird rot, alles danach läuft nicht.")

# ---------------------------------------------------------------- 10 B IaC
s = base("B · Infrastructure as Code – zwei Ebenen", "Terraform stellt den Server bereit, Docker Compose die Dienste", section="Teil B · C07")
picture(s, "diag-iac.png", MARGIN, TOP, Inches(5.4), Inches(5.4))
table(s, [
    ["Umgebung", "Gatus-Image", "Start"],
    ["DEV (lokal)", "Upstream v5.38.0", "docker compose up -d"],
    ["CI-Staging", "frisch gebautes Image", "Pipeline-Stufe 5"],
    ["Staging (AWS)", ":dev", "terraform apply"],
    ["Produktion (AWS)", ":1.0.0 (Release)", "apply nach Freigabe"],
], left=Inches(6.3), top=TOP, width=Inches(6.4), col_widths=[3, 3.4, 3.4], size=14, row_h=Inches(0.5))
callout(s, "Eine Beschreibung für alle Umgebungen – Unterschiede nur als Parameter (environments/*.env, *.tfvars)",
        Inches(6.3), Inches(4.4), Inches(6.4), Inches(0.9), size=15)
notes(s, "Leitfrage 1 aus C07: konsistente Umgebungen. Terraform beschreibt VM, Firewall, verschlüsselte Festplatte und "
         "SSH-Zugang; cloud-init installiert Docker und startet den Compose-Stack. Ehrliche Grenze: terraform apply haben "
         "wir mangels AWS-Konto nicht ausgeführt – dafür gibt es Tests mit Mock-Providern.")

# ---------------------------------------------------------------- 11 B Konzepte
s = base("B · IaC-Konzepte aus C07 – angewandt", section="Teil B · C07")
table(s, [
    ["Konzept (C07)", "Bei uns"],
    ["Deklarativ vs. imperativ", "compose.yaml/Terraform = Soll-Zustand; nur cloud-init ist imperativ"],
    ["Idempotenz", "2. Aufruf von docker compose up: nur „Running“; terraform apply: „No changes“"],
    ["Pets vs. Cattle", "Server wird bei Änderung ersetzt (user_data_replace_on_change), Staging nach jedem Lauf gelöscht"],
    ["Configuration Drift", "feste Versionen statt :stable, Provider-Lock-Datei, terraform plan"],
    ["Notationen", "YAML (Compose, Prometheus), HCL (Terraform), JSON (Dashboards)"],
    ["Tests", "5 Terraform-Tests ohne Cloud (Firewall, IMDSv2, Verschlüsselung …), Abnahmetest 12 Prüfungen"],
], col_widths=[2.6, 8], size=15, row_h=Inches(0.62))
notes(s, "Hier zeigen wir, dass wir die Begriffe der Vorlesung nicht nur kennen, sondern angewendet haben. Beispiel "
         "Negativtest: Schaltet man IMDSv2 ab, schlägt terraform test mit einer klaren Fehlermeldung fehl.")

# ---------------------------------------------------------------- 12 C Architektur
s = base("C · Monitoring & Logging – Architektur", "Metriken, Logs und Alarme auf zwei Ebenen", section="Teil C · C08")
picture(s, "diag-monitoring.png", MARGIN, TOP, Inches(7.6), Inches(5.4))
bullets(s, [
    "Monitoring: Prometheus fragt Gatus alle 10 s ab",
    "Logging: Alloy sammelt Logs aller 8 Container → Loki",
    "Alerting Ebene 1: Gatus → ntfy",
    "Alerting Ebene 2: 6 Regeln → Alertmanager → ntfy",
    "„Wer überwacht den Wächter?“ – Meta-Monitoring",
], left=Inches(8.5), width=Inches(4.3), size=16)
notes(s, "Die drei Leitfragen aus C08: Echtzeit-Zustand über Metriken, Vorgeschichte über zentrale Logs, sofortige "
         "Benachrichtigung über Alerting. Weil Gatus selbst das Monitoring ist, überwacht Prometheus auch Gatus und die "
         "Monitoring-Werkzeuge selbst.")

# ---------------------------------------------------------------- 13 C Dashboard
s = base("C · Betriebs-Dashboard", "Grafana – aktive Alerts, Antwortzeiten, Log-Volumen, Fehler aus den Logs", section="Teil C · C08")
picture(s, "grafana-betrieb.png", MARGIN, TOP, Inches(8.6), Inches(5.4), border=True)
bullets(s, [
    "Live aus unserer Umgebung",
    "1 Endpoint gestört: externe Webseite – Firmen-Proxy bricht TLS auf",
    "TLS-Prüfung bewusst nicht abgeschaltet",
    "Alarm-Strategien (C08):",
    "- nach Schweregrad getrennt",
    "- Bündelung, Unterdrückung von Folgesymptomen",
    "- Runbook-Link in jeder Meldung",
], left=Inches(9.4), width=Inches(3.5), size=15)
notes(s, "Das gestörte Endpoint ist ein echtes Ergebnis: Im Firmennetz scheitert die Zertifikatsprüfung. Statt die "
         "Prüfung abzuschalten, ist das dokumentiert – im Uni- oder Heimnetz ist der Check grün.")

# ---------------------------------------------------------------- 14 C Ausfalltest
s = base("C · Ausfalltest: Loki gezielt gestoppt", "Erster Test deckte einen Fehlalarm auf – Regel verbessert, Regressionstest ergänzt", section="Teil C · C08")
table(s, [
    ["Zeit", "Ereignis"],
    ["16:44:44", "docker compose stop loki"],
    ["16:46:17", "Gatus → ntfy: „monitoring/loki – failed 3 time(s)“"],
    ["16:48:16", "Alertmanager → ntfy 🚨 EndpointDown (kritisch)"],
    ["16:49:39", "nach Neustart: Entwarnung"],
    ["16:52:16", "❌ Fehlalarm „Fehlerquote > 20 %“ – nach der Erholung!"],
], width=Inches(7.6), col_widths=[1.4, 6], size=15, row_h=Inches(0.55))
callout(s, "Lehre: Fehlerquote über 10 min feuert noch nach der Erholung → „Alert Fatigue“.\n\n"
           "Lösung: Flapping-Regel (zählt Zustandswechsel) + Regressionstest. "
           "Zweiter Test: kein Fehlalarm mehr. Heute läuft der Ausfalltest automatisch in jeder Pipeline.",
        Inches(8.5), TOP, Inches(4.3), Inches(3.6), size=15)
notes(s, "Das ist unser schönstes Beispiel für den Teil Erfahrungen: Wir haben die Alarmierung nicht nur gebaut, sondern "
         "gezielt Fehler provoziert. Der Fehlalarm war ein echter Konzeptfehler. Jetzt ist der Ausfalltest Teil der "
         "Pipeline-Stufe 5.")

# ---------------------------------------------------------------- 15 D Stufen
s = base("D · Sicherheit in jeder Stufe (Shift Left)", "Lücken so früh finden, wie es geht – automatisch bei jedem Push", section="Teil D · C09")
picture(s, "diag-devsecops.png", MARGIN, TOP, SLIDE_W - 2 * MARGIN, Inches(2.7))
table(s, [
    ["Prüfung", "Werkzeug", "C06-Gegenstück"],
    ["Bekannte Lücken in Abhängigkeiten (Erreichbarkeit)", "govulncheck, Trivy", "Snyk"],
    ["Statische Code-Analyse (Go, JS, Workflows)", "CodeQL", "SonarQube"],
    ["Geheimnisse in Dateien und Commits", "gitleaks", "(Vault: Verwaltung)"],
    ["Container-Image + Fehlkonfiguration (Dockerfile, Terraform)", "Trivy", "Aqua, Clair"],
], top=Inches(4.15), col_widths=[6, 2.5, 2.5], size=14, row_h=Inches(0.48))
notes(s, "Die Werkzeuge aus C06 waren Snyk, Aqua, SonarQube, Clair und Vault. Wir haben Open-Source-Werkzeuge gewählt, "
         "die ohne Konto und Server laufen. Pipeline bricht bei HIGH/CRITICAL-Lücken ab, für die es einen Fix gibt.")

# ---------------------------------------------------------------- 16 D Ergebnisse
s = base("D · Gefunden – und behoben", section="Teil D · C09")
table(s, [
    ["Prüfung", "Vorher", "Nachher", "Maßnahme"],
    ["govulncheck – erreichbare Lücken", "33", "0", "Go 1.26.3 → 1.26.12; go-jose, x/net; go-github v48 → v86 (entfernt openpgp)"],
    ["npm-Laufzeitpakete (u. a. DOMPurify/XSS)", "6 HIGH", "0", "nicht-brechende Updates, UI neu gebaut"],
    ["Dockerfile", "läuft als root", "behoben", "USER 65534, festes Builder-Image"],
    ["Terraform (70 Prüfungen)", "1 kritisch", "akzeptiert", "ausgehender Verkehr nötig – Begründung im Code"],
    ["Git-Historie (Upstream)", "13 Funde", "dokumentiert", "u. a. Teams-Webhook 2021 → rotieren statt löschen"],
    ["CodeQL (161 Regeln)", "–", "0", "läuft bei jedem PR und wöchentlich"],
], col_widths=[3.6, 1.5, 1.5, 6], size=14, row_h=Inches(0.6))
callout(s, "Plus: Container läuft schreibgeschützt, ohne Linux-Rechte · SBOM je Build · Dependabot · SECURITY.md mit Fristen",
        MARGIN, Inches(5.85), SLIDE_W - 2 * MARGIN, Inches(0.6), size=15)
notes(s, "Brief: Lücken erkennen UND beheben. 29 der 33 Lücken lagen an einer veralteten Go-Version. Für openpgp gab es "
         "keinen Fix – wir haben die Ursache (alte go-github-Version) ersetzt, mit der neuesten Version ohne API-Änderung. "
         "Was nicht behebbar ist, wird begründet akzeptiert – mit Begründung im Code, nicht im Kopf.")

# ---------------------------------------------------------------- 17 E Branching
s = base("E · Git-Branching-Modell", "Vereinfachtes Git Flow – dev = Staging, master = Produktion", section="Teil E · C10")
picture(s, "diag-branching.png", MARGIN, TOP, Inches(6.0), Inches(5.4))
bullets(s, [
    "Feature-Branches <INITIALEN>/<thema>",
    "PR nach dev, Release-PR dev → master",
    "hotfix/* von master, danach zurück nach dev",
    "Conventional Commits, automatisch geprüft",
    "Merge nur mit grüner Pipeline + Review",
    "Warum nicht Git Flow / Trunk-based?",
    "- Git Flow zu schwer für kleines Team",
    "- Trunk-based: kein gemeinsamer Teststand",
], left=Inches(7.0), width=Inches(5.8), size=17)
notes(s, "Das Modell passt 1:1 zu unseren Umgebungen aus A und B. Release-Branches aus Git Flow ersetzen wir durch "
         "Release Candidates als Tags.")

# ---------------------------------------------------------------- 18 E Release
s = base("E · Versionierung und Release-Prozess", "Semantic Versioning, eigene Versionslinie hsm-vX.Y.Z, Changelog", section="Teil E · C10")
picture(s, "diag-release.png", MARGIN, TOP, SLIDE_W - 2 * MARGIN, Inches(1.8))
table(s, [
    ["Schritt", "Was passiert"],
    ["Tag hsm-v1.0.0", "SemVer prüfen, final nur auf master, nicht kleiner als vorige Version"],
    ["Pipeline", "dieselbe ci.yml als Qualitäts-Tor – keine Kopie"],
    ["Veröffentlichen", "Image :1.0.0 / :1.0 / :stable + GitHub-Release (Notes, Binaries, SBOM, Prüfsummen)"],
    ["Ausrollen", "PR ändert nur prod.env → wer hat wann freigegeben? Rollback = Revert"],
], top=Inches(3.3), width=Inches(7.7), col_widths=[1.9, 6], size=13, row_h=Inches(0.55))
picture(s, "github-release.png", Inches(8.55), Inches(3.3), Inches(4.2), Inches(3.4), border=True)
callout(s, "Getestet: Release Candidate hsm-v1.0.0-rc.1 – echtes Pre-Release + Image", MARGIN, Inches(6.25), Inches(7.7), Inches(0.5), size=14)
notes(s, "Zwei Versionslinien: Upstream v5.38.0 gehört dem Original, unsere Distribution versioniert eigenständig mit "
         "hsm-v. Die Upstream-Basis steht im Changelog. Produktion läuft mit fester Version statt latest – reproduzierbar "
         "und Rollback per Revert. Rechts: das echte Pre-Release aus unserem Test – inklusive Release Notes aus dem "
         "Changelog. Erfahrung: Der erste Versuch scheiterte an einem kurzen GitHub-Serverfehler; nur der fehlgeschlagene "
         "Job wurde neu gestartet.")

# ---------------------------------------------------------------- 19 Demo
s = base("Live-Demo (ca. 5 Minuten)")
bullets(s, [
    "Gatus-Dashboard: http://localhost:8099",
    "Pipeline-Lauf auf GitHub: Stufen, Staging-Abnahme, Artefakte",
    "Ausfall provozieren:  docker compose stop loki",
    "- nach ~1,5 min Alarm über ntfy, nach ~3,5 min 🚨 EndpointDown",
    "- Grafana-Dashboard „Betrieb“ und Logs in Loki zeigen",
    "- docker compose start loki → Entwarnung",
    "Security-Ergebnisse: Reiter „Security“, SBOM-Artefakt",
    "Release: GitHub-Release hsm-v1.0.0-rc.1",
], size=20)
callout(s, "Backup: Screenshots auf den vorigen Folien, falls Netz/Docker streikt", MARGIN, Inches(6.0), Inches(7), Inches(0.5), size=14)
notes(s, "Vorher: Stack starten (cd iac; docker compose up -d), ntfy-Topics im Browser abonnieren, GitHub-Tabs öffnen. "
         "Falls etwas nicht klappt, auf die Screenshots der vorigen Folien ausweichen.")

# ---------------------------------------------------------------- 20 Herausforderungen
s = base("Herausforderungen und Erfahrungen")
table(s, [
    ["Herausforderung", "Was wir gelernt haben"],
    ["Firmen-Proxy bricht TLS auf (Docker-Build, externe Checks)", "Sicherheit nicht abschalten – Build/Scan in der Pipeline, Grenze dokumentieren"],
    ["Plattform-Unterschiede (Windows: kein make, Symlink-Test)", "Tests auf definiertem Runner in der CI laufen lassen"],
    ["Fehlalarm nach Erholung (Alert Fatigue)", "Alarmierung testen wie Code – Ausfalltest als Regressionstest"],
    ["33 Lücken, meist durch veraltete Go-Version", "Version an einer Stelle (go.mod), Dependabot für alles"],
    ["Neueste Bibliothek bricht die API", "neueste kompatible Version suchen – kleinste Änderung"],
    ["IaC und CI waren anfangs getrennt", "erst die durchgängige Kette macht eine DevOps-Umgebung"],
    ["Kein AWS-Konto", "Terraform-Tests mit Mock-Providern statt echter Kosten"],
], col_widths=[5, 7], size=14, row_h=Inches(0.62))
notes(s, "Der Brief fordert ausdrücklich Erfahrungen und Herausforderungen. Jede Zeile ist ein echtes Erlebnis aus dem "
         "Projekt, dokumentiert in den Teil-Dokumenten.")

# ---------------------------------------------------------------- 21 Fazit
s = base("Fazit und Ausblick")
bullets(s, [
    "Alle fünf Bereiche konzipiert und umgesetzt – als durchgängige, getestete Kette",
    "Alles ist Code: Pipeline, Infrastruktur, Monitoring-Regeln, Dashboards, Sicherheitsausnahmen, Produktionsversion",
    "Jede Änderung wird automatisch gebaut, gescannt, getestet und in Staging abgenommen",
    "Ausblick:",
    "- terraform apply auf echter Cloud, automatisches Staging-Deployment (OIDC)",
    "- DAST gegen Staging, signierte Images (cosign), Actions per SHA",
    "- Frontend von vue-cli auf Vite (restliche Build-Lücken)",
    "- Tracing mit OpenTelemetry",
], size=20)
notes(s, "Kernbotschaft: Nicht einzelne Werkzeuge, sondern die Verbindung macht DevOps aus. Ausblick zeigt, dass wir "
         "die Grenzen unserer Umsetzung kennen.")

# ---------------------------------------------------------------- 22 Danke
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
bg.fill.solid(); bg.fill.fore_color.rgb = GREEN; bg.line.fill.background()
tb = s.shapes.add_textbox(Inches(0.9), Inches(2.4), Inches(11.5), Inches(3))
tf = tb.text_frame; tf.word_wrap = True
for i, (txt, size, bold) in enumerate([
    ("Vielen Dank – Fragen?", 44, True),
    ("", 12, False),
    ("Repository: github.com/tumarisnur/HS_Mainz-Gatus", 20, False),
    ("Dokumentation: docs/devops/ (Übersicht, Teile A–E) · CHANGELOG.md", 20, False),
]):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    r = p.add_run(); r.text = txt; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = WHITE
notes(s, "Mögliche Fragen vorbereiten: Delivery vs. Deployment? Warum Flapping statt Fehlerquote? Warum eigene "
         "Versionslinie? Was bedeutet Idempotenz bei uns? Warum --ignore-unfixed?")

prs.save(OUT)
print(f"{OUT.name}: {len(prs.slides)} Folien")
