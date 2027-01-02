# Im Auftrag der Produktverantwortung Agora
# Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 02.01.2027
"""Zugang: zweiter Faktor, Geräte, verlorener Zugang und die eine Anmeldung für alle Webseiten (OpenID Connect).

Gehört zu kern.py: Kern erbt von Zugang. Gerechnet wird mit python3-cryptography aus Ubuntu, nichts davon ist selbst erfunden.
  halb     Code aus der Mail stimmt, der zweite Faktor fehlt noch. Darf nichts ausser bestätigen, abmelden und um Hilfe bitten.
  frisch   eben bestätigt, mit dem Stärksten, was dieses Konto hat. Nötig für alles, was den Zugang selbst ändert.
  stark    mit zwei Faktoren bestätigt: Passkey (Gerät und Gesicht, Finger oder PIN) oder Mailcode und App.
"""
import base64
import contextlib
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import struct
from urllib.parse import urlencode, urlsplit

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

TAG = 86400
FRISCH = 10 * 60                 # so lange gilt eine Bestätigung für Änderungen am Zugang
STARK = 12 * 3600                # so lange gilt sie für Bereiche mit Personendaten
HALB = 15 * 60                   # so lange hat man Zeit für den zweiten Faktor
KURZ = 12 * 3600                 # Anmeldung ohne «angemeldet bleiben», und Zugang einer anderen Webseite
FRAGE = 5 * 60
WARTEN = TAG                     # Zurücksetzen wirkt erst einen Tag nach dem Ja des Admins
VERLAUF = 180 * TAG
FEHLER = {"app": ((3600, 10), (30 * TAG, 50)), "neu": ((3600, 10),), "not": ()}      # falsche Codes: App je Stunde und je Monat. Notfallcodes haben 80 Bit und keine Grenze je Konto, sonst sperrt ein Fremder den Menschen aus; je Anschluss bremst der Kern
MELDEN_AB = 5                    # nach so vielen falschen Codes am Tag erfährt es der Mensch
RUHIG = 14 * TAG                # so lange muss der zweite Schritt schon unverändert sein, damit er einen zurückgeholten Wechsel endgültig macht
ZURUECK = 7 * TAG                # so lange lässt sich eine geänderte Mailadresse von der alten aus zurückholen
MAX_SCHLUESSEL = 10
NOTCODES = 10

SCHEMA = """
CREATE TABLE IF NOT EXISTS schluessel(id TEXT PRIMARY KEY, konto TEXT NOT NULL, oeffentlich TEXT NOT NULL, zaehler INTEGER NOT NULL, name TEXT NOT NULL, zeit REAL NOT NULL);
CREATE TABLE IF NOT EXISTS app(konto TEXT PRIMARY KEY, geheim TEXT NOT NULL, schritt INTEGER NOT NULL, zeit REAL NOT NULL);
CREATE TABLE IF NOT EXISTS notcode(abdruck TEXT PRIMARY KEY, konto TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS aufgabe(abdruck TEXT PRIMARY KEY, konto TEXT NOT NULL, art TEXT NOT NULL, inhalt TEXT NOT NULL, bis REAL NOT NULL);
CREATE TABLE IF NOT EXISTS fehlversuch(konto TEXT NOT NULL, zeit REAL NOT NULL, art TEXT NOT NULL DEFAULT 'app');
CREATE TABLE IF NOT EXISTS geraet(abdruck TEXT PRIMARY KEY, konto TEXT NOT NULL, zeit REAL NOT NULL);
CREATE TABLE IF NOT EXISTS ruecksetzung(konto TEXT PRIMARY KEY, zeit REAL NOT NULL, ab REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS ereignis(id INTEGER PRIMARY KEY, zeit REAL NOT NULL, konto TEXT NOT NULL, wer TEXT NOT NULL, art TEXT NOT NULL, text TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS ereignis_konto ON ereignis(konto, zeit);
CREATE TABLE IF NOT EXISTS webseite(id TEXT PRIMARY KEY, name TEXT NOT NULL, ziele TEXT NOT NULL, geheim TEXT NOT NULL DEFAULT '', darf TEXT NOT NULL DEFAULT '', stark INTEGER NOT NULL DEFAULT 0, ohne_pkce INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS weiter(abdruck TEXT PRIMARY KEY, webseite TEXT NOT NULL, sitzung TEXT NOT NULL, ziel TEXT NOT NULL, pruefwort TEXT NOT NULL, nonce TEXT NOT NULL, umfang TEXT NOT NULL, bis REAL NOT NULL, kind TEXT NOT NULL DEFAULT '');
"""
SPALTEN = {"fehlversuch": ("art TEXT NOT NULL DEFAULT 'app'",),
           "konto": ("anwaerter TEXT NOT NULL DEFAULT ''", "sprache TEXT NOT NULL DEFAULT 'de'", "bild TEXT NOT NULL DEFAULT ''", "ziel TEXT NOT NULL DEFAULT ''", "brief REAL NOT NULL DEFAULT 0"),
           "sitzung": ("nr TEXT NOT NULL DEFAULT ''", "zeit REAL NOT NULL DEFAULT 0", "gesehen REAL NOT NULL DEFAULT 0", "geraet TEXT NOT NULL DEFAULT ''", "kennzeichen TEXT NOT NULL DEFAULT ''",
                       "frisch REAL NOT NULL DEFAULT 0", "stark REAL NOT NULL DEFAULT 0", "halb INTEGER NOT NULL DEFAULT 0", "dauer REAL NOT NULL DEFAULT 0", "webseite TEXT NOT NULL DEFAULT ''",
                       "eltern TEXT NOT NULL DEFAULT ''", "umfang TEXT NOT NULL DEFAULT ''"),
           "post": ("art TEXT NOT NULL DEFAULT 'code'", "sprache TEXT NOT NULL DEFAULT 'de'", "daten TEXT NOT NULL DEFAULT '{}'")}
FAKTOREN = ("schluessel", "app", "notcode")


class Nein(Exception):
    """Abgelehnt: Statuszahl und kurzer Name des Grundes."""

    def __init__(self, zahl, grund):
        super().__init__(grund)
        self.zahl, self.grund = zahl, grund


class OauthNein(Nein):
    """Dasselbe in der Form, die OpenID Connect verlangt."""


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def unb64(w, hoechstens=8000):
    if not isinstance(w, str) or len(w) > hoechstens or not re.fullmatch(r"[A-Za-z0-9_-]*", w):
        raise Nein(400, "format")
    try:
        return base64.urlsafe_b64decode(w + "=" * (-len(w) % 4))
    except ValueError:
        raise Nein(400, "format") from None


