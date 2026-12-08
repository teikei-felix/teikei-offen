# Koordinationsstandard – Light (Vorab-Fassung)

Fassung L0.1 vom 2026-12-08 · **Entwurf** · Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeicsx (KI-Assistenz Claude)

**Was das ist:** Die wenigen Formatregeln, die heute schon gelten, damit Dokumente, Seiten, Daten und Code später zusammenpassen. Der Gedanke dahinter: Genormt werden nur die Übergänge – wie bei einer Schraube M10 –, nicht, wie ein Hof oder eine Region innen arbeitet.
**Was das nicht ist:** der vollständige TEIKEI Koordinationsstandard und der Produzenten-Stammdatensatz. Deren Felder folgen in einer nächsten Fassung. Bis dahin gilt: Wer produktive Software für mehrere Höfe baut, fragt vorher nach (Lernbrief, Punkt «teikei»).

## 1. Allgemeine Formate
- Zeichensatz UTF-8. Datum `JJJJ-MM-TT`, Zeit `HH:MM` mit Zeitzone (ISO 8601).
- Mengen immer mit Einheit in eigenem Feld: `menge` (Zahl, Punkt als Dezimalzeichen) und `einheit` (`kg`, `g`, `l`, `ml`, `stueck`, `kiste`, `palette`).
- Geldbeträge: `betrag` (Zahl) und `waehrung` (`EUR`, `CHF`); nie in Lernbriefen.
- Länder und Sprachen als Kürzel (`DE`, `CH`; `de`, `en`).
- Feldnamen klein, ohne Umlaute, mit Unterstrich: `erfasst_am`, `mindest_bestand`.
- Offene Formate: Markdown, CSV (Trennzeichen `;`, Kopfzeile), JSON.

## 2. Herkunft – in jedem Datensatz und jedem Dokument
| Feld | Bedeutung |
|---|---|
| `quelle` | wer es weiss oder erzeugt hat (Betrieb, Person nur mit Einverständnis) |
| `erfasst_am` | Datum |
| `fassung` | A1, A2 … Entwurf; R1.0 … freigegeben |
| `freigabe` | `privat` · `teikei` · `chapter100` |
| `erstellt_ueber` | Werkzeug, zum Beispiel «Claude (KI-Assistenz)» |

Bearbeitung und Quelle bleiben unterscheidbar: Was die KI zusammengefasst hat, ist als solches gekennzeichnet.

## 3. Kennungen
Jeder Datensatz hat eine `kennung`, die sich nie ändert: Kürzel des Betriebs, Art, laufende Nummer, zum Beispiel `HOFX-PRODUKT-0012`. Das Kürzel des Betriebs wird später mit TEIKEI abgestimmt; bis dahin ein eigenes, das gleich bleibt.

## 4. Betrieb – vorläufige Felder (Vorstufe zum Produzenten-Stammdatensatz)
`kennung`, `name`, `rechtsform`, `ort`, `land`, `region`, `betriebsart`, `zertifizierung` (Liste), `flaeche_ha`, `produkte` (Liste von Kennungen), `ansprechrolle`, plus die Herkunftsfelder aus Abschnitt 2. Datei: `stammdaten.json`. Nur ausfüllen, was stimmt; leer lassen statt schätzen.

## 5. Chapter 100
Ein Beitrag für Chapter 100 braucht: `titel`, `text` (in eigenen Worten), `thema`, `quelle`, `erfasst_am`, `freigabe: chapter100`. Die Kapitelnummer vergibt die Redaktion.

## 6. Gestaltung
Schrift: Oswald (Titel), Nunito (Text). Ruhig, viel Weissraum, ein hervorgehobener Handlungsknopf je Seite. Die Farbwerte des TEIKEI Erscheinungsbilds folgen in der nächsten Fassung; bis dahin Schwarz auf Weiss mit einer ruhigen Akzentfarbe.

---
Koordinationsstandard Light · Entwurf L0.1 · 2026-12-08
