---
name: dokument-pdf
description: PDF- und Word-Dokumente (Protokoll, Antrag, Konzept, Bericht, Aushang) nach festen Regeln erzeugen – Kopf- und Fusszeile mit Fassung und Datum, ruhige Gestaltung, Quellen. Auslöser: PDF, Word, Dokument, Protokoll als PDF, Bericht, Konzept, Aushang, drucken.
---

# Dokument als PDF oder Word (Light)

Fassung L2.1 · 2026-12-08 · TEIKEI Intelligence Light

## Pflicht auf jedem Dokument
- **Kopfzeile:** «Im Auftrag der <Rolle>, <Vorname Nachname>» · «Erstellt über: <Werkzeug> (KI-Assistenz)».
- **Titel** mit Fassung und Datum: «<Titel> – Fassung A1 – JJJJ-MM-TT».
- **Fusszeile:** Titel · Fassung · Datum · Seite x von y.
- **Status** sichtbar oben: «Entwurf» oder «Freigegeben am …» (Freigabe nur durch den Menschen).
- **Quellen** am Schluss: jede Zahl und jedes Zitat mit Herkunft.

## Fassungen
A1, A2 … = Entwurf; R1.0 = erste freigegebene Fassung; R1.1 = kleine Änderung, R2.0 = grosse. Die alte Fassung bleibt erhalten: neue Fassung = neue Datei, die alte geht in den Ordner «_verlauf».

## Gestaltung
- Schrift: Überschriften Oswald, Text Nunito; wenn nicht vorhanden, eine schlichte serifenlose Schrift. Text 11–12 pt.
- Farben nach Abschnitt «Gestaltung» in «koordinationsstandard-light.md»; ohne diese Datei: Schwarz auf Weiss, eine ruhige Akzentfarbe.
- Viel Weissraum, keine Zierelemente, Tabellen mit dünnen Linien. Höchstens eine hervorgehobene Handlung pro Dokument.
- Passt es nicht auf die vorgegebene Seitenzahl: Text kürzen, nie die Schrift verkleinern. Fristen, Beträge, Bedingungen und Warnungen nie kürzen.

## Prüfen vor der Übergabe
1. Datei öffnen und jede Seite ansehen (Umbrüche, abgeschnittene Tabellen, leere Seiten).
2. Kopf, Fuss, Fassung, Datum, Status, Quellen vorhanden?
3. Dateiname nach dem Namensbuch, vom Grossen zum Kleinen: «JJJJ-MM-TT – Thema – Art – Herkunft – Kennung.pdf» (Datum der Entstehung; Kennung nur, wenn es eine gibt; bei Preisen, Geld und Recht «Entwurf» im Namen). Keine Zeichen / \ : * ? " < > |.
4. Sagen, was ich nicht prüfen konnte.

## Für die Weiterverarbeitung
Enthält das Dokument Daten (Produkte, Termine, Mengen), lege ich dieselben Daten zusätzlich als CSV oder JSON nach Skill «code-uebergabe» bei.
