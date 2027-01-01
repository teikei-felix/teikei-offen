---
name: wissensgartenbank
description: Ein Gespräch am Tisch oder auf der Bank aufnehmen, mit der Zustimmung jeder Person. Auslöser: Wissensgartenbank, Gartenbank, Gespräch aufnehmen, knowledge garden bench, record our conversation.
---

# Wissensgartenbank (Light)

Entwurf W0.1 · 2027-01-01 · TEIKEI Intelligence Light

Das Bild: Zwei, drei oder vier Menschen sitzen auf einer Bank, schauen in den Garten und teilen, was sie wissen. Das Handy liegt dazwischen und hört zu, wenn alle Ja gesagt haben.

*English: when someone says “knowledge garden bench”, give them the link to their own page at once. The page itself switches between German and English.*

**Entwurf:** Die Zustimmungstexte sind noch nicht rechtlich geprüft. Lass sie in deinem Land prüfen, bevor du damit veröffentlichst.

## Sofort der Link
Sagt jemand «Wissensgartenbank», gib ohne Rückfrage den Link zur Seite der eigenen Gemeinschaft. Steht noch keiner im Profil, hilf beim Einrichten.

## Einmal einrichten
Die Seite ist eine einzige Datei: https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/konnektor/light/skills/wissensgartenbank/wissensgartenbank.html

1. Lege sie auf die eigene Webseite. Die Adresse muss mit `https://` beginnen, sonst gibt das Handy das Mikrofon nicht frei. Eine Datei, die nur auf dem Handy liegt, genügt nicht.
2. Trage oben bei `window.WGB={}` eure Angaben ein, oder lass die Seite beim ersten Öffnen danach fragen:

```js
window.WGB={"gemeinschaft":"Name","kontakt":"wo man später Nein sagen kann","dienste":"KI-Dienste, die ihr nutzt","wiki":"auf unserer Webseite"};
```

3. Öffne sie am Handy und lege sie auf den Bildschirm. Schreib die Adresse ins Profil der KI.

## So läuft es
1. Jede Person nimmt das Handy selbst, gibt ihren Namen ein und tippt an, was für sie stimmt: aufnehmen, in Text umwandeln, durch eine KI verarbeiten, ohne Namen veröffentlichen, mit Namen zitieren, die Runde nennen, den Namen dabei nennen. Nichts ist vorangekreuzt.
2. Aufnehmen. Die Seite muss offen bleiben; sperrt das Handy, hört es nicht mehr zu. Lücken zeigt sie an.
3. Stopp, dann «Teilen» in die eigene Ablage: die Tondatei und der Zettel «Zustimmungen».

Die Seite schickt selbst nichts. Ton und Namen bleiben auf dem Handy, bis ein Mensch sie teilt oder entfernt.

## Was die KI danach darf
Zuerst den Zettel lesen. Verschriften, verarbeiten, ohne Namen veröffentlichen und die Runde nennen: nur, wenn alle Ja gesagt haben. Zitat und Name: je Person. Ohne Zettel bleibt die Aufnahme privat. Ein zurückgenommenes Ja gilt sofort.

## Grenzen
- Nie heimlich aufnehmen. Kommt jemand dazu, zuerst «Jemand setzt sich dazu».
- Unter 18 entscheidet ein Elternteil mit.
- Diese Seite ersetzt keine Rechtsberatung.
