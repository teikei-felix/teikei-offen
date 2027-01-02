#!/usr/bin/env python3
# Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 01.01.2027
"""Trägt einen Prüfgang ein.   eintragen.py <ordner mit altem Stand> <neuer ordner> <ergebnis.json>
funktion.json   jetziger Stand: je Ort geprüfte Seiten und Befunde, je Befund «seit» (erstmals gesehen)
verlauf.json    je Gang und Ort [Seiten, rot, gelb], höchstens 800 Gänge"""
import json, pathlib, sys

ROT = {"oeffnet", "haengt", "klappt", "link", "navigator", "suche", "wackelt"}


def zusammen(alt, neu):
    seit = {(u, b["art"], b["was"]): b["seit"] for o in alt.get("orte", {}).values() for u, l in o["befunde"].items() for b in l}
    for k, o in neu["orte"].items():
        if o.get("abgebrochen") and k in alt.get("orte", {}):   # kein Ergebnis ist kein gutes Ergebnis: der alte Stand bleibt
            neu["orte"][k] = dict(alt["orte"][k], abgebrochen=o["abgebrochen"])
            continue
        besucht = set(o.pop("besucht", []))
        if o.get("nicht_geschafft"):   # Gang war zu kurz: Was er nicht besucht hat, behält seinen alten Befund
            for u, l in alt.get("orte", {}).get(k, {}).get("befunde", {}).items():
                if u not in besucht:
                    o["befunde"].setdefault(u, [dict(b) for b in l])
        for u, l in o["befunde"].items():
            for b in l:
                b["seit"] = seit.get((u, b["art"], b["was"]), neu["von"])
    for k, o in alt.get("orte", {}).items():
        neu["orte"].setdefault(k, o)
    neu["voll"] = alt.get("voll", "2000-01-01") if neu.pop("teil", False) else neu["von"]   # wann zuletzt alles durchging
    return neu


def zaehlen(o):
    alle = [b["art"] in ROT for l in o["befunde"].values() for b in l]
    return [o["seiten"], sum(alle), len(alle) - sum(alle)]


def main(alt, aus, erg):
    lies = lambda p, s: json.loads(p.read_text(encoding="utf-8")) if p.exists() else s
    neu = zusammen(lies(alt / "funktion.json", {}), lies(erg, None))
    verlauf = (lies(alt / "verlauf.json", []) + [dict(von=neu["von"], bis=neu["bis"], orte={k: zaehlen(o) for k, o in neu["orte"].items()})])[-800:]
    aus.mkdir(exist_ok=True)
    (aus / "funktion.json").write_text(json.dumps(neu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (aus / "verlauf.json").write_text(json.dumps(verlauf, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(verlauf[-1], ensure_ascii=False))


if __name__ == "__main__":
    main(*map(pathlib.Path, sys.argv[1:4]))
