Im Auftrag der Produktverantwortung Agora
Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 01.01.2027

# Kleiner Server fürs Netzwerk

**Stand 02.01.2027, Fassung 0.6: gebaut, nicht in Betrieb.** Der ganze Login-Bereich ist zweimal unabhängig geprüft. Die Funde zu 0.4 und 0.5 sind behoben, die Nachprüfung der letzten drei steht aus. Echte Menschen und echte Fotos kommen erst hinein, wenn sie bestanden ist, das Einloggen einmal mit einem echten iPhone und einem echten Android geklappt hat und eine Fachperson für Datenschutz draufgeschaut hat.

Er macht, was das Wiki nicht kann, mit einer Anmeldung für alles:

- **Einloggen** nur auf Einladung, mit Passkey (Gesicht, Finger oder PIN) oder mit einem Code per Mail. Kein Passwort, keine Cookies. Gilt vier Wochen, ohne «Eingeloggt bleiben» zwölf Stunden.
- **Zweiter Schritt:** Passkey oder Code-App, dazu zehn Notfallcodes. Wer ihn hat, kommt mit dem Mailcode allein nirgends mehr hinein. Für Admins ist er Pflicht.
- **Eine Anmeldung für alle TEIKEI Webseiten**, mit Rücksprung (OpenID Connect).
- **Mein Zugang** unter `/konto`: Geräte, Mailadresse, was zuletzt geschah, Daten herunterladen, Konto löschen.
- **Eigene Webseiten** aus der Werkstatt sichern und zeigen. Öffentlich wird eine Seite erst nach dem Ja einer Person mit der Rolle «admin», und zwar genau in der Fassung, die sie angeschaut hat. Die Seiten sind still: ohne Skripte und Formulare, unter einer eigenen Adresse.
- **Fotoalben** je Veranstaltung, nur für Angemeldete. Jede Person kann jedes Foto sofort sperren. Wer es hochgeladen hat, erfährt es ohne Namen.

## Einrichten

Frisches Ubuntu 24.04, eine Zeile, rund zwei Minuten:

    curl -fsSL https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/server/einrichten.sh | sudo bash

Ohne Angabe nimmt er eine kostenlose Adresse aus der Nummer des Servers. Mit eigenen Adressen: `… | sudo bash -s -- <adresse> <adresse für die Seiten der Menschen>`, am besten zwei verschiedene Domains.

Danach auf dem Server `sudo teikei-server` mit:

- `stand`, `mail` (Mailversand eintragen: Anmeldung am Postfach und Absender getrennt. Vorgesehen ist no-reply@teikei.org, eintragen erst, wenn dort eine Testmail ankommt)
- `einladen --admin` (gibt der ersten Person einen Link, der durchs Einloggen und den zweiten Schritt zur Ansicht für Admins führt), `code <mail>` (Anmeldecode, solange noch keine Mails hinausgehen)
- `webseite liste`, `webseite neu <kennung> <name> <rücksprung…>`, `webseite weg <kennung>` (wer diese Anmeldung benutzen darf, siehe unten)
- `zuruecksetzen <mail>` (nimmt den zweiten Schritt weg, für den Fall, dass der einzige Admin alles verloren hat)
- `loeschen <mail>` (wenn ein Mensch darum bittet und nicht selbst hineinkommt)
- `sichern`, `zurueckspielen` (zeigt die Stände), `zurueckspielen <stand>`
- `aktualisieren` (zeigt, ob es eine andere Fassung gibt, und ihre Kennung), `aktualisieren <kennung>`

**Neue Fassungen kommen nie von selbst.** Ein Mensch nennt die Kennung der geprüften Fassung, nur genau die wird installiert. So bestimmt niemand über den Server, nur weil er hier auf `main` schreiben darf. Vor dem Tausch laufen die Prüfungen eingesperrt, ohne Daten, Netz und Passwort. Startet die neue Fassung nicht, kommen die vorherige und ihre Datenbank zurück. Die Kennung rechnet jeder selbst nach:

    sha256sum kern.py zugang.py briefe.py anmelden.html verwaltung.html geologica.woff2 willkommen.webp test_kern.py test_zugang.py | sha256sum

