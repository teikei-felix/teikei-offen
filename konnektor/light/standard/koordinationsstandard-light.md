# Koordinationsstandard – Light (Vorab-Fassung)

Fassung L0.2 vom 2026-12-08 · **Entwurf** · Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeicsx (KI-Assistenz Claude)

**Was das ist:** Die wenigen Formatregeln, die heute schon gelten, damit Dokumente, Seiten, Daten und Code später zusammenpassen. Der Gedanke dahinter: Genormt werden nur die Übergänge – wie bei einer Schraube M10 –, nicht, wie ein Hof oder eine Region innen arbeitet.
**Was das nicht ist:** der vollständige TEIKEI Koordinationsstandard und der Produzenten-Stammdatensatz. Deren Felder folgen in einer nächsten Fassung. Bis dahin gilt: Wer produktive Software für mehrere Höfe baut, fragt vorher nach (Lernbrief, Punkt «teikei»).

## 1. Allgemeine Formate
- Zeichensatz UTF-8. Datum `JJJJ-MM-TT`, Zeit `HH:MM` mit Zeitzone (ISO 8601).
- Mengen immer mit Einheit in eigenem Feld: `menge` (Zahl, Punkt als Dezimalzeichen) und `einheit` (`kg`, `g`, `l`, `ml`, `stueck`, `kiste`, `palette`).
- Geldbeträge: `betrag` (Zahl) und `waehrung` (`EUR`, `CHF`); nie in Lernbriefen.
- Land ausgeschrieben (`Deutschland`, `Schweiz`); Sprache als Kürzel (`de`, `en`). Ein Länderkürzel legt erst der volle Standard fest.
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

## 3. Kennungen (vorläufig)
- **Erzeugerkennung:** vier Buchstaben für den Ort und eine Zahl, `ABCD1`. Sie wird mit TEIKEI abgestimmt und bleibt dann für immer gleich; bis dahin als «vorläufig» kennzeichnen.
- **Eigene Nummer:** Erzeugerkennung, Bindestrich, eigene Bezeichnung, zum Beispiel `ABCD1-HONIG-GROSS`. Nur Buchstaben, Ziffern und Bindestrich, kurz halten. Eine Nummer wird nie für etwas anderes wiederverwendet.
- **Artikel:** eine Sorte in einer Qualität in einem Gebinde.
- **Ebene** jedes Angebots angeben: superlokal · lokal · regional · national · europaregional · international (massgebend ist der Weg zum Abnehmer).

## 4. Betrieb – vorläufige Felder (Vorstufe zum Produzenten-Stammdatensatz)
`kennung`, `name`, `art` (hof · werkstatt), `ebene` (Pflicht, mehrere möglich), `land`, `region`, `standort`, `liefergebiet`, `sprachen`, `erzeugnisse`, `arbeitsweise`, `nachweise` (Zertifikate), `verfuegbarkeit`, `webseite`, `einverstaendnis`, plus die Herkunftsfelder aus Abschnitt 2. Datei: `stammdaten.json`. Nur ausfüllen, was stimmt; leer lassen statt schätzen. Adressen, Mengen, Kosten und Preise gehören nicht in diese Datei.

## 5. Chapter 100
Ein Beitrag für Chapter 100 braucht: `titel`, `text` (in eigenen Worten), `thema`, `quelle`, `erfasst_am`, `freigabe: chapter100`. Die Kapitelnummer vergibt die Redaktion.

## 6. Gestaltung
Schrift: Oswald (Titel), Nunito (Text). Ruhig, viel Weissraum, ein hervorgehobener Handlungsknopf je Seite. Farben (Stand Vorschlag): Schwarz `#000000`, Weiss `#FFFFFF`, Hellgrau `#E3E1DD`, Petrol `#002C3B` (Aktives), Mint `#C2F3C5` (Fragen), Limette `#EDFF6C` nur für den einen Handlungsknopf, Schrift darauf schwarz. Drucke und PDFs immer hell.

---
Koordinationsstandard Light · Entwurf L0.2 · 2026-12-08
