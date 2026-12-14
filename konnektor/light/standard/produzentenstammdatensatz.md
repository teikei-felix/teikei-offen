# Produzentenstammdatensatz

- **Kennung:** KS-003 · **Fassung:** R0.2 Entwurf, öffentlich seit 14.12.2026 (Auftrag der Produktverantwortung Agora)
- **Zweck:** Gleiche Felder für alle anbietenden Stationen auf allen sechs Ebenen – vom Garten bis zum Ursprungsverbund.
- **Grundsatz:** Prozesse und Beziehungen sowie alle Waren-, Geld- und Informationsflüsse (Transaktionen) laufen nach einheitlichen Stammdaten – dem Produzentenstammdatensatz und dem Koordinationsstammdatensatz. Massgebend sind die Stammdaten auf der Agora und in der TEIKEI Intelligence; jede andere Datenbank übernimmt deren Spalten.
- **Regel:** Wer eine Datenbank zu Produzenten oder Abläufen baut, nutzt genau diese Feldnamen als Spalten. Fehlt ein Feld, leer lassen, nicht erfinden; neue Felder als Vorschlag (Lernbrief, Punkt «teikei»).
- **Quelle:** TEIKEI Intelligence, offener Koordinationsstandard. Schutz und Gegenseitigkeit: Name und Weiterentwicklung bleiben beim TEIKEI Netzwerk.

---


## Kurz gesagt

Der Produzentenstammdatensatz ist das Blatt, auf dem eine anbietende Station sagt, wer sie ist, was sie erzeugt oder leistet, wann und wie viel, unter welchen Bedingungen und mit welchen Grundkosten. Er hat einen **Kern**, der auf allen sechs Ebenen gleich ist, und einen **Zusatz je Ebene**.

Weil alle denselben Kern führen, kann jede Station jede andere lesen – der Garten in der Nachbarschaft ebenso wie der Ursprungsverbund auf einem anderen Kontinent.

---

## Aufbau

| Teil | Was | Für wen |
|---|---|---|
| **Kern** | zehn Feldgruppen A bis J | alle Ebenen gleich |
| **Zusatz je Ebene** | zusätzliche Felder, die nur diese Ebene braucht | je Ebene |
| **Offene Kapitel** | was eine Station oder Region frei ergänzt | freiwillig |

**Pflichtstufen:** *Pflicht* (ohne das Feld keine Beziehung) · *empfohlen* · *frei*.
**Sichtbarkeit:** *offen* (für alle im Netzwerk) · *Beziehung* (erst nach beidseitig bestätigter Beziehung) · *intern* (nur die Station selbst und, wo nötig, die prüfende Stelle).

Die Station pflegt ihre Angaben selbst und behält die Hoheit darüber. Eingaben sind mehrsprachig möglich. Personendaten stehen nie im offenen Teil; statt Namen steht die verantwortliche Rolle.

---

## Der Kern: zehn Feldgruppen

### A – Wer

| Feld | Schlüssel | Stufe | Sichtbar |
|---|---|---|---|
| Kennung der Station | `kennung` | Pflicht | offen |
| Name | `name` | Pflicht | offen |
| Art der Station (Garten, Hof, Hofverbund, Bündelung, Verteillager, Sammellager, Ursprungsverbund) | `art` | Pflicht | offen |
| Ebene | `ebene` | Pflicht | offen |
| Land und Region | `land`, `region` | Pflicht | offen |
| Sprachen | `sprachen` | Pflicht | offen |
| Trägerform (zum Beispiel Familienbetrieb, Genossenschaft, Verein) | `traegerform` | empfohlen | offen |
| Verantwortliche Rolle und Vertretung | `verantwortung` | Pflicht | Beziehung |

### B – Wo

| Feld | Schlüssel | Stufe | Sichtbar |
|---|---|---|---|
| Standort der Station | `standort` | Pflicht | offen (Ort), Beziehung (Adresse) |
| Lage der Felder und der Verarbeitung | `flaechen` | empfohlen | Beziehung |
| Gebiet, in das geliefert werden kann | `liefergebiet` | Pflicht | offen |
| Übergabeorte | `uebergabeorte` | Pflicht | Beziehung |

### C – Was

| Feld | Schlüssel | Stufe | Sichtbar |
|---|---|---|---|
| Erzeugnisse oder Leistungen | `erzeugnisse` | Pflicht | offen |
| Sorte, Verarbeitungsgrad | `sorte` | empfohlen | offen |
| Einheit und Gebinde | `einheit` | Pflicht | offen |
| Anbau- und Arbeitsweise in eigenen Worten | `arbeitsweise` | Pflicht | offen |
| Nachweise (Zertifikat, gemeinschaftliche Prüfung) | `nachweise` | empfohlen | offen |

### D – Wann und wie viel

| Feld | Schlüssel | Stufe | Sichtbar |
|---|---|---|---|
| Erntezeitraum oder Verfügbarkeit je Monat | `verfuegbarkeit` | Pflicht | offen |
| Planbare Menge für zwölf Monate | `jahresmenge` | Pflicht | Beziehung |
| Schätzung vorsichtig, erwartet, günstig | `schaetzung` | empfohlen | Beziehung |
| Davon für feste Zusagen und für Ausgleich | `aufteilung` | empfohlen | Beziehung |
| Noch freie Menge | `frei` | Pflicht | offen (ja oder nein), Beziehung (Menge) |

