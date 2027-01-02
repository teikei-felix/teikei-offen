Im Auftrag der Produktverantwortung Agora
Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 01.01.2027

# Kleiner Server fürs Netzwerk

**Stand 01.01.2027, Fassung 0.3: gebaut und auf einem Übungsserver erprobt, nicht in Betrieb.** Eine unabhängige Prüfung fand in Fassung 0.1 sieben Schwächen, sie sind behoben; die letzten drei Punkte der Nachprüfung stecken in 0.3, ihr Urteil steht aus. Bestellt ist nichts. Echte Menschen und echte Fotos kommen erst hinein, wenn eine Fachperson für Datenschutz draufgeschaut hat.

Er macht, was das Wiki nicht kann, mit einer Anmeldung für alles:

- **Anmelden** nur auf Einladung, mit einem Code per Mail. Kein Passwort, keine Cookies. Die Anmeldung gilt vier Wochen.
- **Eigene Webseiten** aus der Werkstatt sichern und zeigen. Öffentlich wird eine Seite erst nach dem Ja einer Person mit der Rolle «admin», und zwar genau in der Fassung, die sie angeschaut hat. Die Seiten sind still: ohne Skripte und Formulare, unter einer eigenen Adresse.
- **Fotoalben** je Veranstaltung, nur für Angemeldete. Jede Person kann jedes Foto sofort sperren. Wer es hochgeladen hat, erfährt es ohne Namen.

## Einrichten

Frisches Ubuntu 24.04, eine Zeile, rund zwei Minuten:

    curl -fsSL https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/server/einrichten.sh | sudo bash

Ohne Angabe nimmt er eine kostenlose Adresse aus der Nummer des Servers. Mit eigenen Adressen: `… | sudo bash -s -- <adresse> <adresse für die Seiten der Menschen>`, am besten zwei verschiedene Domains.

Danach auf dem Server `sudo teikei-server` mit:

- `stand`, `mail` (Mailversand eintragen)
- `einladen --admin` (gibt der ersten Person einen Link zur Ansicht für Admins), `code <mail>` (Anmeldecode, solange noch keine Mails hinausgehen)
- `loeschen <mail>` (wenn ein Mensch darum bittet und nicht selbst hineinkommt)
- `sichern`, `zurueckspielen` (zeigt die Stände), `zurueckspielen <stand>`
- `aktualisieren` (zeigt, ob es eine andere Fassung gibt, und ihre Kennung), `aktualisieren <kennung>`

**Neue Fassungen kommen nie von selbst.** Ein Mensch nennt die Kennung der geprüften Fassung, nur genau die wird installiert. So bestimmt niemand über den Server, nur weil er hier auf `main` schreiben darf. Vor dem Tausch laufen die Prüfungen eingesperrt, ohne Daten, Netz und Passwort. Startet die neue Fassung nicht, kommen die vorherige und ihre Datenbank zurück. Die Kennung rechnet jeder selbst nach:

    sha256sum kern.py verwaltung.html geologica.woff2 test_kern.py | sha256sum

Sicherheitsflicken von Ubuntu kommen weiter jede Nacht von selbst.

## Schnittstelle

Antworten sind JSON mit `ok`, bei einem Nein mit `fehler`. Angemeldet heisst: Kopfzeile `Authorization: Bearer <schluessel>`. Aus dem Browser dürfen nur Seiten des Wikis zugreifen (`TEIKEI_HERKUNFT`).

| Aufruf | Was |
|---|---|
| `POST /api/code` `{mail, einladung?}` | schickt den Code. Antwortet immer gleich, damit niemand erfährt, wer ein Konto hat. Zwölf Ziffern, eine Stunde gültig |
| `POST /api/anmelden` `{mail, code, einladung?, name?}` | gibt `schluessel` und `bis`. Beim ersten Mal mit Einladung und Name |
| `GET`, `DELETE /api/ich` · `GET /api/ich/daten` | eigenes Konto sehen, ganz löschen, alles über mich lesen |
| `PUT /api/ich/zustimmungen` | fünf Schalter, alle am Anfang Nein: `vorschlaege`, `fotos`, `verbindungen`, `oeffentlich`, `mail` |
| `POST /api/abmelden` `{ueberall?}` | dieses oder alle Geräte |
| `POST /api/einladungen` | gibt einen Einladungscode, 30 Tage gültig. Mitglieder haben höchstens drei in 30 Tagen, offene und eingelöste zusammen (Vorschlag) |
| `GET /api/seiten` · `PUT`, `GET`, `DELETE /api/seiten/<name>` | eigene Seiten. Der Körper von `PUT` ist die HTML-Datei aus «Seite sichern», höchstens 30 MB. Mit Skript, Formular, Eingabefeld, Rahmen oder `on…` kommt `skript` zurück. Das JSON mit der id `stammdaten` merkt sich der Server und nimmt es aus der gezeigten Seite heraus |
| `POST /api/seiten/<name>/einreichen` · `/freigeben` `{fassung}` · `/zurueckgeben` `{fassung, satz?}` · `/zurueckziehen` | Weg zur Öffentlichkeit. Zurückgeben lässt stehen, was schon öffentlich ist |
| `GET /verwaltung` | Ansicht für Admins: eingereichte Seiten anschauen, freigeben oder zurückgeben, Menschen einladen, ausschliessen, Rechte geben |
| `GET /api/menschen` · `PUT /api/menschen/<id>` `{rolle}` | nur Admins: `mitglied`, `admin` oder `aus`. «aus» heisst sofort abgemeldet, Seiten und Fotos unsichtbar, nichts gelöscht, umkehrbar |
| `GET /api/kosmos` · `GET /s/<name>` | offen für alle: Liste der freigegebenen Seiten (ohne Stammdaten) und die Seite selbst |
| `GET /api/alben` · `GET /api/alben/<event>` | Alben und Fotos. Schlüssel ist die Kennung der Vernetzungslandkarte |
| `POST /api/alben/<event>?ohne_kinder=ja` | Foto als Körper, höchstens 25 MB. Ohne die Bestätigung nimmt er nichts an. `gesperrt` heisst: Dieses Bild hat jemand gesperrt |
| `GET`, `DELETE /api/fotos/<id>` | Bild holen (mit Kopfzeile, darum im Browser als Blob zeigen), eigenes löschen |
| `PUT`, `DELETE /api/fotos/<id>/sperre` | sperren, zurücknehmen (nur die eigene Sperre; sichtbar wird es erst, wenn alle zurückgenommen sind) |
| `GET`, `POST /api/nachrichten` | lesen, als gelesen merken: `foto-gesperrt`, `seite-eingereicht`, `seite-oeffentlich`, `seite-zurueckgegeben`, `seite-zurueckgezogen`. In `text` steht der Satz des Admins, falls es einen gibt |
| `GET /stand` | läuft er, geht Mail hinaus (eigene Probe alle zehn Minuten), wie viel Platz ist frei, wie alt ist die letzte Sicherung |

