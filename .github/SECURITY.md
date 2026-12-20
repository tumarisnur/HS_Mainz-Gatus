# Sicherheitsrichtlinie (Security Policy)

Dieses Repository ist der Fork `tumarisnur/HS_Mainz-Gatus` einer studentischen Gruppenarbeit (HS Mainz). Sicherheitslücken im Original-Projekt bitte direkt an [TwiN/gatus](https://github.com/TwiN/gatus/security) melden.

## Lücke melden

Bitte **kein öffentliches Issue** anlegen, sondern über GitHub → *Security* → **„Report a vulnerability“** (private Meldung) mit:
- betroffener Komponente (Go-Code, Frontend, Container-Image, `iac/`, Pipeline),
- Schritten zum Nachstellen und erwarteter Auswirkung.

## Reaktionszeiten (Ziel)

| Schweregrad (CVSS) | Erste Rückmeldung | Behebung bzw. Entscheidung |
|---|---|---|
| Kritisch (9.0–10.0) | 1 Werktag | 2 Werktage |
| Hoch (7.0–8.9) | 2 Werktage | 7 Tage |
| Mittel (4.0–6.9) | 5 Werktage | 30 Tage |
| Niedrig (< 4.0) | 10 Werktage | nächstes Release |

Automatisch gefundene Lücken (Pipeline, Dependabot, CodeQL) werden nach demselben Schema behandelt. Ablauf und begründete Ausnahmen: [docs/devops/D-devsecops.md](../docs/devops/D-devsecops.md).