Sicherheitsflicken von Ubuntu kommen weiter jede Nacht von selbst.

## Einloggen auf anderen TEIKEI Webseiten

Codes und Passkeys gibt man nur an einer Stelle ein, auf der Seite dieses Servers. Jede andere Webseite schickt dorthin und bekommt den Menschen zurück. Wer schon eingeloggt ist, merkt davon nichts.

1. Am Server eintragen, mit der genauen Adresse, zu der es zurückgeht. Nur diese Adressen gelten, ohne Platzhalter: `sudo teikei-server webseite neu kultur "TEIKEI Kultur" https://…/zurueck`
   - `--api`: darf im Namen des Menschen Seiten, Alben und Nachrichten benutzen, nie den Zugang selbst und nie Admin-Rechte
   - `--stark`: verlangt immer den zweiten Schritt, für Bereiche mit Personendaten
   - `--geheim`: für Programme mit eigenem Server (Wiki, Messenger), gibt einmal ein Geheimnis aus. `--ohne-pkce` nur, wenn das Programm PKCE nicht kann
2. In die Webseite `teikei-login.js` einbauen, die Anleitung steht oben in der Datei. Programme mit eingebautem OpenID Connect brauchen nur die Adresse des Servers, sie finden den Rest unter `/.well-known/openid-configuration`.

Im Ausweis (`id_token`) steht mit `acr` «2», wenn der zweite Schritt in den letzten zwölf Stunden dabei war, und mit `auth_time`, wann zuletzt bestätigt wurde. Vor Heiklem, etwa einem Bankkonto, schickt die Webseite mit `max_age=300` und `acr_values=2` nochmals her: Dann bestätigt der Mensch frisch.

## Wenn jemand nicht mehr hineinkommt

| Verloren | Weg |
|---|---|
| Handy mit dem Passkey | Notfallcode, danach neuen Passkey einrichten |
| Postfach | mit Passkey einloggen, unter «Mein Zugang» die Adresse ändern |
| Mailadresse, weil jemand sie geändert hat | Knopf in der Mail an die alte Adresse, sieben Tage lang: Sie gilt wieder, alle Geräte sind abgemeldet, der zweite Schritt bleibt. Die wegfallende Adresse bekommt auch eine Mail. Frühere Adressen behalten ihren eigenen Rückweg |
| Mailadresse, weil ein fremdes altes Postfach den Wechsel zurücknimmt | nochmals wechseln. Ist der zweite Schritt seit mindestens vierzehn Tagen vor dem Zurücknehmen unverändert, gilt der Wechsel danach endgültig |
| Handy und Notfallcodes | auf der Seite um Hilfe bitten. Ein Admin spricht persönlich mit dem Menschen und sagt Ja, danach vergeht ein Tag. Wer in der Zeit mit dem alten zweiten Schritt bestätigt, beim Einloggen oder unter «Mein Zugang», beendet die Anfrage |
| Alles, und es gibt keinen zweiten Admin | am Server: `zuruecksetzen`, danach `einladen --admin` und den Link beim Einloggen mit derselben Mailadresse benutzen |
| Postfach, kein Passkey | neue Einladung. Darum beim ersten Einloggen gleich den zweiten Schritt anbieten |

## Nachrichten

Fünfzehn Mails in `briefe.py`, jede Deutsch und Englisch, in der Sprache des Menschen. Alle führen ins Profil, in keiner steht ein Name oder Inhalt, antworten kann man nicht. Ansehen: `python3 briefe.py <ordner>`. Auch wer ohne Konto seine Adresse eingibt, bekommt eine Antwort ins Postfach, höchstens eine in der Woche; auf der Seite steht für alle dasselbe.

