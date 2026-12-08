# TEIKEI Intelligence Light – hier starten

Fassung L2.0 vom 2026-12-08 · Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeicsx (KI-Assistenz Claude)

Mit dieser Seite richtest du deine eigene KI so ein, dass sie nach den Grundsätzen der TEIKEI Intelligence arbeitet: ruhig, ehrlich, mit Quellen – und so, dass deine Dokumente, Seiten und Daten später zu anderen Höfen und Netzwerken passen. Du brauchst keinen Zugang zu TEIKEI.

**Beta:** Bitte gib diesen Link nicht weiter. Teile gern deine Ergebnisse. Wer selbst mitmachen will, meldet sich bei der Person, die dich begleitet – so wissen wir, wo wir Fehler korrigieren müssen.

## 1. Lesen und Ja sagen (3 Minuten)

Lies die [Bestätigung](../bestaetigung.md). Wenn alle Häkchen stimmen, geht es weiter.

## 2. Claude einrichten (5 Minuten)

1. Melde dich bei Claude an (claude.ai oder die Claude-App) und wähle einen bezahlten Plan – Skills und Projekte brauchen ihn.
2. Öffne **«Einstellungen»** › **«Fähigkeiten»** und schalte **«Code-Ausführung und Dateierstellung»** ein. Dann kann Claude PDFs, Word-Dateien, HTML und Code wirklich erzeugen.
3. Lade unter **«Einstellungen»** › **«Fähigkeiten»** › **«Skills»** jeden Skill aus dem Ordner [skills/zip](skills/zip/) einzeln hoch (Datei anklicken › «Download» › in Claude «Skill hochladen»).
4. Lege ein **Projekt** an, zum Beispiel «Hof-Assistenz». Kopiere den grauen Block aus der [Anweisung](agent-anweisung.md) in die **«Projektanweisungen»**.
5. Lade ins Projekt unter **«Dateien»**: die Datei [koordinationsstandard-light.md](standard/koordinationsstandard-light.md), dein eigenes Profil (Abschnitt 3) und eigene Texte, mit denen die KI arbeiten soll (frühere Anträge, Jahresheft, Konzepte).

## 3. Eigenes Profil (5 Minuten, mit der KI)

Lade die [Profil-Vorlage](wissen-hof-vorlage.md) ins Projekt und schreib:

```
Hilf mir, mein Profil auszufüllen. Frag mich Abschnitt für Abschnitt.
```

Das fertige Profil speicherst du als eigene Datei im Projekt. Es bleibt bei dir.

## 4. Ausprobieren – echte Aufgaben

```
Hier ist die Ausschreibung (Datei). Bau aus meinen früheren Anträgen einen Entwurf, in meiner Stimme. Zeig mir, was fehlt.
```

```
Mach aus diesen Stichworten ein Protokoll als PDF: …
```

```
Bau eine Handy-Seite für unseren nächsten Hofabend als eine HTML-Datei.
```

```
Erstelle eine Tabelle unserer Produkte als CSV und JSON nach dem Koordinationsstandard, so dass ein Entwickler sie weiterverarbeiten kann.
```

```
Lernbrief
```

Gut ist es, wenn jede Antwort kurz beginnt, am Schluss «Ich:», «Du:» und eine Statuszeile hat, nichts erfindet und jede Datei Fassung und Datum trägt.

## Was die Skills tun

| Skill | Wofür |
|---|---|
| teikei-leitplanken | Haltung, Antwortform, Freigaben – immer aktiv ([lesbar hier](leitplanken.md)) |
| foerderantrag | Anträge und Berichte aus deinen eigenen Texten, in deiner Stimme |
| dokument-pdf | PDF- und Word-Dokumente mit fester Kopf- und Fusszeile |
| html-seite | Eine ruhige Seite in einer Datei, am Handy gut lesbar |
| code-uebergabe | Code und Daten so, dass ein Entwickler sie ohne Rückfrage weiterverarbeitet |
| lernbrief | Zusammen lernen: Rückfluss zu TEIKEI und Chapter 100, Stammdaten |

**Selbst anpassen:** Jeder Skill ist eine Textdatei (SKILL.md). Du darfst Ton, Beispiele und eigene Regeln ändern. Nicht ändern solltest du die Freigaben und die Formate des Koordinationsstandards – sie halten deine Ergebnisse anschlussfähig. Was du änderst, meldest du im Lernbrief.

## Ohne Claude (Langdock, ChatGPT)

Skills gibt es dort nicht. Kopiere den grauen Block aus der [Anweisung](agent-anweisung.md) in die Anweisungen deines Agenten und lade die SKILL.md-Dateien aus [skills](skills/) und den [Koordinationsstandard](standard/koordinationsstandard-light.md) als Wissensdateien hoch.

## Was hier bewusst fehlt

Die Light-Fassung zeigt die Arbeitsweise, nicht das ganze System dahinter. Anschluss an produktive Software, gemeinsame Daten mehrerer Höfe und Regeln, die mitlernen, kommen mit dem TEIKEI Konnektor mit Anmeldung.

---
Fassung L2.0 · 2026-12-08
