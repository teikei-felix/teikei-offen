---
name: visitenkarte
description: TEIKEI Visitenkarte für eine Person sofort erstellen – zum Selberdrucken (A4), für die Druckerei und digital mit QR-Code. Auslöser: Visitenkarte, digitale Visitenkarte, Kontaktkarte, business card, ich brauche Karten.
---

# TEIKEI Visitenkarte (Light)

Fassung V1.1 · 2026-12-31 · TEIKEI Intelligence Light

Sagt jemand «Ich möchte eine Visitenkarte», bekommt die Person im selben Zug ihre fertige Karte. Es braucht keine zentrale Stelle, keine Bestellung und keine Freigabe: Jede Person macht und druckt ihre eigene.

*English: when someone asks for a business card, fill the data block below with "sprache": "en" and hand over the file. The page itself switches between German and English.*

## Die Vorlage

Eine einzige Datei, läuft ohne Internet in jedem Browser:
https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/konnektor/light/skills/visitenkarte/visitenkarte.html

Für Menschen, zum Herunterladen mit einem Klick: https://wiki.teikei.us/home/vorlagen/teikei-visitenkarte.htm

Nichts nachbauen und nichts am Aussehen ändern: Schrift, Mosaik-Zeichen, Farbpaare, Abstände und QR-Code sind darin festgelegt.

## So gehst du vor

1. **Angaben sammeln.** Nimm, was du von der Person sicher weisst, und frag nur nach dem, was fehlt: Name, Aufgabe, Telefon, Mail. Freiwillig sind Bereich, Webseite, Telegram, Ort und ein Satz. Nichts erfinden. Nur, was andere sehen dürfen. Keine Wohnadresse.
2. **Block füllen:**

```json
{"name":"Anna Beispiel","funktion":"Organisatorin in Musterstadt","bereich":"Obst","telefon":"+49 000 0000000","mail":"«Mailadresse»","web":["https://teikei.us"],"telegram":"","ort":"","satz":"","farbe":"orange","sprache":"de"}
```

   - `bereich`: leer für TEIKEI allgemein, sonst Olive, Obst, Agora, Bulk, Network, Art. Ohne «TEIKEI» davor, das steht im Zeichen.
   - `farbe`: limette, violett, gruen, orange, rosa, blau, schwarz, gelb. Vorschlag: Olive gruen, Obst orange, Agora violett, Bulk blau, sonst limette. Die Person darf frei wählen.
   - `sprache`: de oder en.
3. **Karte übergeben**, je nachdem, was du kannst:
   - *Du kannst Dateien erstellen:* Vorlage laden, nur den Inhalt von `<script id="daten" …>` ersetzen (`<` im Text als `\u003c` schreiben), als «TEIKEI Visitenkarte – Vorname Nachname.html» übergeben.
   - *Du hast zusätzlich einen Browser:* Datei mit `#a4` und mit `#druckerei` am Ende der Adresse öffnen, warten, bis `<html data-fertig="1">` steht, je als PDF drucken (Hintergrund an, Seitengrösse aus der Datei). `window.teikei.digital()` gibt die digitale Karte als HTML, `window.teikei.vcard()` die Kontaktdatei.
   - *Du kannst nur schreiben:* Gib der Person den Link zum Herunterladen und den Block. Sie öffnet die geladene Datei und fügt den Block unter «Angaben von deiner KI einfügen» ein.
4. **Prüfen:** `window.teikei.pruefen()` muss `zulang` leer und `modul_mm` ab 0.42 zeigen, sonst kürzen. Ohne Browser: Bitte die Person, den Code einmal mit dem Handy zu scannen, bevor sie viele druckt.

## So druckt die Person

- **Zu Hause:** Knopf «Zu Hause drucken». Zehn Karten auf A4, Grösse 100 %, Hintergrundgrafiken an, beidseitig über die lange Kante, festes Papier ab 200 g, an den Strichen schneiden.
- **Copyshop oder Druckerei:** Knopf «Druckdaten». 85 × 55 mm mit 3 mm Beschnitt, Vorder- und Rückseite.
- **Digital:** Knopf «Digitale Karte speichern» ergibt eine Datei zum Weiterschicken, mit «Kontakt speichern» und QR-Code.

## Grenzen

- Kontaktdaten bleiben auf dem Gerät der Person. Eine digitale Karte öffentlich ins Netz stellen nur, wenn diese Person selbst Ja sagt.
- Nur für die Person, die fragt, oder mit ihrem Einverständnis.
- Aufgaben so nennen, wie sie abgemacht sind. Keine Titel erfinden.
- Bestellen bei einer Druckerei kostet Geld: Das löst die Person selbst aus.
