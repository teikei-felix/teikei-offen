# Koordinationsstandard – Light (Vorab-Fassung)

Fassung L0.3 vom 2026-12-08 · **Entwurf** · Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeicsx (KI-Assistenz Claude)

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

## 3. Nummernsystem – es gibt eines
Der TEIKEI Koordinationsstandard hat ein gemeinsames Nummernsystem: für Teilnehmende, Erzeuger, Artikel und Belege. Es sorgt dafür, dass ein Produkt vom Feld bis zum Abnehmer rückverfolgbar bleibt und dass Daten verschiedener Höfe und Programme zusammenpassen. Der Aufbau der Nummern steht bewusst nicht auf dieser Seite.

- **Wer produktive Software baut** (Datenbank, Warenwirtschaft, Bestellsystem, Schnittstelle), verwendet dieses Nummernsystem von Anfang an. Aufbau und eigene Nummern bekommst du auf Anfrage: im Lernbrief unter «teikei» schreiben «Nummernsystem anfragen» oder deine Begleitperson ansprechen.
- **Bis dahin:** In jedem Datensatz ein Feld `kennung` vorsehen (Text, eindeutig, ändert sich nie, wird nie für etwas anderes wiederverwendet) und ein Feld `kennung_teikei` leer lassen. So lassen sich die richtigen Nummern später ohne Umbau eintragen.
- Keine eigenen Nummernkreise erfinden, die wie ein Standard aussehen; vorläufige Kennungen als «vorläufig» kennzeichnen.
- Jedes Angebot nennt seine **Ebene**: superlokal · lokal · regional · national · europaregional · international.

## 4. Betrieb – vorläufige Felder (Vorstufe zum Produzenten-Stammdatensatz)
`kennung`, `kennung_teikei` (leer, bis vergeben), `name`, `art` (hof · werkstatt), `ebene` (Pflicht, mehrere möglich), `land`, `region`, `standort`, `liefergebiet`, `sprachen`, `erzeugnisse`, `arbeitsweise`, `nachweise` (Zertifikate), `verfuegbarkeit`, `webseite`, `einverstaendnis`, plus die Herkunftsfelder aus Abschnitt 2. Datei: `stammdaten.json`. Nur ausfüllen, was stimmt; leer lassen statt schätzen. Adressen, Mengen, Kosten und Preise gehören nicht in diese Datei.

## 5. Chapter 100
Ein Beitrag für Chapter 100 braucht: `titel`, `text` (in eigenen Worten), `thema`, `quelle`, `erfasst_am`, `freigabe: chapter100`. Die Kapitelnummer vergibt die Redaktion.

## 6. Gestaltung
Schrift: Oswald (Titel), Nunito (Text). Ruhig, viel Weissraum, ein hervorgehobener Handlungsknopf je Seite. Farben (Stand Vorschlag): Schwarz `#000000`, Weiss `#FFFFFF`, Hellgrau `#E3E1DD`, Petrol `#002C3B` (Aktives), Mint `#C2F3C5` (Fragen), Limette `#EDFF6C` nur für den einen Handlungsknopf, Schrift darauf schwarz. Drucke und PDFs immer hell.

---
Koordinationsstandard Light · Entwurf L0.3 · 2026-12-08
