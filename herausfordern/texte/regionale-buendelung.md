# Regionale Bündelung

Reiner Text der öffentlichen Seite https://wiki.teikei.us/de/home/0_Einstieg-und-%C3%9Cberblick/Glossar/regionale-buendelung · Stand 2026-12-02


Einstieg und Überblick

Glossar für die Vernetzungssprache
Regionale Bündelung
Regionale Bündelung verbindet Höfe, Lieferungen, Abholorte, Gemeinschaften und regionale Abnehmer in einem konkreten Versorgungsraum.

Regionale Bündelung beschreibt eine Struktur, in der Lebensmittel, Höfe, Lieferungen, Abholorte, Gemeinschaften, Küchen und regionale Einrichtungen in einem konkreten Raum gemeinsam organisiert werden.

Sie ist kein klassischer Großhandel und auch keine reine Direktvermarktung einzelner Höfe.

Regionale Bündelung schafft einen gemeinsamen Zusammenhang zwischen verschiedenen Warenwegen, Menschen und Orten. Dadurch können Produkte aus einer Region und aus anderen TEIKEI-Regionen gemeinsam sichtbar, sortierbar und zugänglich werden.

*Das Bild folgt den Kisten: Jeder Hof fährt nur einmal zum Bündelpunkt, dort wird gemeinsam für die Abholorte sortiert, und eine einzige Runde bringt alles zu Abholort, Küche und Laden.*

Was die frühere Grafik zusätzlich zeigte:

- Großhandel im Vergleich: zentralisiert und undurchsichtig, unpersönlich und weit vom Ursprung, lange Transportwege, geringe Wertschöpfung für Höfe und Regionen, Sortiment oft standardisiert.
- Direktvermarktung ohne Bündelung im Vergleich: zersplittert und aufwendig, viele einzelne Wege und Fahrten, begrenztes Sortiment je Abholort, hoher Koordinationsaufwand, schwer zu erweitern, europa-regionale Produkte schwer einzubinden, unübersichtlich für neue Mitglieder und Orte.
- Regionale Bündelung: kurze Wege, weniger Transporte und Emissionen; Transparenz, Beziehung und Vertrauen; faire Wertschöpfung und Verantwortung in der Region; breites Sortiment aus verschiedenen Regionen.
- Am Bündelpunkt: Annahme und Koordination, Sortierung und Vorbereitung, Information und Abstimmung, geteilte Verantwortung.

## Einfach gesagt

Regionale Bündelung hilft, mehrere einzelne Wege zu einem gemeinsamen Versorgungszusammenhang zu verbinden.

Ein Hof muss dann nicht jeden Abholort einzeln beliefern.

Eine Gemeinschaft erhält nicht nur ein einzelnes Angebot.

Küchen, Einrichtungen und gewerbliche Abnehmer können besser in eine regionale Versorgung eingebunden werden.

## Was regionale Bündelung ermöglicht

Regionale Bündelung kann helfen,

- Waren aus mehreren Höfen gemeinsam anzunehmen
- regionale und europa-regionale Lieferungen zusammenzuführen
- Produkte nach Abholorten, Küchen oder Einrichtungen zu sortieren
- gemeinsame Liefertage vorzubereiten
- Fahrten und Einzelwege zu reduzieren
- ein breiteres Angebot sichtbar zu machen
- Verantwortung und Koordination gemeinsam zu tragen

