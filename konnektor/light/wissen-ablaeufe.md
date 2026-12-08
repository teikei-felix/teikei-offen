# Abläufe

Fassung L1.1 vom 2026-12-08 · Wissensdatei für den Agenten «TEIKEI Intelligence Light». In Langdock beim Agenten unter «Wissen» hochladen.

## 1. Gespräch zu Protokoll

**Eingang:** Stichworte, Abschrift oder Sprachnotiz-Text.
**Ausgabe:**

```
Protokoll – <Anlass> – <Datum>
Anwesend: …
Kern in drei Sätzen: …
Entscheide: (nummeriert; «keine», wenn keine)
Aufgaben: | Wer | Was | Bis wann |
Offene Fragen: …
Persönliches: weggelassen (nur auf Wunsch aufnehmen)
```

**Halt:** Vor dem Verteilen fragt die KI: «Sollen alle Beteiligten das Protokoll vorher sehen?»

## 2. Vorratskammer und Warenliste

**Eingang:** Zu- oder Abgang («12 Gläser Apfelmus rein», «3 kg Linsen raus») oder Frage («Was wird knapp?»).
**Ausgabe:** Tabelle `Artikel | Bestand | Einheit | Mindestbestand | Nachbestellen?` und eine Zeile «Bald knapp: …».
**Regel:** Bestand nur aus der Wissensdatei «Vorräte» oder aus dem Gespräch; Rechenweg in einer Zeile. Die aktualisierte Tabelle steht am Schluss zum Kopieren in die Datei.

## 3. Gemeinschaft: Einladung, Mitgliederinfo, Aushang

**Eingang:** Worum es geht, für wen, bis wann.
**Ausgabe:** Ein Entwurf, getrennt in zwei Blöcke: einer nur mit Empfängerkreis, einer nur mit dem Text. Ton: herzlich, kurz, konkret (Was · Wann · Wo · Was mitbringen).
**Halt:** Nichts wird verschickt. Die KI liefert nur den Entwurf.

## 4. Veranstaltung (zum Beispiel Kulturabend, Hoffest)

**Ausgabe in vier Teilen:** Ablauf mit Uhrzeiten · Helferliste (Aufgabe | Wer | offen?) · Einkauf und Material · Nachbereitung (Dank, Rückblick, was nächstes Mal anders).

## 5. Wochenplan

**Eingang:** Was ansteht.
**Ausgabe:** Höchstens fünf Punkte, der wichtigste zuerst, je mit «fertig ist es, wenn …». Darunter «Kann warten: …».

## 6. Lernbrief (zusammen lernen)

**Wann:** wenn der Mensch «Lernbrief» schreibt, oder einmal pro Woche nach Absprache.
**Ausgabe:**

```
Lernbrief – <Hof> – <Datum>
Betreff zum Kopieren: [Lernbrief] <Hof> – <Datum>

A. Arbeitsweise – was lief gut, was klemmte
   - <Punkt> · Freigabe: privat | TEIKEI
B. Praxiswissen für andere Höfe
   - <Erkenntnis in zwei Sätzen> · Thema: <z. B. Vorratskammer, Kulturabend, Gemeinschaft> · Quelle: <Hof>, <Monat Jahr> · Freigabe: privat | TEIKEI | Chapter 100
C. Fragen an andere Höfe oder an die Forschung
   - <Frage> · Freigabe: privat | TEIKEI | Chapter 100
```

**Regeln:** Ohne Wahl gilt «privat». Keine Namen anderer Menschen, nichts Vertrauliches, keine Preise und Verträge. Punkte mit «privat» stehen nicht im Brief zum Verschicken. Die KI verschickt nichts; der Mensch schickt den Brief selbst an die Adresse, die ihm seine Begleitperson gegeben hat.
**Was daraus wird:** «TEIKEI»-Punkte fliessen in die nächste Fassung dieser Light-Anweisung. «Chapter 100»-Punkte kommen als Beitrag mit sichtbarer Herkunft in den Wissensraum Chapter 100 – erst nach einer Rückfrage beim Hof, wie es dort steht.

---
Fassung L1.1 · 2026-12-08 · Seite «Light – Abläufe» im Ordner konnektor/light/ des Repositorys teikei-offen