## Schnittstelle

Antworten sind JSON mit `ok`, bei einem Nein mit `fehler`. Angemeldet heisst: Kopfzeile `Authorization: Bearer <schluessel>`. Aus dem Browser dürfen nur das Wiki (`TEIKEI_HERKUNFT`) und die eingetragenen Webseiten zugreifen. Mit ★ gekennzeichnete Aufrufe nur die Seite des Servers selbst. `halb` heisst: Der zweite Schritt fehlt noch. `frisch` und `stark`: Der Mensch muss zuerst nochmals bestätigen (`/anmelden?brauch=frisch` oder `stark`).

| Aufruf | Was |
|---|---|
| `POST /api/code` `{mail, einladung?, sprache?}` ★ | schickt den Code. Antwortet immer gleich, damit niemand erfährt, wer ein Konto hat. Zwölf Ziffern, eine Stunde gültig |
| `POST /api/anmelden` `{mail, code, einladung?, name?, sprache?, kennzeichen?, bleiben?}` ★ | gibt `schluessel`, `bis` und `halb`. Beim ersten Mal mit Einladung und Name |
| `POST /api/schluessel/frage` · `/anmelden` ★ | mit Passkey, ohne Mailadresse |
| `POST /api/mail-zurueck` `{wort}` ★ | holt die alte Mailadresse zurück, mit dem Wort aus der Mail |
| `POST /api/bestaetigen` `{art, …}` ★ | zweiter Schritt: `schluessel`, `app`, `not` (Notfallcode), oder `code` aus der Mail, wenn das Konto keinen zweiten Schritt hat |
| `/api/zugang` ★ | `GET` Übersicht · `POST`, `PUT`, `DELETE …/app` · `POST …/schluessel`, `DELETE …/schluessel/<nr>` · `POST …/notcodes` · `POST …/hilfe` |
| `GET /api/geraete` · `DELETE /api/geraete/<nr>` ★ | wo ich eingeloggt bin, einzeln abmelden |
| `GET`, `PUT /api/ich` | Name, Sprache, `bild`, `ziel` (Profilseite), `faktoren`, `frisch`, `stark` (Zeit der letzten Bestätigung), `frisch_gilt`, `stark_gilt` |
| `DELETE /api/ich` · `GET /api/ich/daten` · `/verlauf` · `POST`, `PUT /api/ich/mail` ★ | Konto löschen, alles über mich, was geschah, Mailadresse ändern |
| `PUT /api/ich/zustimmungen` | fünf Schalter, alle am Anfang Nein: `vorschlaege`, `fotos`, `verbindungen`, `oeffentlich`, `mail` |
| `POST /api/abmelden` `{ueberall?}` | dieses oder alle Geräte, samt dem Zugang der Webseiten daraus |
| `POST /api/einladungen` | gibt einen Einladungscode, 30 Tage gültig. Mitglieder haben höchstens drei in 30 Tagen, offene und eingelöste zusammen (Vorschlag) |
| `GET /api/seiten` · `PUT`, `GET`, `DELETE /api/seiten/<name>` | eigene Seiten. Der Körper von `PUT` ist die HTML-Datei aus «Seite sichern», höchstens 30 MB. Mit Skript, Formular, Eingabefeld, Rahmen oder `on…` kommt `skript` zurück. Das JSON mit der id `stammdaten` merkt sich der Server und nimmt es aus der gezeigten Seite heraus |
| `POST /api/seiten/<name>/einreichen` · `/freigeben` `{fassung}` · `/zurueckgeben` `{fassung, satz?}` · `/zurueckziehen` | Weg zur Öffentlichkeit. Zurückgeben lässt stehen, was schon öffentlich ist |
| `GET /verwaltung` | Ansicht für Admins: eingereichte Seiten anschauen, freigeben oder zurückgeben, Menschen einladen, ausschliessen, Rechte geben |
| `GET /api/menschen` · `/hilfe` · `PUT /api/menschen/<id>` `{rolle}` · `POST /api/menschen/<id>/hilfe` `{ja}` ★ | nur Admins mit zweitem Schritt aus den letzten zwölf Stunden: `mitglied`, `admin` oder `aus`. «aus» heisst sofort abgemeldet, Seiten und Fotos unsichtbar, nichts gelöscht, umkehrbar |
| `GET /api/kosmos` · `GET /s/<name>` | offen für alle: Liste der freigegebenen Seiten (ohne Stammdaten) und die Seite selbst |
| `GET /api/alben` · `GET /api/alben/<event>` | Alben und Fotos. Schlüssel ist die Kennung der Vernetzungslandkarte |
| `POST /api/alben/<event>?ohne_kinder=ja` | Foto als Körper, höchstens 25 MB. Ohne die Bestätigung nimmt er nichts an. `gesperrt` heisst: Dieses Bild hat jemand gesperrt |
| `GET`, `DELETE /api/fotos/<id>` | Bild holen (mit Kopfzeile, darum im Browser als Blob zeigen), eigenes löschen |
| `PUT`, `DELETE /api/fotos/<id>/sperre` | sperren, zurücknehmen (nur die eigene Sperre; sichtbar wird es erst, wenn alle zurückgenommen sind) |
| `GET`, `POST /api/nachrichten` | lesen, als gelesen merken: `foto-gesperrt`, `seite-eingereicht`, `seite-oeffentlich`, `seite-zurueckgegeben`, `seite-zurueckgezogen`. In `text` steht der Satz des Admins, falls es einen gibt |
| `GET /stand` | läuft er, geht Mail hinaus (eigene Probe alle zehn Minuten), wie viel Platz ist frei, wie alt ist die letzte Sicherung |