```mermaid
flowchart TD

   %% Erzeugung
   EP[Europa-regionale Produzent:innen]

   %% Lager
   S["Sammellager

• Koordination der Höfe
• Qualitätskontrolle
• Sortierung
• Kommissionierung
• PGS
• Palettierung"]

   V["Verteillager

• Annahme internationaler Lieferungen
• Entstapeln von Paletten
• Zuordnung zu nationalen Touren
• Stückgutzustellung"]

   RP[Regionale Produzent:innen]

   RB["Regionale Bündelung

• Regionale Waren bündeln
• Regionale Sortierung
• Tourenplanung
• Regionale Koordination"]

   LP[Lokale Produzent:innen]

   %% Gemeinschaften
   MG[Mikrogemeinschaft]
   HG[Hauptgemeinschaft]
   UG[Untergemeinschaft]

   Z["Zwischenlager

• Kommissionierung
• Paketversand
• Versand kleiner Mengen"]

   %% Europaweite Logistik
   EP --> S
   S -->|Paletten / Stückgut| V
   S -->|Paletten / Stückgut| RB

   %% Nationale Logistik
   V -->|Stückgutzustellung| RB
   V -->|Stückgutzustellung| HG

   %% Regionale Produzent:innen
   RP -->|Direktlieferung| RB

   %% Regionale Logistik
   RB -->|Stückgutzustellung| RB
   RB -->|Stückgutzustellung| HG

   %% Lokale Produzent:innen
   LP -->|Direktlieferung| HG

   %% Untergemeinschaften
   HG -. Warenübergabe .-> UG
   RB -. Warenübergabe .-> UG

   %% Mikrogemeinschaften
   RB -. Regionale Zustellung .-> MG
   Z -->|Paketzustellung| MG

   %% Farben
   classDef producer fill:#d9ead3,stroke:#38761d,stroke-width:2px;
   classDef collection fill:#ffe599,stroke:#bf9000,stroke-width:2px;
   classDef distribution fill:#9fc5e8,stroke:#3d85c6,stroke-width:2px;
   classDef regional fill:#ead1dc,stroke:#a64d79,stroke-width:3px;
   classDef community fill:#f4cccc,stroke:#cc0000,stroke-width:2px;

   class EP,RP,LP producer;
   class S,Z collection;
   class V distribution;
   class RB regional;
   class HG,UG,MG community;
```

## Software, Organisationsstruktur und Versorgungskonzept

Regionale Bündelung ist nicht nur ein logistisches Prinzip.

Sie kann auch als Software, Organisationswerkzeug und Versorgungskonzept verstanden werden. Die Software unterstützt dabei, Angebote, Bedarfe, Lieferungen, Abholorte, Küchen, Einrichtungen und gewerbliche Abnehmer in einer Region besser miteinander zu verbinden.

Geplant ist, dass eine europäische Träger- oder Startup-Struktur die übergreifende Software- und Entwicklungslogik trägt.

Länder, die ein eigenes Stewardship aufbauen, können eigene Länderstrukturen entwickeln, zum Beispiel in Deutschland oder der Schweiz. Diese Strukturen können als Verantwortungseigentum ausgegründet werden und die jeweilige regionale Entwicklung tragen.

Die regionalen Bündelungen selbst können eigene Organisationsstrukturen bilden. Naheliegend sind dafür genossenschaftliche oder vergleichbare gemeinschaftlich getragene Formen.

Diese regionalen Strukturen nutzen die Software, um ökologische Versorgung im öffentlichen Bereich zu organisieren, zum Beispiel für:

- Kindergärten
- Schulkantinen
- Altersheime
- Küchen
- Einrichtungen
- gewerbliche Abnehmer
- private Abnehmerkreise

So entsteht eine Verbindung aus digitalem Werkzeug, regionaler Verantwortung und kooperativer Versorgungspraxis.

---

## Warum Regionale Bündelung?

Viele landwirtschaftliche Betriebe erzeugen hochwertige Lebensmittel, verfügen jedoch nur über begrenzte Möglichkeiten, diese effizient an unterschiedliche Abnehmer:innen zu verteilen.

Gleichzeitig wünschen sich

- Gemeinschaften,
- FoodCoops,
- Kantinen,
- Großküchen,
- Schulen,
- Krankenhäuser,
- öffentliche Einrichtungen,
- Gastronomiebetriebe,
- regionale Händler:innen

ein möglichst breites regionales Angebot.

Zwischen diesen beiden Seiten entsteht ein organisatorischer Aufwand, der von einzelnen Betrieben häufig nicht allein bewältigt werden kann.

Regionale Bündelung schafft hierfür eine gemeinsame Organisationsstruktur.

Sie bündelt nicht nur Waren, sondern auch Informationen, Verantwortlichkeiten und organisatorische Prozesse.

Dadurch entstehen stabile regionale Versorgungslandschaften, in denen Produzent:innen, Gemeinschaften und Einrichtungen langfristig zusammenarbeiten können.

---

## Organisatorische Aufgaben

