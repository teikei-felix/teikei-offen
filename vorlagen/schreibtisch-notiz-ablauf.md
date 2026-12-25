# So arbeitest du mit den Schreibtisch-Notizen

Fassung 1 · 14.12.2026 · gehört zur Vorlage `vorlagen/schreibtisch-notiz.md` (eine Quelle für Menschen und jede KI)

## Für Menschen – in einer Minute

1. **Einen Schreibtisch pro Thema.** Neue Notiz aus der Vorlage «SCHREIBTISCH NN – Neues Thema».
2. **Einfach anfangen.** Alles in «Hier anfangen – Unsortierter Eingang» werfen: Screenshots, Sprachaufnahmen, Links, Gedanken.
3. **Die KI ordnet.** Über Nacht sortiert sie ein, füllt die Abschnitte und hakt ab, was erledigt ist. Die Zeile «Stand» oben zeigt, wann sie zuletzt dran war.
4. **Dein Bereich, KI-Bereich.** Graue Zeilen sagen bei jeder Phase, wer dort schreibt. Du arbeitest nur im unsortierten Eingang und beim Abschluss.
5. **Weiterarbeiten.** Oben steht «Zuerst öffnen»: auf diesen Schreibtisch gehen, das genannte Browser-Profil öffnen, dann die Links darunter antippen. Ein Konto nach dem anderen.
6. **Fertig.** Sind alle Stränge abgehakt, «Schreibtisch schliessen» ankreuzen; die KI archiviert.

## Für jede KI – Ablauf

1. Regeln lesen: `regeln-dynamisch.md`, dann diese Datei und die Vorlage.
2. Laufenden Chat und Bauauftrags-Chat oben eintragen (Name, Link, Konto); Ortsliste für Menschen nach Regeln Zeile 1b.
3. Unsortierten Eingang einordnen, im Sortierten Eingang vermerken (TT.MM. HH:MM · Herkunft · Inhalt · wohin).
4. Kästchen «Stand des Schreibtischs» und «Stand der Arbeitsstränge» nur nach Prüfung am Ziel abhaken.
5. Zeile «Stand» nach jeder Änderung nachführen; vorher vergleichen, ob jemand Neueres geschrieben hat.
6. Ein schreibender Chat je Schreibtisch; andere Konten hängen nur im unsortierten Eingang an.
7. Alten Stand nie löschen: mit «⤓ Älterer Stand – am … von … · gilt nicht mehr» nach unten.
8. Daten zu Produzenten, Bestellungen, Logistik nur mit den Spalten der Stammdatensätze (`konnektor/light/standard/`).
9. Neue Vorlagen-Fassung in teikei-offen: Notiz ergänzen, Zeile «⤓ Neue Vorlage …» setzen.

## Schliessen und was mit der Notiz passiert

1. Die KI erkennt selbst, wann alles erledigt ist (oder du kreuzt «Schreibtisch schliessen» an).
2. Die KI prüft: keine offene Frage, kein offener Faden, Eingang leer.
3. Die KI setzt «z)» vor den Titel und verschiebt die Notiz selbst in den Ordner «Archiv»; den laufenden Chat benennt sie ebenso um. Du musst nichts verschieben.
4. Im Register steht der Schreibtisch als geschlossen mit Datum. Die Nummer wird nicht neu vergeben. Gelöscht wird nichts.

## Bestehende Schreibtische auf eine neue Vorlage bringen

In der Nacht baut die KI die Notiz nach der neuen Vorlage auf; der bisherige Inhalt kommt in den Unsortierten Eingang und wird dann eingeordnet. Schreibtische, an denen ein Mensch gerade arbeitet, bekommen nur Anhänge.

## Standardprompt – wenn jemand fragt «Wie arbeite ich damit?»

```
Lies https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/regeln-dynamisch.md und https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/vorlagen/schreibtisch-notiz-ablauf.md. Erkläre mir dann in fünf einfachen Sätzen, wie ich mit diesem Schreibtisch arbeite, und arbeite selbst nach dem Ablauf «Für jede KI».
