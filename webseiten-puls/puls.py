#!/usr/bin/env python3
# Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeicsx (KI-Assistenz Claude, Claude Code), 30.12.2026
"""Webseiten-Puls: ruft jede Seite einmal auf, bei Fehler nach 20 Sekunden ein zweites Mal, und führt die Ausfälle nach.

  puls.py <Ordner mit dem bisherigen Stand> <Ordner für den neuen Stand>

webseiten.json  jetziger Stand und die Ausfälle der letzten 14 Tage; klein, weil die Dashboards sie bei jedem Öffnen laden
historie.json   alle Ausfälle und je Tag und Seite [Messungen, davon rot, davon orange, Summe der Antwortzeiten in ms], höchstens 800 Tage

Fehlt der bisherige Stand oder ist er kaputt, bricht das Werkzeug ab, statt die Historie leer neu zu beginnen (nur mit --neu).
Rot: zweimal keine richtige Antwort. Orange: über fünf Sekunden oder erst beim zweiten Versuch. Es werden nur Startseiten abgerufen.
"""
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
import zoneinfo

ZEIT = zoneinfo.ZoneInfo("Europe/Zurich")
SEITEN = {"wiki": "https://wiki.teikei.us/de/home", "org": "https://www.teikei.org/", "shop": "https://www.teikei.shop/", "de": "https://de.teikei.shop/",
          "ch": "https://ch.teikei.shop/", "se": "https://se.teikei.shop/", "ente": "https://ente.teikei.shop/", "support": "https://support.teikei.us/", "olive": "https://www.teikeiolive.de/"}


def einmal(url):
    t = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "TEIKEI-Puls/1.0", "Cache-Control": "no-cache"}), timeout=12) as r:
            r.read(2048)
            return r.status, time.monotonic() - t, ""
    except urllib.error.HTTPError as e:
        return e.code, time.monotonic() - t, ""
    except Exception as e:
        return 0, time.monotonic() - t, grund(e)


def grund(e):
    """Was genau fehlte, in einem Satz, den auch ein Anbieter prüfen kann."""
    g = getattr(e, "reason", e)
    if isinstance(g, socket.gaierror):
        return "Name nicht gefunden (DNS)."
    if isinstance(g, ssl.SSLError):
        return "Sichere Verbindung (TLS) kam nicht zustande."
    if isinstance(g, (TimeoutError, socket.timeout)):
        return "Keine Antwort innert 12 Sekunden."
    if isinstance(g, ConnectionRefusedError):
        return "Verbindung abgewiesen."
    return "Verbindung abgebrochen."


def gut(code):
    return 200 <= code < 400 or code in (401, 403, 429)


def messe(url):
    code, s, was = einmal(url)
    zweit = not gut(code)
    if zweit:
        time.sleep(20)
        code, s, was = einmal(url)
    farbe = "rot" if not gut(code) else "orange" if zweit or s > 5 else "gruen"
    m = dict(farbe=farbe, code=code, ms=round(s * 1000))
    if farbe == "rot":
        m["befund"] = was or f"Fehlermeldung {code} vom Server."
    return m


def nachfuehren(alt, seiten, jetzt, davor=None):
    """Rot öffnet einen Ausfall, die nächste richtige Antwort schliesst ihn. «davor» ist die letzte Messung vor dem Ausfall:
    Er begann irgendwann zwischen «davor» und «von». «rot» zählt die roten Messungen."""
    liste = [dict(a) for a in alt]
    offen = {a["seiten"][0]: a for a in liste if not a.get("bis")}
    for s, m in seiten.items():
        if m["farbe"] == "rot":
            if s in offen:
                offen[s]["rot"] = offen[s].get("rot", 1) + 1
                offen[s]["zuletzt_rot"] = jetzt
            else:
                liste.insert(0, dict(id=f"WP-{jetzt[:16]}-{s}", seiten=[s], von=jetzt, davor=davor, zuletzt_rot=jetzt, bis=None, rot=1, genau="etwa",
                                     befund=m.get("befund", "Keine Antwort."), ursache="unbekannt"))
        elif s in offen:
            offen[s]["bis"] = jetzt
    return liste


def zaehlen(tage, seiten, jetzt):
    """Tag nach Schweizer Zeit. Rot zählt nicht zur Antwortzeit."""
    tag = dt.datetime.fromisoformat(jetzt).astimezone(ZEIT).date().isoformat()
    heute = tage.setdefault(tag, {})
    for s, m in seiten.items():
        z = heute.setdefault(s, [0, 0, 0, 0])
        z[0] += 1
        z[1] += m["farbe"] == "rot"
        z[2] += m["farbe"] == "orange"
        z[3] += 0 if m["farbe"] == "rot" else m["ms"]
    for t in sorted(tage)[:-800]:
        del tage[t]
    return tage


def weiter(stand, historie, seiten, jetzt):
    if all(m["farbe"] == "rot" for m in seiten.values()):   # dann fehlt das eigene Netz, nicht neun Seiten
        return dict(stand, versucht=jetzt, hinweis="Eigenes Netz ohne Verbindung, nichts eingetragen."), historie
    alle = nachfuehren(historie.get("ausfaelle", []), seiten, jetzt, stand.get("gemessen"))
    seit = historie.get("seit") or jetzt
    grenze = (dt.datetime.fromisoformat(jetzt) - dt.timedelta(days=14)).isoformat(timespec="seconds")
    neu = dict(gemessen=jetzt, seit=seit, seiten=seiten, ausfaelle=[a for a in alle if not a.get("bis") or a["bis"] >= grenze])
    return neu, dict(gemessen=jetzt, seit=seit, adressen=SEITEN, ausfaelle=alle, tage=zaehlen(historie.get("tage", {}), seiten, jetzt))


def lies(p, neu):
    if neu and not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def main():
    frisch = "--neu" in sys.argv
    alt, ziel = [pathlib.Path(a) for a in sys.argv[1:] if not a.startswith("--")]
    stand, historie = lies(alt / "webseiten.json", frisch), lies(alt / "historie.json", frisch)
    with cf.ThreadPoolExecutor(len(SEITEN)) as x:
        seiten = dict(zip(SEITEN, x.map(messe, SEITEN.values())))
    stand, historie = weiter(stand, historie, seiten, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    ziel.mkdir(exist_ok=True)
    (ziel / "webseiten.json").write_text(json.dumps(stand, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ziel / "historie.json").write_text(json.dumps(historie, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print({s: (m["farbe"], m["code"], m["ms"]) for s, m in seiten.items()})


if __name__ == "__main__":
    main()