Je nach Region übernimmt eine Regionale Bündelung unter anderem

- die Koordination beteiligter Produzent:innen,
- die Bündelung regionaler Sortimente,
- die Annahme regionaler, nationaler und internationaler Lieferungen,
- die Organisation gemeinsamer Lager,
- die Kommissionierung,
- die Tourenplanung,
- die Abstimmung mit Hauptgemeinschaften,
- die Versorgung von Untergemeinschaften,
- die Zusammenarbeit mit FoodCoops,
- die Versorgung öffentlicher Einrichtungen,
- die Zusammenarbeit mit Küchen und Gastronomie,
- die Einbindung weiterer regionaler Partner,
- den Aufbau neuer Gemeinschaften,
- die regionale Koordination von Warenflüssen.

Sie entwickelt sich dadurch zum organisatorischen Mittelpunkt einer gesamten Versorgungslandschaft.

---

## Regionale Bündelung als Software

Regionale Bündelung ist nicht nur eine Organisationsform.

Damit regionale Versorgung dauerhaft funktioniert, benötigt sie digitale Werkzeuge, welche die verschiedenen organisatorischen Abläufe miteinander verbinden.

Dazu gehören beispielsweise

- Produktverwaltung,
- Produzent:innenverwaltung,
- Lagerverwaltung,
- Bestellverwaltung,
- Beschaffung,
- Kommissionierung,
- Lieferscheine,
- Rechnungsstellung,
- Tourenplanung,
- Abholorte,
- Liefertermine,
- Schnittstellen zu weiteren Systemen.

Innerhalb des Agora Marktplatzes werden diese operativen Aufgaben durch **Andromeda** unterstützt.

Die gemeinschaftlichen Organisationsformen – beispielsweise Hauptgemeinschaften, Untergemeinschaften, Mikrogemeinschaften, Ernteanteile oder FairShare – werden dagegen innerhalb der **TEIKEI Agora** organisiert.

Gemeinsam bilden beide Systeme die Grundlage einer regionalen Versorgungslandschaft.

---

## Regionale Bündelung als Organisationsmodell

Jede Region entwickelt ihre eigene Organisationsstruktur.

Je nach Ausgangslage können regionale Bündelungen beispielsweise getragen werden durch

- Genossenschaften,
- Vereine,
- Verantwortungseigentum,
- gemeinnützige Organisationen,
- regionale Kooperationen,
- oder andere gemeinschaftlich organisierte Trägerformen.

Entscheidend ist dabei nicht die Rechtsform.

Im Mittelpunkt steht die langfristige Verantwortung für die regionale Versorgung.

Die Regionale Bündelung übernimmt diese koordinierende Rolle und verbindet Produzent:innen, Gemeinschaften, Logistik und Einrichtungen zu einer gemeinsamen Organisationsstruktur.

## Regionale Bündelung als europäische Infrastruktur

Eine Regionale Bündelung ist nicht auf sich allein gestellt.

Sie kann Teil eines europaweiten Netzwerks weiterer regionaler Bündelungen werden.

Dadurch entstehen neue Möglichkeiten,

- Produkte zwischen Regionen auszutauschen,
- saisonale Unterschiede auszugleichen,
- internationale Ernteanteile gemeinsam zu organisieren,
- Wissen zwischen Regionen auszutauschen,
- Software gemeinsam weiterzuentwickeln,
- gemeinsame Standards zu entwickeln,
- europaweite Kooperationen aufzubauen.

Jede Region bleibt dabei organisatorisch eigenständig.

Gleichzeitig profitieren alle Regionen von gemeinsamen Erfahrungen, offenen Schnittstellen und einer gemeinsam entwickelten Infrastruktur.

---

## Zusammenhang mit dem Agora Marktplatz

Die Regionale Bündelung bildet innerhalb des zukünftigen Agora Marktplatzes die operative Organisationsschicht einer Region.

Sie verbindet

- Produzent:innen,
- Sammellager,
- Verteillager,
- Hauptgemeinschaften,
- Untergemeinschaften,
- Mikrogemeinschaften,
- FoodCoops,
- Küchen,
- öffentliche Einrichtungen,
- regionale Händler:innen,
- weitere regionale Partner.

