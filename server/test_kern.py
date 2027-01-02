#!/usr/bin/env python3
"""Prüft kern.py über echte Anfragen auf dem eigenen Rechner, mit erfundenen Menschen. Aufruf: python3 -B test_kern.py"""
import base64
import http.client
import io
import json
import os
import random
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kern as K  # noqa: E402
import zugang as Z  # noqa: E402

WIKI = "https://wiki.teikei.us"


def bild(art="JPEG", groesse=(3000, 1500), gps=True, motiv=1, guete=75):
    """Erfundenes Motiv aus Flecken: gleiche Nummer, gleiches Bild."""
    z = random.Random(motiv)
    b = Image.frombytes("RGB", (12, 8), bytes(z.randrange(256) for _ in range(288))).resize(groesse, Image.BICUBIC)
    aus, exif = io.BytesIO(), Image.Exif()
    if gps:
        exif[0x0110] = "GEHEIMKAMERA"
        exif.get_ifd(0x8825)[1] = "N"
    b.save(aus, art, exif=exif, quality=guete)
    return aus.getvalue()


def html(titel="Hof Beispiel", stamm=None):
    s = f'<script type="application/json" id="stammdaten">{json.dumps(stamm)}</script>' if stamm is not None else ""
    return f"<!doctype html><html><head><title>{titel}</title>{s}</head><body>Hallo</body></html>".encode()