## Schutz

- Gespeichert sind Name, Mailadresse, wer eingeladen hat, und was jemand selbst hochlädt. Keine Internetadressen, kein Protokoll darüber, was jemand anschaut. Gemerkt ist ein halbes Jahr lang, was am Zugang geschah: eingeloggt, zweiter Schritt geändert, bei welcher Webseite, und welcher Admin wann Namen und Mailadresse sah. Das sieht nur der Mensch selbst.
- Alles, was den Zugang ändert, braucht eine Bestätigung aus den letzten zehn Minuten, mit dem Stärksten, was das Konto hat. Jede Änderung und jedes neue Gerät meldet eine Mail.
- Falsche App-Codes: zehn in der Stunde, fünfzig im Monat, und nur, wer den Mailcode schon hatte. Raten gelingt so gerechnet in einem Jahr mit 0,2 Prozent. Ein Gerät, das das Konto schon kennt, zählt für sich. Notfallcodes haben 80 Bit und keine Grenze je Konto, nur zehn in der Minute je Anschluss: Wer von anderswo rät, sperrt den Menschen nicht aus. Ab dem sechsten Versuch am Tag kommt eine Mail.
- Admin wird niemand, der nur ein Postfach hat: Die Rolle gibt es nur für Konten mit zweitem Schritt, oder mit einer Einladung, wenn er in derselben Anmeldung eingerichtet wird. Nach einem Zurücksetzen ist sie weg, ein anderer Admin gibt sie neu.
- Ein Passkey gilt nur für die Adresse dieses Servers: Auf einer nachgemachten Seite geht er nicht. Wechselt der Server die Adresse, richten alle ihn neu ein. Darum zuerst die endgültige Adresse, dann die Menschen.
- Eine Webseite auf der Liste bekommt einen eigenen Zugang für zwölf Stunden. Kommt ein Einmal-Code zweimal, endet auch der erste Zugang.
- Anmeldungen, Einladungen, Notfallcodes und Codes liegen nur als Abdruck in der Datenbank. Ein Code steht bis zum Versand, höchstens eine Stunde, lesbar in der Post.
- Niemand kann andere aussperren: Es gibt keine Sperre nach falschen Codes (zwölf Ziffern, Raten lohnt sich nie), und wer für fremde Adressen Codes bestellt, verhindert keine Anmeldung.
- Langsame oder sehr viele Anfragen eines Anschlusses halten die anderen nicht auf: 20 gleichzeitig ohne Anmeldung, zehn Sekunden für kurze Anfragen, fünf Minuten für Dateien.
- Fotos zeichnet der Server neu. Ort, Zeit und Gerät fallen weg. Ein gesperrtes Foto nimmt er auch verkleinert oder neu gespeichert nicht mehr an, in keinem Album. Zugeschnitten oder stark verändert erkennt er es nicht. Er vergleicht Bilder, keine Gesichter.
- Seiten von Menschen können nichts ausführen und nichts hinaussenden, der Admin sieht sie vor der Freigabe wie am Rechner, wie am Handy und als Liste mit allem Text und allen Links, auch dem, was erst später erscheint. Täuschen kann eine Seite noch mit Text, Bild und gewöhnlichen Links: Darauf achtet der Mensch, der sie freigibt.
- Wer sein Konto löscht, nimmt Seiten und Fotos mit. Was jemand gesperrt hat, bleibt gesperrt. In den Sicherungen steht Gelöschtes noch 14 Tage, dann ist es weg.
- Beim Zurückspielen gelten Sperren, Löschungen, Rückzüge und Rechte aus neueren Ständen weiter. Ist der Server samt Platte verloren, fehlt, was seit der letzten Nacht dazukam, auch Sperren: dann zuerst die Menschen fragen, bevor Alben wieder offen sind.