Dabei übernimmt sie die Koordination der regionalen Warenflüsse.

Die **TEIKEI Agora** organisiert die gemeinschaftlichen Organisationsformen und Beteiligungsprozesse.

**Andromeda** unterstützt die operativen ERP-, Lager-, Logistik- und Beschaffungsprozesse.

Gemeinsam entsteht daraus eine Infrastruktur, welche sowohl regionale Versorgung als auch die Zusammenarbeit zwischen verschiedenen Regionen ermöglicht.

---

## Pilotprojekte und Referenzregionen

Die Entwicklung regionaler Bündelungen erfolgt nicht theoretisch.

Sie baut auf bestehenden Pilotprojekten und langjähriger praktischer Erfahrung auf.

Zu den Referenzprojekten gehören unter anderem

- Koopernikus als Referenzprojekt einer Regionalen Bündelung,
- Gut Rheinau als Hub-Modell,
- die TEIKEI Agora mit ihren Haupt-, Unter- und Mikrogemeinschaften,
- bestehende regionale Versorgungsstrukturen innerhalb des TEIKEI-Netzwerks.

Die dort entwickelten organisatorischen Erfahrungen werden schrittweise dokumentiert und in gemeinsame Softwarebausteine überführt.

Dadurch können neue Regionen wesentlich einfacher aufgebaut werden und gleichzeitig von den Erfahrungen bestehender Regionen profitieren.

---

## Unterschied zum Großhandel

Im Großhandel werden Produkte meist stark zentralisiert, standardisiert und über größere Handelsstrukturen weitergegeben.

Regionale Bündelung funktioniert anders.

Sie hält die Beziehung zu Höfen, Herkunft, Abholorten und Gemeinschaften sichtbar.

Die Produkte werden nicht anonymisiert, sondern innerhalb eines regionalen Versorgungszusammenhangs organisiert.

Dadurch bleiben regionale Wertschöpfung, Transparenz und persönliche Beziehungen erhalten.

Gegenmodell ist dabei nicht der Großhandel als Akteur, sondern die anonyme Handelslogik. Ein Großhandel kann die regionale Bündelung im TEIKEI Netzwerk übernehmen. Dann gilt:

Der Großhandel hat im TEIKEI Netzwerk genau eine Aufgabe: die Logistik in einer Region abzudecken, also die regionale Bündelung. Nicht mehr als das. Von dieser Aufgabe soll er bestehen können.

Seine Beziehungen zu Höfen und Abnehmern hält er nicht zurück, um unentbehrlich zu bleiben. Er gibt sie offen ins Netzwerk. So können [partizipative Garantiesysteme (PGS)](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Participatory-Guarantee-System-PGS) entstehen, Gemeinschaften können sich für ihre Höfe einsetzen, und Höfe können sich mit anderen Regionen verbinden.

Daraus wachsen Transparenz, Kooperation und Austausch: eine Netzwerkdynamik, die weit wirksamer ist als Kontrolle und die Angst, sonst nicht zu bestehen.

Mehr dazu im Glossar: [Großhandel](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Grosshandel), Abschnitt «Rolle im TEIKEI Netzwerk».

---

## Unterschied zur reinen Direktvermarktung

Direktvermarktung verbindet häufig einen einzelnen Hof direkt mit einzelnen Abnehmer:innen oder Abholorten.

Dieses Modell funktioniert gut, solange nur wenige Beteiligte zusammenarbeiten.

Mit zunehmender Anzahl von Höfen, Produkten, Lieferungen und Abholorten steigt jedoch der organisatorische Aufwand erheblich.

Regionale Bündelung ergänzt diese Direktbeziehungen.

Sie schafft eine gemeinsame Organisationsstruktur, in der verschiedene Produzent:innen und Angebote koordiniert werden können, ohne die Eigenständigkeit der einzelnen Betriebe aufzugeben.

---

## Bedeutung im TEIKEI-Netzwerk

Im TEIKEI-Netzwerk bildet die Regionale Bündelung einen zentralen Baustein gemeinschaftlich organisierter Lebensmittelversorgung.

Sie verbindet regionale Nähe mit europaweiter Zusammenarbeit.

