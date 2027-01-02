#!/usr/bin/env python3
"""Prüft zugang.py und briefe.py über echte Anfragen, mit einem nachgebauten Passkey und einer nachgebauten Code-App. Aufruf: python3 -B test_zugang.py"""
import base64
import hashlib
import json
import os
import re
import secrets
import struct
import sys
import tempfile
import threading
import unittest
from unittest import mock
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import briefe  # noqa: E402
import kern as K  # noqa: E402
import zugang as Z  # noqa: E402
from test_kern import WIKI, Basis, html  # noqa: E402

HIER = "https://server.test"
ZURUECK = "https://kultur.test/zurueck"


def cb(w):
    """CBOR schreiben, nur was ein Passkey braucht."""
    def kopf(art, n):
        return bytes([art << 5 | n]) if n < 24 else bytes([art << 5 | 24, n]) if n < 256 else bytes([art << 5 | 25]) + n.to_bytes(2, "big")
    if isinstance(w, int):
        return kopf(0, w) if w >= 0 else kopf(1, -1 - w)
    if isinstance(w, bytes):
        return kopf(2, len(w)) + w
    if isinstance(w, str):
        return kopf(3, len(w.encode())) + w.encode()
    return kopf(5, len(w)) + b"".join(cb(k) + cb(v) for k, v in w.items())


class Geraet:
    """Ein Passkey-Gerät, das sich auch falsch benehmen kann."""

    def __init__(self, art="ec"):
        self.art, self.id, self.zaehler, self.mensch = art, secrets.token_bytes(32), 0, b""
        self.k = ec.generate_private_key(ec.SECP256R1()) if art == "ec" else rsa.generate_private_key(65537, 2048)

    def cose(self):
        z = self.k.public_key().public_numbers()
        if self.art == "ec":
            return cb({1: 2, 3: -7, -1: 1, -2: z.x.to_bytes(32, "big"), -3: z.y.to_bytes(32, "big")})
        return cb({1: 3, 3: -257, -1: z.n.to_bytes(256, "big"), -2: z.e.to_bytes(3, "big")})

    def client(self, art, frage, herkunft=HIER, **mehr):
        return json.dumps({"type": art, "challenge": frage, "origin": herkunft, "crossOrigin": False, **mehr}).encode()

    def auth(self, flags, rp="server.test"):
        self.zaehler += 1
        return hashlib.sha256(rp.encode()).digest() + bytes([flags]) + struct.pack(">I", self.zaehler)

    def neu(self, a, flags=0x45, rp="server.test", herkunft=HIER):
        self.mensch = Z.unb64(a["mensch"]["id"])
        auth = self.auth(flags, rp) + bytes(16) + struct.pack(">H", 32) + self.id + self.cose()
        return {"client": Z.b64(self.client("webauthn.create", a["frage"], herkunft)), "antwort": Z.b64(cb({"fmt": "none", "attStmt": {}, "authData": auth}))}

    def zeigen(self, a, flags=5, rp="server.test", herkunft=HIER, art="webauthn.get", **mehr):
        c, auth = self.client(art, a["frage"], herkunft, **mehr), self.auth(flags, rp)
        d = auth + hashlib.sha256(c).digest()
        u = self.k.sign(d, ec.ECDSA(hashes.SHA256())) if self.art == "ec" else self.k.sign(d, padding.PKCS1v15(), hashes.SHA256())
        return {"id": Z.b64(self.id), "client": Z.b64(c), "daten": Z.b64(auth), "unterschrift": Z.b64(u), "mensch": Z.b64(self.mensch)}