### E – Unter welchen Bedingungen

| Feld | Schlüssel | Stufe | Sichtbar |
|---|---|---|---|
| Kleinste und grösste Menge je Lieferung | `mengenrahmen` | Pflicht | Beziehung |
| Lagerfähigkeit, Kühlung | `lagerung` | Pflicht | offen |
| Verpackung und Rücknahme | `verpackung` | empfohlen | Beziehung |
| Vorlauf zwischen Meldung und Übergabe | `vorlauf` | Pflicht | Beziehung |
| Besonderheiten bei Ernte, Verarbeitung, Lieferung | `besonderheiten` | frei | offen |

### F – Grundkosten

| Feld | Schlüssel | Stufe | Sichtbar |
|---|---|---|---|
| Grundkosten für zwölf Monate, gesamt | `grundkosten_jahr` | Pflicht | Beziehung |
| Kostenpositionen | `grundkosten_positionen` | Pflicht | Beziehung |
| Mengenkosten je Einheit | `mengenkosten` | Pflicht | Beziehung |
| Deckungsjahr (erster und letzter Monat) | `deckungsjahr` | Pflicht | offen |
| Deckungsstand | `deckungsstand` | Pflicht | Beziehung |
| Gewünschte Form der Deckung (Ernteanteil, Grundkostenanteil, beides) | `deckungsform` | Pflicht | offen |

### G – Beziehungen und Zusagen

| Feld | Schlüssel | Stufe | Sichtbar |
|---|---|---|---|
| Bestätigte Beziehungen (Kennungen der Gegenüber) | `beziehungen` | Pflicht | Beziehung |
| Laufende Zusagen mit Zeitraum | `zusagen` | Pflicht | Beziehung |
| Offen für neue Beziehungen | `offen_fuer` | Pflicht | offen |

### H – Vertrauen

| Feld | Schlüssel | Stufe | Sichtbar |
|---|---|---|---|
| Selbstauskunft mit Datum | `selbstauskunft` | Pflicht | offen |
| Gegenseitige Prüfung durch andere Stationen | `gegenpruefung` | empfohlen | offen |
| Prüfung der vier TEIKEI-Grundsätze | `grundsaetze` | Pflicht | offen |

### I – Stand

| Feld | Schlüssel | Stufe | Sichtbar |
|---|---|---|---|
| Letzte Aktualisierung | `stand` | Pflicht | offen |
| Gültig für das Deckungsjahr | `gilt_fuer` | Pflicht | offen |

### J – Offene Kapitel

Geschichte der Station, Bilder, Menschen, eigenes Erscheinungsbild, eigene Felder der Region. Alles frei; nichts davon ist Voraussetzung für eine Beziehung.

---

## Zusatz je Ebene

### Super-lokal – der Garten vor der eigenen Küche

| | |
|---|---|
| **Wer füllt aus** | Haushalt oder Gemeinschaft mit eigenem Garten |
| **Vom Kern genügt** | A, B (nur Ort), C, D (grob: was, wann, ungefähr wie viel), G, I |
| **Zusatzfelder** | Überschuss zum Teilen oder Tauschen · Abholung oder Bringen · Gegenleistung (Tausch, Mithilfe, Beitrag) |
| **Grundkosten** | frei; wer sie angeben will, nennt Saatgut, Wasser, Werkzeug |
| **Typisches Gegenüber** | Nachbarschaft, eigene Gemeinschaft |

### Lokal – der einzelne Hof

| | |
|---|---|
| **Wer füllt aus** | der Hof |
| **Vom Kern genügt** | alles, A bis I |
| **Zusatzfelder** | Felder und Kulturen (Fläche, Sorte, Alter und Zustand der Bestände) · Ertrag je Fläche im Durchschnitt und erwartet · Anzahl möglicher und geplanter Ernteanteile, Menge je Anteil · Arbeitsspitzen im Jahr · Möglichkeiten zur Mithilfe |
| **Grundkosten** | Feldpflege, Schnitt, Bodenaufbau, Wasser, Maschinen, feste Arbeit, Pacht, Versicherung, Rücklagen, Hofentwicklung |
| **Typisches Gegenüber** | Gemeinschaften, Läden, Küchen, Verarbeitung, regionale Bündelung, Sammellager |

### Regional – Hofverbund und regionale Bündelung

| | |
|---|---|
| **Wer füllt aus** | die Bündelung oder der Hofverbund |
| **Vom Kern genügt** | alles, A bis I |
| **Zusatzfelder** | angeschlossene Höfe (Kennungen) · gebündeltes Sortiment je Monat · Lager und Kühlfläche · Kommissionierung (was, wie oft) · Touren und Liefertage · angeschlossene Verarbeitung (Mühle, Bäckerei, Metzgerei, Käserei) · Abnehmende nach Art (Gemeinschaft, Laden, Küche, Grosshandel) |
| **Grundkosten** | Lager, Kühlung, Fahrzeuge, Kommissionierung, Koordination, Abrechnung |
| **Typisches Gegenüber** | Höfe der Region, Gemeinschaften, Läden, Grossküchen, andere Bündelungen, Verteillager |

