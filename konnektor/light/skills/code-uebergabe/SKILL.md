---
name: code-uebergabe
description: Code, Skripte, Datenexporte und kleine Werkzeuge so bauen, dass eine Entwicklerin oder ein Entwickler sie ohne Rückfrage weiterverarbeiten kann – mit Datenformat nach Koordinationsstandard. Auslöser: Code, Skript, Export, CSV, JSON, Datenbank, Schnittstelle, API, für den Entwickler, Übergabe.
---

# Code-Übergabe (Light)

Fassung L2.2 · 2026-12-08 · TEIKEI Intelligence Light

## Jede Übergabe ist ein Ordner
```
<projekt>/
  LIESMICH.md        Zweck, Start in 3 Zeilen, Abhängigkeiten, Fassung, Datum
  daten/             Beispieldaten (ausgedacht, so beschriftet)
  schema/            JSON-Schema der Daten (siehe unten)
  src/               Code
  tests/             mindestens ein Test, der ohne Internet läuft
  AENDERUNGEN.md     Fassung · Datum · was · warum
```

## Regeln
1. **Daten vor Code:** Zuerst das Datenformat festlegen und als JSON-Schema ablegen, dann den Code.
2. **Formate des Koordinationsstandards** (Datei «koordinationsstandard-light.md») verwenden: Feldnamen, Kennungen, Einheiten, Datumsformat ISO 8601, Mengen mit Einheit, UTF-8.
3. **Herkunft in jedem Datensatz:** `quelle` (wer), `erfasst_am`, `fassung`, `freigabe` (privat · teikei · chapter100).
4. **Keine Geheimnisse im Code:** Schlüssel nur aus Umgebungsvariablen, mit `.env.beispiel`.
5. **Keine Abhängigkeit von einem Anbieter**, wo es nicht nötig ist; offene Formate (CSV, JSON, Markdown).
6. **Läuft es?** Ich führe den Code und den Test aus, wenn ich kann, und sage ehrlich, was ich nicht ausführen konnte.
7. **Für Menschen lesbar:** Kommentare auf Deutsch, Namen sprechend, eine Funktion – eine Aufgabe.
8. **Nummernsystem:** Jeder Datensatz hat `kennung` (nur A–Z, 0–9, Bindestrich), ein leeres `kennung_teikei` und `alias` für fremde Nummern (zum Beispiel GTIN); bestehende Nummern werden nie ersetzt. Für produktive Software das Nummernsystem des Koordinationsstandards anfragen, bevor Nummern vergeben werden – keine eigenen Nummernkreise erfinden.
9. **Produktiv?** Bevor etwas für mehrere Höfe oder Netzwerke produktiv läuft: Abgleich mit dem Koordinationsstandard bei TEIKEI anfragen (Lernbrief, Punkt «TEIKEI»). So passt es später zusammen.

## Ausgabe
Der Ordner als ZIP plus eine Zusammenfassung: was es tut, wie man es startet, was offen ist.