class Basis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.zeit = 1_800_000_000.0
        K.PLATZ_RESERVE = K.GLEICH_LANG = 0
        e = {**K.einstellung(), "ordner": self.tmp.name, "port": 0, "adresse": "https://server.test", "herkunft": [WIKI], "smtp": ""}
        self.s, self.k = K.dienst(e)
        self.k.uhr = lambda: self.zeit
        threading.Thread(target=self.s.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.absender = 0

    def tearDown(self):
        self.s.shutdown()
        self.s.server_close()
        self.tmp.cleanup()

    def ruf(self, m, weg, koerper=None, wort="", kopf=None, roh=False):
        c = http.client.HTTPConnection("127.0.0.1", self.s.server_address[1], timeout=20)
        self.absender += 1
        h = {"X-Forwarded-For": f"10.0.{self.absender // 250}.{self.absender % 250}", **({"Authorization": f"Bearer {wort}"} if wort else {}), **(kopf or {})}
        c.request(m, weg, json.dumps(koerper) if isinstance(koerper, dict) else koerper, h)
        a = c.getresponse()
        d = a.read()
        c.close()
        return (a.status, d, a.headers) if roh else (a.status, json.loads(d) if d else {})

    def post_code(self, mail):
        with self.k.db() as c:
            z = c.execute("SELECT code FROM post WHERE an=? AND art='code'", (mail,)).fetchone()
        return z and z[0]

    def mensch(self, name, admin=False):
        mail, e = f"{name}@beispiel.test", self.k.einladen(rolle="admin" if admin else "mitglied")
        self.assertEqual(self.ruf("POST", "/api/code", {"mail": mail, "einladung": e})[0], 200)
        z, d = self.ruf("POST", "/api/anmelden", {"mail": mail, "code": self.post_code(mail), "einladung": e, "name": name})
        self.assertEqual(z, 200, d)
        if admin:
            self.stark(d["schluessel"])
        return d["schluessel"]

    def stark(self, wort):
        """Zweiter Faktor wie mit einer echten Code-App. Gibt den geheimen Schlüssel der App."""
        a = self.ruf("POST", "/api/zugang/app", {}, wort)[1]
        geheim = base64.b32decode(a["geheim"].replace(" ", ""))
        z, d = self.ruf("PUT", "/api/zugang/app", {"code": Z.app_code(geheim, int(self.zeit // 30))}, wort)
        self.assertEqual((z, len(d["notcodes"])), (200, 10))
        return geheim

    def neu_anmelden(self, name):
        m = f"{name}@beispiel.test"
        return self.ruf("POST", "/api/anmelden", {"mail": m, "code": self.k.code(m, selbst=True)})[1]["schluessel"]


class Pruefung(Basis):
    # --- Anmeldung
    def test_ohne_einladung_kein_konto_und_gleiche_antwort(self):
        self.mensch("anna")
        fremd = self.ruf("POST", "/api/code", {"mail": "fremd@beispiel.test"})
        bekannt = self.ruf("POST", "/api/code", {"mail": "anna@beispiel.test"})
        self.assertEqual(fremd, bekannt)
        self.assertIsNone(self.post_code("fremd@beispiel.test"))
        self.assertTrue(self.post_code("anna@beispiel.test"))

    def test_einladung_gilt_einmal_und_laeuft_ab(self):
        e = self.k.einladen()
        for mail, soll in (("a@beispiel.test", 200), ("b@beispiel.test", 403)):
            code = self.k.code(mail, selbst=True)
            self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": mail, "code": code, "einladung": e, "name": "X"})[0], soll)
        e = self.k.einladen()
        self.zeit += K.GILT_EINLADUNG + 1
        code = self.k.code("c@beispiel.test", selbst=True)
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": "c@beispiel.test", "code": code, "einladung": e, "name": "X"})[0], 403)

    def test_code_ablaufen_wiederholen_und_schreibweise(self):
        self.mensch("anna")
        m = "anna@beispiel.test"
        code = self.k.code(m, selbst=True)
        self.assertEqual(len(code), 12)
        self.zeit += K.GILT_CODE + 1
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": code})[0], 401)
        code = self.k.code(m, selbst=True)
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": f" {code[:3]} {code[3:6]}-{code[6:]} "})[0], 200)
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": code})[0], 401, "ein Code gilt einmal")

    def test_niemand_sperrt_andere_aus(self):
        """Fremde bestellen und raten ununterbrochen: Die Person kommt zu jeder Zeit hinein, und ihr Postfach bleibt leer genug."""
        self.mensch("anna")
        self.zeit += 7200
        m, briefe = "anna@beispiel.test", []
        for minute in range(6 * 60):
            self.zeit += 60
            for _ in range(3):
                self.k.code(m)
            self.k.post_senden(lambda an, code: briefe.append((self.zeit, code)))
            with self.assertRaises(K.Nein):
                self.k.anmelden(m, f"{minute:012d}")
            with self.k.db() as c:
                self.assertTrue(c.execute("SELECT 1 FROM code WHERE mail=? AND abdruck=? AND bis>?", (m, self.k.abdruck("code", m, briefe[-1][1]), self.zeit + 30 * 60)).fetchone(), "der letzte Code im Postfach gilt noch lange")
        self.assertLessEqual(len(briefe), 6 * 6)
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": briefe[-1][1]})[0], 200)

    def test_unmoegliche_adressen_und_ein_kaputter_brief(self):
        for m in ("(?=):!:@[1].ch", "a@b", "a..b@c.ch", ".a@b.ch", "a@-b.ch", "a@b.ch\nBcc: x@y.ch", "ä@b.ch", "a" * 65 + "@b.ch", "a@b.c"):
            self.assertEqual(self.ruf("POST", "/api/code", {"mail": m, "einladung": self.k.einladen()})[0], 400, m)
        for n in ("anna", "bert"):
            self.mensch(n)
            self.ruf("POST", "/api/code", {"mail": n + "@beispiel.test"})
        raus = []

        def senden(an, code):
            if an.startswith("anna"):
                raise IndexError("x")
            raus.append(an)
        self.k.post_senden(senden)
        self.assertEqual(raus, ["bert@beispiel.test"])

    def test_stand_verraet_kein_konto(self):
        self.mensch("anna")
        vor = self.ruf("GET", "/stand")[1]
        self.ruf("POST", "/api/code", {"mail": "anna@beispiel.test"})
        nach = self.ruf("GET", "/stand")[1]
        self.assertEqual({**vor, "frei_gb": 0}, {**nach, "frei_gb": 0})
        K.GLEICH_LANG = 0.2
        for m in ("anna", "fremd"):
            an = time.monotonic()
            self.ruf("POST", "/api/code", {"mail": m + "@beispiel.test"})
            self.assertGreaterEqual(time.monotonic() - an, 0.2)

    def test_bremse_je_absender(self):
        k = {"X-Forwarded-For": "1.2.3.4, 9.9.9.9"}
        z = [self.ruf("POST", "/api/code", {"mail": "x@beispiel.test"}, kopf=k)[0] for _ in range(11)]
        self.assertEqual(z.count(429) >= 1, True)
        self.assertEqual(self.ruf("POST", "/api/code", {"mail": "x@beispiel.test"}, kopf={"X-Forwarded-For": "1.2.3.4, 8.8.8.8"})[0], 200)

    def test_bremse_zaehlt_ganze_netze(self):
        b = K.Bremse()
        self.assertEqual([b.darf_netz(f"2001:db8:0:1::{i:x}", "code", 10) for i in range(1, 13)], [True] * 10 + [False] * 2, "ein Anschluss")
        b = K.Bremse()
        self.assertEqual(sum(b.darf_netz(f"2001:db8:0:{i:x}::1", "code", 10) for i in range(1, 201)), 50, "ein Anbieter mit vielen Anschlüssen")
        b = K.Bremse()
        self.assertEqual(sum(b.darf_netz(f"::ffff:1.2.3.{i}", "code", 1) for i in range(4)), 4, "IPv4 zählt einzeln")

    def test_admin_schliesst_aus_und_laesst_wieder_zu(self):
        a, w = self.mensch("admin", True), self.mensch("anna")
        self.ruf("PUT", "/api/seiten/hof", html(), w)
        self.ruf("POST", "/api/seiten/hof/einreichen", {}, w)
        f = self.ruf("GET", "/api/seiten", wort=a)[1]["eingereicht"][0]["fassung"]
        self.ruf("POST", "/api/seiten/hof/freigeben", {"fassung": f}, a)
        fid = self.ruf("POST", "/api/alben/x?ohne_kinder=ja", bild(), w)[1]["id"]
        m = {x["name"]: x for x in self.ruf("GET", "/api/menschen", wort=a)[1]["menschen"]}
        self.assertEqual(self.ruf("GET", "/api/menschen", wort=w)[0], 403)
        self.assertEqual(self.ruf("PUT", "/api/menschen/" + m["anna"]["id"], {"rolle": "admin"}, w)[0], 403)
        self.assertEqual(self.ruf("PUT", "/api/menschen/" + m["admin"]["id"], {"rolle": "mitglied"}, a)[1]["fehler"], "selbst")
        weg = "/api/menschen/" + m["anna"]["id"]
        self.assertEqual(self.ruf("PUT", weg, {"rolle": "aus"}, a)[0], 200)
        self.assertEqual([self.ruf("GET", "/api/ich", wort=w)[0], self.ruf("GET", "/s/hof")[0], self.ruf("GET", "/api/fotos/" + fid, wort=a)[0], len(self.ruf("GET", "/api/alben/x", wort=a)[1]["fotos"]), len(self.ruf("GET", "/api/kosmos")[1]["seiten"])], [401, 404, 404, 0, 0])
        self.ruf("POST", "/api/code", {"mail": "anna@beispiel.test", "einladung": self.k.einladen()})
        self.assertIsNone(self.post_code("anna@beispiel.test"))
        self.assertEqual(self.ruf("PUT", weg, {"rolle": "mitglied"}, a)[0], 200)
        self.assertEqual(self.ruf("GET", "/s/hof", roh=True)[0], 200)
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 401, "alte Anmeldung lebt nicht wieder auf")

    def test_anmeldung_endet_nach_vier_wochen_und_beim_abmelden(self):
        w = self.mensch("anna")
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 200)
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w + "x")[0], 401)
        self.zeit += K.GILT_ANMELDUNG + 1
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 401)
        w = self.mensch("bert")
        self.ruf("POST", "/api/abmelden", {}, wort=w)
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 401)

    def test_ohne_anmeldung_geht_nichts(self):
        for m, weg in (("GET", "ich"), ("DELETE", "ich"), ("GET", "ich/daten"), ("PUT", "ich/zustimmungen"), ("POST", "einladungen"), ("GET", "nachrichten"), ("GET", "seiten"),
                       ("PUT", "seiten/hof"), ("DELETE", "seiten/hof"), ("POST", "seiten/hof/freigeben"), ("GET", "alben"), ("GET", "alben/x"), ("POST", "alben/x"), ("GET", "fotos/x"),
                       ("DELETE", "fotos/x"), ("PUT", "fotos/x/sperre")):
            self.assertEqual(self.ruf(m, "/api/" + weg)[0], 401, (m, weg))

    def test_mitglied_hat_drei_einladungen_und_macht_keine_admins(self):
        w = self.mensch("anna")
        self.assertEqual(self.ruf("POST", "/api/einladungen", {"rolle": "admin"}, w)[0], 403)
        self.assertEqual([self.ruf("POST", "/api/einladungen", {}, w)[0] for _ in range(4)], [200, 200, 200, 429])
        w, e = self.mensch("bert"), None
        for i in range(3):
            e = self.ruf("POST", "/api/einladungen", {}, w)[1]["einladung"]
            m = f"gast{i}@beispiel.test"
            self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": self.k.code(m, selbst=True), "einladung": e, "name": "G"})[0], 200)
        self.assertEqual(self.ruf("POST", "/api/einladungen", {}, w)[0], 429, "eingelöste zählen mit")
        self.k.e["konten"] = 5
        m = "zuviel@beispiel.test"
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": self.k.code(m, selbst=True), "einladung": self.k.einladen(), "name": "G"})[1]["fehler"], "voll")

    def test_zustimmungen_alle_nein_und_einzeln(self):
        w = self.mensch("anna")
        self.assertEqual(set(self.ruf("GET", "/api/ich", wort=w)[1]["zustimmungen"].values()), {False})
        self.assertEqual(self.ruf("PUT", "/api/ich/zustimmungen", {"fotos": True}, w)[0], 200)
        self.assertEqual([z for z, j in self.ruf("GET", "/api/ich", wort=w)[1]["zustimmungen"].items() if j], ["fotos"])
        self.assertEqual(self.ruf("PUT", "/api/ich/zustimmungen", {"fotos": "ja"}, w)[0], 400)

    def test_nichts_im_klartext(self):
        w, e = self.mensch("anna"), self.k.einladen()
        code = self.k.code("anna@beispiel.test", selbst=True)
        with self.k.db() as c:
            alles = "\n".join(c.iterdump())
        for geheim in (w, e, f"'{code}'"):
            self.assertNotIn(geheim, alles)

    # --- Webseiten
    def test_seite_vom_entwurf_bis_oeffentlich(self):
        a, w, f = self.mensch("admin", True), self.mensch("anna"), self.mensch("bert")
        stamm = {"produzent": {"name": "Hof Beispiel"}}
        self.assertEqual(self.ruf("PUT", "/api/seiten/hof-beispiel", html(stamm=stamm), w)[1]["stammdaten"], stamm)
        self.assertEqual(self.ruf("GET", "/s/hof-beispiel")[0], 404)
        self.assertEqual(self.ruf("GET", "/api/seiten/hof-beispiel", wort=w, roh=True)[0], 200)
        self.assertEqual(self.ruf("GET", "/api/seiten/hof-beispiel", wort=f)[0], 404)
        self.assertEqual(self.ruf("GET", "/api/seiten/hof-beispiel", wort=a)[0], 404, "Entwürfe sieht auch admin nicht")
        self.assertEqual(self.ruf("PUT", "/api/seiten/hof-beispiel", html(), f)[0], 409)
        self.assertEqual(self.ruf("POST", "/api/seiten/hof-beispiel/einreichen", {}, w)[0], 200)
        self.assertEqual(self.ruf("POST", "/api/seiten/hof-beispiel/freigeben", {}, w)[0], 403)
        fassung = self.ruf("GET", "/api/seiten", wort=a)[1]["eingereicht"][0]["fassung"]
        self.ruf("PUT", "/api/seiten/hof-beispiel", html("Getauscht", stamm), w)
        self.ruf("POST", "/api/seiten/hof-beispiel/einreichen", {}, w)
        self.assertEqual(self.ruf("POST", "/api/seiten/hof-beispiel/freigeben", {"fassung": fassung}, a)[0], 409, "untergeschobene Fassung")
        fassung = self.ruf("GET", "/api/seiten", wort=a)[1]["eingereicht"][0]["fassung"]
        self.assertEqual(self.ruf("POST", "/api/seiten/hof-beispiel/freigeben", {"fassung": fassung}, a)[0], 200)
        z, d, h = self.ruf("GET", "/s/hof-beispiel", roh=True)
        self.assertEqual(z, 200)
        self.assertIn(b"Getauscht", d)
        self.assertNotIn(b"stammdaten", d)
        self.assertIn("sandbox", h["Content-Security-Policy"])
        for offen in ("allow-same-origin", "allow-scripts", "allow-forms", "script-src", "unsafe-eval"):
            self.assertNotIn(offen, h["Content-Security-Policy"])
        kosmos = self.ruf("GET", "/api/kosmos")[1]["seiten"]
        self.assertEqual(set(kosmos[0]), {"name", "titel", "zeit", "adresse"}, "Stammdaten sind nicht öffentlich")
        self.ruf("PUT", "/api/seiten/hof-beispiel", html("Dritte"), w)
        self.assertIn(b"Getauscht", self.ruf("GET", "/s/hof-beispiel", roh=True)[1], "Änderung wird nicht von selbst öffentlich")
        self.ruf("POST", "/api/seiten/hof-beispiel/zurueckziehen", {}, w)
        self.assertEqual(self.ruf("GET", "/s/hof-beispiel")[0], 404)
        self.assertEqual(len(os.listdir(os.path.join(self.tmp.name, "seiten"))), 1, "keine verwaisten Dateien")

    def test_admin_schaut_genau_eine_fassung_an(self):
        a, w = self.mensch("admin", True), self.mensch("anna")
        self.ruf("PUT", "/api/seiten/hof", html("Eins"), w)
        self.assertEqual(self.ruf("POST", "/api/seiten/hof/ansehen", {}, a)[0], 404, "Entwurf")
        self.ruf("POST", "/api/seiten/hof/einreichen", {}, w)
        self.assertEqual(self.ruf("GET", "/api/seiten", wort=a)[1]["eingereicht"][0]["von"], "anna")
        self.assertEqual(self.ruf("POST", "/api/seiten/hof/ansehen", {}, w)[0], 403)
        d = self.ruf("POST", "/api/seiten/hof/ansehen", {}, a)[1]
        z, inhalt, h = self.ruf("GET", d["adresse"], roh=True)
        self.assertIn(b"Eins", inhalt)
        self.assertIn("sandbox", h["Content-Security-Policy"])
        self.assertEqual(self.ruf("GET", "/ansehen/falsch")[0], 404)
        self.assertEqual(self.ruf("POST", "/api/seiten/hof/freigeben", {"fassung": d["fassung"]}, a)[0], 200)
        self.zeit += 301
        self.assertEqual(self.ruf("GET", d["adresse"])[0], 404, "abgelaufen")
        self.ruf("PUT", "/api/seiten/hof", html("Zwei"), w)
        self.ruf("POST", "/api/seiten/hof/einreichen", {}, w)
        d = self.ruf("POST", "/api/seiten/hof/ansehen", {}, a)[1]
        self.assertEqual(self.ruf("POST", "/api/seiten/hof/zurueckgeben", {"fassung": d["fassung"]}, w)[0], 403)
        self.assertEqual(self.ruf("POST", "/api/seiten/hof/zurueckgeben", {"fassung": d["fassung"], "satz": "Das Bild\nfehlt."}, a)[0], 200)
        self.assertIn(b"Eins", self.ruf("GET", "/s/hof", roh=True)[1], "das Öffentliche bleibt")
        self.assertEqual(self.ruf("GET", "/api/nachrichten", wort=w)[1]["nachrichten"][0]["text"], "Das Bild fehlt.")

    def test_seite_ist_still(self):
        w = self.mensch("anna")
        for x in ("<script>1</script>", "<script src=x></script>", "<script type='module'>1</script>", "<img src=x onerror=1>", "<a href=' java\nscript:1'>x</a>", "<meta http-equiv=refresh content='0;url=//x'>",
                  "<iframe></iframe>", "<form></form>", "<input>", "<base href=//x>", "<link rel=stylesheet href=//x>", "<svg><a xlink:href='javascript:1'></a></svg>"):
            self.assertEqual(self.ruf("PUT", "/api/seiten/hof", html().replace(b"Hallo", x.encode()), w)[1].get("fehler"), "skript", x)
        self.assertEqual(self.ruf("PUT", "/api/seiten/hof", html(stamm={"a": 1}).replace(b"Hallo", b"<style>@media(max-width:600px){p::before{content:'Bitte neu \\61nmelden'}}</style><p hidden>Spaeter</p><a href='https://hof.example' target=_blank>Hof</a><button>x</button>"), w)[0], 200)
        for x in ("<fo<script type='application/json'>1</script>rm><input>", "<scr<script type='application/json'></script>ipt>1</scr<script type='application/json'></script>ipt>"):
            self.assertEqual(self.ruf("PUT", "/api/seiten/hof", html().replace(b"Hallo", x.encode()), w)[1].get("fehler"), "skript", x)
        a = self.mensch("admin", True)
        self.ruf("POST", "/api/seiten/hof/einreichen", {}, w)
        d = self.ruf("POST", "/api/seiten/hof/ansehen", {}, a)[1]
        self.assertEqual(d["links"], ["https://hof.example"])
        for t in ("Bitte neu anmelden", "Spaeter", "Hof Beispiel", "Hof"):
            self.assertIn(t, d["texte"])

    def test_langsame_sperren_niemanden_aus(self):
        K.FRIST_KURZ = 2
        offen = []
        try:
            for i in range(60):
                c = socket.create_connection(self.s.server_address)
                c.sendall(b"POST /api/code HTTP/1.1\r\nHost: x\r\nX-Forwarded-For: 2001:db8::%x\r\nContent-Length: 50\r\n\r\n{" % (i + 1))
                offen.append(c)
            time.sleep(0.5)
            self.assertLessEqual(sum(n for w, n in self.s.RequestHandlerClass.bremse.offen.items() if w.startswith("offen")), K.JE_ANSCHLUSS)
            an = time.monotonic()
            self.assertEqual(self.ruf("GET", "/stand")[0], 200)
            self.assertLess(time.monotonic() - an, 1)
            for _ in range(5):                           # Tröpfeln verlängert die Frist nicht
                time.sleep(1.5)
                for c in offen:
                    try:
                        c.sendall(b" ")
                    except OSError:
                        pass
            self.assertEqual(sum(self.s.RequestHandlerClass.bremse.offen.values()), 0, "alle Langsamen sind weg")
        finally:
            K.FRIST_KURZ = 10
            [c.close() for c in offen]

    def test_eigene_adresse_fuer_seiten(self):
        self.k.e["seiten"] = self.k.seiten_adresse = "https://seiten.test"
        a = self.mensch("admin", True)
        self.ruf("PUT", "/api/seiten/hof", html(), a)
        self.ruf("POST", "/api/seiten/hof/einreichen", {}, a)
        d = self.ruf("POST", "/api/seiten/hof/ansehen", {}, a)[1]
        self.assertTrue(d["adresse"].startswith("https://seiten.test/ansehen/"))
        weg, hier = d["adresse"][len("https://seiten.test"):], {"Host": "seiten.test"}
        self.assertEqual(self.ruf("GET", weg)[0], 404)
        h = self.ruf("GET", weg, kopf=hier, roh=True)
        self.assertEqual(h[0], 200)
        self.assertIn("frame-ancestors https://server.test", h[2]["Content-Security-Policy"])
        self.ruf("POST", "/api/seiten/hof/freigeben", {"fassung": d["fassung"]}, a)
        self.assertEqual(self.ruf("GET", "/api/kosmos")[1]["seiten"][0]["adresse"], "https://seiten.test/s/hof")
        self.assertEqual([self.ruf("GET", "/s/hof", kopf=hier, roh=True)[0], self.ruf("GET", "/s/hof")[0]], [200, 404])
        for x in ("/verwaltung", "/stand", "/api/kosmos"):
            self.assertEqual([self.ruf("GET", x, kopf=hier)[0], self.ruf("GET", x, roh=True)[0]], [404, 200], x)
        self.assertIn("frame-src https://seiten.test;", self.ruf("GET", "/verwaltung", roh=True)[2]["Content-Security-Policy"])

    def test_seite_weist_falsches_ab(self):
        w = self.mensch("anna")
        for name in ("..%2Fkern.db", "Hof", "-hof", "api", "a" * 80):
            self.assertEqual(self.ruf("PUT", f"/api/seiten/{name}", html(), w)[0], 400, name)
        self.assertEqual(self.ruf("PUT", "/api/seiten/hof", b"\xff\xfe<html", w)[0], 400)
        self.assertEqual(self.ruf("PUT", "/api/seiten/hof", b'<html><script id="stammdaten">{kaputt</script></html>', w)[0], 400)
        self.assertEqual(self.ruf("PUT", "/api/seiten/hof", kopf={"Content-Length": str(K.MAX_SEITE + 1)}, wort=w)[0], 413)
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, "seiten")), [])

    # --- Fotos
    def test_foto_ohne_ort_und_geraet(self):
        w = self.mensch("anna")
        roh = bild()
        self.assertIn(b"GEHEIMKAMERA", roh)
        z, d = self.ruf("POST", "/api/alben/event-1?ohne_kinder=ja", roh, w)
        self.assertEqual((z, d["breite"], d["hoehe"]), (201, 2000, 1000))
        z, f, h = self.ruf("GET", f"/api/fotos/{d['id']}", wort=w, roh=True)
        self.assertNotIn(b"GEHEIMKAMERA", f)
        self.assertEqual(len(Image.open(io.BytesIO(f)).getexif()), 0)
        self.assertEqual(h["Cache-Control"], "no-store")

    def test_jede_person_sperrt_sofort(self):
        a, b, c = self.mensch("anna"), self.mensch("bert"), self.mensch("cleo")
        fid = self.ruf("POST", "/api/alben/event-1?ohne_kinder=ja", bild(), a)[1]["id"]
        self.assertEqual(self.ruf("PUT", f"/api/fotos/{fid}/sperre", b"", b)[0], 200)
        for w in (a, b, c):
            self.assertEqual(self.ruf("GET", f"/api/fotos/{fid}", wort=w)[0], 404)
            self.assertEqual(self.ruf("GET", "/api/alben/event-1", wort=w)[1]["fotos"], [])
        for w in (a, c):
            self.assertEqual(self.ruf("DELETE", f"/api/fotos/{fid}/sperre", wort=w)[0], 404, "nur wer gesperrt hat, nimmt zurück")
        n = self.ruf("GET", "/api/nachrichten", wort=a)
        self.assertEqual(n[1]["nachrichten"][0]["art"], "foto-gesperrt")
        self.assertNotIn("bert", json.dumps(n))
        self.assertEqual(self.ruf("GET", "/api/alben/event-1", wort=b)[1]["von_mir_gesperrt"], [fid])
        self.assertEqual(self.ruf("DELETE", f"/api/fotos/{fid}/sperre", wort=b)[0], 200)
        self.assertEqual(self.ruf("GET", f"/api/fotos/{fid}", wort=c, roh=True)[0], 200)
        self.ruf("PUT", f"/api/fotos/{fid}/sperre", b"", b)
        self.assertEqual(self.ruf("DELETE", "/api/ich", wort=b)[0], 200)
        self.assertEqual(self.ruf("GET", f"/api/fotos/{fid}", wort=c)[0], 404, "gesperrt bleibt gesperrt, auch ohne Konto")

    def test_mehrere_sperren_und_kein_zweiter_versuch(self):
        a, b, c = self.mensch("anna"), self.mensch("bert"), self.mensch("cleo")
        neu = lambda w, d, album="x": self.ruf("POST", f"/api/alben/{album}?ohne_kinder=ja", d, w)      # noqa: E731
        fid, kopie = neu(a, bild())[1]["id"], neu(c, bild(groesse=(1500, 750)))[1]["id"]
        anders = neu(a, bild(motiv=2))[1]["id"]
        for w in (a, b):                                 # zuerst die hochladende Person selbst, dann eine zweite
            self.assertEqual(self.ruf("PUT", f"/api/fotos/{fid}/sperre", b"", w)[0], 200)
        self.assertEqual(self.ruf("DELETE", f"/api/fotos/{fid}/sperre", wort=a)[0], 200)
        for f, soll in ((fid, 404), (kopie, 404), (anders, 200)):
            self.assertEqual(self.ruf("GET", f"/api/fotos/{f}", wort=a, roh=True)[0], soll, "Kopie geht mit, anderes Bild bleibt")
        for d in (bild(), bild(guete=40), bild(groesse=(1200, 600)), bild("PNG", (900, 450))):
            self.assertEqual(neu(c, d, "anderes-album")[1].get("fehler"), "gesperrt")
        self.assertEqual(neu(c, bild(motiv=3))[0], 201)
        self.ruf("DELETE", f"/api/fotos/{fid}", wort=a)
        self.ruf("DELETE", f"/api/fotos/{kopie}", wort=c)
        self.assertEqual(neu(a, bild())[1].get("fehler"), "gesperrt", "löschen und nochmals hochladen ist kein Ausweg")

    def test_viele_langsame_leser(self):
        w = self.mensch("anna")
        self.ruf("PUT", "/api/seiten/hof", html() + b" " * 20_000_000, w)

        def rss():
            with open("/proc/self/statm") as f:
                return int(f.read().split()[1]) * 4096
        vor, offen = rss(), []
        for _ in range(30):
            c = socket.create_connection(self.s.server_address)
            c.sendall(f"GET /api/seiten/hof HTTP/1.1\r\nHost: x\r\nX-Forwarded-For: 10.9.9.{len(offen)}\r\nAuthorization: Bearer {w}\r\n\r\n".encode())
            offen.append(c)
        [c.recv(100) for c in offen]
        self.assertLess(rss() - vor, 60_000_000)
        [c.close() for c in offen]

    def test_foto_weist_falsches_ab(self):
        w = self.mensch("anna")
        self.assertEqual(self.ruf("POST", "/api/alben/x", bild(), w)[1]["fehler"], "kinder")
        for daten in (b"", b"kein bild", bild()[:500], html(), bild("GIF", (20, 20), False)):
            self.assertEqual(self.ruf("POST", "/api/alben/x?ohne_kinder=ja", daten, w)[0], 400)
        self.assertEqual(self.ruf("POST", "/api/alben/x?ohne_kinder=ja", bild("PNG", (9000, 9000), False), w)[0], 413)
        b = self.mensch("bert")
        fid = self.ruf("POST", "/api/alben/x?ohne_kinder=ja", bild(), w)[1]["id"]
        self.assertEqual(self.ruf("DELETE", f"/api/fotos/{fid}", wort=b)[0], 404)
        self.assertEqual(self.ruf("DELETE", f"/api/fotos/{fid}", wort=w)[0], 200)
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, "fotos")), [])

    def test_hochladen_waehrend_das_konto_geht(self):
        w = self.mensch("anna")
        k = self.k.wer(w)
        self.ruf("DELETE", "/api/ich", wort=w)
        for f in (lambda: self.k.seite_sichern(k, "hof", html()), lambda: self.k.foto_neu(k, "x", bild(), True), lambda: self.k.einladen(k), lambda: self.k.zustimmen(k, {"fotos": True}), lambda: self.k.sperren(k, "x", True)):
            with self.assertRaises(K.Nein) as n:
                f()
            self.assertEqual(n.exception.zahl, 401)
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, "seiten")) + os.listdir(os.path.join(self.tmp.name, "fotos")), [])

    def test_konto_loeschen_nimmt_alles_mit(self):
        a, w = self.mensch("admin", True), self.mensch("anna")
        self.ruf("PUT", "/api/seiten/anna-hof", html(), w)
        self.ruf("POST", "/api/seiten/anna-hof/einreichen", {}, w)
        self.ruf("POST", "/api/alben/x?ohne_kinder=ja", bild(), w)
        self.assertEqual(len(self.ruf("GET", "/api/ich/daten", wort=w)[1]["fotos"]), 1)
        self.assertEqual(self.ruf("DELETE", "/api/ich", wort=w)[0], 200)
        raus = []
        with unittest.mock.patch.object(self.k, "_smtp", lambda *a: raus.append(a[:3])):
            self.k.post_senden()
        self.assertEqual([a for a in raus if a[0].startswith("anna")], [("anna@beispiel.test", "", "konto-weg")], "zum Abschied eine letzte Mail, sonst nichts mehr")
        with self.k.db() as c:
            self.assertNotIn("anna", "\n".join(c.iterdump()))
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, "seiten")) + os.listdir(os.path.join(self.tmp.name, "fotos")), [])
        self.assertEqual(self.ruf("DELETE", "/api/ich", wort=a)[1]["fehler"], "letzter-admin")

    # --- Betrieb
    def test_nur_das_wiki_darf_aus_dem_browser(self):
        self.assertEqual(self.ruf("OPTIONS", "/api/ich", kopf={"Origin": WIKI}, roh=True)[2]["Access-Control-Allow-Origin"], WIKI)
        self.assertIsNone(self.ruf("OPTIONS", "/api/ich", kopf={"Origin": "https://boese.test"}, roh=True)[2]["Access-Control-Allow-Origin"])
        self.assertIsNone(self.ruf("GET", "/api/kosmos", roh=True)[2]["Set-Cookie"])

    def test_post_kommt_nach_ausfall_und_verraet_nichts(self):
        self.mensch("anna")
        self.k.post_senden(lambda *a: None)
        self.ruf("POST", "/api/code", {"mail": "anna@beispiel.test"})
        raus = []

        def kaputt(*a):
            raise OSError("weg")
        self.k.post_senden(kaputt)
        self.k.post_senden(lambda *a: raus.append(a))
        self.assertEqual(raus, [], "wartet nach einem Fehler")
        self.zeit += 16
        self.k.post_senden(lambda *a: raus.append(a))
        self.k.post_senden(lambda *a: raus.append(a))
        self.assertEqual([a for a, _ in raus], ["anna@beispiel.test"], "genau einmal")

    def test_mail_mit_verschluesselung_und_ohne_fremdes(self):
        from unittest import mock
        self.k.e.update(smtp="mail.test", smtp_name="ab@sender.test", smtp_wort="geheim")
        with mock.patch.object(K.smtplib, "SMTP") as smtp:
            self.k._smtp("anna@beispiel.test", "123456789012")
        s = smtp.return_value.__enter__.return_value
        self.assertEqual([a[0] for a in s.method_calls], ["starttls", "login", "send_message"])
        m = s.send_message.call_args[0][0]
        self.assertEqual((m["To"], m["From"]), ("anna@beispiel.test", "TEIKEI <ab@sender.test>"))
        self.assertIn("123 456 789 012", m.get_body(("plain",)).get_content())
        self.assertNotIn("http", m.get_body(("plain",)).get_content(), "zum Code gehört kein Link")

    def test_sicherung_haelt_14_tage_und_schont_fremdes(self):
        w = self.mensch("anna")
        fid = self.ruf("POST", "/api/alben/x?ohne_kinder=ja", bild(), w)[1]["id"]
        with tempfile.TemporaryDirectory() as o, tempfile.TemporaryDirectory() as leer:
            da = lambda: os.listdir(os.path.join(o, "fotos"))      # noqa: E731
            for _ in range(20):
                self.zeit += K.TAG
                self.k.sichern(o)
            self.assertEqual(len(K.staende(o)), 15)
            self.zeit += K.TAG / 2
            self.assertEqual(self.ruf("GET", "/stand")[1]["gesichert_vor_tagen"], 0.5)
            self.ruf("DELETE", f"/api/fotos/{fid}", wort=self.neu_anmelden("anna"))
            self.k.sichern(o)
            self.assertEqual(da(), [fid], "ältere Stände brauchen es noch")
            fremd = K.Kern({**self.k.e, "ordner": leer}, lambda: self.zeit)
            vorher = sorted(os.listdir(o))
            with self.assertRaises(SystemExit):
                fremd.sichern(o)
            self.assertEqual((da(), sorted(os.listdir(o))), ([fid], vorher), "ein neuer Server rührt nichts an")
            for t in ("2000-01-01-000000", "2099-01-01-000000"):
                os.mkdir(os.path.join(self.tmp.name, "vorher-" + t))
            self.zeit += K.HALTEN + K.TAG
            self.k.sichern(o)
            self.assertEqual((da(), len(K.staende(o))), ([], 1), "nach 14 Tagen ist es wirklich weg")
            self.assertEqual([n for n in os.listdir(self.tmp.name) if n.startswith("vorher-")], ["vorher-2099-01-01-000000"])

    def test_zurueckspielen(self):
        a, w, b = self.mensch("admin", True), self.mensch("anna"), self.mensch("bert")
        neu = lambda wort, n: self.ruf("POST", "/api/alben/x?ohne_kinder=ja", bild(motiv=n), wort)[1]["id"]      # noqa: E731
        bleibt, spaeter_gesperrt, spaeter_weg, von_bert = neu(w, 1), neu(w, 2), neu(w, 3), neu(b, 4)
        for n in ("hof", "zurueck"):
            self.ruf("PUT", "/api/seiten/" + n, html(n), w)
            self.ruf("POST", f"/api/seiten/{n}/einreichen", {}, w)
            f = [x for x in self.ruf("GET", "/api/seiten", wort=a)[1]["eingereicht"] if x["name"] == n][0]["fassung"]
            self.ruf("POST", f"/api/seiten/{n}/freigeben", {"fassung": f}, a)
        with tempfile.TemporaryDirectory() as o, tempfile.TemporaryDirectory() as frisch:
            stand = self.k.sichern(o)
            self.ruf("PUT", f"/api/fotos/{spaeter_gesperrt}/sperre", b"", b)
            self.ruf("DELETE", f"/api/fotos/{spaeter_weg}", wort=w)
            self.ruf("POST", "/api/seiten/zurueck/zurueckziehen", {}, w)
            self.ruf("DELETE", "/api/ich", wort=b)
            self.zeit += 60
            for ordner, neuerer in ((self.tmp.name, False), (frisch, True)):      # derselbe Server, dann ein ganz neuer mit einer neueren Sicherung daneben
                if neuerer:
                    self.k.sichern(o)
                text = K.zurueckspielen({**self.k.e, "ordner": ordner}, stand)
                self.assertIn(" 0 Dateien fehlten", text)
                k = K.Kern({**self.k.e, "ordner": ordner}, lambda: self.zeit)
                with k.db() as c:
                    self.assertEqual([x[0] for x in c.execute("SELECT name FROM konto ORDER BY name")], ["admin", "anna"])
                    self.assertEqual(c.execute("SELECT count(*) FROM sitzung").fetchone()[0], 0)
                k.foto_lesen(bleibt).close()
                k.seite_lesen("hof")[0].close()
                for f in (spaeter_gesperrt, spaeter_weg, von_bert):
                    with self.assertRaises(K.Nein):
                        k.foto_lesen(f)
                with self.assertRaises(K.Nein):
                    k.seite_lesen("zurueck")
                self.assertEqual(sorted(os.listdir(os.path.join(ordner, "fotos"))), sorted([bleibt, spaeter_gesperrt]))

    def test_viele_gleichzeitig(self):
        w = self.mensch("anna")
        z = []
        t = [threading.Thread(target=lambda i=i: z.append(self.ruf("PUT", "/api/seiten/hof", html(f"T{i}"), w)[0])) for i in range(40)]
        [x.start() for x in t]
        [x.join() for x in t]
        self.assertEqual(z, [200] * 40)
        self.assertEqual(len(os.listdir(os.path.join(self.tmp.name, "seiten"))), 1)

    def test_einladung_nur_einmal_auch_gleichzeitig(self):
        e, z = self.k.einladen(), []
        codes = {f"p{i}@beispiel.test": self.k.code(f"p{i}@beispiel.test", selbst=True) for i in range(8)}
        t = [threading.Thread(target=lambda m=m, c=c: z.append(self.ruf("POST", "/api/anmelden", {"mail": m, "code": c, "einladung": e, "name": "P"})[0])) for m, c in codes.items()]
        [x.start() for x in t]
        [x.join() for x in t]
        self.assertEqual(sorted(z), [200] + [403] * 7)


if __name__ == "__main__":
    unittest.main()
