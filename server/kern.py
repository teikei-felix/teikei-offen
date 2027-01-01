#!/usr/bin/env python3
# Im Auftrag der Produktverantwortung Agora
# Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 01.01.2027
"""Kleiner Server fürs Netzwerk: Anmeldung, eigene Webseiten, Fotoalben (Entwurf, nicht in Betrieb).

Eine Anmeldung für alles, was das Wiki nicht kann:
  Anmeldung   nur auf Einladung, mit Einmal-Code per Mail. Kein Passwort, keine Cookies. Gilt 28 Tage.
  Webseiten   in der Werkstatt gebaute Seiten sichern und zeigen, öffentlich unter /s/<name>.
              Öffentlich wird eine Seite erst, wenn jemand mit der Rolle «admin» sie freigibt.
  Fotoalben   ein Album je Veranstaltung, nur für Angemeldete. Jede Person kann jedes Foto sofort sperren.

Nur Standardbibliothek, dazu Pillow für Fotos. Lauscht nur auf 127.0.0.1, davor steht Caddy mit Verschlüsselung.
    kern.py dienst                       startet (Einstellungen aus der Umgebung, siehe EINSTELLUNG)
    kern.py einladen [--admin]           gibt einen Einladungscode aus (für die erste Person)
    kern.py code <mail>                  gibt einen Anmeldecode aus, solange noch kein Mailversand eingerichtet ist
    kern.py sichern <ordner>             sichert Datenbank und Fotos, behält 14 Stände der Datenbank
"""
import argparse
import base64
import contextlib
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import shutil
import smtplib
import sqlite3
import sys
import threading
import time
from email.message import EmailMessage
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

FASSUNG = "0.1"
TAG = 86400
GILT_ANMELDUNG = 28 * TAG        # Entscheid der Produktverantwortung: vier Wochen
GILT_CODE = 10 * 60
GILT_EINLADUNG = 30 * TAG
VERSUCHE = 5                     # falsche Eingaben je Code
CODES_JE_STUNDE = 5              # je Mailadresse
OFFENE_EINLADUNGEN = 3           # je Mitglied, Vorschlag
MAX_SEITE = 30_000_000
MAX_FOTO = 25_000_000
MAX_JSON = 64_000
MAX_SEITEN = 20                  # je Konto
MAX_PLATZ_FOTOS = 500_000_000    # je Konto
KANTE = 2000                     # längste Seite eines Fotos in Pixeln
PLATZ_RESERVE = 2_000_000_000    # darunter nimmt der Server keine Dateien mehr an
ZUSTIMMUNGEN = ("vorschlaege", "fotos", "verbindungen", "oeffentlich", "mail")   # Vertrauensraum: alle stehen am Anfang auf Nein
MAIL = re.compile(r"[^\s@,;<>\"]{1,64}@[^\s@,;<>\"]{1,190}\.[^\s@,;<>\".]{2,24}")
NAME_SEITE = re.compile(r"[a-z0-9](?:[a-z0-9-]{1,58}[a-z0-9])")
ALBUM = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9_.-]{0,79})")
VERGEBEN = {"admin", "api", "teikei", "login", "anmelden", "stand", "wiki", "agora", "hilfe", "konto"}

# Fremde Seiten laufen eingesperrt: eigener leerer Ursprung, kein Zugriff auf Anmeldungen, keine Verbindung und kein Formular
# nach aussen. Nur Logo und Schrift dürfen aus dem Wiki kommen.
SPERRE_SEITE = ("sandbox allow-scripts allow-popups allow-popups-to-escape-sandbox allow-top-navigation-by-user-activation; "
                "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob: {wiki}; media-src data: blob:; "
                "font-src data: {wiki}; connect-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors {rahmen}")



def _beilage(name):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), "rb") as f:
        return f.read()


VERWALTUNG, SCHRIFT = _beilage("verwaltung.html"), _beilage("geologica.woff2")
_skript = base64.b64encode(hashlib.sha256(re.search(rb"<script>(.*?)</script>", VERWALTUNG, re.S)[1]).digest()).decode()
SPERRE_VERWALTUNG = (f"default-src 'none'; script-src 'sha256-{_skript}'; style-src 'unsafe-inline'; font-src 'self'; connect-src 'self'; frame-src 'self'; "
                     "form-action 'none'; base-uri 'none'; frame-ancestors 'none'")

SCHEMA = """
CREATE TABLE IF NOT EXISTS konto(id TEXT PRIMARY KEY, mail TEXT NOT NULL UNIQUE, name TEXT NOT NULL, rolle TEXT NOT NULL, zeit REAL NOT NULL,
  eingeladen_von TEXT NOT NULL DEFAULT '', ja TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS einladung(abdruck TEXT PRIMARY KEY, von TEXT NOT NULL, rolle TEXT NOT NULL, bis REAL NOT NULL);
CREATE TABLE IF NOT EXISTS code(mail TEXT PRIMARY KEY, abdruck TEXT NOT NULL, bis REAL NOT NULL, versuche INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS codezahl(mail TEXT NOT NULL, zeit REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sitzung(abdruck TEXT PRIMARY KEY, konto TEXT NOT NULL, bis REAL NOT NULL);
CREATE TABLE IF NOT EXISTS seite(name TEXT PRIMARY KEY, konto TEXT NOT NULL, titel TEXT NOT NULL, stand TEXT NOT NULL, fassung TEXT NOT NULL,
  gezeigt TEXT NOT NULL DEFAULT '', stammdaten TEXT NOT NULL DEFAULT '', zeit REAL NOT NULL);
CREATE TABLE IF NOT EXISTS foto(id TEXT PRIMARY KEY, album TEXT NOT NULL, konto TEXT NOT NULL, zeit REAL NOT NULL, groesse INTEGER NOT NULL,
  breite INTEGER NOT NULL, hoehe INTEGER NOT NULL, gesperrt_von TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS foto_album ON foto(album, zeit);
CREATE TABLE IF NOT EXISTS nachricht(id INTEGER PRIMARY KEY, konto TEXT NOT NULL, art TEXT NOT NULL, bezug TEXT NOT NULL, zeit REAL NOT NULL, gelesen INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS post(id INTEGER PRIMARY KEY, an TEXT NOT NULL, code TEXT NOT NULL, bis REAL NOT NULL, versuche INTEGER NOT NULL DEFAULT 0, frei_ab REAL NOT NULL DEFAULT 0);
"""


