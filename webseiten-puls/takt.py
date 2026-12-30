#!/usr/bin/env python3
"""takt.py <letzter Stand> – «weiter=ja», wenn die letzte Messung mindestens acht Minuten her ist.
Ohne Wartezeit in der Umgebung «takt» folgten sich die Läufe pausenlos; dann steht hier «nein», und die Kette endet."""
import datetime as dt
import json
import sys

try:
    alt = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(json.load(open(sys.argv[1], encoding="utf-8"))["gemessen"])
    weiter = alt >= dt.timedelta(minutes=8)
except (OSError, ValueError, KeyError):
    weiter = False
print("weiter=" + ("ja" if weiter else "nein"))