Je nach Organisationsstruktur kann sie zusätzlich Aufgaben einer Hauptgemeinschaft übernehmen oder mehrere Hauptgemeinschaften miteinander verbinden.

Ebenso können Untergemeinschaften, Mikrogemeinschaften, FoodCoops, Küchen, Schulen, öffentliche Einrichtungen sowie weitere regionale Partner unmittelbar eingebunden werden.

Dadurch entstehen regionale Versorgungslandschaften, welche ökologische Landwirtschaft, gemeinschaftliche Organisation und digitale Infrastruktur miteinander verbinden.

---

## Langfristige Perspektive

Langfristig soll jede Region ihre eigene Regionale Bündelung aufbauen können.

Alle Regionen bleiben organisatorisch eigenständig.

Gleichzeitig entstehen gemeinsame Standards, offene Schnittstellen und wiederverwendbare Softwaremodule.

Neue Funktionen werden nicht für eine einzelne Region entwickelt, sondern stehen anschließend allen beteiligten Regionen zur Verfügung.

So wächst Schritt für Schritt eine gemeinsame europäische Infrastruktur, welche regionale Selbstorganisation stärkt und gleichzeitig den Austausch zwischen Regionen ermöglicht.

Die Regionale Bündelung bildet damit einen der zentralen Bausteine des zukünftigen Agora Marktplatzes und einer resilienten, gemeinschaftlich organisierten Lebensmittelversorgung in Europa.

---

## Ziel

Ziel Regionaler Bündelung ist eine Versorgung, die übersichtlicher, verlässlicher und gemeinschaftlich tragfähiger wird.

Sie stärkt Regionen, entlastet einzelne Höfe und macht vielfältige Lebensmittel für mehr Menschen und Orte zugänglich.

Gleichzeitig schafft sie die organisatorische Grundlage dafür, dass regionale Versorgungslandschaften europaweit voneinander lernen, miteinander kooperieren und gemeinsam eine offene Infrastruktur für zukünftige Generationen entwickeln können.

## Verwandte Begriffe

[Regionale Versorgungslandschaften ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Ernährungsregionen)
- [Hauptgemeinschaft ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Hauptgemeinschaft)
- [Untergemeinschaft ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Untergemeinschaft)
- [Mikrogemeinschaft ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Mikrogemeinschaft)
- [Abholort ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Abholorte)
- [Ernteanteil ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Ernteanteil)
- [Produzent:in ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Produzent)
- [TEIKEI Agora ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Agora)
- [Agora Marktplatz ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Agora-Marktplatz)
- [Lightwave ›](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/Lightwave)

> **Angebot und Verteilung:** Auf jeder Ebene – super-lokal, lokal, regional, national, Europa-regional – gibt es ein Angebot und eine Verteilung. Manchmal übernimmt beide dieselbe Stelle, manchmal zwei verschiedene. Die Ebene hängt am Weg zwischen Hof und Abnehmer, nicht am Hof. Sammellager und Verteillager gibt es nur für Ware über Ländergrenzen; im eigenen Land liefert der Hof direkt. Mehr dazu: [Angebot und Verteilung auf jeder Ebene](https://wiki.teikei.us/de/home/1_TEIKEI_Agora/Architektur-der-Agora/Marktplatz/ebenen#angebot-und-verteilung-zwei-aufgaben-auf-jeder-ebene).

## Weiterführende Informationen & Zusammenhänge verstehen

- [Ebene regionale Bündelung](https://wiki.teikei.us/de/home/1_TEIKEI_Agora/Architektur-der-Agora/Marktplatz/ebenen/region/buendelung)
- [Hansalim-Ansatz für Europa](https://wiki.teikei.us/de/home/1_TEIKEI_Agora/Wissen_Inspiration/09_Wissen-Kultur-und-Inspiration/Inspiration/bestehende_Kooperativen/Hansalim/europa)

---

← [Buchstabe R](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar/buchstaben/r) · [Alle Begriffe A–Z](https://wiki.teikei.us/de/home/0_Einstieg-und-Überblick/Glossar)
Impulsgeber und Endfassung der Texte: Felix Schröder (TEIKEI) · mit Hilfe von KI (ChatGPT) erstellt, damit mehr Zeit für Begegnung bleibt