class Nein(Exception):
    """Abgelehnt: Statuszahl und kurzer Name des Grundes."""

    def __init__(self, zahl, grund):
        super().__init__(grund)
        self.zahl, self.grund = zahl, grund


def einstellung():
    u = os.environ.get
    return {
        "ordner": u("TEIKEI_ORDNER", "/var/lib/teikei-server"),
        "port": int(u("TEIKEI_PORT", "8080")),
        "adresse": u("TEIKEI_ADRESSE", "http://127.0.0.1:8080").rstrip("/"),
        "herkunft": [h for h in u("TEIKEI_HERKUNFT", "https://wiki.teikei.us").split() if h],
        "smtp": u("TEIKEI_SMTP", ""), "smtp_port": int(u("TEIKEI_SMTP_PORT", "587")),
        "smtp_name": u("TEIKEI_SMTP_NAME", ""), "smtp_wort": u("TEIKEI_SMTP_WORT", ""),
    }


def einfach(w, laenge):
    """Text ohne Steuerzeichen, in einer Zeile."""
    if not isinstance(w, str):
        raise Nein(400, "format")
    return " ".join("".join(z if z.isprintable() else " " for z in w).split())[:laenge]


def mail_rein(w):
    w = einfach(w, 260).lower()
    if not MAIL.fullmatch(w):
        raise Nein(400, "mail")
    return w