## Was er noch nicht kann

- **Abmelden auf fremden Programmen:** «Überall abmelden» beendet jeden Zugang hier. Ein Programm, das sich den Menschen selbst merkt (Wiki, Messenger), tut das noch, bis seine eigene Anmeldung abläuft.
- **Echte Geräte:** Passkeys sind mit einem nachgestellten Gerät geprüft, nicht mit einem echten iPhone oder Android.
- **Anmeldungen in grosser Zahl:** dafür gibt es den eigenen Eingang, der noch auf seine unabhängige Prüfung wartet. Platz daneben ist da.
- **Agora:** braucht zuerst einen Zugang von der Entwicklung der Agora.
- **Sicherung ausser Haus:** Die Sicherung liegt auf demselben Server. Vor dem Betrieb die Sicherung beim Anbieter dazunehmen.

## Prüfen

`python3 -B test_kern.py` und `python3 -B test_zugang.py` (34 und 43 Prüfungen, zusammen rund zwanzig Sekunden, brauchen Pillow, cryptography und qrcode). Auf dem Übungsserver erprobt am 02.01.2027 mit 0.4: Einrichten über 0.3 und nochmals, erste Person samt zweitem Schritt, zweite Anmeldung nur noch mit beidem, Webseite eintragen, stille Seite, geänderte, fehlerhafte und nicht startende Fassung, Zurückspielen auf einen leeren Server samt zweitem Schritt, Zurücksetzen. Am 01.01.2027 mit 0.3: stille Seite aus der Werkstatt, Fassung ohne und mit falscher Kennung, ausspähende, fehlerhafte und nicht startende Fassung, Sichern, Zurückspielen auf denselben und auf einen leeren Server. Mail nur nachgestellt.

Einloggen, zweiter Schritt, verlorener Zugang und Rücksprung von einer anderen Webseite: `node pruefen_anmelden.js`. Die Ansicht für Admins: `node pruefen_verwaltung.js` (Handy, Rechner, hell, dunkel, ohne Netz).
Die Schrift `geologica.woff2` ist frei (SIL Open Font License 1.1), © The Geologica Project Authors.
