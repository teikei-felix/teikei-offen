---
name: html-seite
description: Eine ruhige, eigenständige HTML-Seite in einer Datei bauen – am Handy gut lesbar, hell und dunkel, mit Fassung und Datum, ohne fremde Dienste. Auslöser: HTML, Webseite, Handy-Seite, Einladung als Seite, Infoseite, Landingpage, Microsite.
---

# HTML-Seite (Light)

Fassung L2.0 · 2026-12-08 · TEIKEI Intelligence Light

## Aufbau
- **Eine Datei**: HTML, CSS und Skript zusammen; keine Schriften, Bilder oder Skripte von fremden Servern (ausser der Mensch will es ausdrücklich). Bilder als Datei daneben oder eingebettet.
- Oben: Titel, ein Satz, worum es geht. Dann die Inhalte in kurzen Abschnitten. Unten: Fusszeile mit Titel · Fassung · Datum · «Erstellt über: <Werkzeug> (KI-Assistenz)».
- Im `<head>`: `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">`, `<title>` mit Titel und Fassung, `<meta name="fassung">` und `<meta name="datum">`.

## Gestaltung
- Handy zuerst: Breite bis 700 px eine Spalte, Knöpfe mindestens 48 px hoch, kein seitliches Scrollen.
- Hell und dunkel: `prefers-color-scheme` beachten; Text immer gut lesbar.
- «Bewegung reduzieren» beachten: keine Animation, wenn der Mensch es so eingestellt hat.
- Schrift Oswald (Titel) und Nunito (Text), sonst Systemschrift. Farben nach Abschnitt «Gestaltung» in «koordinationsstandard-light.md»; genau **ein** hervorgehobener Handlungsknopf je Seite.
- Keine Zeichen und Emojis in Überschriften. Kein Text doppelt.

## Inhalt
- Nichts erfinden: Termine, Orte, Preise nur aus den Unterlagen des Menschen.
- Daten auf der Seite (Termine, Produkte) zusätzlich maschinenlesbar: ein `<script type="application/json" id="daten">` mit den Feldern aus dem Koordinationsstandard.
- Links nach aussen öffnen in neuem Fenster; keine Formulare, die Daten an fremde Server schicken.

## Prüfen vor der Übergabe
1. Datei im Browser öffnen, schmal (Handy) und breit ansehen, hell und dunkel.
2. Jeden Knopf und Link einmal anklicken.
3. Fassung und Datum in Titel und Fusszeile?
4. Sagen, was ich nicht prüfen konnte.