class _Lesen(HTMLParser):
    """Titel und Stammdaten (script id="stammdaten") aus einer gesicherten Seite der Werkstatt."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.wo, self.titel, self.stammdaten = "", "", ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title" and not self.titel:
            self.wo = "titel"
        elif tag == "script" and a.get("id") == "stammdaten" and not self.stammdaten:
            self.wo = "stammdaten"

    def handle_endtag(self, tag):
        self.wo = ""

    def handle_data(self, d):
        if self.wo:
            setattr(self, self.wo, getattr(self, self.wo) + d)


class Kern:
    def __init__(self, e, uhr=time.time):
        self.e, self.uhr = e, uhr
        for o in ("seiten", "fotos"):
            os.makedirs(os.path.join(e["ordner"], o), mode=0o700, exist_ok=True)
        self.datei = os.path.join(e["ordner"], "kern.db")
        self.salz = self._salz()
        self.scheine, self.scheinschloss = {}, threading.Lock()      # kurze Scheine zum Anschauen: Wort -> (Fassung, bis), nur im Speicher
        self.bilder = threading.BoundedSemaphore(2)      # Bilder rechnen braucht viel Speicher
        with self.db() as c:
            c.executescript(SCHEMA)

    def _salz(self):
        p = os.path.join(self.e["ordner"], "salz")
        with contextlib.suppress(FileExistsError):
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_hex(32))
        with open(p) as f:
            return f.read().encode()

    def abdruck(self, *teile):
        return hmac.new(self.salz, "\0".join(teile).encode(), hashlib.sha256).hexdigest()

    @contextlib.contextmanager
    def db(self):
        c = sqlite3.connect(self.datei, timeout=15, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute("PRAGMA journal_mode=WAL")
            c.execute("PRAGMA secure_delete=ON")
            c.execute("BEGIN IMMEDIATE")
            try:
                yield c
            except BaseException:
                if c.in_transaction:
                    c.execute("ROLLBACK")
                raise
            if c.in_transaction:
                c.execute("COMMIT")
        finally:
            c.close()

    def pfad(self, art, name):
        return os.path.join(self.e["ordner"], art, name)

    def ablegen(self, art, name, daten):
        """Schreibt ganz oder gar nicht."""
        if shutil.disk_usage(self.e["ordner"]).free < PLATZ_RESERVE + len(daten):
            raise Nein(507, "voll")
        ziel = self.pfad(art, name)
        neu = f"{ziel}.{secrets.token_hex(4)}.neu"
        try:
            with open(neu, "wb") as f:
                f.write(daten)
                f.flush()
                os.fsync(f.fileno())
            os.replace(neu, ziel)
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(neu)

    def weg(self, art, name):
        with contextlib.suppress(FileNotFoundError):
            os.unlink(self.pfad(art, name))

    # --- Anmeldung ---------------------------------------------------------------------------------------------------

    def einladen(self, konto=None, rolle="mitglied"):
        jetzt, wort = self.uhr(), secrets.token_urlsafe(18)
        with self.db() as c:
            c.execute("DELETE FROM einladung WHERE bis<?", (jetzt,))
            if konto and konto["rolle"] != "admin":
                if rolle != "mitglied":
                    raise Nein(403, "rolle")
                if c.execute("SELECT count(*) FROM einladung WHERE von=?", (konto["id"],)).fetchone()[0] >= OFFENE_EINLADUNGEN:
                    raise Nein(429, "einladungen")
            c.execute("INSERT INTO einladung VALUES(?,?,?,?)", (self.abdruck("einladung", wort), konto["id"] if konto else "", rolle, jetzt + GILT_EINLADUNG))
        return wort

    def _einladung(self, c, wort):
        if not isinstance(wort, str) or not wort:
            return None
        return c.execute("SELECT * FROM einladung WHERE abdruck=? AND bis>=?", (self.abdruck("einladung", wort), self.uhr())).fetchone()

    def code(self, mail, einladung="", selbst=False):
        """Legt einen Code in die Post. Die Antwort ist immer gleich, damit niemand erfährt, wer ein Konto hat."""
        mail, jetzt = mail_rein(mail), self.uhr()
        wort = f"{secrets.randbelow(10**6):06d}"
        with self.db() as c:
            c.execute("DELETE FROM codezahl WHERE zeit<?", (jetzt - 3600,))
            if not selbst and not c.execute("SELECT 1 FROM konto WHERE mail=?", (mail,)).fetchone() and not self._einladung(c, einladung):
                return None
            if c.execute("SELECT count(*) FROM codezahl WHERE mail=?", (mail,)).fetchone()[0] >= CODES_JE_STUNDE:
                return None
            c.execute("INSERT INTO codezahl VALUES(?,?)", (mail, jetzt))
            c.execute("INSERT OR REPLACE INTO code VALUES(?,?,?,0)", (mail, self.abdruck("code", mail, wort), jetzt + GILT_CODE))
            c.execute("DELETE FROM post WHERE an=?", (mail,))
            if not selbst:
                c.execute("INSERT INTO post(an,code,bis) VALUES(?,?,?)", (mail, wort, jetzt + GILT_CODE))
        return wort if selbst else None

    def anmelden(self, mail, code, einladung="", name=""):
        mail, jetzt = mail_rein(mail), self.uhr()
        code = re.sub(r"\D", "", einfach(code, 20))
        falsch = False
        with self.db() as c:
            z = c.execute("SELECT * FROM code WHERE mail=? AND bis>=?", (mail, jetzt)).fetchone()
            if not z or z["versuche"] >= VERSUCHE:
                raise Nein(401, "code")
            if not hmac.compare_digest(z["abdruck"], self.abdruck("code", mail, code)):
                c.execute("UPDATE code SET versuche=versuche+1 WHERE mail=?", (mail,))
                falsch = True                             # erst nach dem Speichern ablehnen, sonst zählt der Versuch nicht
            else:
                k = c.execute("SELECT * FROM konto WHERE mail=?", (mail,)).fetchone()
                if not k:
                    e = self._einladung(c, einladung)
                    name = einfach(name, 80)
                    if not e:
                        raise Nein(403, "einladung")
                    if not name:
                        raise Nein(400, "name")
                    kid = secrets.token_hex(8)
                    c.execute("INSERT INTO konto(id,mail,name,rolle,zeit,eingeladen_von) VALUES(?,?,?,?,?,?)", (kid, mail, name, e["rolle"], jetzt, e["von"]))
                    c.execute("DELETE FROM einladung WHERE abdruck=?", (e["abdruck"],))
                else:
                    kid = k["id"]
                c.execute("DELETE FROM code WHERE mail=?", (mail,))
                c.execute("DELETE FROM sitzung WHERE bis<?", (jetzt,))
                wort = secrets.token_urlsafe(32)
                c.execute("INSERT INTO sitzung VALUES(?,?,?)", (self.abdruck("sitzung", wort), kid, jetzt + GILT_ANMELDUNG))
        if falsch:
            raise Nein(401, "code")
        return {"schluessel": wort, "bis": int(jetzt + GILT_ANMELDUNG)}

    def wer(self, wort):
        if wort:
            with self.db() as c:
                k = c.execute("SELECT konto.* FROM sitzung JOIN konto ON konto.id=sitzung.konto WHERE abdruck=? AND bis>=?", (self.abdruck("sitzung", wort), self.uhr())).fetchone()
            if k:
                return k
        raise Nein(401, "anmelden")

    def abmelden(self, konto, wort, ueberall=False):
        with self.db() as c:
            if ueberall:
                c.execute("DELETE FROM sitzung WHERE konto=?", (konto["id"],))
            else:
                c.execute("DELETE FROM sitzung WHERE abdruck=?", (self.abdruck("sitzung", wort),))

    def ich(self, k):
        ja = json.loads(k["ja"])
        return {"id": k["id"], "name": k["name"], "mail": k["mail"], "rolle": k["rolle"], "zustimmungen": {z: bool(ja.get(z)) for z in ZUSTIMMUNGEN}}

    def zustimmen(self, k, neu):
        if not isinstance(neu, dict) or not neu or any(z not in ZUSTIMMUNGEN or not isinstance(w, bool) for z, w in neu.items()):
            raise Nein(400, "zustimmung")
        with self.db() as c:
            ja = json.loads(c.execute("SELECT ja FROM konto WHERE id=?", (k["id"],)).fetchone()[0])
            ja.update(neu)
            c.execute("UPDATE konto SET ja=? WHERE id=?", (json.dumps(ja), k["id"]))

    def daten(self, k):
        """Alles, was der Server über diese Person weiss."""
        with self.db() as c:
            von = c.execute("SELECT name FROM konto WHERE id=?", (k["eingeladen_von"],)).fetchone()
            return {**self.ich(k), "seit": int(k["zeit"]), "eingeladen_von": von["name"] if von else "",
                    "seiten": [self._seite(s, True) for s in c.execute("SELECT * FROM seite WHERE konto=?", (k["id"],))],
                    "fotos": [{"id": f["id"], "album": f["album"], "zeit": int(f["zeit"]), "gesperrt": bool(f["gesperrt_von"])} for f in c.execute("SELECT * FROM foto WHERE konto=?", (k["id"],))],
                    "gesperrt": [f["id"] for f in c.execute("SELECT id FROM foto WHERE gesperrt_von=?", (k["id"],))]}

    def konto_loeschen(self, k):
        with self.db() as c:
            if k["rolle"] == "admin" and c.execute("SELECT count(*) FROM konto WHERE rolle='admin'").fetchone()[0] < 2:
                raise Nein(409, "letzter-admin")
            seiten = c.execute("SELECT fassung, gezeigt FROM seite WHERE konto=?", (k["id"],)).fetchall()
            fotos = c.execute("SELECT id FROM foto WHERE konto=?", (k["id"],)).fetchall()
            c.execute("DELETE FROM seite WHERE konto=?", (k["id"],))
            c.execute("DELETE FROM nachricht WHERE konto=? OR bezug IN (SELECT id FROM foto WHERE konto=?)", (k["id"], k["id"]))
            c.execute("DELETE FROM foto WHERE konto=?", (k["id"],))
            c.execute("UPDATE foto SET gesperrt_von='geloescht' WHERE gesperrt_von=?", (k["id"],))      # gesperrt bleibt gesperrt
            c.execute("UPDATE konto SET eingeladen_von='' WHERE eingeladen_von=?", (k["id"],))
            c.execute("DELETE FROM einladung WHERE von=?", (k["id"],))
            c.execute("DELETE FROM sitzung WHERE konto=?", (k["id"],))
            for t, f in (("code", "mail"), ("codezahl", "mail"), ("post", "an")):
                c.execute(f"DELETE FROM {t} WHERE {f}=?", (k["mail"],))
            c.execute("DELETE FROM konto WHERE id=?", (k["id"],))
        for s in seiten:
            for f in {s["fassung"], s["gezeigt"]} - {""}:
                self.weg("seiten", f)
        for f in fotos:
            self.weg("fotos", f["id"])

    # --- Webseiten ---------------------------------------------------------------------------------------------------

    def _seite(self, s, eigen=False):
        d = {"name": s["name"], "titel": s["titel"], "zeit": int(s["zeit"]), "adresse": f"{self.e['adresse']}/s/{s['name']}" if s["gezeigt"] else ""}
        if eigen:
            d.update(stand=s["stand"], stammdaten=json.loads(s["stammdaten"]) if s["stammdaten"] else None)
        return d

    def seite_sichern(self, k, name, daten):
        if not NAME_SEITE.fullmatch(name) or name in VERGEBEN:
            raise Nein(400, "name")
        try:
            text = daten.decode("utf-8")
        except UnicodeDecodeError:
            raise Nein(400, "format") from None
        if "<html" not in text[:5000].lower():
            raise Nein(400, "format")
        leser = _Lesen()
        leser.feed(text)
        stamm = ""
        if leser.stammdaten.strip():
            try:
                d = json.loads(leser.stammdaten)
                stamm = json.dumps(d, ensure_ascii=False) if isinstance(d, dict) else ""
            except (ValueError, RecursionError):
                raise Nein(400, "stammdaten") from None
        fassung = secrets.token_hex(16)
        self.ablegen("seiten", fassung, daten)
        alt = ""
        try:
            with self.db() as c:
                s = c.execute("SELECT * FROM seite WHERE name=?", (name,)).fetchone()
                if s and s["konto"] != k["id"]:
                    raise Nein(409, "vergeben")
                if not s and c.execute("SELECT count(*) FROM seite WHERE konto=?", (k["id"],)).fetchone()[0] >= MAX_SEITEN:
                    raise Nein(429, "seiten")
                if s and s["fassung"] != s["gezeigt"]:
                    alt = s["fassung"]
                titel = einfach(leser.titel, 120) or name
                c.execute("INSERT INTO seite(name,konto,titel,stand,fassung,stammdaten,zeit) VALUES(?,?,?,'entwurf',?,?,?) ON CONFLICT(name) DO UPDATE SET "
                          "titel=excluded.titel, stand='entwurf', fassung=excluded.fassung, stammdaten=excluded.stammdaten, zeit=excluded.zeit",
                          (name, k["id"], titel, fassung, stamm, self.uhr()))
                s = c.execute("SELECT * FROM seite WHERE name=?", (name,)).fetchone()
        except BaseException:
            self.weg("seiten", fassung)
            raise
        if alt:
            self.weg("seiten", alt)
        return self._seite(s, True)

    def seite_stand(self, k, name, was, fassung=""):
        alt = ""
        with self.db() as c:
            s = c.execute("SELECT * FROM seite WHERE name=?", (name,)).fetchone()
            admin = k["rolle"] == "admin"
            if not s or not (admin or s["konto"] == k["id"]):
                raise Nein(404, "seite")
            if was == "einreichen" and s["konto"] == k["id"]:
                c.execute("UPDATE seite SET stand='eingereicht' WHERE name=?", (name,))
                for a in c.execute("SELECT id FROM konto WHERE rolle='admin'").fetchall():
                    self._melden(c, a["id"], "seite-eingereicht", name)
            elif was == "freigeben":
                if not admin:
                    raise Nein(403, "rolle")
                if s["stand"] != "eingereicht" or fassung != s["fassung"]:
                    raise Nein(409, "fassung")           # nur genau das freigeben, was angeschaut wurde
                alt = s["gezeigt"] if s["gezeigt"] != s["fassung"] else ""
                c.execute("UPDATE seite SET stand='oeffentlich', gezeigt=fassung WHERE name=?", (name,))
                self._melden(c, s["konto"], "seite-oeffentlich", name)
            elif was == "zurueckgeben":                  # was schon öffentlich ist, bleibt öffentlich
                if not admin:
                    raise Nein(403, "rolle")
                if s["stand"] != "eingereicht" or fassung != s["fassung"]:
                    raise Nein(409, "fassung")
                c.execute("UPDATE seite SET stand='entwurf' WHERE name=?", (name,))
                self._melden(c, s["konto"], "seite-zurueckgegeben", name)
            elif was == "zurueckziehen":
                alt = s["gezeigt"] if s["gezeigt"] != s["fassung"] else ""
                c.execute("UPDATE seite SET stand='entwurf', gezeigt='' WHERE name=?", (name,))
                if s["konto"] != k["id"]:
                    self._melden(c, s["konto"], "seite-zurueckgezogen", name)
            else:
                raise Nein(400, "was")
        if alt:
            self.weg("seiten", alt)

    def seite_loeschen(self, k, name):
        with self.db() as c:
            s = c.execute("SELECT * FROM seite WHERE name=? AND konto=?", (name, k["id"])).fetchone()
            if not s:
                raise Nein(404, "seite")
            c.execute("DELETE FROM seite WHERE name=?", (name,))
        for f in {s["fassung"], s["gezeigt"]} - {""}:
            self.weg("seiten", f)

    def seite_lesen(self, name, k=None):
        """Ohne Konto: die freigegebene Fassung. Mit Konto: die eigene letzte Fassung (admin: jede eingereichte)."""
        with self.db() as c:
            s = c.execute("SELECT * FROM seite WHERE name=?", (name,)).fetchone()
        f = s and (s["gezeigt"] if not k else s["fassung"] if s["konto"] == k["id"] or (k["rolle"] == "admin" and s["stand"] == "eingereicht") else "")
        if not f:
            raise Nein(404, "seite")
        return self._datei("seiten", f), f

    def _datei(self, art, name):
        try:
            with open(self.pfad(art, name), "rb") as f:
                return f.read()
        except FileNotFoundError:                        # im selben Moment ersetzt oder gelöscht
            raise Nein(404, "weg") from None

    def seiten(self, k):
        with self.db() as c:
            eigene = [self._seite(s, True) for s in c.execute("SELECT * FROM seite WHERE konto=? ORDER BY zeit DESC", (k["id"],))]
            warten = [{**self._seite(s), "fassung": s["fassung"], "von": s["von"]} for s in c.execute("SELECT seite.*, konto.name von FROM seite JOIN konto ON konto.id=seite.konto WHERE stand='eingereicht' ORDER BY seite.zeit")] if k["rolle"] == "admin" else []
        return {"eigene": eigene, **({"eingereicht": warten} if k["rolle"] == "admin" else {})}

    def ansehen(self, k, name):
        """Schein für genau eine eingereichte Fassung, fünf Minuten gültig. So läuft die Seite eingesperrt unter eigener Adresse."""
        if k["rolle"] != "admin":
            raise Nein(403, "rolle")
        f, wort, jetzt = self.seite_lesen(name, k)[1], secrets.token_urlsafe(24), self.uhr()
        with self.scheinschloss:
            self.scheine = {w: s for w, s in self.scheine.items() if s[1] >= jetzt}
            self.scheine[wort] = (f, jetzt + 300)
        return {"adresse": f"/ansehen/{wort}", "fassung": f}

    def schein(self, wort):
        f, bis = self.scheine.get(wort, ("", 0))
        if bis < self.uhr():
            raise Nein(404, "schein")
        return self._datei("seiten", f)

    def kosmos(self):
        with self.db() as c:
            return {"seiten": [self._seite(s) for s in c.execute("SELECT * FROM seite WHERE gezeigt<>'' ORDER BY zeit DESC LIMIT 1000")]}

    # --- Fotoalben ---------------------------------------------------------------------------------------------------

    def foto_neu(self, k, album, daten, ohne_kinder):
        if not ALBUM.fullmatch(album):
            raise Nein(400, "album")
        if not ohne_kinder:
            raise Nein(400, "kinder")
        with self.bilder:
            bild, breite, hoehe = neu_zeichnen(daten)
        fid = secrets.token_hex(16)
        with self.db() as c:
            if (c.execute("SELECT coalesce(sum(groesse),0) FROM foto WHERE konto=?", (k["id"],)).fetchone()[0]) + len(bild) > MAX_PLATZ_FOTOS:
                raise Nein(429, "platz")
        self.ablegen("fotos", fid, bild)
        try:
            with self.db() as c:
                if not c.execute("SELECT 1 FROM konto WHERE id=?", (k["id"],)).fetchone():
                    raise Nein(401, "anmelden")
                c.execute("INSERT INTO foto(id,album,konto,zeit,groesse,breite,hoehe) VALUES(?,?,?,?,?,?,?)", (fid, album, k["id"], self.uhr(), len(bild), breite, hoehe))
        except BaseException:
            self.weg("fotos", fid)
            raise
        return {"id": fid, "breite": breite, "hoehe": hoehe}

    def alben(self):
        with self.db() as c:
            return {"alben": [{"album": a["album"], "fotos": a["n"]} for a in c.execute("SELECT album, count(*) n FROM foto WHERE gesperrt_von='' GROUP BY album ORDER BY max(zeit) DESC")]}

    def album(self, k, album):
        """Gesperrte Fotos sieht niemand. Nur wer gesperrt hat, sieht die Nummer, um es zurückzunehmen."""
        with self.db() as c:
            zeilen = c.execute("SELECT foto.*, konto.name FROM foto JOIN konto ON konto.id=foto.konto WHERE album=? ORDER BY foto.zeit, foto.id", (album,)).fetchall()
        return {"album": album, "fotos": [{"id": f["id"], "von": f["name"], "eigen": f["konto"] == k["id"], "zeit": int(f["zeit"]), "breite": f["breite"], "hoehe": f["hoehe"]} for f in zeilen if not f["gesperrt_von"]],
                "von_mir_gesperrt": [f["id"] for f in zeilen if f["gesperrt_von"] == k["id"]]}

    def foto_lesen(self, fid):
        with self.db() as c:
            if not c.execute("SELECT 1 FROM foto WHERE id=? AND gesperrt_von=''", (fid,)).fetchone():
                raise Nein(404, "foto")
        return self._datei("fotos", fid)

    def sperren(self, k, fid, an):
        with self.db() as c:
            f = c.execute("SELECT * FROM foto WHERE id=?", (fid,)).fetchone()
            if not f or (f["gesperrt_von"] and f["gesperrt_von"] != k["id"]):
                raise Nein(404, "foto")
            if an and not f["gesperrt_von"]:
                c.execute("UPDATE foto SET gesperrt_von=? WHERE id=?", (k["id"], fid))
                if f["konto"] != k["id"]:
                    self._melden(c, f["konto"], "foto-gesperrt", fid)     # ohne den Namen der Person, die gesperrt hat
            elif not an:
                c.execute("UPDATE foto SET gesperrt_von='' WHERE id=?", (fid,))

    def foto_loeschen(self, k, fid):
        with self.db() as c:
            if not c.execute("DELETE FROM foto WHERE id=? AND konto=?", (fid, k["id"])).rowcount:
                raise Nein(404, "foto")
        self.weg("fotos", fid)

    def _melden(self, c, konto, art, bezug):
        c.execute("INSERT INTO nachricht(konto,art,bezug,zeit) VALUES(?,?,?,?)", (konto, art, bezug, self.uhr()))

    def nachrichten(self, k, gelesen=False):
        with self.db() as c:
            z = [dict(n) for n in c.execute("SELECT id, art, bezug, zeit, gelesen FROM nachricht WHERE konto=? ORDER BY id DESC LIMIT 100", (k["id"],))]
            if gelesen:
                c.execute("UPDATE nachricht SET gelesen=1 WHERE konto=?", (k["id"],))
        return {"nachrichten": z}

    # --- Betrieb -----------------------------------------------------------------------------------------------------

    def stand(self):
        with self.db() as c:
            post = c.execute("SELECT count(*) FROM post WHERE bis>=?", (self.uhr(),)).fetchone()[0]
        frei = shutil.disk_usage(self.e["ordner"]).free
        return {"ok": frei > PLATZ_RESERVE, "fassung": FASSUNG, "mail": bool(self.e["smtp"]), "post_wartet": post, "frei_gb": round(frei / 1e9, 1)}

    def post_senden(self, senden=None):
        """Verschickt wartende Codes. Abgelaufene fallen weg, ein Fehler wird später nochmals versucht."""
        jetzt = self.uhr()
        with self.db() as c:
            c.execute("DELETE FROM post WHERE bis<?", (jetzt,))
            briefe = c.execute("SELECT * FROM post WHERE frei_ab<=? ORDER BY id LIMIT 50", (jetzt,)).fetchall()
        for b in briefe:
            try:
                (senden or self._smtp)(b["an"], b["code"])
            except (OSError, smtplib.SMTPException) as f:
                print(f"post: {type(f).__name__}", file=sys.stderr, flush=True)      # ohne Adresse und Inhalt
                with self.db() as c:
                    c.execute("UPDATE post SET versuche=versuche+1, frei_ab=? WHERE id=?", (jetzt + 15 * 2 ** min(b["versuche"], 4), b["id"]))
            else:
                with self.db() as c:
                    c.execute("DELETE FROM post WHERE id=?", (b["id"],))

    def _smtp(self, an, code):
        e, m = self.e, EmailMessage()
        m["From"], m["To"] = f"TEIKEI <{e['smtp_name']}>", an
        m["Subject"] = f"{code} ist dein Code für TEIKEI"
        m["Auto-Submitted"] = "auto-generated"
        m.set_content(f"Dein Code für die Anmeldung: {code}\n\nEr gilt zehn Minuten. Hast du ihn nicht bestellt, musst du nichts tun.\n\n"
                      f"Your sign-in code: {code}\n\nIt is valid for ten minutes. If you did not ask for it, you can ignore this mail.\n")
        import ssl
        with smtplib.SMTP(e["smtp"], e["smtp_port"], timeout=20) as s:
            s.starttls(context=ssl.create_default_context())
            s.login(e["smtp_name"], e["smtp_wort"])
            s.send_message(m)

    def sichern(self, ordner):
        os.makedirs(ordner, mode=0o700, exist_ok=True)
        ziel = os.path.join(ordner, time.strftime("kern-%Y-%m-%d-%H%M%S.db", time.gmtime(self.uhr())))
        quelle, neu = sqlite3.connect(self.datei), sqlite3.connect(ziel + ".neu")
        try:
            quelle.backup(neu)
            if neu.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("Sicherung beschädigt")
        finally:
            quelle.close()
            neu.close()
        os.replace(ziel + ".neu", ziel)
        shutil.copy2(os.path.join(self.e["ordner"], "salz"), ordner)
        for art in ("seiten", "fotos"):
            da = os.path.join(ordner, art)
            os.makedirs(da, mode=0o700, exist_ok=True)
            hier = {n for n in os.listdir(os.path.join(self.e["ordner"], art)) if not n.endswith(".neu")}
            for n in hier - set(os.listdir(da)):
                with contextlib.suppress(FileNotFoundError):
                    shutil.copy2(self.pfad(art, n), os.path.join(da, n + ".neu"))
                    os.replace(os.path.join(da, n + ".neu"), os.path.join(da, n))
            for n in set(os.listdir(da)) - hier:         # was ein Mensch gelöscht hat, verschwindet auch aus der Sicherung
                os.unlink(os.path.join(da, n))
        for n in sorted(n for n in os.listdir(ordner) if re.fullmatch(r"kern-.*\.db", n))[:-14]:
            os.unlink(os.path.join(ordner, n))
        return ziel


def neu_zeichnen(daten):
    """Zeichnet das Foto neu: Ort, Zeit, Gerät und alles andere neben dem Bild fallen weg."""
    from PIL import Image, ImageOps
    try:
        b = Image.open(io.BytesIO(daten), formats=("JPEG", "PNG", "WEBP"))
        if b.width * b.height > 60_000_000:
            raise Nein(413, "gross")
        b = ImageOps.exif_transpose(b)
        b.thumbnail((KANTE, KANTE))
        rein = Image.new("RGB", b.size, "white")
        rein.paste(b.convert("RGB"), mask=b.convert("RGBA").getchannel("A"))
        aus = io.BytesIO()
        rein.save(aus, "JPEG", quality=85, optimize=True)
    except Nein:
        raise
    except Exception:                                    # kaputte oder bösartige Dateien scheitern auf viele Arten
        raise Nein(400, "bild") from None
    return aus.getvalue(), *rein.size


class Bremse:
    """Zählt Anfragen je Absender und Minute, nur im Speicher. Adressen werden nirgends aufgeschrieben."""

    def __init__(self):
        self.schloss, self.minute, self.zahl = threading.Lock(), 0, {}

    def darf(self, wer, art, hoechstens):
        with self.schloss:
            m = int(time.time() // 60)
            if m != self.minute:
                self.minute, self.zahl = m, {}
            n = self.zahl[(wer, art)] = self.zahl.get((wer, art), 0) + 1
            return n <= hoechstens


class Annahme(BaseHTTPRequestHandler):
    server_version, sys_version = "TEIKEI", ""
    protocol_version = "HTTP/1.1"
    timeout = 60
    kern = bremse = None

    def log_message(self, *a):
        pass                                             # kein Protokoll über Menschen

    def antwort(self, zahl, inhalt, art="application/json; charset=utf-8", kopf=None):
        daten = inhalt if isinstance(inhalt, bytes) else json.dumps(inhalt, ensure_ascii=False).encode()
        self.send_response(zahl)
        h = {"Content-Type": art, "Content-Length": str(len(daten)), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
             "Referrer-Policy": "no-referrer", "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'", "Vary": "Origin", **(kopf or {})}
        if self.headers.get("Origin") in self.kern.e["herkunft"]:
            h.update({"Access-Control-Allow-Origin": self.headers["Origin"], "Access-Control-Allow-Headers": "Authorization, Content-Type",
                      "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE", "Access-Control-Max-Age": "600"})
        for n, w in h.items():
            self.send_header(n, w)
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(daten)

    def koerper(self, hoechstens):
        try:
            n = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            n = -1
        if n < 0 or self.headers.get("Transfer-Encoding"):
            raise Nein(411, "laenge")
        if n > hoechstens:
            raise Nein(413, "gross")
        self.gelesen = True
        daten = self.rfile.read(n)
        if len(daten) != n:
            raise Nein(400, "abgebrochen")
        return daten

    def json(self):
        try:
            d = json.loads(self.koerper(MAX_JSON) or b"{}")
        except (ValueError, RecursionError):
            raise Nein(400, "format") from None
        if not isinstance(d, dict):
            raise Nein(400, "format")
        return d

    def handle_any(self):
        self.gelesen = False
        try:
            try:
                zahl, inhalt, art, kopf = self.weg()
            except Nein as n:
                zahl, inhalt, art, kopf = n.zahl, {"ok": False, "fehler": n.grund}, "application/json; charset=utf-8", None
            except (ConnectionError, TimeoutError):
                raise
            except Exception as f:
                print(f"fehler: {type(f).__name__} bei {self.command}", file=sys.stderr, flush=True)
                zahl, inhalt, art, kopf = 500, {"ok": False, "fehler": "server"}, "application/json; charset=utf-8", None
            if not self.gelesen and self.headers.get("Content-Length", "0") != "0" or self.headers.get("Transfer-Encoding"):
                self.close_connection = True             # ungelesener Rest darf nicht als nächste Anfrage gelten
            self.antwort(zahl, inhalt, art, kopf)
        except (ConnectionError, TimeoutError):
            self.close_connection = True

    do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = do_OPTIONS = handle_any

    def weg(self):
        k, m = self.kern, "GET" if self.command == "HEAD" else self.command
        js = "application/json; charset=utf-8"
        gut = lambda d=None, zahl=200: (zahl, {"ok": True, **(d or {})}, js, None)      # noqa: E731
        u = urlsplit(self.path)
        t = [unquote(x) for x in u.path.strip("/").split("/")]
        frage = {n: w[-1] for n, w in parse_qs(u.query).items()}
        wer = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[-1].strip()
        if not self.bremse.darf(wer, "alles", 600):
            raise Nein(429, "langsam")
        if m == "OPTIONS":
            return 204, b"", js, None
        if m == "GET" and t == ["stand"]:
            d = k.stand()
            return 200 if d["ok"] else 503, d, js, None
        if m == "GET" and len(t) == 2 and t[0] == "s":
            daten, f = k.seite_lesen(t[1])
            return 200, daten, "text/html; charset=utf-8", {"Content-Security-Policy": SPERRE_SEITE.format(wiki=" ".join(k.e["herkunft"]), rahmen=" ".join(["'self'", *k.e["herkunft"]])), "Cache-Control": "no-cache"}
        if m == "GET" and len(t) == 2 and t[0] == "ansehen":
            return 200, k.schein(t[1]), "text/html; charset=utf-8", {"Content-Security-Policy": SPERRE_SEITE.format(wiki=" ".join(k.e["herkunft"]), rahmen="'self'")}
        if m == "GET" and t == ["verwaltung"]:
            return 200, VERWALTUNG, "text/html; charset=utf-8", {"Content-Security-Policy": SPERRE_VERWALTUNG}
        if m == "GET" and t == ["geologica.woff2"]:
            return 200, SCHRIFT, "font/woff2", {"Cache-Control": "max-age=86400"}
        if t[0] != "api" or len(t) < 2:
            raise Nein(404, "weg")
        t = t[1:]
        if m == "GET" and t == ["kosmos"]:
            return gut(k.kosmos())
        if m == "POST" and t == ["code"]:
            if not self.bremse.darf(wer, "code", 10):
                raise Nein(429, "langsam")
            d = self.json()
            k.code(d.get("mail"), d.get("einladung", ""))
            return gut()
        if m == "POST" and t == ["anmelden"]:
            if not self.bremse.darf(wer, "code", 10):
                raise Nein(429, "langsam")
            d = self.json()
            return gut(k.anmelden(d.get("mail"), d.get("code"), d.get("einladung", ""), d.get("name", "")))

        # Ab hier nur mit Anmeldung
        kopf = self.headers.get("Authorization", "")
        wort = kopf[7:].strip() if kopf.startswith("Bearer ") else ""
        ich = k.wer(wort)
        if t == ["ich"] and m == "GET":
            return gut(k.ich(ich))
        if t == ["ich"] and m == "DELETE":
            return gut(k.konto_loeschen(ich))
        if t == ["ich", "daten"] and m == "GET":
            return gut(k.daten(ich))
        if t == ["ich", "zustimmungen"] and m == "PUT":
            return gut(k.zustimmen(ich, self.json()))
        if t == ["abmelden"] and m == "POST":
            return gut(k.abmelden(ich, wort, self.json().get("ueberall") is True))
        if t == ["einladungen"] and m == "POST":
            return gut({"einladung": k.einladen(ich, "admin" if self.json().get("rolle") == "admin" else "mitglied")})
        if t == ["nachrichten"] and m in ("GET", "POST"):
            return gut(k.nachrichten(ich, m == "POST"))
        if t == ["seiten"] and m == "GET":
            return gut(k.seiten(ich))
        if t[0] == "seiten" and len(t) == 2:
            if m == "GET":
                daten, f = k.seite_lesen(t[1], ich)
                return 200, daten, "text/html; charset=utf-8", {"Content-Security-Policy": SPERRE_SEITE.format(wiki=" ".join(k.e["herkunft"]), rahmen="'none'")}
            if m == "PUT":
                return gut(k.seite_sichern(ich, t[1], self.koerper(MAX_SEITE)))
            if m == "DELETE":
                return gut(k.seite_loeschen(ich, t[1]))
        if t[0] == "seiten" and len(t) == 3 and t[2] == "ansehen" and m == "POST":
            return gut(k.ansehen(ich, t[1]))
        if t[0] == "seiten" and len(t) == 3 and m == "POST":
            return gut(k.seite_stand(ich, t[1], t[2], self.json().get("fassung", "")))
        if t == ["alben"] and m == "GET":
            return gut(k.alben())
        if t[0] == "alben" and len(t) == 2:
            if m == "GET":
                return gut(k.album(ich, t[1]))
            if m == "POST":
                return gut(k.foto_neu(ich, t[1], self.koerper(MAX_FOTO), frage.get("ohne_kinder") == "ja"), 201)
        if t[0] == "fotos" and len(t) == 2:
            if m == "GET":
                return 200, k.foto_lesen(t[1]), "image/jpeg", None
            if m == "DELETE":
                return gut(k.foto_loeschen(ich, t[1]))
        if t[0] == "fotos" and len(t) == 3 and t[2] == "sperre" and m in ("PUT", "DELETE"):
            return gut(k.sperren(ich, t[1], m == "PUT"))
        raise Nein(404, "weg")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 256                             # die Vorgabe 5 liess bei 40 gleichzeitigen Anfragen welche fallen


def dienst(e):
    k = Kern(e)
    h = type("A", (Annahme,), {"kern": k, "bremse": Bremse()})
    s = Server(("127.0.0.1", e["port"]), h)
    if e["smtp"]:
        def bote():
            while True:
                try:
                    k.post_senden()
                except Exception as f:                   # der Bote darf nie stehen bleiben
                    print(f"post: {type(f).__name__}", file=sys.stderr, flush=True)
                time.sleep(2)
        threading.Thread(target=bote, daemon=True).start()
    return s, k


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    b = p.add_subparsers(dest="was", required=True)
    b.add_parser("dienst")
    b.add_parser("einladen").add_argument("--admin", action="store_true")
    b.add_parser("code").add_argument("mail")
    b.add_parser("sichern").add_argument("ordner")
    a, e = p.parse_args(), einstellung()
    if a.was == "dienst":
        dienst(e)[0].serve_forever()
    elif a.was == "einladen":
        wort = Kern(e).einladen(rolle="admin" if a.admin else "mitglied")
        print(f"{e['adresse']}/verwaltung#einladung={wort}" if a.admin else wort)
    elif a.was == "code":
        print(Kern(e).code(a.mail, selbst=True) or "Zu viele Codes in einer Stunde, bitte später nochmals.")
    else:
        print(Kern(e).sichern(a.ordner))


if __name__ == "__main__":
    main()