## Schutz

- Gespeichert sind Name, Mailadresse, wer eingeladen hat, und was jemand selbst hochlädt. Kein Protokoll über Besuche, keine Internetadressen.
- Anmeldungen, Einladungen und Codes liegen nur als Abdruck in der Datenbank. Ein Code steht bis zum Versand, höchstens eine Stunde, lesbar in der Post.
- Niemand kann andere aussperren: Es gibt keine Sperre nach falschen Codes (zwölf Ziffern, Raten lohnt sich nie), und wer für fremde Adressen Codes bestellt, verhindert keine Anmeldung.
- Langsame oder sehr viele Anfragen eines Anschlusses halten die anderen nicht auf: 20 gleichzeitig ohne Anmeldung, zehn Sekunden für kurze Anfragen, fünf Minuten für Dateien.
- Fotos zeichnet der Server neu. Ort, Zeit und Gerät fallen weg. Ein gesperrtes Foto nimmt er auch verkleinert oder neu gespeichert nicht mehr an, in keinem Album. Zugeschnitten oder stark verändert erkennt er es nicht. Er vergleicht Bilder, keine Gesichter.
- Seiten von Menschen können nichts ausführen und nichts hinaussenden, der Admin sieht sie vor der Freigabe wie am Rechner, wie am Handy und als Liste mit allem Text und allen Links, auch dem, was erst später erscheint. Täuschen kann eine Seite noch mit Text, Bild und gewöhnlichen Links: Darauf achtet der Mensch, der sie freigibt.
- Wer sein Konto löscht, nimmt Seiten und Fotos mit. Was jemand gesperrt hat, bleibt gesperrt. In den Sicherungen steht Gelöschtes noch 14 Tage, dann ist es weg.
- Beim Zurückspielen gelten Sperren, Löschungen, Rückzüge und Rechte aus neueren Ständen weiter. Ist der Server samt Platte verloren, fehlt, was seit der letzten Nacht dazukam, auch Sperren: dann zuerst die Menschen fragen, bevor Alben wieder offen sind.

## Was er noch nicht kann

- **Anmelden im Browser:** Die Schnittstelle steht, die Seite dazu bauen die Werkstatt, die Alben und das Profil ein.
- **Messenger:** braucht eine zusätzliche Anmeldestrecke (OpenID Connect). Erst bauen, wenn der Messenger entschieden ist.
- **Anmeldungen in grosser Zahl:** dafür gibt es den eigenen Eingang, der noch auf seine unabhängige Prüfung wartet. Platz daneben ist da.
- **Agora:** braucht zuerst einen Zugang von der Entwicklung der Agora.
- **Sicherung ausser Haus:** Die Sicherung liegt auf demselben Server. Vor dem Betrieb die Sicherung beim Anbieter dazunehmen.

## Prüfen

`python3 -B test_kern.py` (34 Prüfungen, rund zwanzig Sekunden, braucht Pillow). Auf dem Übungsserver erprobt am 01.01.2027: Einrichten zweimal, erste Person, stille Seite aus der Werkstatt, Fassung ohne und mit falscher Kennung, ausspähende, fehlerhafte und nicht startende Fassung, Sichern, Zurückspielen auf denselben und auf einen leeren Server. Mail nur nachgestellt.

Die Ansicht für Admins: `node pruefen_verwaltung.js` (Handy, Rechner, hell, dunkel, ohne Netz).
Die Schrift `geologica.woff2` ist frei (SIL Open Font License 1.1), © The Geologica Project Authors.
