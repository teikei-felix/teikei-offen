"""python3 webseiten-puls/test_puls.py"""
import pathlib
import socket
import subprocess
import sys
import tempfile
import urllib.error

import puls

R, G = dict(farbe="rot", code=0, ms=12000, befund="Keine Antwort innert 12 Sekunden."), dict(farbe="gruen", code=200, ms=300)
T = ["2026-12-30T22:4%d:00+00:00" % i for i in range(5)] + ["2026-12-30T23:10:00+00:00"]
st, h = puls.weiter({}, {}, dict(a=G, b=G), T[0])
assert st["ausfaelle"] == [] and h["seit"] == T[0]
st, h = puls.weiter(st, h, dict(a=R, b=G), T[1])
st, h = puls.weiter(st, h, dict(a=R, b=G), T[2])
a = st["ausfaelle"][0]
assert len(st["ausfaelle"]) == 1 and a["davor"] == T[0] and a["von"] == T[1] and a["rot"] == 2 and a["bis"] is None
vorher = h
s2, h2 = puls.weiter(st, h, dict(a=R, b=R), T[3])        # alles rot: eigenes Netz, nichts zählen
assert h2 is vorher and s2["gemessen"] == T[2]
st, h = puls.weiter(st, h, dict(a=G, b=G), T[5])
assert h["ausfaelle"][0]["bis"] == T[5]
assert h["tage"] == {"2026-12-30": dict(a=[3, 2, 0, 300], b=[3, 0, 0, 900]), "2026-12-31": dict(a=[1, 0, 0, 300], b=[1, 0, 0, 300])}  # Tag nach Schweizer Zeit
st, h = puls.weiter(st, h, dict(a=G, b=G), "2027-01-20T00:00:00+00:00")
assert st["ausfaelle"] == [] and len(h["ausfaelle"]) == 1  # klein bleibt klein, die Historie behält alles
assert puls.grund(urllib.error.URLError(socket.gaierror())) == "Name nicht gefunden (DNS)."
assert puls.grund(urllib.error.URLError(TimeoutError())) == "Keine Antwort innert 12 Sekunden."
with tempfile.TemporaryDirectory() as d:                 # kaputter Stand: abbrechen, nie leer beginnen
    pathlib.Path(d, "webseiten.json").write_text("{")
    assert subprocess.run([sys.executable, puls.__file__, d, d + "/neu"], capture_output=True).returncode != 0
    assert not pathlib.Path(d, "neu").exists()
print("✅ alle Prüfungen bestanden")
