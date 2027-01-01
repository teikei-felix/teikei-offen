Im Auftrag der Produktverantwortung Agora
Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 01.01.2027

# Kleiner Server fürs Netzwerk

**Stand 01.01.2027: gebaut und auf einem Übungsserver erprobt, nicht in Betrieb.** Bestellt ist nichts. Echte Menschen und echte Fotos kommen erst hinein, wenn eine Fachperson für Datenschutz draufgeschaut hat.

Er macht, was das Wiki nicht kann, mit einer Anmeldung für alles:

- **Anmelden** nur auf Einladung, mit einem Code per Mail. Kein Passwort, keine Cookies. Die Anmeldung gilt vier Wochen.
- **Eigene Webseiten** aus der Werkstatt sichern und zeigen. Öffentlich wird eine Seite erst nach dem Ja einer Person mit der Rolle «admin», und zwar genau in der Fassung, die sie angeschaut hat.
- **Fotoalben** je Veranstaltung, nur für Angemeldete. Jede Person kann jedes Foto sofort sperren. Wer es hochgeladen hat, erfährt es ohne Namen.

## Einrichten

Frisches Ubuntu 24.04, eine Zeile, rund zwei Minuten:

    curl -fsSL https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/server/einrichten.sh | sudo bash

Danach auf dem Server: `sudo teikei-server` mit `stand`, `mail` (Mailversand eintragen), `einladen --admin` (gibt der ersten Person einen Link zur Ansicht für Admins), `code <mail>` (Anmeldecode, solange noch keine Mails hinausgehen), `sichern`, `aktualisieren`.

Jede Nacht sichert er sich und holt die neueste Fassung von `main`. Besteht sie die Prüfung nicht oder startet sie nicht, läuft die vorherige weiter. **Wer hier auf `main` schreiben darf, bestimmt also, was auf dem Server läuft.**

## Schnittstelle

Antworten sind JSON mit `ok`, bei einem Nein mit `fehler`. Angemeldet heisst: Kopfzeile `Authorization: Bearer <schluessel>`. Aus dem Browser dürfen nur Seiten des Wikis zugreifen (`TEIKEI_HERKUNFT`).

| Aufruf | Was |
|---|---|
| `POST /api/code` `{mail, einladung?}` | schickt den Code. Antwortet immer gleich, damit niemand erfährt, wer ein Konto hat |
| `POST /api/anmelden` `{mail, code, einladung?, name?}` | gibt `schluessel` und `bis`. Beim ersten Mal mit Einladung und Name |
| `GET`, `DELETE /api/ich` · `GET /api/ich/daten` | eigenes Konto sehen, ganz löschen, alles über mich lesen |
| `PUT /api/ich/zustimmungen` | fünf Schalter, alle am Anfang Nein: `vorschlaege`, `fotos`, `verbindungen`, `oeffentlich`, `mail` |
| `POST /api/abmelden` `{ueberall?}` | dieses oder alle Geräte |
| `POST /api/einladungen` | gibt einen Einladungscode, 30 Tage gültig. Mitglieder haben höchstens drei offene (Vorschlag) |
| `GET /api/seiten` · `PUT`, `GET`, `DELETE /api/seiten/<name>` | eigene Seiten. Der Körper von `PUT` ist die HTML-Datei aus «Seite sichern», höchstens 30 MB. Das JSON mit der id `stammdaten` liest der Server mit |
| `POST /api/seiten/<name>/einreichen` · `/freigeben` `{fassung}` · `/zurueckgeben` `{fassung}` · `/zurueckziehen` | Weg zur Öffentlichkeit. Zurückgeben lässt stehen, was schon öffentlich ist |
| `GET /verwaltung` | Ansicht für Admins: eingereichte Seiten anschauen, freigeben oder zurückgeben, Menschen einladen |
| `GET /api/kosmos` · `GET /s/<name>` | offen für alle: Liste der freigegebenen Seiten (ohne Stammdaten) und die Seite selbst |
| `GET /api/alben` · `GET /api/alben/<event>` | Alben und Fotos. Schlüssel ist die Kennung der Vernetzungslandkarte |
| `POST /api/alben/<event>?ohne_kinder=ja` | Foto als Körper, höchstens 25 MB. Ohne die Bestätigung nimmt er nichts an |
| `GET`, `DELETE /api/fotos/<id>` | Bild holen (mit Kopfzeile, darum im Browser als Blob zeigen), eigenes löschen |
| `PUT`, `DELETE /api/fotos/<id>/sperre` | sperren, zurücknehmen (nur wer gesperrt hat) |
| `GET`, `POST /api/nachrichten` | lesen, als gelesen merken: `foto-gesperrt`, `seite-eingereicht`, `seite-oeffentlich`, `seite-zurueckgegeben`, `seite-zurueckgezogen` |
| `GET /stand` | läuft er, geht Mail hinaus, wie viel Platz ist frei |

## Schutz

- Gespeichert sind Name, Mailadresse, wer eingeladen hat, und was jemand selbst hochlädt. Kein Protokoll über Besuche, keine Internetadressen.
- Anmeldungen, Einladungen und Codes liegen nur als Abdruck in der Datenbank. Ein Code steht bis zum Versand, höchstens zehn Minuten, lesbar in der Post.
- Fotos zeichnet der Server neu. Ort, Zeit und Gerät fallen weg.
- Seiten von Menschen laufen eingesperrt: Sie sehen keine Anmeldungen, senden nichts und haben keine Formulare.
- Wer sein Konto löscht, nimmt Seiten und Fotos mit. Was jemand gesperrt hat, bleibt gesperrt. In älteren Sicherungen der Datenbank stehen Name und Mailadresse noch bis zu 14 Tage.

## Was er noch nicht kann

- **Anmelden im Browser:** Die Schnittstelle steht, die Seite dazu bauen die Werkstatt, die Alben und das Profil ein.
- **Messenger:** braucht eine zusätzliche Anmeldestrecke (OpenID Connect). Erst bauen, wenn der Messenger entschieden ist.
- **Anmeldungen in grosser Zahl:** dafür gibt es den eigenen Eingang, der noch auf seine unabhängige Prüfung wartet. Platz daneben ist da.
- **Agora:** braucht zuerst einen Zugang von der Entwicklung der Agora.
- **Sicherung ausser Haus:** Die Sicherung liegt auf demselben Server. Vor dem Betrieb die Sicherung beim Anbieter dazunehmen.

## Prüfen

`python3 -B test_kern.py` (23 Prüfungen, rund zwei Sekunden, braucht Pillow). Auf dem Übungsserver erprobt am 01.01.2027: Einrichten zweimal, erste Person, echte Seite aus der Werkstatt im Browser, fehlerhafte und nicht startende neue Fassung, Neustart, Sicherung.

Die Ansicht für Admins: `node pruefen_verwaltung.js` (Handy, Rechner, hell, dunkel, ohne Netz).
Die Schrift `geologica.woff2` ist frei (SIL Open Font License 1.1), © The Geologica Project Authors.
