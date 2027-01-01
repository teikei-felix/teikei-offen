#!/usr/bin/env python3
"""Prüft kern.py über echte Anfragen auf dem eigenen Rechner, mit erfundenen Menschen. Aufruf: python3 -B test_kern.py"""
import http.client
import io
import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kern as K  # noqa: E402

WIKI = "https://wiki.teikei.us"


def bild(art="JPEG", groesse=(3000, 1500), gps=True):
    b, aus, exif = Image.new("RGB", groesse, (200, 120, 40)), io.BytesIO(), Image.Exif()
    if gps:
        exif[0x0110] = "GEHEIMKAMERA"
        exif.get_ifd(0x8825)[1] = "N"
    b.save(aus, art, exif=exif)
    return aus.getvalue()


def html(titel="Hof Beispiel", stamm=None):
    s = f'<script type="application/json" id="stammdaten">{json.dumps(stamm)}</script>' if stamm is not None else ""
    return f"<!doctype html><html><head><title>{titel}</title>{s}</head><body>Hallo</body></html>".encode()


class Pruefung(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.zeit = 1_800_000_000.0
        K.PLATZ_RESERVE = 0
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
            z = c.execute("SELECT code FROM post WHERE an=?", (mail,)).fetchone()
        return z and z[0]

    def mensch(self, name, admin=False):
        mail, e = f"{name}@beispiel.test", self.k.einladen(rolle="admin" if admin else "mitglied")
        self.assertEqual(self.ruf("POST", "/api/code", {"mail": mail, "einladung": e})[0], 200)
        z, d = self.ruf("POST", "/api/anmelden", {"mail": mail, "code": self.post_code(mail), "einladung": e, "name": name})
        self.assertEqual(z, 200, d)
        return d["schluessel"]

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

    def test_code_raten_ablaufen_wiederholen(self):
        self.mensch("anna")
        m = "anna@beispiel.test"
        code = self.k.code(m, selbst=True)
        falsch = "000000" if code != "000000" else "111111"
        for _ in range(K.VERSUCHE):
            self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": falsch})[0], 401)
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": code})[0], 401, "nach fünf falschen gilt auch der richtige nicht")
        code = self.k.code(m, selbst=True)
        self.zeit += K.GILT_CODE + 1
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": code})[0], 401)
        self.zeit += 3600
        code = self.k.code(m, selbst=True)
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": f" {code[:3]} {code[3:]} "})[0], 200)
        self.assertEqual(self.ruf("POST", "/api/anmelden", {"mail": m, "code": code})[0], 401, "ein Code gilt einmal")

    def test_hoechstens_fuenf_codes_je_stunde(self):
        self.mensch("anna")
        self.zeit += 3601
        self.assertEqual([bool(self.k.code("anna@beispiel.test", selbst=True)) for _ in range(6)], [True] * 5 + [False])

    def test_bremse_je_absender(self):
        k = {"X-Forwarded-For": "1.2.3.4, 9.9.9.9"}
        z = [self.ruf("POST", "/api/code", {"mail": "x@beispiel.test"}, kopf=k)[0] for _ in range(11)]
        self.assertEqual(z.count(429) >= 1, True)
        self.assertEqual(self.ruf("POST", "/api/code", {"mail": "x@beispiel.test"}, kopf={"X-Forwarded-For": "1.2.3.4, 8.8.8.8"})[0], 200)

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
        self.ruf("PUT", "/api/seiten/hof-beispiel", html("Getauscht"), w)
        self.ruf("POST", "/api/seiten/hof-beispiel/einreichen", {}, w)
        self.assertEqual(self.ruf("POST", "/api/seiten/hof-beispiel/freigeben", {"fassung": fassung}, a)[0], 409, "untergeschobene Fassung")
        fassung = self.ruf("GET", "/api/seiten", wort=a)[1]["eingereicht"][0]["fassung"]
        self.assertEqual(self.ruf("POST", "/api/seiten/hof-beispiel/freigeben", {"fassung": fassung}, a)[0], 200)
        z, d, h = self.ruf("GET", "/s/hof-beispiel", roh=True)
        self.assertEqual(z, 200)
        self.assertIn(b"Getauscht", d)
        self.assertIn("sandbox", h["Content-Security-Policy"])
        self.assertNotIn("allow-same-origin", h["Content-Security-Policy"])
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
        self.assertEqual(self.ruf("POST", "/api/seiten/hof/zurueckgeben", {"fassung": d["fassung"]}, a)[0], 200)
        self.assertIn(b"Eins", self.ruf("GET", "/s/hof", roh=True)[1], "das Öffentliche bleibt")
        self.assertEqual(self.ruf("GET", "/api/nachrichten", wort=w)[1]["nachrichten"][0]["art"], "seite-zurueckgegeben")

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

    def test_konto_loeschen_nimmt_alles_mit(self):
        a, w = self.mensch("admin", True), self.mensch("anna")
        self.ruf("PUT", "/api/seiten/hof", html(), w)
        self.ruf("POST", "/api/alben/x?ohne_kinder=ja", bild(), w)
        self.assertEqual(len(self.ruf("GET", "/api/ich/daten", wort=w)[1]["fotos"]), 1)
        self.assertEqual(self.ruf("DELETE", "/api/ich", wort=w)[0], 200)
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
            self.k._smtp("anna@beispiel.test", "123456")
        s = smtp.return_value.__enter__.return_value
        self.assertEqual([a[0] for a in s.method_calls], ["starttls", "login", "send_message"])
        m = s.send_message.call_args[0][0]
        self.assertEqual((m["To"], m["From"]), ("anna@beispiel.test", "TEIKEI <ab@sender.test>"))
        self.assertIn("123456", m.get_content())
        self.assertNotIn("http", m.get_content())

    def test_sicherung_laesst_sich_oeffnen(self):
        w = self.mensch("anna")
        fid = self.ruf("POST", "/api/alben/x?ohne_kinder=ja", bild(), w)[1]["id"]
        with tempfile.TemporaryDirectory() as o:
            for _ in range(16):
                self.zeit += 86400
                p = self.k.sichern(o)
            self.assertEqual(len([n for n in os.listdir(o) if n.endswith(".db")]), 14)
            self.assertEqual(os.listdir(os.path.join(o, "fotos")), [fid])
            c = sqlite3.connect(p)
            self.assertEqual(c.execute("SELECT name FROM konto").fetchall(), [("anna",)])
            c.close()
            self.k.weg("fotos", fid)
            self.k.sichern(o)
            self.assertEqual(os.listdir(os.path.join(o, "fotos")), [])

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
