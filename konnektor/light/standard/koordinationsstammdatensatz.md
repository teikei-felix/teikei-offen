# Koordinationsstammdatensatz

- **Kennung:** SA-002 (im Koordinationsstandard) · **Fassung:** R0.2 Entwurf, öffentlich seit 14.12.2026 (Auftrag der Produktverantwortung Agora)
- **Zweck:** Gleiche Objekte und Pflichtfelder für Bestellung, Logistik, Übergabe und Rückmeldung zwischen allen Stationen.
- **Grundsatz:** Prozesse und Beziehungen sowie alle Waren-, Geld- und Informationsflüsse (Transaktionen) laufen nach einheitlichen Stammdaten – dem Produzentenstammdatensatz und dem Koordinationsstammdatensatz. Massgebend sind die Stammdaten auf der Agora und in der TEIKEI Intelligence; jede andere Datenbank übernimmt deren Spalten.
- **Regel:** Wer eine Datenbank zu Produzenten oder Abläufen baut, nutzt genau diese Feldnamen als Spalten. Fehlt ein Feld, leer lassen, nicht erfinden; neue Felder als Vorschlag (Lernbrief, Punkt «teikei»).
- **Quelle:** TEIKEI Intelligence, offener Koordinationsstandard. Schutz und Gegenseitigkeit: Name und Weiterentwicklung bleiben beim TEIKEI Netzwerk.

---

## Logik

Jede eigene Software muss diese Objekte liefern bzw. empfangen können. «Liefert» = die eigene Software meldet an die Agora; «empfängt» = die Agora meldet an die eigene Software. Wo die eigene Software die Rolle selbst trägt (z. B. eigene Bestellrunde), liefert sie das Objekt.

| Objekt | Pflichtfelder laut Wiki | Verantwortliche Rolle | Pflichtstufe | Quelle |
|---|---|---|---|---|
| **Systemteilnehmer:in / Partner** | Kennung (Partnernummer), Art (Hof, Lager, Logistik, Laden, Privat, grosser Partner, Netzwerk, Lieferant, Behörde), Land | jede:r für die eigenen Daten | Pflicht | Glossar Kampagnensystem «Partnernummer» |
| **Hof / Produzent:in** | Grunddaten, Lage der Felder und der Verarbeitung, Produkte, Verfügbarkeit (wann), planbare Mengen, Bedingungen der Bereitstellung, Besonderheiten in Anbau, Ernte, Verarbeitung, Lieferung; Bio-Zertifikat; Grundkosten (freiwillig, für den Geldfluss) | Hof | Pflicht | Produzentendatenstamm; Kampagne Phase 0 und I |
| **Produkt / Artikel** | Artikelnummer, Artikelname, Verpackungseinheit (VPE), Hofzuordnung | Hof mit Koordination | Pflicht | Szenario A; Ernte- und Packauftrag |
| **Angebot** | wer dahinter steht, Einstieg, nötige Form von Ernteanteil oder Grundkostenbeteiligung, wo verfügbar, über welche Gemeinschaft oder welchen Abholort verteilt | anbietende Ebene (Hof, Hofverbund, Bündelung, Land) | Pflicht | Verantwortungsfluss, «Was der Agora Marktplatz sichtbar macht» |
| **Ernteanteil / Bestellung** | Ernteanteilsnummer, Positionen (Artikel, VPE, Menge je Liefermonat), Laufzeit (erster Liefermonat bis Ende), geplante Liefermonate, Zustellart (Gemeinschaft oder Haustür), zugeordnete Gemeinschaft bzw. Abholort | Abnehmer:in | Pflicht | Szenario A, 2.1 |
| **Gemeinschaft / Abholort** | Kennung, Adresse des Abholorts, Liefermenge, aktive Liefermonate, Abholzeiten, Organisator:in (Rolle) | Gemeinschaft, Organisator:in | Pflicht | Lieferlogik «Liefermenge», Szenario A Status 4 |
| **Bestellrunde / Liefermonat** | Liefermonat, Plananker, Bestellstichtag, Stand der Liefermenge je Gemeinschaft | Koordination (Land oder Region) | Pflicht | FL-003; Lieferzyklus |
| **Ernte- und Packauftrag (Endmengen)** | je Hof und Liefermonat: Packmenge je Artikelnummer, Zusammensetzung der Mischkisten, Nettomenge, Ausschuss, Erntemenge, Packtermin; Lieferort | Koordination → Hof | Pflicht | Ernte- und Packauftrag |
| **Lieferung / Lieferschein** | Lieferscheinnummer, Auslieferung an Abholort(e), Positionen mit Artikelnummer und Menge, Abholliste | Koordination; Abholort bestätigt Empfang | Pflicht | Lieferscheine; Wareneingang am Abholort |
| **Station und Übergabe** | Art der Station (Sammellager, Verteillager, regionale Bündelung, Abholort), Ort, Übergabezeitpunkt, empfangene Menge, Abweichungen | jeweilige Station | Pflicht | FL-001; Wareneingang |
| **Charge** | im Wiki als Punkt der Rückverfolgung genannt, **Felder nicht beschrieben** | Hof bzw. Veredelung | Pflicht (Grundsatz 4) | FL-002; LUECKEN Nr. 2 |
| **Liefermeldung (Rückmeldung zur Lieferung)** | Position, Markierung «abgeholt», «fehlend» oder «nicht zufriedenstellend», Nachweis (z. B. Foto), Entscheid | Mitglied meldet; Koordination entscheidet | Pflicht | QR-Meldung; Liefermeldung |
| **Zahlung** | Betrag, Zahlungsvorgang, Stand der Zahlung | Länder- oder Regionalstruktur | freiwillig | FL-020; Datenschutz-Sammelliste |
| **Gutschrift** | Anlass bzw. Art, Betrag, Bezug zur Liefermeldung oder Position | Länder- oder Regionalstruktur | freiwillig | Liefermeldung; Lieferlogik «Liefermenge» (Typ 3) |

**Datenweitergabe:** Personendaten nur, soweit für die Übergabe nötig; Beträge und Zahlungsdaten nie an Organisator:innen, Höfe, Lager oder Logistik (FL-011).

---

## Fassungen und Updates (angenommen 14.12.2026)

So erfahren eigene Systeme von neuen Fassungen, zum Beispiel die App eines Hofes, die diesen Datensatz über die Schnittstelle nutzt:

- **Fassungsnummer:** Jeder Datensatz trägt eine eigene Fassung (oben unter «Fassung»).
- **Schema und Änderungsliste:** Beides liegt hier in teikei-offen. Es ist die eine Quelle, die sich überallhin spiegeln lässt, auch auf eigene Server.
- **Nur ergänzend:** Neue Felder kommen dazu, bestehende bleiben.
- **Ankündigung mit Frist:** Jede neue Fassung wird angekündigt. Die alte bleibt zwölf Monate gültig, im selben Takt wie die Grundkostendeckung.
- **Eigene Systeme melden ihre Fassung:** Sie holen Neues selbst, über die Schnittstelle oder durch Abruf aus diesem Repository (`git pull`).

Der Änderungspfad im Allgemeinen steht im [Koordinationsstandard Light, Abschnitt 7](koordinationsstandard-light.md#7-fassungen-und-änderungspfad).
