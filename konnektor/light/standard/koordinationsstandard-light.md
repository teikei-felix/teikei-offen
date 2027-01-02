# Koordinationsstandard – Light (Vorab-Fassung)

Fassung L0.8 vom 2027-01-02 · **Entwurf** · Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeicsx (KI-Assistenz Claude); L0.6: Konto teikeibrain; L0.7 und L0.8: Konto teikeibrain2 · English: [coordination-standard-light-en.md](coordination-standard-light-en.md)

**Was das ist:** Die wenigen Formatregeln, die heute schon gelten, damit Dokumente, Seiten, Daten und Code später zusammenpassen. Der Gedanke dahinter: Genormt werden nur die Übergänge – wie bei einer Schraube M10 –, nicht, wie ein Hof oder eine Region innen arbeitet.
**Was das nicht ist:** der vollständige TEIKEI Koordinationsstandard. Produzenten-Stammdatensatz und Koordinations-Stammdatensatz liegen seit 14.12.2026 daneben (produzentenstammdatensatz.md, koordinationsstammdatensatz.md); ihre Feldnamen sind die Spalten jeder Datenbank; beide sind noch Entwurf. Wer produktive Software für mehrere Höfe baut, fragt vorher nach (Lernbrief, Punkt «teikei»).

## 1. Allgemeine Formate
- Zeichensatz UTF-8. Datum `JJJJ-MM-TT`, Zeit `HH:MM` mit Zeitzone (ISO 8601).
- Mengen immer mit Einheit in eigenem Feld: `menge` (Zahl, Punkt als Dezimalzeichen) und `einheit` (`kg`, `g`, `l`, `ml`, `stueck`, `kiste`, `palette`).
- Geldbeträge: `betrag` (Zahl) und `waehrung` (`EUR`, `CHF`); nie in Lernbriefen.
- Brücken zu fremden Normen, als Felder: `land` nach ISO 3166-1 (`DE`, `CH`, `GR`), `sprache` nach ISO 639-1 (`de`, `en`), `waehrung` nach ISO 4217. Fremde Normen dienen der Übersetzung nach aussen, nicht als Massstab nach innen.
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

## 3. Namensbuch und Nummernsystem – es gibt sie, und sie gelten schon

Zum Offenen Koordinationsstandard gehört das **Namensbuch**: Benennung und Nummerung für kooperative Ernährungsnetzwerke in Europa. Dazu gehören die **Nummernsysteme**, mit denen die Vernetzung über Länder hinweg arbeitet – für Systemteilnehmer, Höfe und Erzeuger, Artikel, Lose und Belege. Sie sind für ganz Europa ausgelegt, in jeder Sprache. Beides ist noch Entwurf und nicht offen veröffentlicht. Der Aufbau der Nummern steht bewusst nicht auf dieser Seite; eine Nummer bekommst du einzeln, auf Anfrage.

### 3.1 Der Rahmen – sieben Sätze zu Kennungen an der Naht
Wo zwei Betriebe, Lager oder Programme sich etwas übergeben, gilt für jede Kennung:
1. **Eindeutig** – eine Kennung meint genau ein Ding.
2. **Durchgehend** – sie bleibt an jeder Station dieselbe.
3. **Für immer** – was vergeben ist, bleibt; nie für etwas anderes wiederverwenden.
4. **Eigenes bleibt eigen** – deine eigenen Nummern behältst du; sie stehen neben der gemeinsamen. Beispiel: Der Hof schreibt «Kiste 7 vom 4. Juli», das Lager «L-0815» – auf dem Lieferschein stehen beide.
5. **Wer vergibt, führt die Liste.**
6. **Keine Personen** – Kennungen enthalten keine Namen von Menschen.
7. **Das Format ist frei** – an der Naht zählt, dass die Kennung hält, nicht wie sie aussieht.

### 3.2 So wendest du es heute an
- **In jedem Datensatz:** `kennung` (deine eigene; nur A–Z, 0–9 und Bindestrich), `kennung_teikei` (leer, bis vergeben) und `alias` (Liste fremder Nummern mit ihrem System, zum Beispiel GTIN). Fremde und bestehende Nummern werden nie ersetzt, nur daneben gestellt.
- **Eine Nummer nur, wo sie gebraucht wird:** wenn etwas darauf verweist, wenn es viele gleiche gibt, wenn Gesetz oder Nachweis sie verlangen, wenn sie Umzüge überleben muss oder eine Maschine zuordnen soll. Sonst reichen Datum und Thema.
- **Namen von Dateien und Ordnern:** vom Grossen zum Kleinen – `JJJJ-MM-TT – Thema – Art – Herkunft – Kennung`. Das Datum meint die Entstehung. Die Kennung steht am Ende, nur wenn es eine gibt.
- **Name vor Nummer:** Wo ein Mensch liest, steht zuerst der Name, dann die Nummer. Verweise hängen an der Nummer.
- **Nichts überschreiben, nichts löschen:** neue Fassung = neue Datei; das Alte geht in einen Ordner `_verlauf`.
- **Ein Ding, ein Ort:** Jede Sache hat genau einen Ordner.
- **Rollen statt Personen** in Regeln, Registern und Seiten. «Systemteilnehmer», nie «Kunde».
- **«Entwurf» im Namen** bei allem zu Preisen, Geld, Recht und Verträgen, bis ein Mensch es abnimmt.
- **Ebene** jedes Angebots: super-lokal · lokal · regional · national · europa-regional · international.

