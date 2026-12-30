#!/usr/bin/env python3
# Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeicsx (KI-Assistenz Claude, Claude Code), 30.12.2026
"""Webseiten-Puls: ruft jede Seite einmal auf, bei Fehler nach 20 Sekunden ein zweites Mal, und führt die Ausfälle nach.

  puls.py <bisheriger Stand> <neuer Stand>

Rot: zweimal keine richtige Antwort. Orange: über fünf Sekunden oder erst beim zweiten Versuch. Es werden nur Startseiten abgerufen.
"""
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

SEITEN = {"wiki": "https://wiki.teikei.us/de/home", "org": "https://www.teikei.org/", "shop": "https://www.teikei.shop/", "de": "https://de.teikei.shop/",
          "ch": "https://ch.teikei.shop/", "se": "https://se.teikei.shop/", "ente": "https://ente.teikei.shop/", "support": "https://support.teikei.us/", "olive": "https://www.teikeiolive.de/"}


def einmal(url):
    t = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "TEIKEI-Puls/1.0", "Cache-Control": "no-cache"}), timeout=12) as r:
            r.read(2048)
            return r.status, time.monotonic() - t
    except urllib.error.HTTPError as e:
        return e.code, time.monotonic() - t
    except Exception:
        return 0, time.monotonic() - t


def gut(code):
    return 200 <= code < 400 or code in (401, 403, 429)


def messe(url):
    code, s = einmal(url)
    zweit = not gut(code)
    if zweit:
        time.sleep(20)
        code, s = einmal(url)
    farbe = "rot" if not gut(code) else "orange" if zweit or s > 5 else "gruen"
    return dict(farbe=farbe, code=code, ms=round(s * 1000))


def nachfuehren(alt, seiten, jetzt):
    """Rot öffnet einen Ausfall, die nächste richtige Antwort schliesst ihn. Die letzten 100 bleiben stehen."""
    liste = [dict(a) for a in alt]
    offen = {a["seiten"][0]: a for a in liste if not a.get("bis")}
    for s, m in seiten.items():
        if m["farbe"] == "rot" and s not in offen:
            liste.insert(0, dict(id=f"WP-{jetzt[:16]}-{s}", seiten=[s], von=jetzt, bis=None, genau="etwa", befund=f"Fehler {m['code']}." if m["code"] else "Keine Antwort.", ursache="unbekannt"))
        elif m["farbe"] != "rot" and s in offen:
            offen[s]["bis"] = jetzt
    return liste[:100]


def main():
    alt = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8") or "{}")
    with cf.ThreadPoolExecutor(len(SEITEN)) as x:
        seiten = dict(zip(SEITEN, x.map(messe, SEITEN.values())))
    jetzt = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    if all(m["farbe"] == "rot" for m in seiten.values()):   # dann fehlt das eigene Netz, nicht neun Seiten
        neu = dict(alt, gemessen=jetzt, hinweis="Eigenes Netz ohne Verbindung, nichts eingetragen.")
    else:
        neu = dict(gemessen=jetzt, seit=alt.get("seit") or jetzt, seiten=seiten, ausfaelle=nachfuehren(alt.get("ausfaelle", []), seiten, jetzt))
    pathlib.Path(sys.argv[2]).write_text(json.dumps(neu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print({s: m["farbe"] for s, m in neu.get("seiten", {}).items()})


if __name__ == "__main__":
    main()