def geraet_name(agent):
    """Grob und ohne Nummern: «iPhone, Safari». Nur damit ein Mensch seine Geräte wiedererkennt."""
    a = agent or ""
    wo = next((n for m, n in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"), ("Macintosh", "Mac"), ("CrOS", "Chromebook"), ("Linux", "Linux")) if m in a), "")
    womit = next((n for m, n in (("Firefox", "Firefox"), ("FxiOS", "Firefox"), ("Edg", "Edge"), ("SamsungBrowser", "Samsung"), ("CriOS", "Chrome"), ("Chrome", "Chrome"), ("Safari", "Safari")) if m in a), "")
    return ", ".join(x for x in (wo, womit) if x)


# --- Passkeys (WebAuthn) ---------------------------------------------------------------------------------------------

def cbor(b, i=0, tief=0):
    """Liest nur, was in einer Passkey-Antwort vorkommt: Zahlen, Bytes, Text, Listen, Tabellen. Gibt (Wert, nächste Stelle)."""
    if tief > 6 or i >= len(b):
        raise ValueError("cbor")
    art, n = b[i] >> 5, b[i] & 31
    i += 1
    if n >= 24:
        if n > 27:
            raise ValueError("cbor")
        laenge = 1 << (n - 24)
        if i + laenge > len(b):
            raise ValueError("cbor")
        n, i = int.from_bytes(b[i:i + laenge], "big"), i + laenge
    if art == 0:
        return n, i
    if art == 1:
        return -1 - n, i
    if art in (2, 3):
        if i + n > len(b):
            raise ValueError("cbor")
        return (bytes(b[i:i + n]) if art == 2 else b[i:i + n].decode()), i + n
    if art == 4 and n <= 64:
        liste = []
        for _ in range(n):
            w, i = cbor(b, i, tief + 1)
            liste.append(w)
        return liste, i
    if art == 5 and n <= 64:
        d = {}
        for _ in range(n):
            k, i = cbor(b, i, tief + 1)
            d[k], i = cbor(b, i, tief + 1)
        return d, i
    raise ValueError("cbor")


def _oeffentlich(cose):
    """Öffentlicher Schlüssel aus der Passkey-Antwort: ES256 oder RS256, sonst nichts."""
    if (cose.get(1), cose.get(3), cose.get(-1)) == (2, -7, 1):
        x, y = cose[-2], cose[-3]
        if len(x) != 32 or len(y) != 32:
            raise ValueError("schluessel")
        return ec.EllipticCurvePublicNumbers(int.from_bytes(x, "big"), int.from_bytes(y, "big"), ec.SECP256R1()).public_key()      # prüft, ob der Punkt auf der Kurve liegt
    if (cose.get(1), cose.get(3)) == (3, -257):
        n = int.from_bytes(cose[-1], "big")
        if not 2048 <= n.bit_length() <= 4096:
            raise ValueError("schluessel")
        return rsa.RSAPublicNumbers(int.from_bytes(cose[-2], "big"), n).public_key()
    raise ValueError("schluessel")


def _client_daten(roh, art, herkunft):
    d = json.loads(roh)
    if d.get("type") != art or d.get("origin") != herkunft or d.get("crossOrigin") is True or "topOrigin" in d:
        raise ValueError("herkunft")
    return unb64(d["challenge"])


def _auth_daten(b, rp):
    """Prüft Adresse, Anwesenheit und dass das Gerät den Menschen erkannt hat (Gesicht, Finger oder PIN)."""
    if len(b) < 37 or not hmac.compare_digest(b[:32], hashlib.sha256(rp.encode()).digest()) or b[32] & 5 != 5:
        raise ValueError("geraet")
    return b[32], struct.unpack(">I", b[33:37])[0]


def _unterschrift(oeffentlich, unterschrift, daten):
    k = serialization.load_pem_public_key(oeffentlich.encode())
    if isinstance(k, rsa.RSAPublicKey):
        k.verify(unterschrift, daten, padding.PKCS1v15(), hashes.SHA256())
    else:
        k.verify(unterschrift, daten, ec.ECDSA(hashes.SHA256()))


# --- Code aus der App (TOTP, RFC 6238) -------------------------------------------------------------------------------

def app_code(geheim, schritt):
    h = hmac.new(geheim, struct.pack(">Q", schritt), hashlib.sha1).digest()
    o = h[-1] & 15
    return f"{(struct.unpack('>I', h[o:o + 4])[0] & 0x7fffffff) % 10**6:06d}"


def qr(text):
    """Zeilen aus 0 und 1, die Seite zeichnet sie selbst. Kein fremder Dienst sieht den Schlüssel."""
    import qrcode
    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(text)
    q.make()
    return ["".join("01"[bool(x)] for x in z) for z in q.get_matrix()]


class Zugang:
    """Teil von Kern. Braucht von dort: db(), uhr(), abdruck(), e, _brief(), _melden(), _sitzungen_weg()."""

    def _zugang_start(self, c):
        c.executescript(SCHEMA)
        for t, spalten in SPALTEN.items():
            da = {z["name"] for z in c.execute(f"PRAGMA table_info({t})")}
            for s in spalten:
                if s.split()[0] not in da:
                    c.execute(f"ALTER TABLE {t} ADD COLUMN {s}")
        self.rp = self.e.get("rp") or urlsplit(self.e["adresse"]).hostname

    # --- Bausteine

    def _ereignis(self, c, konto, art, text="", wer=None):
        c.execute("DELETE FROM ereignis WHERE zeit<?", (self.uhr() - VERLAUF,))
        c.execute("INSERT INTO ereignis(zeit,konto,wer,art,text) VALUES(?,?,?,?,?)", (self.uhr(), konto, wer or konto, art, text))

    def _hat(self, c, kid):
        """Welche zweiten Faktoren dieses Konto hat."""
        return [n for n, t in (("schluessel", "schluessel"), ("app", "app")) if c.execute(f"SELECT 1 FROM {t} WHERE konto=?", (kid,)).fetchone()]

    def frisch(self, k):
        if self.uhr() - k["s_frisch"] > FRISCH:
            raise Nein(403, "frisch")

    def _versuch(self, k, was):
        """Eigene Buchung vor der Prüfung, damit auch viele gleichzeitige Versuche zählen. Gibt ihre Nummer, ein richtiger Code nimmt sie zurück.
        Geräte, die das Konto schon kennt, zählen für sich: Wer von anderswo rät, sperrt den Menschen an seinem Handy nicht aus."""
        jetzt, kid = self.uhr(), k["id"]
        with self.db() as c:
            kennt = was == "app" and k["s_kennzeichen"] and c.execute("SELECT 1 FROM geraet WHERE abdruck=? AND konto=?", (k["s_kennzeichen"], kid)).fetchone()
            art = f"{was} {k['s_kennzeichen']}" if kennt else was
            c.execute("DELETE FROM fehlversuch WHERE zeit<?", (jetzt - 30 * TAG,))
            for zeit, zahl in FEHLER[was]:
                if c.execute("SELECT count(*) FROM fehlversuch WHERE konto=? AND art=? AND zeit>?", (kid, art, jetzt - zeit)).fetchone()[0] >= zahl:
                    raise Nein(429, "versuche")
            if was != "neu" and c.execute("SELECT count(*) FROM fehlversuch WHERE konto=? AND art<>'neu' AND zeit>?", (kid, jetzt - TAG)).fetchone()[0] >= MELDEN_AB \
                    and not c.execute("SELECT 1 FROM ereignis WHERE konto=? AND art='geraten' AND zeit>?", (kid, jetzt - TAG)).fetchone():
                self._ereignis(c, kid, "geraten")
                self._brief(c, kid, "geraten", {})
            return c.execute("INSERT INTO fehlversuch(konto,zeit,art) VALUES(?,?,?)", (kid, jetzt, art)).lastrowid

    def _zu(self, zweck, text):
        """Verschlüsselt für die Datenbank. Der Schlüssel liegt daneben im «salz», das schützt eine einzeln weggekommene Datenbank, nicht den ganzen Server."""
        n = secrets.token_bytes(12)
        return b64(n + AESGCM(hmac.new(self.salz, b"app", hashlib.sha256).digest()).encrypt(n, text, zweck.encode()))

    def _auf(self, zweck, text):
        b = unb64(text)
        return AESGCM(hmac.new(self.salz, b"app", hashlib.sha256).digest()).decrypt(b[:12], b[12:], zweck.encode())

    def _frage(self, zweck):
        """Einmalige Frage an einen Passkey. Steht nirgends, bis sie gebraucht ist: So füllt niemand den Speicher mit Anfragen."""
        b = struct.pack(">Q", int(self.uhr())) + secrets.token_bytes(16)
        return b64(b + bytes.fromhex(self.abdruck("frage", zweck, b.hex()))[:16])

    def _frage_gut(self, c, zweck, b):
        jetzt = self.uhr()
        if len(b) != 40 or not hmac.compare_digest(b[24:], bytes.fromhex(self.abdruck("frage", zweck, b[:24].hex()))[:16]) or not -60 <= jetzt - struct.unpack(">Q", b[:8])[0] <= FRAGE:
            raise Nein(401, "schluessel")
        c.execute("DELETE FROM aufgabe WHERE bis<?", (jetzt,))
        if not c.execute("INSERT OR IGNORE INTO aufgabe VALUES(?,'','gebraucht','',?)", (self.abdruck("gebraucht", b.hex()), jetzt + 2 * FRAGE)).rowcount:
            raise Nein(401, "schluessel")

    # --- Sitzungen

    def _sitzung_neu(self, c, kid, geraet="", kennzeichen="", bleiben=True, halb=False, stark=False):
        """Gibt (Wort, bis, Abdruck). Das Wort kennt danach nur das Gerät."""
        jetzt, wort, dauer = self.uhr(), secrets.token_urlsafe(32), self.GILT_ANMELDUNG if bleiben else KURZ
        sid, bis = self.abdruck("sitzung", wort), jetzt + (HALB if halb else dauer)
        kz = self.abdruck("geraet", kid, kennzeichen) if isinstance(kennzeichen, str) and 16 <= len(kennzeichen) <= 64 else ""
        c.execute("INSERT INTO sitzung(abdruck,konto,bis,nr,zeit,gesehen,geraet,kennzeichen,frisch,stark,halb,dauer) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                  (sid, kid, bis, secrets.token_hex(6), jetzt, jetzt, geraet, kz, 0 if halb else jetzt, jetzt if stark else 0, int(halb), dauer))
        if not halb:
            self._angekommen(c, kid, sid, stark)
        return wort, bis, sid

    def _angekommen(self, c, kid, sid, stark):
        """Jetzt ist jemand wirklich angemeldet. Kennt das Konto dieses Gerät noch nicht, geht eine Nachricht hinaus."""
        s, jetzt = c.execute("SELECT * FROM sitzung WHERE abdruck=?", (sid,)).fetchone(), self.uhr()
        if stark:
            self._hilfe_ende(c, kid)
        c.execute("DELETE FROM geraet WHERE zeit<?", (jetzt - 400 * TAG,))
        bekannt = s["kennzeichen"] and c.execute("SELECT 1 FROM geraet WHERE abdruck=?", (s["kennzeichen"],)).fetchone()
        erstes = not c.execute("SELECT 1 FROM ereignis WHERE konto=? AND art='angemeldet'", (kid,)).fetchone()
        if s["kennzeichen"]:
            c.execute("INSERT OR REPLACE INTO geraet VALUES(?,?,?)", (s["kennzeichen"], kid, jetzt))
        self._ereignis(c, kid, "angemeldet", s["geraet"])
        if not bekannt and not erstes:
            self._brief(c, kid, "neues-geraet", {"geraet": s["geraet"]})

    def bestaetigen(self, k, d, agent=""):
        """Zweiter Faktor beim Anmelden, oder nochmals für heikle Dinge. Ohne zweiten Faktor im Konto zählt ein neuer Mailcode."""
        art, kid = d.get("art"), k["id"]
        versuch = self._versuch(k, art) if art in ("app", "not") else 0
        with self.db() as c:
            self._da(c, k)
            hat = self._hat(c, kid)
            if art == "schluessel":
                if self._schluessel_pruefen(c, d, "konto " + kid) != kid:
                    raise Nein(401, "schluessel")
            elif art == "app":
                self._app_pruefen(c, kid, d.get("code"))
            elif art == "not":
                n = re.sub(r"[^a-z2-7]", "", str(d.get("code"))[:60].lower())
                if not hat or not c.execute("DELETE FROM notcode WHERE abdruck=? AND konto=?", (self.abdruck("notcode", kid, n), kid)).rowcount:
                    raise Nein(401, "code")
                rest = c.execute("SELECT count(*) FROM notcode WHERE konto=?", (kid,)).fetchone()[0]
                self._ereignis(c, kid, "notcode", str(rest))
                self._brief(c, kid, "notcode", {"rest": rest})
            elif art == "code" and not hat and not k["s_halb"]:
                self._mailcode(c, k["mail"], d.get("code"))
            else:
                raise Nein(400, "art")
            stark, jetzt = art != "code", self.uhr()
            if versuch:
                c.execute("DELETE FROM fehlversuch WHERE rowid=?", (versuch,))
            if stark:
                self._hilfe_ende(c, kid)
            s = c.execute("SELECT * FROM sitzung WHERE abdruck=?", (k["s_abdruck"],)).fetchone()
            if not s:
                raise Nein(401, "anmelden")
            c.execute("UPDATE sitzung SET frisch=?, stark=?, halb=0, bis=? WHERE abdruck=?", (jetzt, jetzt if stark else s["stark"], jetzt + s["dauer"] if s["halb"] else s["bis"], s["abdruck"]))
            if s["halb"]:
                self._angekommen(c, kid, s["abdruck"], stark)
            return {"bis": int(jetzt + s["dauer"] if s["halb"] else s["bis"])}

    def geraete(self, k):
        with self.db() as c:
            return {"geraete": [{"nr": s["nr"], "name": s["geraet"], "seit": int(s["zeit"]), "gesehen": int(s["gesehen"]), "dieses": s["abdruck"] == k["s_abdruck"],
                                 "webseiten": [w[0] for w in c.execute("SELECT DISTINCT webseite.name FROM sitzung JOIN webseite ON webseite.id=sitzung.webseite WHERE eltern=? AND bis>=?", (s["abdruck"], self.uhr()))]}
                                for s in c.execute("SELECT * FROM sitzung WHERE konto=? AND webseite='' AND halb=0 AND bis>=? ORDER BY gesehen DESC", (k["id"], self.uhr()))]}

    def geraet_weg(self, k, nr):
        with self.db() as c:
            if not self._sitzungen_weg(c, "konto=? AND nr=? AND webseite=''", (k["id"], nr)):
                raise Nein(404, "geraet")
            self._ereignis(c, k["id"], "geraet-weg")

    # --- Zweiter Faktor

    def zugang(self, k):
        """Was die Seite «Mein Zugang» zeigt."""
        with self.db() as c:
            r = c.execute("SELECT * FROM ruecksetzung WHERE konto=?", (k["id"],)).fetchone()
            return {"schluessel": [{"nr": self._nr(s["id"]), "name": s["name"], "seit": int(s["zeit"])} for s in c.execute("SELECT * FROM schluessel WHERE konto=? ORDER BY zeit", (k["id"],))],
                    "app": bool(c.execute("SELECT 1 FROM app WHERE konto=?", (k["id"],)).fetchone()),
                    "notcodes": c.execute("SELECT count(*) FROM notcode WHERE konto=?", (k["id"],)).fetchone()[0],
                    "hilfe": ("laeuft" if r["ab"] else "wartet") if r else "", "hilfe_ab": int(r["ab"]) if r else 0}

    def _nr(self, sid):
        return self.abdruck("nr", sid)[:12]

    def _faktor_neu(self, c, k, art, text=""):
        """Nach dem Einrichten: diese Anmeldung ist stark, alle anderen Geräte melden sich mit dem neuen Faktor nochmals an. Beim ersten kommen die Notfallcodes dazu."""
        jetzt, erster = self.uhr(), not c.execute("SELECT 1 FROM notcode WHERE konto=?", (k["id"],)).fetchone()
        c.execute("UPDATE sitzung SET frisch=?, stark=? WHERE abdruck=?", (jetzt, jetzt, k["s_abdruck"]))
        if len(self._hat(c, k["id"])) == 1 and erster:
            self._sitzungen_weg(c, "konto=? AND webseite='' AND abdruck<>?", (k["id"], k["s_abdruck"]))
            self._anwaerter(c, k)
        self._ereignis(c, k["id"], art, text)
        self._brief(c, k["id"], "faktor-neu", {"was": art})
        return {"notcodes": self._notcodes(c, k["id"])} if erster else {}

    def _anwaerter(self, c, k):
        """Erster zweiter Faktor in einem Admin-Konto: Admin bleibt nur, wer ihn in der Anmeldung mit der Einladung einrichtet. Sonst genügte das Postfach, um Admin zu werden."""
        z = c.execute("SELECT rolle, anwaerter FROM konto WHERE id=?", (k["id"],)).fetchone()
        if z["rolle"] == "admin" and z["anwaerter"] != k["s_abdruck"]:
            self._kein_admin(c, k["id"])
        c.execute("UPDATE konto SET anwaerter='' WHERE id=?", (k["id"],))

    def _kein_admin(self, c, kid):
        if c.execute("UPDATE konto SET rolle='mitglied', anwaerter='' WHERE id=? AND rolle='admin'", (kid,)).rowcount:
            c.execute("DELETE FROM einladung WHERE von=? AND rolle='admin'", (kid,))
            self._ereignis(c, kid, "rolle-zurueck")

    def _notcodes(self, c, kid):
        c.execute("DELETE FROM notcode WHERE konto=?", (kid,))
        aus = []
        for _ in range(NOTCODES):
            w = base64.b32encode(secrets.token_bytes(10)).decode().lower()      # 80 Bit
            c.execute("INSERT INTO notcode VALUES(?,?)", (self.abdruck("notcode", kid, w), kid))
            aus.append("-".join(w[i:i + 4] for i in range(0, 16, 4)))
        return aus

    def notcodes_neu(self, k):
        self.frisch(k)
        with self.db() as c:
            self._da(c, k)
            if not self._hat(c, k["id"]):
                raise Nein(409, "faktor")
            self._ereignis(c, k["id"], "notcodes-neu")
            return {"notcodes": self._notcodes(c, k["id"])}

    def schluessel_frage(self, k=None):
        """Ohne Konto: Anmelden mit Passkey, niemand muss sagen, wer er ist."""
        if not k:
            return {"frage": self._frage("anmelden"), "rp": self.rp, "schluessel": []}
        with self.db() as c:
            ids = [s["id"] for s in c.execute("SELECT id FROM schluessel WHERE konto=?", (k["id"],))]
        return {"frage": self._frage("konto " + k["id"]), "rp": self.rp, "schluessel": ids, "mensch": {"id": b64(k["id"].encode()), "name": k["mail"], "anzeige": k["name"]}}

    def schluessel_neu(self, k, d, name=""):
        self.frisch(k)
        try:
            frage = _client_daten(unb64(d.get("client")), "webauthn.create", self.e["adresse"])
            auth = cbor(unb64(d.get("antwort"), 16000))[0]["authData"]
            art, zaehler = _auth_daten(auth, self.rp)
            n = struct.unpack(">H", auth[53:55])[0]
            sid, rest = auth[55:55 + n], auth[55 + n:]
            if not art & 64 or not 16 <= n <= 1023 or len(sid) != n:
                raise ValueError("geraet")
            oeffentlich = _oeffentlich(cbor(rest)[0]).public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, struct.error, RecursionError):
            raise Nein(400, "schluessel") from None
        with self.db() as c:
            self._da(c, k)
            self._frage_gut(c, "konto " + k["id"], frage)
            if c.execute("SELECT count(*) FROM schluessel WHERE konto=?", (k["id"],)).fetchone()[0] >= MAX_SCHLUESSEL:
                raise Nein(429, "schluessel-zahl")
            if not c.execute("INSERT OR IGNORE INTO schluessel VALUES(?,?,?,?,?,?)", (b64(sid), k["id"], oeffentlich, zaehler, name or "Passkey", self.uhr())).rowcount:
                raise Nein(409, "schluessel-da")
            return self._faktor_neu(c, k, "schluessel-neu", name)

    def _schluessel_pruefen(self, c, d, zweck):
        """Gibt das Konto, dem dieser Passkey gehört."""
        try:
            s = c.execute("SELECT * FROM schluessel WHERE id=?", (b64(unb64(d.get("id"))),)).fetchone()
            client, auth = unb64(d.get("client")), unb64(d.get("daten"))
            frage = _client_daten(client, "webauthn.get", self.e["adresse"])
            _, zaehler = _auth_daten(auth, self.rp)
            if not s or d.get("mensch") and unb64(d["mensch"]).decode() != s["konto"]:
                raise ValueError("unbekannt")
            _unterschrift(s["oeffentlich"], unb64(d.get("unterschrift")), auth + hashlib.sha256(client).digest())
            if (zaehler or s["zaehler"]) and zaehler <= s["zaehler"]:
                raise ValueError("kopie")
        except (ValueError, KeyError, TypeError, AttributeError, InvalidSignature, RecursionError):
            raise Nein(401, "schluessel") from None
        self._frage_gut(c, zweck, frage)
        c.execute("UPDATE schluessel SET zaehler=? WHERE id=?", (zaehler, s["id"]))
        return s["konto"]

    def schluessel_anmelden(self, d, agent=""):
        with self.db() as c:
            kid = self._schluessel_pruefen(c, d, "anmelden")
            k = c.execute("SELECT * FROM konto WHERE id=?", (kid,)).fetchone()
            if k["rolle"] == "aus":
                raise Nein(403, "ausgeschlossen")
            c.execute("DELETE FROM sitzung WHERE bis<?", (self.uhr(),))
            if d.get("sprache") in ("de", "en"):
                c.execute("UPDATE konto SET sprache=? WHERE id=?", (d["sprache"], kid))
            wort, bis, _ = self._sitzung_neu(c, kid, geraet_name(agent), d.get("kennzeichen"), d.get("bleiben") is not False, stark=True)
        return {"schluessel": wort, "bis": int(bis), "halb": False}

    def schluessel_weg(self, k, nr):
        self.frisch(k)
        with self.db() as c:
            self._da(c, k)
            s = next((s for s in c.execute("SELECT * FROM schluessel WHERE konto=?", (k["id"],)).fetchall() if self._nr(s["id"]) == nr), None)
            if not s:
                raise Nein(404, "schluessel")
            c.execute("DELETE FROM schluessel WHERE id=?", (s["id"],))
            self._faktor_weg(c, k, "schluessel-weg", s["name"])

    def _faktor_weg(self, c, k, art, text=""):
        if not self._hat(c, k["id"]):
            if c.execute("SELECT 1 FROM konto WHERE id=? AND rolle='admin'", (k["id"],)).fetchone():
                raise Nein(409, "admin-schritt")
            c.execute("DELETE FROM notcode WHERE konto=?", (k["id"],))
            c.execute("UPDATE sitzung SET stark=0 WHERE konto=?", (k["id"],))
        self._ereignis(c, k["id"], art, text)
        self._brief(c, k["id"], "faktor-weg", {"was": art})

    def app_frage(self, k):
        """Neuer geheimer Schlüssel für eine Code-App. Gilt erst, wenn der erste Code daraus stimmt."""
        self.frisch(k)
        geheim = secrets.token_bytes(20)
        with self.db() as c:
            self._da(c, k)
            c.execute("DELETE FROM aufgabe WHERE konto=? AND art='app'", (k["id"],))
            c.execute("INSERT INTO aufgabe VALUES(?,?,'app',?,?)", (self.abdruck("aufgabe-app", k["id"]), k["id"], self._zu("app " + k["id"], geheim), self.uhr() + HALB))
        wort = base64.b32encode(geheim).decode()
        adresse = f"otpauth://totp/TEIKEI:{k['mail'].replace('@', '%40').replace('+', '%2B')}?" + urlencode({"secret": wort, "issuer": "TEIKEI"})
        return {"geheim": " ".join(wort[i:i + 4] for i in range(0, 32, 4)), "adresse": adresse, "qr": qr(adresse)}

    def app_neu(self, k, code):
        self.frisch(k)
        versuch = self._versuch(k, "neu")
        with self.db() as c:
            self._da(c, k)
            a = c.execute("SELECT * FROM aufgabe WHERE konto=? AND art='app' AND bis>=?", (k["id"], self.uhr())).fetchone()
            if not a:
                raise Nein(409, "abgelaufen")
            c.execute("INSERT OR REPLACE INTO app VALUES(?,?,0,?)", (k["id"], a["inhalt"], self.uhr()))
            self._app_pruefen(c, k["id"], code)
            c.execute("DELETE FROM aufgabe WHERE abdruck=?", (a["abdruck"],))
            c.execute("DELETE FROM fehlversuch WHERE rowid=?", (versuch,))
            return self._faktor_neu(c, k, "app-neu")

    def _app_pruefen(self, c, kid, code):
        """Der laufende Code, der davor und der danach. Jeder geht nur einmal."""
        a = c.execute("SELECT * FROM app WHERE konto=?", (kid,)).fetchone()
        code, t = re.sub(r"\D", "", str(code)[:20]), int(self.uhr() // 30)
        geheim = a and self._auf("app " + kid, a["geheim"])
        for s in (t, t - 1, t + 1) if a else ():
            if s > a["schritt"] and hmac.compare_digest(app_code(geheim, s), code):
                c.execute("UPDATE app SET schritt=? WHERE konto=?", (s, kid))
                return
        raise Nein(401, "code")

    def app_weg(self, k):
        self.frisch(k)
        with self.db() as c:
            self._da(c, k)
            if not c.execute("DELETE FROM app WHERE konto=?", (k["id"],)).rowcount:
                raise Nein(404, "app")
            self._faktor_weg(c, k, "app-weg")

    # --- Verlorener Zugang

    def hilfe_bitten(self, k):
        """Alles verloren, auch die Notfallcodes. Ein Admin muss den Menschen kennen und Ja sagen, danach vergeht noch ein Tag."""
        with self.db() as c:
            self._da(c, k)
            if not k["s_halb"]:
                raise Nein(409, "art")
            if c.execute("INSERT OR IGNORE INTO ruecksetzung(konto,zeit) VALUES(?,?)", (k["id"], self.uhr())).rowcount:
                self._ereignis(c, k["id"], "hilfe-verlangt")
                self._brief(c, k["id"], "hilfe-verlangt", {})
                for a in c.execute("SELECT id FROM konto WHERE rolle='admin' AND id<>?", (k["id"],)).fetchall():
                    self._melden(c, a["id"], "zugang-verloren", k["id"])

    def hilfe_liste(self, k):
        """Nur wer gerade auf Hilfe wartet, nicht alle Menschen."""
        self._admin(k)
        with self.db() as c:
            alle = c.execute("SELECT konto.id, name, mail FROM ruecksetzung JOIN konto ON konto.id=konto WHERE ab=0 AND rolle<>'aus' AND konto.id<>?", (k["id"],)).fetchall()
            self._angesehen(c, k, [m["id"] for m in alle])
            return {"menschen": [dict(m) for m in alle]}

    def hilfe_geben(self, k, kid, ja):
        self._admin(k)
        self.frisch(k)
        with self.db() as c:
            self._admin(self._da(c, k))
            if kid == k["id"]:
                raise Nein(409, "selbst")
            if not c.execute("SELECT 1 FROM ruecksetzung WHERE konto=? AND ab=0", (kid,)).fetchone():
                raise Nein(404, "hilfe")
            if ja:
                c.execute("UPDATE ruecksetzung SET ab=? WHERE konto=?", (self.uhr() + WARTEN, kid))
            else:
                c.execute("DELETE FROM ruecksetzung WHERE konto=?", (kid,))
            self._ereignis(c, kid, "hilfe-ja" if ja else "hilfe-nein", wer=k["id"])
            self._brief(c, kid, "hilfe-ja" if ja else "hilfe-nein", {"ab": self.uhr() + WARTEN} if ja else {})

    def _hilfe_ende(self, c, kid):
        """Wer den zweiten Faktor hat, braucht kein Zurücksetzen. Fremde Anfragen enden so auch."""
        if c.execute("DELETE FROM ruecksetzung WHERE konto=?", (kid,)).rowcount:
            self._ereignis(c, kid, "hilfe-ende")

    def _hilfe_wirkt(self, c, kid):
        """Beim Anmelden mit dem Mailcode: Ist der Tag um, fallen die verlorenen Faktoren weg."""
        c.execute("DELETE FROM ruecksetzung WHERE zeit<?", (self.uhr() - 14 * TAG,))
        if c.execute("SELECT 1 FROM ruecksetzung WHERE konto=? AND ab>0 AND ab<=?", (kid, self.uhr())).fetchone():
            self._faktoren_weg(c, kid)

    def _faktoren_weg(self, c, kid):
        for t in (*FAKTOREN, "ruecksetzung"):
            c.execute(f"DELETE FROM {t} WHERE konto=?", (kid,))
        self._sitzungen_weg(c, "konto=?", (kid,))
        self._ereignis(c, kid, "zurueckgesetzt")
        self._kein_admin(c, kid)
        self._brief(c, kid, "faktor-weg", {"was": "zurueckgesetzt"})

    # --- Mailadresse

    def mail_neu(self, k, mail, sprache=None):
        """Code an die neue Adresse. Gehört sie schon jemandem, geht nichts hinaus, und die Antwort bleibt gleich."""
        self.frisch(k)
        wort, jetzt = f"{secrets.randbelow(10**12):012d}", self.uhr()
        with self.db() as c:
            self._da(c, k)
            n = c.execute("SELECT count(*) FROM codezahl WHERE mail=? AND zeit>?", ("neu " + k["id"], jetzt - 3600)).fetchone()[0]
            if n >= 5:
                raise Nein(429, "langsam")
            c.execute("INSERT INTO codezahl VALUES(?,?)", ("neu " + k["id"], jetzt))
            c.execute("DELETE FROM aufgabe WHERE konto=? AND art='mail'", (k["id"],))
            if not c.execute("SELECT 1 FROM konto WHERE mail=?", (mail,)).fetchone():
                c.execute("INSERT INTO aufgabe VALUES(?,?,'mail',?,?)", (self.abdruck("mailneu", k["id"], wort), k["id"], mail, jetzt + 3600))
                c.execute("INSERT INTO post(an,code,bis,sprache) VALUES(?,?,?,?)", (mail, wort, jetzt + 3600, k["sprache"]))

    def mail_fertig(self, k, code):
        self.frisch(k)
        code = re.sub(r"\D", "", str(code)[:40])
        with self.db() as c:
            self._da(c, k)
            a = c.execute("SELECT * FROM aufgabe WHERE abdruck=? AND konto=? AND bis>=?", (self.abdruck("mailneu", k["id"], code), k["id"], self.uhr())).fetchone()
            if not a:
                raise Nein(401, "code")
            self._mail_setzen(c, k["id"], a["inhalt"], self._endgueltig(c, k))
            c.execute("DELETE FROM aufgabe WHERE abdruck=?", (a["abdruck"],))

    def _endgueltig(self, c, k):
        """Wurde der letzte Wechsel zurückgeholt und bestätigt ihn der Mensch nun nochmals mit dem zweiten Schritt, gibt es kein neues Wort: Sonst nähme ein fremdes altes Postfach jeden Wechsel wieder zurück.
        Ein zweiter Schritt, der erst kurz vor dem Zurückholen oder danach dazukam, zählt nicht: Er könnte von dem sein, der die Adresse gestohlen hat."""
        jetzt, kid = self.uhr(), k["id"]
        z = c.execute("SELECT art, zeit FROM ereignis WHERE konto=? AND art IN ('mail-neu','mail-zurueck') ORDER BY id DESC LIMIT 1", (kid,)).fetchone()
        return bool(z and z["art"] == "mail-zurueck" and jetzt - z["zeit"] <= 30 * TAG and self._hat(c, kid) and jetzt - k["s_stark"] <= FRISCH
                    and not c.execute("SELECT 1 FROM ereignis WHERE konto=? AND art IN ('schluessel-neu','app-neu') AND zeit>?", (kid, z["zeit"] - RUHIG)).fetchone())

    def _mail_setzen(self, c, kid, mail, endgueltig=False):
        alt = c.execute("SELECT mail FROM konto WHERE id=?", (kid,)).fetchone()["mail"]
        if endgueltig:
            self._brief(c, kid, "mail-fest", {})
        else:
            wort = secrets.token_urlsafe(32)
            self._brief(c, kid, "mail-neu", {"_wort": wort})  # an die alte Adresse, solange sie noch im Konto steht
            c.execute("INSERT INTO aufgabe VALUES(?,?,'mailzurueck',?,?)", (self.abdruck("mailzurueck", wort), kid, alt, self.uhr() + ZURUECK))
        self._post_weg(c, alt)
        try:
            c.execute("UPDATE konto SET mail=? WHERE id=?", (mail, kid))
        except sqlite3.IntegrityError:
            raise Nein(409, "vergeben") from None
        self._ereignis(c, kid, "mail-neu")

    def mail_zurueck(self, wort):
        """«Das war ich nicht» aus der Mail an die alte Adresse: Sie gilt wieder, und alle Geräte sind abgemeldet. Der zweite Faktor bleibt, mehr bekommt niemand nur mit dem alten Postfach."""
        with self.db() as c:
            a = c.execute("SELECT rowid AS nr, * FROM aufgabe WHERE abdruck=? AND art='mailzurueck' AND bis>=?", (self.abdruck("mailzurueck", self._einfach(wort, 100)), self.uhr())).fetchone()
            if not a:
                raise Nein(404, "link")
            kid = a["konto"]
            jetzt_mail = c.execute("SELECT mail FROM konto WHERE id=?", (kid,)).fetchone()["mail"]
            self._post_weg(c, jetzt_mail)
            self._brief(c, kid, "mail-weg", {})       # an die Adresse, die jetzt wegfällt
            try:
                c.execute("UPDATE konto SET mail=? WHERE id=?", (a["inhalt"], kid))
            except sqlite3.IntegrityError:
                raise Nein(409, "vergeben") from None
            # Dieses Wort und jüngere sind verbraucht. Ältere bleiben: Sie gehören früheren Adressen, und die ursprüngliche darf ihren Rückweg nie durch einen späteren Wechsel verlieren.
            c.execute("DELETE FROM aufgabe WHERE konto=? AND (art='mail' OR art='mailzurueck' AND rowid>=?)", (kid, a["nr"]))
            self._sitzungen_weg(c, "konto=?", (kid,))
            self._ereignis(c, kid, "mail-zurueck")

    def profil(self, k, d):
        """Name, Sprache, und fürs Bild oben rechts: Bild und Profilseite, beides nur von den eigenen Webseiten."""
        neu = {}
        if "name" in d:
            neu["name"] = self._einfach(d["name"], 80)
            if not neu["name"]:
                raise Nein(400, "name")
        if "sprache" in d:
            if d["sprache"] not in ("de", "en"):
                raise Nein(400, "sprache")
            neu["sprache"] = d["sprache"]
        for f in ("bild", "ziel"):
            if f in d:
                w = d[f]
                if not isinstance(w, str) or len(w) > 500 or w and ("\\" in w or re.search(r"[\x00-\x20\x7f]", w) or not any(w.startswith(h + "/") for h in self.e["herkunft"])):
                    raise Nein(400, f)
                neu[f] = w
        if not neu:
            raise Nein(400, "format")
        with self.db() as c:
            self._da(c, k)
            c.execute(f"UPDATE konto SET {', '.join(f + '=?' for f in neu)} WHERE id=?", (*neu.values(), k["id"]))

    def verlauf(self, k):
        with self.db() as c:
            return {"verlauf": [{"zeit": int(z["zeit"]), "art": z["art"], "text": z["text"], "wer": z["name"] or "" if z["wer"] != k["id"] else ""}
                                for z in c.execute("SELECT ereignis.*, konto.name FROM ereignis LEFT JOIN konto ON konto.id=ereignis.wer WHERE ereignis.konto=? ORDER BY ereignis.id DESC LIMIT 100", (k["id"],))]}

    def _angesehen(self, c, k, kids):
        """Wer als Admin Namen und Mailadressen sieht, steht bei jedem Menschen im Verlauf, einmal am Tag."""
        schon = {z["konto"] for z in c.execute("SELECT konto FROM ereignis WHERE wer=? AND art='angesehen' AND zeit>?", (k["id"], self.uhr() - TAG))}
        for kid in kids:
            if kid != k["id"] and kid not in schon:
                self._ereignis(c, kid, "angesehen", wer=k["id"])

    # --- Eine Anmeldung für alle Webseiten (OpenID Connect, Authorization Code mit PKCE)

    def _rsa(self):
        """Mit diesem Schlüssel unterschreibt der Server, wer jemand ist. Er entsteht beim ersten Mal und verlässt den Server nie, auch nicht in der Sicherung."""
        if not getattr(self, "_rsa_da", None):
            p = os.path.join(self.e["ordner"], "unterschrift.pem")
            if not os.path.exists(p):
                neu = rsa.generate_private_key(65537, 2048).private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
                t = p + "." + secrets.token_hex(4)
                with os.fdopen(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
                    f.write(neu)
                with contextlib.suppress(FileExistsError):
                    os.link(t, p)                        # der erste gewinnt, auch wenn zwei gleichzeitig kommen
                os.unlink(t)
            with open(p, "rb") as f:
                self._rsa_da = serialization.load_pem_private_key(f.read(), None)
        return self._rsa_da

    def jwk(self):
        z = self._rsa().public_key().public_numbers()
        zahl = lambda n: b64(n.to_bytes((n.bit_length() + 7) // 8, "big"))      # noqa: E731
        d = {"e": zahl(z.e), "kty": "RSA", "n": zahl(z.n)}
        return {**d, "kid": b64(hashlib.sha256(json.dumps(d, separators=(",", ":")).encode()).digest()), "use": "sig", "alg": "RS256"}

    def jwt(self, d):
        t = ".".join(b64(json.dumps(x, separators=(",", ":"), ensure_ascii=False).encode()) for x in ({"alg": "RS256", "typ": "JWT", "kid": self.jwk()["kid"]}, d))
        return t + "." + b64(self._rsa().sign(t.encode(), padding.PKCS1v15(), hashes.SHA256()))

    def oidc(self):
        a = self.e["adresse"]
        return {"issuer": a, "authorization_endpoint": a + "/oauth/authorize", "token_endpoint": a + "/oauth/token", "userinfo_endpoint": a + "/oauth/userinfo", "jwks_uri": a + "/oauth/jwks",
                "end_session_endpoint": a + "/oauth/abmelden", "response_types_supported": ["code"], "response_modes_supported": ["query"], "grant_types_supported": ["authorization_code"],
                "subject_types_supported": ["public"], "id_token_signing_alg_values_supported": ["RS256"], "scopes_supported": ["openid", "profile", "email"], "code_challenge_methods_supported": ["S256"],
                "token_endpoint_auth_methods_supported": ["none", "client_secret_basic", "client_secret_post"], "acr_values_supported": ["1", "2"], "prompt_values_supported": ["none", "login"],
                "claims_supported": ["sub", "iss", "aud", "exp", "iat", "auth_time", "nonce", "acr", "name", "locale", "picture", "profile", "email", "email_verified"],
                "ui_locales_supported": ["de", "en"], "authorization_response_iss_parameter_supported": True, "request_parameter_supported": False, "request_uri_parameter_supported": False}

    def webseite_neu(self, wid, name, ziele, geheim=False, darf="", stark=False, ohne_pkce=False):
        """Nur am Server selbst aufrufbar: Welche Webseiten diese Anmeldung benutzen dürfen, bestimmt niemand übers Netz."""
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", wid) or not self._einfach(name, 60) or not ziele:
            raise Nein(400, "webseite")
        for z in ziele:
            u = urlsplit(z)
            if not (u.scheme == "https" and u.hostname or u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1")) or u.fragment or u.username or "*" in z or not u.path or re.search(r"[\s\\\x00-\x1f]", z):
                raise Nein(400, "ruecksprung")
        if ohne_pkce and not geheim:
            raise Nein(400, "pkce")
        wort = secrets.token_urlsafe(32) if geheim else ""
        with self.db() as c:
            c.execute("INSERT OR REPLACE INTO webseite VALUES(?,?,?,?,?,?,?)", (wid, self._einfach(name, 60), json.dumps(ziele), self.abdruck("webseite", wid, wort) if wort else "", "api" if darf else "", int(stark), int(ohne_pkce)))
        return wort

    def webseite_weg(self, wid):
        with self.db() as c:
            self._sitzungen_weg(c, "webseite=?", (wid,))
            return c.execute("DELETE FROM webseite WHERE id=?", (wid,)).rowcount

    def herkuenfte(self):
        """Webseiten, die aus dem Browser nach dem Zugang fragen dürfen."""
        with self.db() as c:
            return {"{0.scheme}://{0.netloc}".format(urlsplit(z)) for w in c.execute("SELECT ziele FROM webseite") for z in json.loads(w["ziele"])}

    def oauth_weiter(self, d, k=None):
        """Jemand kommt von einer unserer Webseiten. Antwort: wohin es geht, oder was noch fehlt. Zu einer Adresse, die nicht genau auf der Liste steht, führt nie ein Weg."""
        w = lambda n, laenge=2000: d[n] if isinstance(d.get(n), str) and len(d[n]) <= laenge else ""      # noqa: E731
        jetzt = self.uhr()
        with self.db() as c:
            s = c.execute("SELECT * FROM webseite WHERE id=?", (w("client_id", 60),)).fetchone()
            if not s or w("redirect_uri") not in json.loads(s["ziele"]):
                raise Nein(400, "webseite")
            ziel = w("redirect_uri")

            def hin(**f):
                f = {**f, **({"state": w("state")} if w("state") else {}), "iss": self.e["adresse"]}
                return ziel + ("&" if "?" in ziel else "?") + urlencode(f)
            umfang = w("scope", 300).split()
            pkce = re.fullmatch(r"[A-Za-z0-9_-]{43}", w("code_challenge", 60)) and w("code_challenge_method") == "S256"
            if w("response_type") != "code":
                return {"ziel": hin(error="unsupported_response_type")}
            if "openid" not in umfang or w("response_mode") not in ("", "query") or not pkce and not (s["ohne_pkce"] and not w("code_challenge", 2000)) or "request" in d or "request_uri" in d:
                return {"ziel": hin(error="invalid_request" if "openid" in umfang else "invalid_scope")}
            still, neu = "none" in w("prompt").split(), {"login", "select_account"} & set(w("prompt").split())
            alter = int(w("max_age", 9)) if w("max_age", 9).isdigit() else None
            antwort = {"webseite": s["name"], "abbruch": hin(error="access_denied")}
            seit = int(w("seit", 12)) if w("seit", 12).isdigit() else 0      # die Anmeldeseite sagt, wann sie geöffnet wurde: «prompt=login» ist erfüllt, wenn danach bestätigt wurde
            brauch = ""
            if not k or k["s_halb"]:
                brauch = "anmelden"
            elif (s["stark"] or "2" in w("acr_values").split()) and jetzt - k["s_stark"] > STARK:
                brauch = "stark"
            elif neu and not (seit and k["s_frisch"] >= max(seit - 1, jetzt - FRISCH)) or alter is not None and jetzt - k["s_frisch"] > max(alter, 30):
                brauch = "frisch"
            if brauch:
                return {"ziel": hin(error="login_required")} if still else {**antwort, "brauch": brauch}
            self._da(c, k)
            wort = secrets.token_urlsafe(32)
            c.execute("DELETE FROM weiter WHERE bis<?", (jetzt - 3600,))
            c.execute("INSERT INTO weiter(abdruck,webseite,sitzung,ziel,pruefwort,nonce,umfang,bis) VALUES(?,?,?,?,?,?,?,?)",
                      (self.abdruck("weiter", wort), s["id"], k["s_abdruck"], ziel, w("code_challenge", 60) if pkce else "", w("nonce", 500), " ".join(u for u in ("openid", "profile", "email") if u in umfang), jetzt + 60))
        return {**antwort, "ziel": hin(code=wort)}

    def oauth_token(self, d, kopf=""):
        """Die Webseite tauscht den Einmal-Code gegen den Zugang. Kommt derselbe Code zweimal, hat ihn jemand abgefangen: Dann ist auch der erste Zugang zu Ende."""
        wid, geheim = d.get("client_id", ""), d.get("client_secret", "")
        if kopf.startswith("Basic "):
            try:
                from urllib.parse import unquote_plus
                a, _, b = base64.b64decode(kopf[6:].strip(), validate=True).decode().partition(":")
                wid, geheim = unquote_plus(a), unquote_plus(b)
            except ValueError:
                raise OauthNein(401, "invalid_client") from None
        if d.get("grant_type") != "authorization_code":
            raise OauthNein(400, "unsupported_grant_type")
        jetzt, zweimal = self.uhr(), False
        with self.db() as c:
            s = c.execute("SELECT * FROM webseite WHERE id=?", (wid,)).fetchone()
            if not s or bool(s["geheim"]) != bool(geheim) or s["geheim"] and not hmac.compare_digest(s["geheim"], self.abdruck("webseite", wid, geheim)):
                raise OauthNein(401, "invalid_client")
            z = c.execute("SELECT * FROM weiter WHERE abdruck=? AND webseite=?", (self.abdruck("weiter", d.get("code", "")), wid)).fetchone()
            if z and z["kind"]:
                self._sitzungen_weg(c, "abdruck=?", (z["kind"],))
                zweimal = True
            else:
                pruef = b64(hashlib.sha256(d.get("code_verifier", "").encode()).digest())
                if (not z or z["bis"] < jetzt or z["ziel"] != d.get("redirect_uri") or z["pruefwort"] and not hmac.compare_digest(z["pruefwort"], pruef) or not z["pruefwort"] and d.get("code_verifier")):
                    raise OauthNein(400, "invalid_grant")
                e = c.execute("SELECT * FROM sitzung WHERE abdruck=? AND bis>=? AND halb=0", (z["sitzung"], jetzt)).fetchone()
                k = e and c.execute("SELECT * FROM konto WHERE id=? AND rolle<>'aus'", (e["konto"],)).fetchone()
                if not k:
                    raise OauthNein(400, "invalid_grant")
                wort = secrets.token_urlsafe(32)
                kind, bis = self.abdruck("sitzung", wort), min(jetzt + KURZ, e["bis"])
                neu = not c.execute("SELECT 1 FROM sitzung WHERE eltern=? AND webseite=?", (e["abdruck"], wid)).fetchone()
                c.execute("INSERT INTO sitzung(abdruck,konto,bis,nr,zeit,gesehen,geraet,frisch,stark,webseite,eltern,umfang) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                          (kind, k["id"], bis, secrets.token_hex(6), jetzt, jetzt, e["geraet"], e["frisch"], e["stark"], wid, e["abdruck"], z["umfang"] + (" api" if s["darf"] == "api" else "")))
                c.execute("UPDATE weiter SET kind=? WHERE abdruck=?", (kind, z["abdruck"]))
                if neu:
                    self._ereignis(c, k["id"], "webseite", s["name"])
                ausweis = {"iss": self.e["adresse"], "aud": wid, "iat": int(jetzt), "exp": int(jetzt + 600), "auth_time": int(e["frisch"]), "acr": "2" if jetzt - e["stark"] <= STARK else "1",
                           **({"nonce": z["nonce"]} if z["nonce"] else {}), **self._angaben(k, z["umfang"])}
        if zweimal:
            raise OauthNein(400, "invalid_grant")
        return {"access_token": wort, "token_type": "Bearer", "expires_in": int(bis - jetzt), "scope": z["umfang"], "id_token": self.jwt(ausweis)}

    def _angaben(self, k, umfang):
        u, d = umfang.split(), {"sub": k["id"]}
        if "profile" in u:
            d.update(name=k["name"], locale=k["sprache"], **({"picture": k["bild"]} if k["bild"] else {}), **({"profile": k["ziel"]} if k["ziel"] else {}))
        if "email" in u:
            d.update(email=k["mail"], email_verified=True)
        return d

    def abgang(self, d):
        """Nach dem Abmelden zurück, aber nur zu einer Webseite auf der Liste."""
        with self.db() as c:
            s = c.execute("SELECT * FROM webseite WHERE id=?", (str(d.get("client_id"))[:60],)).fetchone()
        ziel = d.get("ziel")
        u = urlsplit(ziel) if s and isinstance(ziel, str) and len(ziel) < 500 and not re.search(r"[\s\\\x00-\x1f]", ziel) else None
        gut = u and not u.username and any((u.scheme, u.netloc) == (urlsplit(z).scheme, urlsplit(z).netloc) for z in json.loads(s["ziele"]))
        return {"ziel": ziel if gut else "", "webseite": s["name"] if s else ""}