### 3.3 Für produktive Software
Wer eine Datenbank, eine Warenwirtschaft, ein Bestellsystem oder eine Schnittstelle baut, verwendet die Nummernsysteme von Anfang an: im Lernbrief unter «teikei» schreiben «Nummernsystem anfragen» oder die Begleitperson ansprechen. Bis dahin keine eigenen Nummernkreise erfinden, die wie ein Standard aussehen; vorläufige Kennungen als «vorläufig» kennzeichnen. Prüfstein: Bricht ein Ausbauschritt eine bestehende Nummer, ist er falsch.

## 4. Betrieb – vorläufige Felder (Vorstufe zum Produzenten-Stammdatensatz)
`kennung`, `kennung_teikei` (leer, bis vergeben), `alias`, `name`, `art` (hof · werkstatt), `ebene` (Pflicht, mehrere möglich), `land`, `region`, `standort`, `liefergebiet`, `sprachen`, `erzeugnisse`, `arbeitsweise`, `nachweise` (Zertifikate), `verfuegbarkeit`, `webseite`, `einverstaendnis`, plus die Herkunftsfelder aus Abschnitt 2. Datei: `stammdaten.json`. Nur ausfüllen, was stimmt; leer lassen statt schätzen. Adressen, Mengen, Kosten und Preise gehören nicht in diese Datei.

## 5. Chapter 100
Ein Beitrag für Chapter 100 braucht: `titel`, `text` (in eigenen Worten), `thema`, `quelle`, `erfasst_am`, `freigabe: chapter100`. Die Kapitelnummer vergibt die Redaktion.

## 6. Gestaltung
Schrift: Oswald (Titel), Nunito (Text). Ruhig, viel Weissraum, ein hervorgehobener Handlungsknopf je Seite. Farben (Stand Vorschlag): Schwarz `#000000`, Weiss `#FFFFFF`, Hellgrau `#E3E1DD`, Petrol `#002C3B` (Aktives), Mint `#C2F3C5` (Fragen), Limette `#EDFF6C` nur für den einen Handlungsknopf, Schrift darauf schwarz. Drucke und PDFs immer hell.

## 7. Fassungen und Änderungspfad
Angenommen am 14.12.2026. Ändern sich Vorlagen, Regeln oder Stammdatensätze, sollen alle davon erfahren: Menschen in ihren Notizen, KIs in ihren Unterlagen und eigene Systeme, die dezentral laufen.
1. **Eine Quelle:** Jede Fassung und ihre Änderungsliste liegen hier in teikei-offen und lassen sich per `git pull` überallhin spiegeln, auch ohne ständige Verbindung.
2. **Jede Vorlage nennt ihre Fassung:** Eine KI vergleicht die Fassung mit der Quelle und ergänzt Neues mit der Zeile «⤓ Neue Vorlage». Bestehender Inhalt bleibt unverändert.
3. **Nur ergänzend:** Neue Fassungen fügen hinzu, sie nehmen nichts weg. Muss doch etwas wegfallen, wird es mit Frist angekündigt.
4. **Frist:** Eine alte Fassung bleibt zwölf Monate gültig.
5. **Meldung:** Wichtige Änderungen gehen als Nachricht an alle, die mit dem Standard arbeiten.
6. **Fassungsliste für Maschinen:** Die Datei [fassungen.json](../fassungen.json) nennt zu jeder Datei der Light-Fassung Fassung, Datum und Prüfsumme. Eine KI mit Internetzugang liest sie und sagt, was bei dir älter ist; ohne Internetzugang vergleichst du die Fassung im Kopf deiner Datei mit der Liste.

## 8. Mit KI sparsam rechnen
Eine KI liest bei jeder Nachricht das ganze bisherige Gespräch mit. Je länger es offen bleibt, desto mehr kostet jede weitere Antwort, an Geld und an Strom. Darum gilt für alle, die nach diesem Standard mit KI arbeiten:
1. **Fertig heisst geschlossen.** Ist das Ziel geprüft erreicht, sichert die KI den Stand und schliesst das Gespräch selbst. Das ist nicht die Aufgabe des Menschen.
2. **Lang heisst Etappe.** Hört die Arbeit nie ganz auf, schreibt die KI nach jeder Etappe den Stand in eine kurze Datei: Ziel, was steht, was offen ist, Entscheide, Links. Ein frisches Gespräch macht dort weiter.
3. **Offen bleibt nur, was wartet:** auf einen Entscheid, eine Prüfung, eine Antwort oder einen Termin.
4. **Wiederkehrendes läuft in einem frischen, kleinen Gespräch** und nur so oft, wie es Neues gibt.
5. **Zuerst Vorhandenes lesen, dann rechnen.** Gespart wird am Mitlesen, nie an der Prüfung.

## 9. Gute Zusammenarbeit
So arbeiten Mensch und KI ohne Suchen und Nachfragen zusammen:
1. **Bild zum Hochladen, Name dabei.** Zeigt die KI ein Bild, ein Icon oder eine Datei, die ein Mensch irgendwo hochladen soll, steht der genaue Dateiname samt Endung allein in einem Codeblock daneben. So lässt er sich kopieren und suchen.
2. **Zuerst ablegen, dann bitten.** Bevor die KI um das Hochladen bittet, prüft sie, dass die Datei unter genau diesem Namen dort liegt, wo der Mensch sie sucht.

---
Koordinationsstandard Light · Entwurf L0.8 · 2027-01-02 · L0.8: Abschnitt 9 «Gute Zusammenarbeit» · L0.7: Abschnitt 8 «Mit KI sparsam rechnen» · L0.6: Kopf und Fusszeile nennen dieselbe Fassung, Satz zu den Stammdatensätzen berichtigt, Abschnitt 7 Punkt 6 (Fassungsliste), englische Fassung daneben · L0.5 (2026-12-14): Abschnitt 7