class Zugang(Basis):
    def frage(self, wort=""):
        return self.ruf("POST", "/api/schluessel/frage", {"ich": True} if wort else {}, wort)[1]

    def passkey(self, wort, art="ec"):
        g = Geraet(art)
        z, d = self.ruf("POST", "/api/zugang/schluessel", g.neu(self.frage(wort)), wort)
        self.assertEqual(z, 200, d)
        return g, d

    def mailcode(self, name, **mehr):
        m = f"{name}@beispiel.test"
        return self.ruf("POST", "/api/anmelden", {"mail": m, "code": self.k.code(m, selbst=True), **mehr})[1]

    def briefe(self):
        """Was seit dem letzten Mal hinausging: (an, art)."""
        raus = []
        with mock.patch.object(self.k, "_smtp", lambda an, code, art, sprache, daten: raus.append((an.split("@")[0], art))):
            self.k.post_senden()
        return raus

    def oauth(self, wort="", wid="kultur", pruefwort=None, **mehr):
        self.pruefwort = pruefwort or secrets.token_urlsafe(40)
        d = {"response_type": "code", "client_id": wid, "redirect_uri": ZURUECK, "scope": "openid profile email", "state": "s1", "nonce": "n1",
             "code_challenge": Z.b64(hashlib.sha256(self.pruefwort.encode()).digest()), "code_challenge_method": "S256", **mehr}
        return self.ruf("POST", "/api/oauth/weiter", {k: w for k, w in d.items() if w is not None}, wort)

    def tausch(self, ziel, kopf=None, **mehr):
        c = parse_qs(urlsplit(ziel).query)["code"][0]
        d = {"grant_type": "authorization_code", "code": c, "redirect_uri": ZURUECK, "client_id": "kultur", "code_verifier": self.pruefwort, **mehr}
        return self.ruf("POST", "/oauth/token", urlencode({k: w for k, w in d.items() if w is not None}), kopf={"Content-Type": "application/x-www-form-urlencoded", **(kopf or {})})

    # --- Passkeys
    def test_passkey_einrichten_und_ohne_mail_anmelden(self):
        for art in ("ec", "rsa"):
            w = self.mensch(art)
            g, d = self.passkey(w, art)
            self.assertEqual(len(set(d["notcodes"])), 10)
            z, a = self.ruf("POST", "/api/schluessel/anmelden", g.zeigen(self.frage()))
            self.assertEqual((z, a["halb"]), (200, False))
            i = self.ruf("GET", "/api/ich", wort=a["schluessel"])[1]
            self.assertEqual((i["name"], i["faktoren"], i["stark_gilt"]), (art, ["schluessel"], True))

    def test_passkey_weist_falsches_ab(self):
        w = self.mensch("anna")
        for falsch in ({"flags": 0x41}, {"flags": 0x05}, {"rp": "boese.test"}, {"herkunft": "https://boese.test"}):
            self.assertEqual(self.ruf("POST", "/api/zugang/schluessel", Geraet().neu(self.frage(w), **falsch), w)[0], 400, falsch)
        self.assertEqual(self.ruf("POST", "/api/zugang/schluessel", Geraet().neu({**self.frage(w), "frage": self.frage()["frage"]}), w)[0], 401, "Frage für etwas anderes")
        g, _ = self.passkey(w)
        gut = lambda d: self.ruf("POST", "/api/schluessel/anmelden", d)[0]      # noqa: E731
        for falsch in ({"flags": 1}, {"flags": 4}, {"rp": "boese.test"}, {"herkunft": "https://server.test.boese.test"}, {"art": "webauthn.create"}, {"crossOrigin": True}, {"topOrigin": "https://x.test"}):
            self.assertEqual(gut(g.zeigen(self.frage(), **falsch)), 401, falsch)
        self.assertEqual(gut(g.zeigen({"frage": self.frage(w)["frage"]})), 401, "Frage für die Bestätigung gilt nicht zum Anmelden")
        self.assertEqual(gut(g.zeigen({"frage": Z.b64(secrets.token_bytes(40))})), 401, "erfundene Frage")
        d = g.zeigen(self.frage())
        for feld in ("unterschrift", "id"):
            self.assertEqual(gut({**d, feld: Z.b64(secrets.token_bytes(64))}), 401, feld)
        fremd = Geraet()
        fremd.id, fremd.mensch, fremd.zaehler = g.id, g.mensch, 99
        self.assertEqual(gut(fremd.zeigen(self.frage())), 401, "fremder Schlüssel mit bekannter Nummer")
        self.assertEqual([gut(d), gut(d)], [200, 401], "jede Antwort gilt einmal")
        alt = self.frage()
        self.zeit += Z.FRAGE + 5
        self.assertEqual(gut(g.zeigen(alt)), 401, "abgelaufen")
        g.zaehler = 0
        self.assertEqual(gut(g.zeigen(self.frage())), 401, "eine Kopie des Geräts fällt auf")
        for muell in ({}, {"id": 5}, {"id": "x", "client": "e30", "daten": "", "unterschrift": ""}, {"id": "ä"}, {"client": "x" * 9000}):
            self.assertIn(gut(muell), (400, 401))
        for muell in (b"", b"\x5f", b"\xa1" * 50, b"\x9b" + b"\xff" * 8, cb({"authData": b"x"}), cb({"fmt": "x"}), b"\x01", b"\x81" * 400):
            d = Geraet().neu(self.frage(self.mensch("m" + secrets.token_hex(3))))
            self.assertEqual(self.ruf("POST", "/api/zugang/schluessel", {**d, "antwort": Z.b64(muell)}, self.neu_mit_faktor())[0], 400, muell)

    def neu_mit_faktor(self):
        self.n = getattr(self, "n", 0) + 1
        return self.mensch(f"z{self.n}")

    # --- Zweiter Faktor
    def test_mailcode_allein_reicht_nicht_mehr(self):
        geheim = self.stark(self.mensch("anna"))
        a = self.mailcode("anna")
        self.assertEqual((a["halb"], a["faktoren"]), (True, ["app"]))
        w = a["schluessel"]
        for m, weg in (("GET", "ich/daten"), ("DELETE", "ich"), ("PUT", "ich"), ("GET", "seiten"), ("GET", "alben"), ("GET", "geraete"), ("POST", "zugang/app"), ("DELETE", "zugang/app"), ("POST", "zugang/notcodes"),
                       ("POST", "einladungen"), ("POST", "ich/mail"), ("GET", "ich/verlauf"), ("GET", "nachrichten"), ("PUT", "seiten/hof")):
            self.assertEqual(self.ruf(m, "/api/" + weg, {}, w)[1].get("fehler"), "halb", (m, weg))
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "code", "code": self.k.code("anna@beispiel.test", selbst=True)}, w)[0], 400, "nochmals derselbe Faktor zählt nicht")
        self.zeit += 60
        code = Z.app_code(geheim, int(self.zeit // 30))
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "app", "code": code[:3] + " " + code[3:]}, w)[0], 200)
        self.assertEqual(self.ruf("GET", "/api/seiten", wort=w)[0], 200)
        b = self.mailcode("anna")["schluessel"]
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "app", "code": code}, b)[0], 401, "derselbe Code geht kein zweites Mal")
        self.zeit += Z.HALB + 1
        self.assertEqual(self.ruf("GET", "/api/ich", wort=b)[0], 401, "halbe Anmeldung läuft ab")
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 200)

    def test_app_codes_nach_rfc_6238(self):
        for t, soll in ((59, "287082"), (1111111109, "081804"), (20000000000, "353130")):
            self.assertEqual(Z.app_code(b"12345678901234567890", t // 30), soll)

    def test_raten_endet_und_sperrt_sonst_niemanden(self):
        g = self.stark(self.mensch("anna"))
        w = self.mailcode("anna")["schluessel"]
        z = [self.ruf("POST", "/api/bestaetigen", {"art": "app", "code": "000000"}, w)[0] for _ in range(12)]
        self.assertEqual(z, [401] * 10 + [429] * 2)
        self.zeit += 3601
        w = self.mailcode("anna")["schluessel"]
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "app", "code": Z.app_code(g, int(self.zeit // 30))}, w)[0], 200)
        # Ohne den Mailcode kommt niemand zum Raten
        for d in ({"art": "app", "code": "1"}, {"art": "not", "code": "x"}):
            self.assertEqual(self.ruf("POST", "/api/bestaetigen", d)[0], 401)

    def test_notfallcode_geht_einmal(self):
        _, d = self.passkey(self.mensch("anna"))
        w = self.mailcode("anna")["schluessel"]
        self.briefe()
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "not", "code": " " + d["notcodes"][0].upper().replace("-", " ")}, w)[0], 200)
        self.assertIn(("anna", "notcode"), self.briefe())
        self.assertEqual(self.ruf("GET", "/api/zugang", wort=w)[1]["notcodes"], 9)
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "not", "code": d["notcodes"][0]}, self.mailcode("anna")["schluessel"])[0], 401)
        self.assertEqual(self.ruf("POST", "/api/zugang/notcodes", {}, w)[0], 200)
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "not", "code": d["notcodes"][1]}, self.mailcode("anna")["schluessel"])[0], 401, "neue Codes ersetzen die alten")

    def test_zugang_aendern_nur_frisch(self):
        w = self.mensch("anna")
        g, _ = self.passkey(w)
        nr = self.ruf("GET", "/api/zugang", wort=w)[1]["schluessel"][0]["nr"]
        self.zeit += Z.FRISCH + 1
        for m, weg, d in (("POST", "zugang/app", {}), ("PUT", "zugang/app", {"code": "1"}), ("DELETE", "zugang/schluessel/" + nr, None), ("POST", "zugang/notcodes", {}), ("POST", "zugang/schluessel", {}), ("DELETE", "ich", None),
                          ("POST", "ich/mail", {"mail": "neu@beispiel.test"}), ("PUT", "ich/mail", {"code": "1"}), ("DELETE", "zugang/app", None)):
            self.assertEqual(self.ruf(m, "/api/" + weg, d, w)[1]["fehler"], "frisch", weg)
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "code", "code": self.k.code("anna@beispiel.test", selbst=True)}, w)[0], 400, "mit zweitem Faktor zählt der Mailcode nicht")
        b = self.mensch("bert")
        gb, _ = self.passkey(b)
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "schluessel", **gb.zeigen(self.frage(w))}, w)[0], 401, "fremder Passkey bestätigt nichts")
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "schluessel", **g.zeigen(self.frage(w))}, w)[0], 200)
        self.assertEqual(self.ruf("DELETE", "/api/zugang/schluessel/" + nr, wort=w)[0], 200)
        i, z = self.ruf("GET", "/api/ich", wort=w)[1], self.ruf("GET", "/api/zugang", wort=w)[1]
        self.assertEqual((i["faktoren"], i["stark"], z["notcodes"]), ([], 0, 0))
        self.zeit += Z.FRISCH + 1
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "code", "code": self.k.code("anna@beispiel.test", selbst=True)}, w)[0], 200, "ohne zweiten Faktor reicht ein neuer Mailcode")
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[1]["stark"], 0, "stark ist das nicht")

    def test_neuer_faktor_wirft_andere_geraete_hinaus(self):
        w, dieb = self.mensch("anna"), None
        dieb = self.mailcode("anna")["schluessel"]
        self.passkey(w)
        self.assertEqual([self.ruf("GET", "/api/ich", wort=x)[0] for x in (w, dieb)], [200, 401])

    def test_admin_nur_mit_zweitem_faktor(self):
        m, e = "ada@beispiel.test", self.k.einladen(rolle="admin")
        w = self.ruf("POST", "/api/anmelden", {"mail": m, "code": self.k.code(m, selbst=True), "einladung": e, "name": "Ada"})[1]["schluessel"]
        b = self.mensch("bert")
        bid = self.ruf("GET", "/api/ich", wort=b)[1]["id"]
        self.ruf("PUT", "/api/seiten/hof", html(), b)
        self.ruf("POST", "/api/seiten/hof/einreichen", {}, b)
        wege = (("GET", "menschen", None), ("GET", "menschen/hilfe", None), ("PUT", "menschen/" + bid, {"rolle": "aus"}), ("POST", "seiten/hof/ansehen", {}), ("POST", f"menschen/{bid}/hilfe", {"ja": True}))
        for m, weg, d in wege:
            self.assertEqual(self.ruf(m, "/api/" + weg, d, w)[1]["fehler"], "stark", weg)
        self.assertEqual(self.ruf("POST", "/api/seiten/hof/freigeben", {"fassung": "x"}, w)[0], 404)
        self.assertEqual(self.ruf("POST", "/api/einladungen", {"rolle": "admin"}, w)[0], 403)
        self.assertNotIn("eingereicht", self.ruf("GET", "/api/seiten", wort=w)[1])
        self.assertEqual(self.ruf("DELETE", "/api/ich", wort=w)[1]["fehler"], "letzter-admin", "auch ohne zweiten Faktor")
        self.stark(w)
        self.assertEqual(self.ruf("GET", "/api/menschen", wort=w)[0], 200)
        self.zeit += Z.FRISCH + 1
        self.assertEqual(self.ruf("PUT", "/api/menschen/" + bid, {"rolle": "aus"}, w)[1]["fehler"], "frisch")
        self.zeit += Z.STARK
        self.assertEqual(self.ruf("GET", "/api/menschen", wort=w)[1]["fehler"], "stark", "nach zwölf Stunden nochmals")

    def test_wer_meine_daten_sah_steht_im_verlauf(self):
        a, w = self.mensch("admin", True), self.mensch("anna")
        for _ in range(3):
            self.ruf("GET", "/api/menschen", wort=a)
        v = [(x["art"], x["wer"]) for x in self.ruf("GET", "/api/ich/verlauf", wort=w)[1]["verlauf"]]
        self.assertEqual(v.count(("angesehen", "admin")), 1)
        self.assertEqual(v[-1], ("angemeldet", ""))
        self.zeit += Z.VERLAUF + 1
        self.assertEqual(len(self.ruf("GET", "/api/ich/verlauf", wort=self.neu_anmelden("anna"))[1]["verlauf"]), 1, "nach einem halben Jahr weg")

    # --- Geräte
    def test_geraete_und_hinweis_bei_neuem(self):
        ua = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605 Version/19 Mobile/15 Safari/604"}
        w = self.mensch("anna")
        d = lambda kz: self.ruf("POST", "/api/anmelden", {"mail": "anna@beispiel.test", "code": self.k.code("anna@beispiel.test", selbst=True), "kennzeichen": kz}, kopf=ua)[1]["schluessel"]      # noqa: E731
        self.assertEqual(self.briefe(), [], "das erste Gerät ist keine Meldung")
        x = d("a" * 24)
        self.assertEqual(self.briefe(), [("anna", "neues-geraet")])
        d("a" * 24)
        self.assertEqual(self.briefe(), [], "bekanntes Gerät")
        d("")
        self.assertEqual(self.briefe(), [("anna", "neues-geraet")], "ohne Kennzeichen lieber einmal zu viel")
        g = self.ruf("GET", "/api/geraete", wort=x)[1]["geraete"]
        self.assertEqual(len(g), 4)
        self.assertEqual([y["name"] for y in g if y["dieses"]], ["iPhone, Safari"])
        fremd = self.mensch("bert")
        self.assertEqual(self.ruf("DELETE", "/api/geraete/" + g[0]["nr"], wort=fremd)[0], 404)
        nr = [y["nr"] for y in g if not y["dieses"] and y["name"] == ""][0]
        self.assertEqual(self.ruf("DELETE", "/api/geraete/" + nr, wort=x)[0], 200)
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 401)
        self.ruf("POST", "/api/abmelden", {"ueberall": True}, x)
        self.assertEqual(self.ruf("GET", "/api/ich", wort=x)[0], 401)
        kurz = self.mailcode("anna", bleiben=False)
        self.assertEqual(kurz["bis"], int(self.zeit + Z.KURZ))

    # --- Verlorener Zugang
    def test_alles_verloren(self):
        a, w = self.mensch("admin", True), self.mensch("anna")
        aid, kid = (self.ruf("GET", "/api/ich", wort=x)[1]["id"] for x in (a, w))
        g, _ = self.passkey(w)
        self.assertEqual(self.ruf("POST", "/api/zugang/hilfe", {}, w)[0], 409, "wer drin ist, braucht es nicht")
        halb = self.mailcode("anna")["schluessel"]
        self.briefe()
        for _ in range(2):
            self.assertEqual(self.ruf("POST", "/api/zugang/hilfe", {}, halb)[0], 200)
        self.assertEqual(self.briefe(), [("anna", "hilfe-verlangt")])
        self.assertEqual([n["art"] for n in self.ruf("GET", "/api/nachrichten", wort=a)[1]["nachrichten"]], ["zugang-verloren"])
        self.assertEqual([m["hilfe"] for m in self.ruf("GET", "/api/menschen", wort=a)[1]["menschen"]], ["", "wartet"])
        self.assertEqual([m["name"] for m in self.ruf("GET", "/api/menschen/hilfe", wort=a)[1]["menschen"]], ["anna"])
        self.zeit += Z.TAG * 2
        self.assertTrue(self.mailcode("anna")["halb"], "ohne Ja eines Menschen geschieht nichts")
        a = self.neu_stark("admin")
        self.assertEqual(self.ruf("POST", f"/api/menschen/{kid}/hilfe", {"ja": True}, a)[0], 200)
        self.assertEqual(self.ruf("POST", f"/api/menschen/{aid}/hilfe", {"ja": True}, a)[0], 409)
        self.assertIn(("anna", "hilfe-ja"), self.briefe())
        self.zeit += Z.WARTEN - 60
        self.assertTrue(self.mailcode("anna")["halb"], "der Tag ist noch nicht um")
        self.zeit += 120
        d = self.mailcode("anna")
        self.assertFalse(d["halb"])
        self.assertIn(("anna", "faktor-weg"), self.briefe())
        self.assertEqual(self.ruf("POST", "/api/schluessel/anmelden", g.zeigen(self.frage()))[0], 401, "der verlorene Passkey öffnet nichts mehr")
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 401)

    def neu_stark(self, name):
        """Admin ohne Gerät zur Hand: über die Datenbank stark machen, die Wege dahin prüfen andere Tests."""
        w = self.mailcode(name)["schluessel"]
        with self.k.db() as c:
            c.execute("UPDATE sitzung SET halb=0, frisch=?, stark=?, bis=? WHERE abdruck=?", (self.zeit, self.zeit, self.zeit + 9e5, self.k.abdruck("sitzung", w)))
        return w

    def test_wer_noch_hineinkommt_beendet_fremde_hilfe(self):
        self.mensch("admin", True)
        g, _ = self.passkey(self.mensch("anna"))
        kid = g.mensch.decode()
        dieb = self.mailcode("anna")["schluessel"]
        self.ruf("POST", "/api/zugang/hilfe", {}, dieb)
        self.ruf("POST", f"/api/menschen/{kid}/hilfe", {"ja": True}, self.neu_stark("admin"))
        self.assertEqual(self.ruf("POST", "/api/schluessel/anmelden", g.zeigen(self.frage()))[0], 200)
        self.zeit += Z.WARTEN + 60
        self.assertTrue(self.mailcode("anna")["halb"], "der Dieb kommt nicht hinein")

    def test_auch_wer_schon_drin_ist_beendet_fremde_hilfe(self):
        self.mensch("admin", True)
        w = self.mensch("anna")
        g, d = self.passkey(w)
        for art in ("schluessel", "not"):
            self.ruf("POST", "/api/zugang/hilfe", {}, self.mailcode("anna")["schluessel"])
            self.ruf("POST", f"/api/menschen/{g.mensch.decode()}/hilfe", {"ja": True}, self.neu_stark("admin"))
            self.assertEqual(self.ruf("GET", "/api/zugang", wort=w)[1]["hilfe"], "laeuft", "«Mein Zugang» zeigt es")
            self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": art, **(g.zeigen(self.frage(w)) if art == "schluessel" else {"code": d["notcodes"][0]})}, w)[0], 200)
            self.assertEqual(self.ruf("GET", "/api/zugang", wort=w)[1]["hilfe"], "")
        self.assertIn("hilfe-ende", [x["art"] for x in self.ruf("GET", "/api/ich/verlauf", wort=w)[1]["verlauf"]])
        self.zeit += Z.WARTEN + 60
        self.assertTrue(self.mailcode("anna")["halb"])
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 200)

    def test_raten_ueber_monate_und_ohne_den_menschen_auszusperren(self):
        kz = "k" * 24
        w = self.mensch("anna")
        g = self.stark(w)
        nc = self.ruf("POST", "/api/zugang/notcodes", {}, w)[1]["notcodes"]
        eigen = self.mailcode("anna", kennzeichen=kz)["schluessel"]
        self.zeit += 60
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "app", "code": Z.app_code(g, int(self.zeit // 30))}, eigen)[0], 200)
        self.briefe()
        geraten, gemeldet = 0, 0
        for _ in range(20 * 24):
            dieb = self.mailcode("anna", kennzeichen="d" * 24)["schluessel"]
            for _ in range(11):
                if self.ruf("POST", "/api/bestaetigen", {"art": "app", "code": "x"}, dieb)[0] != 401:
                    break
                geraten += 1
            gemeldet += self.briefe().count(("anna", "geraten"))
            self.zeit += 3601
        self.assertEqual((geraten, gemeldet), (50, 1))
        self.assertIn("geraten", [x["art"] for x in self.ruf("GET", "/api/ich/verlauf", wort=eigen)[1]["verlauf"]])
        # Der Mensch selbst: am bekannten Gerät mit der App, anderswo mit dem Notfallcode
        b = self.mailcode("anna", kennzeichen=kz)["schluessel"]
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "app", "code": Z.app_code(g, int(self.zeit // 30))}, b)[0], 200)
        b = self.mailcode("anna", kennzeichen="n" * 24)["schluessel"]
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "app", "code": Z.app_code(g, int(self.zeit // 30) + 1)}, b)[0], 429)
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "not", "code": nc[0]}, b)[0], 200)

    def test_notfallcode_laesst_sich_von_fremden_nicht_sperren(self):
        w = self.mensch("anna")
        self.stark(w)
        nc = self.ruf("POST", "/api/zugang/notcodes", {}, w)[1]["notcodes"]
        dieb = self.mailcode("anna", kennzeichen="d" * 24)["schluessel"]
        zahlen = [self.ruf("POST", "/api/bestaetigen", {"art": "not", "code": "a" * 16}, dieb, kopf={"X-Forwarded-For": f"10.{i}.1.1"})[0] for i in range(60)]
        self.assertEqual(set(zahlen), {401})
        b = self.mailcode("anna", kennzeichen="n" * 24)["schluessel"]
        self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "not", "code": nc[0]}, b, kopf={"X-Forwarded-For": "10.99.1.1"})[0], 200)
        dieb = self.mailcode("anna", kennzeichen="d" * 24)["schluessel"]
        zahlen = [self.ruf("POST", "/api/bestaetigen", {"art": "not", "code": "a" * 16}, dieb, kopf={"X-Forwarded-For": "10.77.1.1"})[0] for _ in range(25)]
        self.assertIn(429, zahlen, "je Anschluss gebremst")

    def test_admin_nie_nur_mit_dem_postfach(self):
        a, w = self.mensch("admin", True), self.mensch("anna")
        kid = self.ruf("GET", "/api/ich", wort=w)[1]["id"]
        rolle = lambda x: self.ruf("GET", "/api/ich", wort=x)[1]["rolle"]      # noqa: E731
        self.assertEqual(self.ruf("PUT", "/api/menschen/" + kid, {"rolle": "admin"}, a)[1]["fehler"], "schritt-fehlt")
        g = self.stark(w)
        self.assertEqual(self.ruf("PUT", "/api/menschen/" + kid, {"rolle": "admin"}, a)[0], 200)
        self.assertEqual(self.ruf("DELETE", "/api/zugang/app", wort=w)[1]["fehler"], "admin-schritt", "den letzten Schritt gibt ein Admin nicht ab")
        self.assertTrue(g)
        with self.k.db() as c:
            self.k._faktoren_weg(c, kid)
        w = self.mailcode("anna")["schluessel"]
        self.stark(w)
        self.assertEqual((rolle(w), self.ruf("GET", "/api/menschen", wort=w)[0]), ("mitglied", 403), "nach dem Zurücksetzen gibt ein anderer Admin die Rechte neu")
        # Mit der Einladung eingeloggt, zweiter Schritt erst später von einer anderen Anmeldung: kein Admin
        m, e = "cem@beispiel.test", self.k.einladen(rolle="admin")
        self.ruf("POST", "/api/anmelden", {"mail": m, "code": self.k.code(m, selbst=True), "einladung": e, "name": "Cem"})
        w = self.mailcode("cem")["schluessel"]
        self.stark(w)
        self.assertEqual(rolle(w), "mitglied")
        # Eine neue Einladung geht auch, wenn es das Konto schon gibt
        d = self.mailcode("cem", einladung=self.k.einladen(rolle="admin"))
        self.assertEqual((d["halb"], rolle(d["schluessel"])), (True, "admin"))
        self.mensch("dora")
        w = self.mailcode("dora", einladung=self.k.einladen(rolle="admin"))["schluessel"]
        self.stark(w)
        self.assertEqual((rolle(w), self.ruf("GET", "/api/menschen", wort=w)[0]), ("admin", 200))

    # --- Mailadresse und Profil
    def test_geaenderte_mailadresse_zurueckholen(self):
        w = self.mensch("anna")
        worte = []
        for neu in ("dieb@beispiel.test", "dieb2@beispiel.test"):
            self.ruf("POST", "/api/ich/mail", {"mail": neu}, w)
            self.ruf("PUT", "/api/ich/mail", {"code": self.post_code(neu)}, w)
        with self.k.db() as c:
            worte = [json.loads(z["daten"])["_wort"] for z in c.execute("SELECT daten FROM post WHERE art='mail-neu' ORDER BY id")]
            self.assertFalse([z for z in c.execute("SELECT * FROM aufgabe") if worte[0] in tuple(z)], "nur als Abdruck")
        for falsch in ("", "x", None, 5):
            self.assertIn(self.ruf("POST", "/api/mail-zurueck", {"wort": falsch})[0], (400, 404))
        self.assertEqual(self.ruf("POST", "/api/mail-zurueck", {"wort": worte[0]}, kopf={"Origin": "https://boese.test"})[0], 403)
        self.assertEqual(self.ruf("POST", "/api/mail-zurueck", {"wort": worte[0]})[0], 200)
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 401, "alle Geräte abgemeldet")
        for x in worte:
            self.assertEqual(self.ruf("POST", "/api/mail-zurueck", {"wort": x})[0], 404)
        w = self.mailcode("anna")["schluessel"]
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[1]["mail"], "anna@beispiel.test")
        self.ruf("POST", "/api/ich/mail", {"mail": "neu@beispiel.test"}, w)
        self.ruf("PUT", "/api/ich/mail", {"code": self.post_code("neu@beispiel.test")}, w)
        with self.k.db() as c:
            wort = json.loads(c.execute("SELECT daten FROM post WHERE art='mail-neu' ORDER BY id DESC").fetchone()[0])["_wort"]
        self.zeit += Z.ZURUECK + 1
        self.assertEqual(self.ruf("POST", "/api/mail-zurueck", {"wort": wort})[0], 404, "nach sieben Tagen vorbei")

    def wechsel(self, wort, neu):
        """Ändert die Mailadresse. Gibt das Wort aus der Mail an die alte, oder None, und die Art der Mail."""
        self.briefe()
        self.ruf("POST", "/api/ich/mail", {"mail": neu}, wort)
        self.assertEqual(self.ruf("PUT", "/api/ich/mail", {"code": self.post_code(neu)}, wort)[0], 200)
        with self.k.db() as c:
            z = c.execute("SELECT art, daten FROM post WHERE art LIKE 'mail-%' ORDER BY id DESC").fetchone()
        return json.loads(z["daten"]).get("_wort"), z["art"]

    def test_juengeres_wort_laesst_das_aeltere_gelten(self):
        w = self.mensch("anna")
        erstes, _ = self.wechsel(w, "dieb@beispiel.test")
        zweites, _ = self.wechsel(w, "dieb2@beispiel.test")
        self.briefe()
        self.assertEqual(self.ruf("POST", "/api/mail-zurueck", {"wort": zweites})[0], 200)
        self.assertEqual(self.briefe(), [("dieb2", "mail-weg")], "die wegfallende Adresse erfährt es")
        self.assertEqual(self.ruf("POST", "/api/mail-zurueck", {"wort": zweites})[0], 404)
        self.assertEqual(self.ruf("POST", "/api/mail-zurueck", {"wort": erstes})[0], 200)
        self.assertEqual(self.ruf("GET", "/api/ich", wort=self.mailcode("anna")["schluessel"])[1]["mail"], "anna@beispiel.test")

    def test_fremdes_altes_postfach_stoert_nicht_dauernd(self):
        for alt, art in ((20, "mail-fest"), (1, "mail-neu")):       # ein junger zweiter Schritt könnte vom Dieb sein
            n = f"anna{alt}"
            w = self.mensch(n)
            g = self.stark(w)
            self.zeit += alt * Z.TAG
            def rein():
                self.zeit += 60
                x = self.mailcode(n)["schluessel"]
                self.assertEqual(self.ruf("POST", "/api/bestaetigen", {"art": "app", "code": Z.app_code(g, int(self.zeit // 30))}, x)[0], 200)
                return x
            wort, a = self.wechsel(rein(), f"neu{alt}@beispiel.test")
            self.assertEqual(a, "mail-neu")
            self.assertEqual(self.ruf("POST", "/api/mail-zurueck", {"wort": wort})[0], 200)
            w = rein()
            wort, a = self.wechsel(w, f"neu{alt}@beispiel.test")
            self.assertEqual((a, bool(wort)), (art, art == "mail-neu"))
            if art == "mail-fest":
                self.assertTrue(self.wechsel(w, "weiter@beispiel.test")[0], "der nächste Wechsel gibt wieder ein Wort")

    def test_halbe_zeichen_sind_ein_falsches_format(self):
        for weg, d in (("anmelden", b'{"mail":"a@b.ch","code":"1","einladung":"\\ud800"}'), ("oauth/weiter", b'{"client_id":"\\udfff"}')):
            self.assertEqual(self.ruf("POST", "/api/" + weg, d)[0], 400)

    def test_mailadresse_aendern(self):
        w, _ = self.mensch("anna"), self.mensch("bert")
        self.briefe()
        self.assertEqual(self.ruf("POST", "/api/ich/mail", {"mail": "bert@beispiel.test"}, w), (200, {"ok": True}), "verrät nicht, dass es Bert gibt")
        self.assertIsNone(self.post_code("bert@beispiel.test"))
        self.assertEqual(self.ruf("POST", "/api/ich/mail", {"mail": "neu@beispiel.test"}, w), (200, {"ok": True}))
        code = self.post_code("neu@beispiel.test")
        self.assertEqual(self.ruf("PUT", "/api/ich/mail", {"code": "1" * 12}, w)[0], 401)
        self.assertEqual(self.ruf("PUT", "/api/ich/mail", {"code": code}, w)[0], 200)
        self.assertEqual(self.ruf("PUT", "/api/ich/mail", {"code": code}, w)[0], 401)
        self.assertIn(("anna", "mail-neu"), self.briefe(), "die alte Adresse erfährt es")
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[1]["mail"], "neu@beispiel.test")

    def test_profil_nur_eigene_webseiten(self):
        w = self.mensch("anna")
        self.assertEqual(self.ruf("PUT", "/api/ich", {"name": "Anna B.", "sprache": "en", "bild": WIKI + "/a.webp", "ziel": WIKI + "/de/profil"}, w)[0], 200)
        for d in ({"ziel": "https://boese.test/"}, {"ziel": WIKI + ".boese.test/"}, {"bild": "javascript:alert(1)"}, {"ziel": WIKI + "@boese.test/"}, {"name": " "}, {"sprache": "xx"}, {}, {"bild": WIKI + "/\\x"}, {"rolle": "admin"}):
            self.assertEqual(self.ruf("PUT", "/api/ich", d, w)[0], 400, d)
        i = self.ruf("GET", "/api/ich", wort=w)[1]
        self.assertEqual((i["name"], i["sprache"], i["ziel"], i["rolle"]), ("Anna B.", "en", WIKI + "/de/profil", "mitglied"))

    def test_codes_nur_auf_der_eigenen_seite(self):
        w = self.mensch("anna")
        for h in (WIKI, "https://boese.test", "null"):
            for m, weg in (("POST", "code"), ("POST", "anmelden"), ("POST", "schluessel/frage"), ("POST", "schluessel/anmelden"), ("POST", "bestaetigen"), ("POST", "oauth/weiter"), ("GET", "zugang"), ("DELETE", "ich")):
                self.assertEqual(self.ruf(m, "/api/" + weg, {}, w, kopf={"Origin": h})[1]["fehler"], "herkunft", (h, weg))
        self.assertEqual(self.ruf("GET", "/api/zugang", wort=w, kopf={"Origin": HIER})[0], 200)

    # --- Eine Anmeldung für alle Webseiten
    def test_ruecksprung_ganzer_weg(self):
        self.k.webseite_neu("kultur", "TEIKEI Kultur", [ZURUECK])
        w = self.mensch("anna")
        z, d = self.oauth()
        self.assertEqual((z, d["brauch"], d["webseite"]), (200, "anmelden", "TEIKEI Kultur"))
        self.assertNotIn("ziel", d)
        ziel = self.oauth(w)[1]["ziel"]
        f = parse_qs(urlsplit(ziel).query)
        self.assertEqual((ziel.split("?")[0], f["state"], f["iss"]), (ZURUECK, ["s1"], [HIER]))
        z, t = self.tausch(ziel)
        self.assertEqual((z, t["token_type"]), (200, "Bearer"), t)
        kopf, leib, unterschrift = t["id_token"].split(".")
        j = self.ruf("GET", "/oauth/jwks")[1]["keys"][0]
        zahl = lambda x: int.from_bytes(Z.unb64(x), "big")      # noqa: E731
        rsa.RSAPublicNumbers(zahl(j["e"]), zahl(j["n"])).public_key().verify(Z.unb64(unterschrift), f"{kopf}.{leib}".encode(), padding.PKCS1v15(), hashes.SHA256())
        a = json.loads(Z.unb64(leib))
        self.assertEqual((a["iss"], a["aud"], a["nonce"], a["acr"], a["name"], a["email"], a["exp"] - a["iat"]), (HIER, "kultur", "n1", "1", "anna", "anna@beispiel.test", 600))
        u = self.ruf("GET", "/oauth/userinfo", wort=t["access_token"])[1]
        self.assertEqual((u["sub"], u["email"]), (a["sub"], "anna@beispiel.test"))
        self.assertEqual(self.ruf("GET", "/api/ich", wort=t["access_token"])[1]["fehler"], "webseite", "ohne Erlaubnis nur die Angaben")
        self.assertEqual(self.ruf("GET", "/oauth/userinfo", wort=w)[0], 401)
        # Derselbe Code nochmals: abgefangen, auch der erste Zugang endet
        self.assertEqual(self.tausch(ziel)[1], {"error": "invalid_grant"})
        self.assertEqual(self.ruf("GET", "/oauth/userinfo", wort=t["access_token"])[0], 401)
        self.assertEqual(self.ruf("GET", "/api/ich", wort=w)[0], 200)
        d = self.ruf("GET", "/.well-known/openid-configuration")[1]
        self.assertEqual((d["issuer"], d["code_challenge_methods_supported"]), (HIER, ["S256"]))

    def test_ruecksprung_nur_auf_die_liste(self):
        self.k.webseite_neu("kultur", "K", [ZURUECK, "https://kultur.test/zwei?x=1"])
        w = self.mensch("anna")
        for r in (ZURUECK + "/", ZURUECK + "?x", "https://kultur.test", "https://boese.test/zurueck", "http://kultur.test/zurueck", ZURUECK + "#x", "https://kultur.test/zurueck/../boese", "", None, "https://kultur.test@boese.test/zurueck"):
            z, d = self.oauth(w, redirect_uri=r)
            self.assertEqual((z, d["fehler"]), (400, "webseite"), r)
        self.assertEqual(self.oauth(w, wid="unbekannt")[0], 400)
        self.assertIn("/zwei?x=1&code=", self.oauth(w, redirect_uri="https://kultur.test/zwei?x=1")[1]["ziel"])
        for falsch in ({"code_challenge": None}, {"code_challenge_method": "plain"}, {"code_challenge_method": None}, {"response_type": "token"}, {"scope": "profile"}, {"request": "x"}, {"response_mode": "fragment"}):
            self.assertIn("error=", self.oauth(w, **falsch)[1]["ziel"], falsch)
        for ziele in (["http://kultur.test/x"], ["https://*.test/x"], ["https://a.test/x#y"], ["javascript:x"], ["https://u@a.test/x"], [], ["https://a.test"]):
            with self.assertRaises(Z.Nein, msg=ziele):
                self.k.webseite_neu("x1", "X", ziele)

    def test_tausch_weist_falsches_ab(self):
        self.k.webseite_neu("kultur", "K", [ZURUECK])
        self.k.webseite_neu("andere", "A", [ZURUECK])
        w = self.mensch("anna")
        for falsch in ({"code_verifier": "falsch" * 9}, {"code_verifier": None}, {"redirect_uri": ZURUECK + "x"}, {"client_id": "andere"}, {"code": "x"}):
            ziel = self.oauth(w)[1]["ziel"]
            self.assertEqual(self.tausch(ziel, **falsch), (400, {"error": "invalid_grant"}), falsch)
        self.assertEqual(self.tausch(self.oauth(w)[1]["ziel"], client_secret="x")[1], {"error": "invalid_client"})
        ziel = self.oauth(w)[1]["ziel"]
        self.zeit += 61
        self.assertEqual(self.tausch(ziel)[0], 400, "nach einer Minute abgelaufen")
        ziel = self.oauth(w)[1]["ziel"]
        self.ruf("POST", "/api/abmelden", {}, w)
        self.assertEqual(self.tausch(ziel)[0], 400, "wer sich abmeldet, ist auch dort nicht mehr angemeldet")
        self.assertEqual(self.ruf("POST", "/oauth/token", "grant_type=authorization_code&code=a&code=b")[1], {"error": "invalid_request"})
        for muell in (b"\xff\xfe", "a=1&" * 50, ""):
            self.assertEqual(self.ruf("POST", "/oauth/token", muell)[0], 400)

    def test_webseite_mit_geheimnis(self):
        g = self.k.webseite_neu("kultur", "Wiki", [ZURUECK], geheim=True, ohne_pkce=True)
        w = self.mensch("anna")
        ohne = {"code_challenge": None, "code_challenge_method": None}
        basic = lambda p: {"Authorization": "Basic " + base64.b64encode(f"kultur:{quote(p)}".encode()).decode()}      # noqa: E731
        neu = lambda: self.oauth(w, **ohne)[1]["ziel"]      # noqa: E731
        self.assertEqual(self.tausch(neu(), code_verifier=None, client_secret=g)[0], 200)
        self.assertEqual(self.tausch(neu(), kopf=basic(g), client_id=None, code_verifier=None)[0], 200)
        for k, s in ((basic("falsch"), None), ({"Authorization": "Basic %%%"}, None), (None, "falsch"), (None, None)):
            self.assertEqual(self.tausch(neu(), kopf=k, client_secret=s, code_verifier=None), (401, {"error": "invalid_client"}))
        with self.k.db() as c:
            self.assertNotIn(g, "\n".join(c.iterdump()))
        with self.assertRaises(Z.Nein):
            self.k.webseite_neu("offen", "O", [ZURUECK], ohne_pkce=True)

    def test_starke_webseite_und_erneute_anmeldung(self):
        self.k.webseite_neu("kultur", "K", [ZURUECK], stark=True)
        self.k.webseite_neu("normal", "N", [ZURUECK])
        w = self.mensch("anna")
        self.assertEqual(self.oauth(w)[1]["brauch"], "stark")
        self.assertEqual(self.oauth(w, wid="normal", acr_values="2")[1]["brauch"], "stark")
        self.stark(w)
        a = json.loads(Z.unb64(self.tausch(self.oauth(w)[1]["ziel"])[1]["id_token"].split(".")[1]))
        self.assertEqual(a["acr"], "2")
        self.assertEqual(self.oauth(w, prompt="login")[1]["brauch"], "frisch")
        self.assertIn("ziel", self.oauth(w, prompt="login", seit=str(int(self.zeit)))[1])
        self.zeit += 100
        self.assertEqual(self.oauth(w, max_age="60")[1]["brauch"], "frisch")
        self.assertIn("ziel", self.oauth(w, max_age="600")[1])
        for wort in ("", self.mailcode("anna")["schluessel"]):
            self.assertIn("error=login_required", self.oauth(wort, prompt="none")[1]["ziel"])
            self.assertEqual(self.oauth(wort)[1]["brauch"], "anmelden", "auch halb angemeldet kommt niemand weiter")

    def test_zugang_einer_webseite_kommt_nie_an_den_zugang_selbst(self):
        self.k.webseite_neu("kultur", "Werkstatt", [ZURUECK], darf="api")
        a = self.mensch("admin", True)
        t = self.tausch(self.oauth(a)[1]["ziel"])[1]["access_token"]
        self.assertEqual([self.ruf("GET", "/api/" + x, wort=t)[0] for x in ("ich", "seiten", "alben", "nachrichten")], [200] * 4)
        self.assertEqual(self.ruf("PUT", "/api/seiten/hof", html(), t)[0], 200)
        for m, weg in (("GET", "zugang"), ("POST", "zugang/app"), ("POST", "zugang/schluessel"), ("GET", "geraete"), ("POST", "bestaetigen"), ("DELETE", "ich"), ("GET", "ich/daten"), ("POST", "ich/mail"), ("GET", "menschen"), ("GET", "ich/verlauf")):
            self.assertEqual(self.ruf(m, "/api/" + weg, {}, t)[1]["fehler"], "webseite", weg)
        self.assertNotIn("eingereicht", self.ruf("GET", "/api/seiten", wort=t)[1], "Admin-Rechte gehen nicht mit")
        self.assertEqual(self.ruf("POST", "/api/einladungen", {"rolle": "admin"}, t)[0], 403)
        self.assertEqual(self.oauth(t)[1]["brauch"], "anmelden", "ein Zugang erzeugt keinen zweiten")
        self.assertEqual(self.ruf("GET", "/api/geraete", wort=a)[1]["geraete"][0]["webseiten"], ["Werkstatt"])
        o = {"Origin": "https://kultur.test"}
        self.assertEqual(self.ruf("GET", "/api/ich", wort=t, kopf=o, roh=True)[2]["Access-Control-Allow-Origin"], "https://kultur.test")
        self.ruf("POST", "/api/abmelden", {}, a)
        self.assertEqual(self.ruf("GET", "/api/ich", wort=t)[0], 401, "endet mit der Anmeldung")

    def test_webseite_darf_niemanden_ueberall_abmelden(self):
        self.k.webseite_neu("kultur", "W", [ZURUECK], darf="api")
        w = self.mensch("anna")
        t = self.tausch(self.oauth(w)[1]["ziel"])[1]["access_token"]
        self.ruf("POST", "/api/abmelden", {"ueberall": True}, t)
        self.assertEqual([self.ruf("GET", "/api/ich", wort=x)[0] for x in (w, t)], [200, 401])

    def test_abgang_nur_zu_bekannten(self):
        self.k.webseite_neu("kultur", "K", [ZURUECK])
        for z, soll in (("https://kultur.test/tschuess", 1), ("https://boese.test/", 0), ("https://kultur.test@boese.test/", 0), ("javascript:alert(1)", 0), ("//boese.test", 0), (None, 0), ("https://kultur.test\\@boese.test/", 0)):
            self.assertEqual(bool(self.ruf("POST", "/api/oauth/abgang", {"client_id": "kultur", "ziel": z})[1]["ziel"]), bool(soll), z)

    # --- Nachrichten
    def test_menschen_ohne_konto(self):
        ruf = lambda m, **d: self.ruf("POST", "/api/code", {"mail": m, **d})      # noqa: E731
        self.assertEqual(ruf("fremd@beispiel.test", sprache="en"), (200, {"ok": True}))
        self.assertEqual(self.briefe(), [("fremd", "ohne-konto")])
        for _ in range(3):
            self.zeit += 3600
            ruf("fremd@beispiel.test")
        self.assertEqual(self.briefe(), [], "höchstens eine in der Woche")
        with self.k.db() as c:
            self.assertNotIn("fremd@", "\n".join(c.iterdump()))
        for i in range(K.FREMDE_AM_TAG + 20):
            self.k.code(f"x{i}@beispiel.test")
        self.assertLessEqual(len(self.briefe()) + len(self.briefe()) + len(self.briefe()), K.FREMDE_AM_TAG, "am Tag nicht mehr")

    def test_neues_nur_mit_ja_und_hoechstens_zweimal_am_tag(self):
        a, w = self.mensch("admin", True), self.mensch("anna")
        self.briefe()
        with self.k.db() as c:
            kid = c.execute("SELECT id FROM konto WHERE name='anna'").fetchone()[0]
        neu = lambda: [self.k.db().__enter__ and self._melde(kid) for _ in range(3)]      # noqa: E731
        neu()
        self.assertEqual(self.briefe(), [])
        self.ruf("PUT", "/api/ich/zustimmungen", {"mail": True}, w)
        neu()
        self.assertEqual(self.briefe(), [("anna", "neues")])
        self.zeit += K.ABSTAND_NEUES + 1
        neu()
        self.assertEqual(self.briefe(), [("anna", "neues")])
        self.assertTrue(a)

    def _melde(self, kid):
        with self.k.db() as c:
            self.k._melden(c, kid, "foto-gesperrt", "x")

    def test_jede_nachricht_deutsch_und_englisch(self):
        links = {"konto": HIER + "/konto", "hilfe": WIKI + "/h", "profil": WIKI + "/p", "logo": WIKI + "/l.png"}
        daten = {"code": "123456789012", "geraet": '<b>"Boese"</b>', "was": "app-neu", "rest": 3, "ab": 1.8e9, "zeit": 1.8e9}
        for art in briefe.BRIEFE:
            self.assertEqual(set(briefe.BRIEFE[art]), {"de", "en"})
            de, en = (briefe.brief(art, s, daten, links) for s in ("de", "en"))
            self.assertNotEqual(de[0], en[0])
            for b, t, h in (de, en):
                self.assertNotIn("{", b + t)
                self.assertNotIn("<b>", h)
                self.assertNotRegex(b + t, r"mailto:|\b(?:Antworte|Reply)\b")
                self.assertRegex(t, "Antworten liest hier niemand|Nobody reads replies here")
                self.assertEqual(h.count("background-color:#eaff5a"), 0 if art in ("konto-weg", "mail-fest", "mail-weg") else 1, "ein gelber Knopf")
                self.assertLessEqual(len(b), 60)
        self.assertEqual(briefe.brief("hilfe-ja", "de", daten, links)[1].split("Ab ")[1][:23], "15. Januar, 09:00 Uhr l")
        self.assertEqual(set(briefe.WAS["de"]), set(briefe.WAS["en"]))

    def test_mail_kommt_von_no_reply(self):
        self.k.e.update(smtp="mail.test", smtp_name="konto@sender.test", smtp_wort="geheim", absender="no-reply@sender.test")
        self.mensch("anna")
        self.ruf("POST", "/api/code", {"mail": "anna@beispiel.test", "sprache": "en"})
        with mock.patch.object(K.smtplib, "SMTP") as smtp:
            self.k.post_senden()
        m = smtp.return_value.__enter__.return_value.send_message.call_args[0][0]
        self.assertEqual((m["From"], m["Auto-Submitted"], m["Reply-To"]), ("TEIKEI <no-reply@sender.test>", "auto-generated", None))
        self.assertRegex(m["Subject"], r"^(\d{3} ){4}is your code")
        self.assertEqual([t.get_content_type() for t in m.iter_parts()], ["text/plain", "text/html"])

    # --- Betrieb
    def test_kein_geheimnis_im_klartext(self):
        w = self.mensch("anna")
        geheim = self.stark(w)
        _, d = self.passkey(w)
        self.assertEqual(d.get("notcodes"), None, "Notfallcodes gibt es nur beim ersten Faktor")
        self.ruf("POST", "/api/ich/mail", {"mail": "neu@beispiel.test"}, w)
        nc = self.ruf("POST", "/api/zugang/notcodes", {}, w)[1]["notcodes"]
        with self.k.db() as c:
            alles = "\n".join(c.iterdump())
        for g in (w, base64.b32encode(geheim).decode(), geheim.hex(), nc[0], nc[0].replace("-", "")):
            self.assertNotIn(g, alles)
        self.assertEqual(os.stat(os.path.join(self.tmp.name, "salz")).st_mode & 0o77, 0)
        self.k.jwk()
        self.assertEqual(os.stat(os.path.join(self.tmp.name, "unterschrift.pem")).st_mode & 0o77, 0)

    def test_unterschrift_entsteht_nur_einmal(self):
        ids = []
        t = [threading.Thread(target=lambda: ids.append(K.Kern(self.k.e).jwk()["kid"])) for _ in range(4)]
        [x.start() for x in t]
        [x.join() for x in t]
        self.assertEqual(len(set(ids)), 1)

    def test_zurueckspielen_bringt_keinen_entfernten_faktor_zurueck(self):
        w = self.mensch("anna")
        g, _ = self.passkey(w)
        with tempfile.TemporaryDirectory() as o:
            stand = self.k.sichern(o)
            nr = self.ruf("GET", "/api/zugang", wort=w)[1]["schluessel"][0]["nr"]
            neu, _ = self.passkey(w)
            self.assertEqual(self.ruf("DELETE", "/api/zugang/schluessel/" + nr, wort=w)[0], 200)
            self.zeit += 60
            K.zurueckspielen(self.k.e, stand)
        k = K.Kern(self.k.e, lambda: self.zeit)
        with k.db() as c:
            self.assertEqual([z[0] for z in c.execute("SELECT id FROM schluessel")], [Z.b64(neu.id)])
        self.assertNotEqual(neu.id, g.id)

    def test_datenbank_der_fassung_03_laeuft_weiter(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as o:
            c = sqlite3.connect(os.path.join(o, "kern.db"))
            c.executescript(K.SCHEMA)
            c.execute("INSERT INTO konto(id,mail,name,rolle,zeit) VALUES('k1','alt@beispiel.test','Alt','admin',1)")
            c.commit()
            c.close()
            k = K.Kern({**self.k.e, "ordner": o}, lambda: self.zeit)
            d = k.anmelden("alt@beispiel.test", k.code("alt@beispiel.test", selbst=True))
            self.assertEqual(k.ich(k.wer(d["schluessel"]))["sprache"], "de")
            K.Kern({**self.k.e, "ordner": o})

    def test_seiten_des_servers(self):
        for weg in ("/anmelden", "/konto", "/oauth/authorize?x=1", "/oauth/abmelden", "/verwaltung"):
            z, d, h = self.ruf("GET", weg, roh=True)
            self.assertEqual(z, 200)
            p = h["Content-Security-Policy"]
            s = base64.b64encode(hashlib.sha256(re.search(rb"<script>(.*?)</script>", d, re.S)[1]).digest()).decode()
            self.assertIn(f"script-src 'sha256-{s}';", p)
            for teil in ("default-src 'none'", "frame-ancestors 'none'", "form-action 'none'", "base-uri 'none'"):
                self.assertIn(teil, p)
            self.assertEqual((h["Strict-Transport-Security"], h["Set-Cookie"], h["Referrer-Policy"]), ("max-age=31536000", None, "no-referrer"))
        self.assertEqual(self.ruf("GET", "/willkommen.webp", roh=True)[2]["Content-Type"], "image/webp")

    def test_stil_steht_nie_als_text_in_der_seite(self):
        seite = """<!doctype html><html><head><title>T</title><style>style{display:block!important} p::after{content:'aus dem Stil'}</style></head><body>
        <p>Hallo</p><style media="(max-width: 600px)">p{color:red}</style><svg><style><![CDATA[.s{fill:red}]]></style></svg><STYLE id=x>*{display:block}</STYLE ></body></html>"""
        aus = K.stile_heraus(seite)
        self.assertNotIn("<style", aus.lower())
        stil = base64.b64decode(aus.split(K.VERWEIS)[1].split('"')[0]).decode()
        self.assertIn("@media (max-width: 600px){p{color:red}}", stil)
        self.assertNotIn("CDATA", stil)
        w = self.mensch("anna")
        self.assertEqual(self.ruf("PUT", "/api/seiten/hof", seite.encode(), w)[0], 200)
        leser = K._Lesen()
        leser.feed(aus)
        self.assertEqual((leser.aktiv, "aus dem Stil" in leser.inhalt()["texte"]), (False, True), "die Textliste liest den Stil weiter")
        for boese in ("<svg><![CDATA[sichtbar]]></svg>", "<p><![cdata[x]]></p>", '<link rel="stylesheet" href="https://x.test/a.css">', '<link rel="stylesheet" href="data:text/css,p{}">', "<sty<style></style>le x", f'<link rel="stylesheet" href="{K.VERWEIS}***">'):
            self.assertEqual(self.ruf("PUT", "/api/seiten/hof", seite.replace("<p>Hallo</p>", boese).encode(), w)[0], 400, boese)

    def test_textliste_zeigt_auch_verstecktes(self):
        seite = r'''<!doctype html><html><head><title>T</title><style>
        :root{--a:"aus Variable"} p::before{content:var(--a)} .b::after{content:"mit \"Strich\" \41 BC"} /* "nur Kommentar" */ .c::after{content:attr(data-boese) ' einfach'}
        @property --p{syntax:"*";initial-value:"aus Property"} @counter-style x{system:cyclic;symbols:Zahl Dich;suffix:" ! "} q{quotes:"Anfuehrung" "x"} li{list-style-type:"Listenzeichen"} .lang::after{content:"zwei\
zeilen"} .offen::after{content:"nie zu
        } .d::after{content:"danach"}</style></head><body>
        <p data-boese="im Attribut" style="--b:'im Stilattribut'">Hallo</p><svg><style>.s::after{content:&quot;im SVG&quot;}</style><title>Zweiter Titel</title><text>gezeichnet</text></svg>
        <a href="https://x.test/">L</a><details><summary>zu</summary>versteckt</details><p>''' + "lang " * 600 + "</p></body></html>"
        leser = K._Lesen()
        leser.feed(seite)
        leser.close()
        d = leser.inhalt()
        alles = "\n".join(d["texte"])
        for t in ("aus Variable", 'mit "Strich" ABC', "im Attribut", "einfach", "aus Property", "Zahl Dich", "Anfuehrung", "Listenzeichen", "zweizeilen", "danach", "im Stilattribut", "im SVG", "Zweiter Titel", "gezeichnet", "versteckt"):
            self.assertIn(t, alles)
        self.assertNotIn("nur Kommentar", alles)
        self.assertEqual((d["gekuerzt"], "[+999]" in alles), (1, True))
        self.assertEqual(d["links"], ["https://x.test/"])


if __name__ == "__main__":
    unittest.main()