### National – Länderstruktur mit zentralem Verteillager

| | |
|---|---|
| **Wer füllt aus** | die Länderstruktur |
| **Vom Kern genügt** | alles, A bis I |
| **Zusatzfelder** | Verteillager (Ort, Fläche, Umschlag je Monat) · Netz der Abholorte und Bündelungen im Land · Liefermonate und Bestellstichtage · Sprache, Währung, Steuer- und Kennzeichnungsregeln des Landes · verantwortliche Rolle für das Land |
| **Grundkosten** | Lager, Umschlag, Verteilung im Land, Länderkoordination, Begleitung der Gemeinschaften |
| **Typisches Gegenüber** | Sammellager anderer Länder, Bündelungen und Gemeinschaften im Land |

### Europa-regional – Sammellager im Ursprungsland

| | |
|---|---|
| **Wer füllt aus** | das Sammellager gemeinsam mit seinen Höfen |
| **Vom Kern genügt** | alles, A bis I |
| **Zusatzfelder** | angeschlossene Höfe (Kennungen) mit Mengen je Hof · Sammel- und Packkapazität je Woche · Erntefenster je Erzeugnis · feste Routen zu Verteillagern (Dauer, Takt, Mindestmenge) · Begleitpapiere · Ersatz bei Ernteausfall (welcher Hof springt ein) |
| **Grundkosten** | Halle, Packlinie, Kühlung, Koordination der Höfe, fest zugesagte Ferntransporte |
| **Typisches Gegenüber** | Verteillager und Bündelungen in anderen Ländern |

### International – Ursprungsverbund ausserhalb Europas

| | |
|---|---|
| **Wer füllt aus** | der Ursprungsverbund (zum Beispiel eine Kooperative) mit seiner Partnerstation in Europa |
| **Vom Kern genügt** | alles, A bis I |
| **Zusatzfelder** | Ursprungsland und Verbund der Erzeugenden · Erntejahr des Ursprungs · Einfuhr (Hafen, Zoll, Papiere) · Vorlauf der Seefracht · Währung und Absicherung · Nachweis der Sorgfalt in der Lieferkette · Partnerstation in Europa (Kennung) |
| **Grundkosten** | Verbund vor Ort, Aufbereitung, Lager im Ursprung, Seefracht und Einfuhr als feste Zusage |
| **Typisches Gegenüber** | Länderstrukturen und Sammellager in Europa |

---

## Die Bedarfsseite

Zum Stammdatensatz der anbietenden Station gehört das Gegenstück der abnehmenden: Gemeinschaft, Laden, Küche oder Lager melden, **was** sie in **welchen Monaten** in **welcher Menge** brauchen, wo übergeben wird und welchen Grundkostenanteil sie zusagen. Die Bedarfsmeldung nutzt dieselben Feldgruppen A, B, D, E und G – nur aus der Sicht des Bedarfs. Aus Angebot und Bedarf entsteht die Zusage.

---

## Was heute schon da ist und was neu ist

- **Schon beschrieben:** die Idee des Produzentendatenstamms im öffentlichen Wiki, die Felder des Hofmoduls zur Grundkostendeckung, das Objekt «Hof» im Vertrag zur Schnittstelle der Agora.
- **Neu in diesem Entwurf:** ein Feldkatalog mit Pflichtstufe und Sichtbarkeit, derselbe Kern für alle Ebenen, der Zusatz je Ebene, die Ebene «international» und die Bedarfsseite als Gegenstück.
- **Noch offen:** das technische Format für den Austausch, die Felder der Charge, die Rechte fremder Software und der Umgang mit Personendaten – diese Punkte stehen in den Lücken des Schnittstellen-Vertrags.

---

## Fassungen und Updates (angenommen 14.12.2026)

So erfahren eigene Systeme von neuen Fassungen, zum Beispiel die App eines Hofes, die diesen Datensatz über die Schnittstelle nutzt:

- **Fassungsnummer:** Jeder Datensatz trägt eine eigene Fassung (oben unter «Fassung»).
- **Schema und Änderungsliste:** Beides liegt hier in teikei-offen. Es ist die eine Quelle, die sich überallhin spiegeln lässt, auch auf eigene Server.
- **Nur ergänzend:** Neue Felder kommen dazu, bestehende bleiben.
- **Ankündigung mit Frist:** Jede neue Fassung wird angekündigt. Die alte bleibt zwölf Monate gültig, im selben Takt wie die Grundkostendeckung.
- **Eigene Systeme melden ihre Fassung:** Sie holen Neues selbst, über die Schnittstelle oder durch Abruf aus diesem Repository (`git pull`).

Der Änderungspfad im Allgemeinen steht im [Koordinationsstandard Light, Abschnitt 7](koordinationsstandard-light.md#7-fassungen-und-änderungspfad).
