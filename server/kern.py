#!/usr/bin/env python3
# Im Auftrag der Produktverantwortung Agora
# Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 01.01.2027
"""Kleiner Server fürs Netzwerk: Anmeldung, eigene Webseiten, Fotoalben (Entwurf, nicht in Betrieb).

Eine Anmeldung für alles, was das Wiki nicht kann:
  Anmeldung   nur auf Einladung, mit Passkey oder Einmal-Code per Mail. Kein Passwort, keine Cookies. Gilt 28 Tage.
  Zugang      zweiter Faktor, Geräte, verlorener Zugang, Anmelden für andere Webseiten: zugang.py
  Nachrichten alle Mails, Deutsch und Englisch: briefe.py
  Webseiten   in der Werkstatt gebaute Seiten sichern und zeigen, öffentlich unter /s/<name>.
              Öffentlich wird eine Seite erst, wenn jemand mit der Rolle «admin» sie freigibt.
  Fotoalben   ein Album je Veranstaltung, nur für Angemeldete. Jede Person kann jedes Foto sofort sperren.

Dazu braucht er Pillow für Fotos, cryptography für Unterschriften und qrcode, alles aus Ubuntu. Lauscht nur auf 127.0.0.1, davor steht Caddy mit Verschlüsselung.
    kern.py dienst                       startet (Einstellungen aus der Umgebung, siehe EINSTELLUNG)
    kern.py einladen [--admin]           gibt einen Einladungscode aus (für die erste Person)
    kern.py code <mail>                  gibt einen Anmeldecode aus, solange noch kein Mailversand eingerichtet ist
    kern.py zuruecksetzen <mail>         nimmt den zweiten Faktor weg, wenn der einzige Admin alles verloren hat
    kern.py webseite …                   wer diese Anmeldung benutzen darf: liste, neu <id> <name> <rücksprung…>, weg <id>
    kern.py loeschen <mail>              löscht ein Konto mit allem, wenn ein Mensch darum bittet und nicht selbst hineinkommt
    kern.py sichern <ordner>             sichert Datenbank und Dateien, behält die Stände der letzten 14 Tage
    kern.py zurueckspielen <stand>       holt eine Sicherung zurück (Dienst vorher anhalten); Sperren und Löschungen von danach bleiben gültig
"""
import argparse
import base64
import contextlib
import hashlib
import hmac
import html
import io
import ipaddress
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
from email.utils import formatdate, make_msgid
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import briefe  # noqa: E402
from zugang import FAKTOREN, FRISCH, STARK, TAG, Nein, OauthNein, Zugang, geraet_name  # noqa: E402

FASSUNG = "0.5"
GILT_ANMELDUNG = 28 * TAG        # Entscheid der Produktverantwortung: vier Wochen
GILT_CODE = 60 * 60
GILT_EINLADUNG = 30 * TAG
# Der Code hat zwölf Ziffern. Raten lohnt sich damit nie, darum gibt es keine Sperre nach falschen Eingaben, mit der jemand andere aussperren könnte.
# Mails je Adresse: die ersten drei in einer Stunde mit einer Minute Abstand, danach alle 20 Minuten. Kommt keine neue, liegt also immer
# schon eine gültige im Postfach, auch wenn Fremde für diese Adresse bestellen.
ABSTAND_CODE = (60, 60, 60, 20 * 60)
FREMDE_AM_TAG = 100              # so viele Mails am Tag an Menschen ohne Konto, je Adresse höchstens eine in der Woche
GILT_BRIEF = 3 * TAG             # so lange versucht er es mit allen anderen Nachrichten
ABSTAND_NEUES = TAG / 2          # «Neu in deinem Profil» höchstens zweimal am Tag
GLEICH_LANG = 0.3                # so lange dauert jede Antwort auf eine Code-Anfrage, damit auch die Zeit nichts verrät
EINLADUNGEN = 3                  # je Mitglied in 30 Tagen, offene und eingelöste zusammen, Vorschlag
MAX_SEITE = 30_000_000
MAX_FOTO = 25_000_000
MAX_JSON = 64_000
MAX_KONTEN = 500                 # so viele Menschen, dann nimmt er keine neuen mehr an (TEIKEI_KONTEN)
MAX_SEITEN = 20                  # je Konto
MAX_PLATZ_FOTOS = 500_000_000    # je Konto
AEHNLICH = 12                    # so viele von 256 Bildpunkten dürfen abweichen, damit ein Foto noch als dasselbe gilt
GLEICHZEITIG = 1000              # offene Verbindungen insgesamt
JE_ANSCHLUSS = 20                # Anfragen gleichzeitig ohne Anmeldung, je Anschluss
JE_KONTO = 60                    # mit Anmeldung, ein Album lädt viele Fotos auf einmal
FRIST_KURZ, FRIST_LANG = 10, 300 # Sekunden für die ganze Anfrage: kurze Texte, Dateien
JE_MENSCH = 3                    # gleichzeitige Uploads je Konto
HALTEN = 14 * TAG                # so lange bleiben Sicherungen
KANTE = 2000                     # längste Seite eines Fotos in Pixeln
PLATZ_RESERVE = 2_000_000_000    # darunter nimmt der Server keine Dateien mehr an
ZUSTIMMUNGEN = ("vorschlaege", "fotos", "verbindungen", "oeffentlich", "mail")   # Vertrauensraum: alle stehen am Anfang auf Nein
_TEIL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
MAIL = re.compile(rf"(?=[^@]{{1,64}}@.{{1,190}}$)[a-z0-9_+'-]+(?:\.[a-z0-9_+'-]+)*@(?:{_TEIL}\.)+(?:[a-z]{{2,24}}|xn--[a-z0-9-]{{2,40}}[a-z0-9])", re.ASCII)
NAME_SEITE = re.compile(r"[a-z0-9](?:[a-z0-9-]{1,58}[a-z0-9])")
ALBUM = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9_.-]{0,79})")
VERGEBEN = {"admin", "api", "teikei", "login", "anmelden", "stand", "wiki", "agora", "hilfe", "konto", "oauth"}

# Seiten von Menschen sind still: kein Skript, keine Verbindung, kein Formular, keine Weiterleitung von selbst. So sieht der Admin genau das,
# was alle sehen, und die Seite kann nichts hinaussenden. Nur Bilder und Schrift dürfen aus dem Wiki kommen.
SPERRE_SEITE = ("sandbox allow-popups allow-popups-to-escape-sandbox allow-top-navigation-by-user-activation; "
                "default-src 'none'; style-src 'unsafe-inline' data:; img-src data: {wiki}; media-src data:; font-src data: {wiki}; "
                "form-action 'none'; base-uri 'none'; frame-ancestors {rahmen}")
VERBOTEN = {"iframe", "frame", "frameset", "object", "embed", "applet", "base", "link", "form", "input", "textarea", "select", "portal"}


def _beilage(name):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), "rb") as f:
        return f.read()


def _sperre(seite):
    """Nur das eine Skript, das in der Seite steht, und keine fremde Adresse."""
    skript = base64.b64encode(hashlib.sha256(re.search(rb"<script>(.*?)</script>", seite, re.S)[1]).digest()).decode()
    return f"default-src 'none'; script-src 'sha256-{skript}'; style-src 'unsafe-inline'; font-src 'self'; img-src 'self'; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'"


VERWALTUNG, ANMELDEN, SCHRIFT, BILD = _beilage("verwaltung.html"), _beilage("anmelden.html"), _beilage("geologica.woff2"), _beilage("willkommen.webp")
SPERRE_VERWALTUNG, SPERRE_ANMELDEN = "frame-src {seiten}; " + _sperre(VERWALTUNG), _sperre(ANMELDEN)

SCHEMA = """
CREATE TABLE IF NOT EXISTS konto(id TEXT PRIMARY KEY, mail TEXT NOT NULL UNIQUE, name TEXT NOT NULL, rolle TEXT NOT NULL, zeit REAL NOT NULL,
  eingeladen_von TEXT NOT NULL DEFAULT '', ja TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS einladung(abdruck TEXT PRIMARY KEY, von TEXT NOT NULL, rolle TEXT NOT NULL, bis REAL NOT NULL);
CREATE TABLE IF NOT EXISTS code(abdruck TEXT PRIMARY KEY, mail TEXT NOT NULL, bis REAL NOT NULL);
CREATE TABLE IF NOT EXISTS fremdbrief(abdruck TEXT PRIMARY KEY, zeit REAL NOT NULL);
CREATE TABLE IF NOT EXISTS codezahl(mail TEXT NOT NULL, zeit REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sitzung(abdruck TEXT PRIMARY KEY, konto TEXT NOT NULL, bis REAL NOT NULL);
CREATE TABLE IF NOT EXISTS seite(name TEXT PRIMARY KEY, konto TEXT NOT NULL, titel TEXT NOT NULL, stand TEXT NOT NULL, fassung TEXT NOT NULL,
  gezeigt TEXT NOT NULL DEFAULT '', stammdaten TEXT NOT NULL DEFAULT '', zeit REAL NOT NULL);
CREATE TABLE IF NOT EXISTS foto(id TEXT PRIMARY KEY, album TEXT NOT NULL, konto TEXT NOT NULL, zeit REAL NOT NULL, groesse INTEGER NOT NULL,
  breite INTEGER NOT NULL, hoehe INTEGER NOT NULL, bild TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS foto_album ON foto(album, zeit);
CREATE TABLE IF NOT EXISTS sperre(foto TEXT NOT NULL, konto TEXT NOT NULL, PRIMARY KEY(foto, konto));
CREATE TABLE IF NOT EXISTS sperrbild(bild TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS geloescht(was TEXT PRIMARY KEY, zeit REAL NOT NULL);
CREATE TABLE IF NOT EXISTS nachricht(id INTEGER PRIMARY KEY, konto TEXT NOT NULL, art TEXT NOT NULL, bezug TEXT NOT NULL, zeit REAL NOT NULL, gelesen INTEGER NOT NULL DEFAULT 0, text TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS post(id INTEGER PRIMARY KEY, an TEXT NOT NULL, code TEXT NOT NULL, bis REAL NOT NULL, versuche INTEGER NOT NULL DEFAULT 0, frei_ab REAL NOT NULL DEFAULT 0);
"""

SICHTBAR = "NOT EXISTS(SELECT 1 FROM sperre WHERE sperre.foto=foto.id) AND foto.konto NOT IN (SELECT id FROM konto WHERE rolle='aus')"


def einstellung():
    u = os.environ.get
    return {
        "ordner": u("TEIKEI_ORDNER", "/var/lib/teikei-server"),
        "port": int(u("TEIKEI_PORT", "8080")),
        "adresse": u("TEIKEI_ADRESSE", "http://127.0.0.1:8080").rstrip("/"),
        "seiten": u("TEIKEI_SEITEN", "").rstrip("/"),      # eigene Adresse für die Seiten der Menschen, leer: dieselbe
        "konten": int(u("TEIKEI_KONTEN", str(MAX_KONTEN))),
        "herkunft": [h for h in u("TEIKEI_HERKUNFT", "https://wiki.teikei.us").split() if h],
        "smtp": u("TEIKEI_SMTP", ""), "smtp_port": int(u("TEIKEI_SMTP_PORT", "587")),
        "smtp_name": u("TEIKEI_SMTP_NAME", ""), "smtp_wort": u("TEIKEI_SMTP_WORT", ""),
        "absender": u("TEIKEI_ABSENDER", ""),              # leer: dieselbe Adresse wie die Anmeldung am Postfach
        "rp": u("TEIKEI_PASSKEY_ADRESSE", ""),             # leer: die Adresse des Servers. Wechselt sie, gelten alte Passkeys nicht mehr
        "hilfe": u("TEIKEI_HILFE", "https://wiki.teikei.us/{sprache}/home/mitschreiben"),
        "logo": u("TEIKEI_LOGO", "https://wiki.teikei.us/home/logo/teikei-favicon-180.png"),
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


def stil_texte(stil):
    """Jeder Text in Anführungszeichen aus einem Stil, egal in welcher Eigenschaft oder Variable, dazu alles aus @counter-style und die Namen in attr()."""
    texte, namen = [], set()
    for s in dict.fromkeys((stil, html.unescape(stil))):     # in gezeichneten Bildern (SVG) löst der Browser Zeichen wie &quot; auch im Stil auf
        for z in re.finditer(r"/\*.*?(?:\*/|\Z)|\"((?:\\.|[^\"\\\n])*)(?:\"|\n|\Z)|'((?:\\.|[^'\\\n])*)(?:'|\n|\Z)", s, re.S):
            w = z[1] if z[1] is not None else z[2]
            if w:
                texte.append(entwertet(w))
        ohne = entwertet(re.sub(r"/\*.*?(?:\*/|\Z)", " ", s, flags=re.S))
        texte += re.findall(r"@counter-style([^}]*)", ohne, re.I)
        namen |= {n.lower() for n in re.findall(r"attr\(\s*([\w|-]+)", ohne, re.I)}
    return texte, namen


def entwertet(w):
    """Löst die Schreibweisen mit umgekehrtem Strich auf, mit denen sich Text im Stil verstecken lässt."""
    def eins(m):
        if m[1]:
            n = int(m[1], 16)
            return chr(n) if 0 < n < 0x110000 and not 0xD800 <= n < 0xE000 else "\ufffd"
        return "" if m[2] == "\n" else m[2]
    return re.sub(r"\\(?:([0-9a-fA-F]{1,6})\s?|(.))", eins, w, flags=re.S)


STIL = re.compile(r"<style(?=[\s/>])([^>]*)>(.*?)(?:</style\s*>|\Z)", re.S | re.I)
VERWEIS = "data:text/css;charset=utf-8;base64,"


def stile_heraus(text):
    """Alle Stile in einem Verweis vor dem Ende des Kopfs. Ein Stil-Block liesse sich sonst mit seinem eigenen Inhalt als sichtbarer Text auf die Seite stellen."""
    stuecke = []
    for m in STIL.finditer(text):
        nur, stil = re.search(r"\bmedia\s*=\s*(\"[^\"{};]*\"|'[^'{};]*'|[^\s\"'{};]+)", m[1], re.I), re.sub(r"<!\[CDATA\[|\]\]>", "", m[2])
        stuecke.append(f"@media {nur[1].strip(chr(34) + chr(39))}{{{stil}}}" if nur else stil)
    alle = "\n".join(stuecke)
    ohne = STIL.sub("", text)
    if not alle.strip():
        return ohne
    verweis = f'<link rel="stylesheet" href="{VERWEIS}{base64.b64encode(alle.encode()).decode()}">'
    i = re.search(r"</head\s*>|<body\b", ohne, re.I)
    return ohne[:i.start()] + verweis + ohne[i.start():] if i else ohne.replace(">", ">" + verweis, 1)


class _Lesen(HTMLParser):
    """Titel und Stammdaten (script id="stammdaten") aus einer gesicherten Seite der Werkstatt."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.wo, self.titel, self.stammdaten, self.aktiv, self.stil = "", "", "", False, ""
        self.texte, self.links, self.angaben = [], [], []

    def handle_starttag(self, tag, attrs):
        a = {n: w or "" for n, w in attrs}
        if tag == "link" and set(a) == {"rel", "href"} and a["rel"] == "stylesheet" and a["href"].startswith(VERWEIS):      # so legt der Server die Stile selbst ab
            try:
                self.stil += "\n" + base64.b64decode(a["href"][len(VERWEIS):], validate=True).decode()
            except ValueError:
                self.aktiv = True
            return
        # Die eigentliche Sperre ist SPERRE_SEITE. Hier geht es darum, dass niemand eine Seite einreicht, die dann nicht funktioniert.
        if (tag in VERBOTEN or tag == "script" and a.get("type", "").strip().lower() != "application/json" or tag == "meta" and "http-equiv" in a
                or any(n.startswith("on") or n == "srcdoc" or re.sub(r"[\x00-\x20]", "", w).lower().startswith(("javascript:", "vbscript:", "data:text")) for n, w in a.items())):
            self.aktiv = True
        self.texte += [a[n] for n in ("alt", "title", "aria-label", "label", "placeholder", "summary") if a.get(n, "").strip()]
        self.links += [w for n, w in a.items() if n in ("href", "xlink:href") and not w.startswith("#")]
        self.angaben += [(n, w) for n, w in a.items() if w.strip()]
        self.stil += "\n" + a.get("style", "")
        if tag == "style":
            self.wo, self.stil = "stil", self.stil + "\n"
        elif tag == "script":
            self.wo = "nichts"
        if tag == "title" and not self.titel:
            self.wo = "titel"
        elif tag == "script" and a.get("id") == "stammdaten" and not self.stammdaten:
            self.wo = "stammdaten"

    def handle_endtag(self, tag):
        self.wo = ""

    def handle_data(self, d):
        if self.wo == "nichts":
            return
        if self.wo:
            setattr(self, self.wo, getattr(self, self.wo) + d)
        elif d.strip():
            self.texte.append(d)

    def inhalt(self):
        """Der ganze Text und alle Links, auch was nur am Handy, erst später oder aus dem Stil erscheint. Was nicht mehr Platz hat, steht als Zahl da."""
        stil, namen = stil_texte(self.stil)
        stil += [w for n, w in self.angaben if n in namen]

        def ein(liste, hoechstens):
            alle = [x for x in dict.fromkeys(einfach(t, 10**9) for t in liste) if x]
            return [x if len(x) <= 2000 else f"{x[:2000]} … [+{len(x) - 2000}]" for x in alle[:hoechstens]], max(0, len(alle) - hoechstens)
        texte, mehr = ein([self.titel, *self.texte, *stil], 5000)
        links, mehr_links = ein(self.links, 1000)
        return {"texte": texte, "links": links, "gekuerzt": mehr + mehr_links + sum(len(t) > 2000 and t.endswith("]") for t in texte)}


class Kern(Zugang):
    GILT_ANMELDUNG = GILT_ANMELDUNG
    _einfach = staticmethod(einfach)

    def __init__(self, e, uhr=time.time):
        self.e, self.uhr = e, uhr
        for o in ("seiten", "fotos"):
            os.makedirs(os.path.join(e["ordner"], o), mode=0o700, exist_ok=True)
        self.datei = os.path.join(e["ordner"], "kern.db")
        self.salz = self._salz()
        self.seiten_adresse = e.get("seiten") or e["adresse"]
        self.post_gut = False                            # geht gerade Mail hinaus? Aus einer eigenen Probe, nie aus wartenden Briefen
        self.scheine, self.scheinschloss = {}, threading.Lock()      # kurze Scheine zum Anschauen: Wort -> (Fassung, bis), nur im Speicher
        self.bilder = threading.BoundedSemaphore(2)      # Bilder rechnen braucht viel Speicher
        with self.db() as c:
            c.executescript(SCHEMA)
            self._zugang_start(c)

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
            if konto:
                self._da(c, konto)
            if konto and konto["rolle"] != "admin":
                if rolle != "mitglied":
                    raise Nein(403, "rolle")
                if c.execute("SELECT (SELECT count(*) FROM einladung WHERE von=?1) + (SELECT count(*) FROM konto WHERE eingeladen_von=?1 AND zeit>?2)", (konto["id"], jetzt - GILT_EINLADUNG)).fetchone()[0] >= EINLADUNGEN:
                    raise Nein(429, "einladungen")
            c.execute("INSERT INTO einladung VALUES(?,?,?,?)", (self.abdruck("einladung", wort), konto["id"] if konto else "", rolle, jetzt + GILT_EINLADUNG))
        return wort

    def _einladung(self, c, wort):
        if not isinstance(wort, str) or not wort:
            return None
        return c.execute("SELECT * FROM einladung WHERE abdruck=? AND bis>=?", (self.abdruck("einladung", wort), self.uhr())).fetchone()

    def _da(self, c, k):
        """Das Konto gibt es in diesem Moment noch, und es ist nicht ausgeschlossen. Gehört in jede Änderung: zwischen Anfrage und Schreiben kann es gelöscht werden."""
        z = c.execute("SELECT * FROM konto WHERE id=? AND rolle<>'aus'", (k["id"],)).fetchone()
        if not z:
            raise Nein(401, "anmelden")
        if "echt" in k.keys() and k["rolle"] != k["echt"]:       # Admin ohne frischen zweiten Faktor: auch hier nur wie ein Mitglied
            z = {**z, "rolle": k["rolle"]}
        return z

    def code(self, mail, einladung="", selbst=False, sprache=""):
        """Legt einen Code in die Post. Die Antwort ist immer gleich, damit niemand erfährt, wer ein Konto hat."""
        mail, jetzt = mail_rein(mail), self.uhr()
        wort = f"{secrets.randbelow(10**12):012d}"
        with self.db() as c:
            c.execute("DELETE FROM codezahl WHERE zeit<?", (jetzt - 3600,))
            c.execute("DELETE FROM code WHERE bis<?", (jetzt,))
            c.execute("DELETE FROM post WHERE bis<?", (jetzt,))
            if not selbst:
                k = c.execute("SELECT rolle, sprache FROM konto WHERE mail=?", (mail,)).fetchone()
                sprache = sprache if sprache in ("de", "en") else k["sprache"] if k else "de"
                if k and k["rolle"] == "aus":
                    return None
                if not k and not self._einladung(c, einladung):
                    return self._ohne_konto(c, mail, sprache)
                n, letzte = c.execute("SELECT count(*), max(zeit) FROM codezahl WHERE mail=?", (mail,)).fetchone()
                if n and jetzt - letzte < ABSTAND_CODE[min(n, len(ABSTAND_CODE)) - 1]:
                    return None                          # der letzte Code gilt noch, mindestens 40 Minuten
                c.execute("INSERT INTO codezahl VALUES(?,?)", (mail, jetzt))
                c.execute("INSERT INTO post(an,code,bis,sprache) VALUES(?,?,?,?)", (mail, wort, jetzt + GILT_CODE, sprache))
            c.execute("INSERT INTO code VALUES(?,?,?)", (self.abdruck("code", mail, wort), mail, jetzt + GILT_CODE))
        return wort if selbst else None

    def _ohne_konto(self, c, mail, sprache):
        """Auch wer kein Konto hat, bekommt eine Antwort ins Postfach, auf der Seite sagen wir es nie. Gemerkt ist nur ein Abdruck der Adresse, eine Woche lang."""
        jetzt, ab = self.uhr(), self.abdruck("fremd", mail)
        c.execute("DELETE FROM fremdbrief WHERE zeit<?", (jetzt - 7 * TAG,))
        if (c.execute("SELECT 1 FROM fremdbrief WHERE abdruck=?", (ab,)).fetchone()
                or c.execute("SELECT count(*) FROM fremdbrief WHERE zeit>?", (jetzt - TAG,)).fetchone()[0] >= FREMDE_AM_TAG):
            return
        c.execute("INSERT INTO fremdbrief VALUES(?,?)", (ab, jetzt))
        c.execute("INSERT INTO post(an,code,bis,art,sprache) VALUES(?,'',?,'ohne-konto',?)", (mail, jetzt + GILT_CODE, sprache))

    def _mailcode(self, c, mail, code):
        code = re.sub(r"[^0-9]", "", einfach(code, 40))
        if not c.execute("SELECT 1 FROM code WHERE abdruck=? AND bis>=?", (self.abdruck("code", mail, code), self.uhr())).fetchone():
            raise Nein(401, "code")
        self._post_weg(c, mail)

    def anmelden(self, mail, code, einladung="", name="", sprache="", agent="", kennzeichen="", bleiben=True):
        """Mit dem Code aus der Mail. Hat das Konto einen zweiten Faktor, ist die Anmeldung erst halb: Sie darf noch nichts, bis er bestätigt ist."""
        mail, jetzt = mail_rein(mail), self.uhr()
        with self.db() as c:
            self._mailcode(c, mail, code)
            k = c.execute("SELECT * FROM konto WHERE mail=?", (mail,)).fetchone()
            if k and k["rolle"] == "aus":
                raise Nein(403, "ausgeschlossen")
            if not k:
                e = self._einladung(c, einladung)
                name = einfach(name, 80)
                if not e:
                    raise Nein(403, "einladung")
                if not name:
                    raise Nein(400, "name")
                if c.execute("SELECT count(*) FROM konto").fetchone()[0] >= self.e.get("konten", MAX_KONTEN):
                    raise Nein(507, "voll")
                kid = secrets.token_hex(8)
                c.execute("INSERT INTO konto(id,mail,name,rolle,zeit,eingeladen_von) VALUES(?,?,?,?,?,?)", (kid, mail, name, e["rolle"], jetzt, e["von"]))
                c.execute("DELETE FROM einladung WHERE abdruck=?", (e["abdruck"],))
            else:
                kid, e = k["id"], self._einladung(c, einladung)
                self._hilfe_wirkt(c, kid)
                if e and e["rolle"] == "admin" and c.execute("SELECT 1 FROM konto WHERE id=? AND rolle<>'admin'", (kid,)).fetchone():      # auch wer schon dabei ist, wird mit so einem Link Admin
                    c.execute("UPDATE konto SET rolle='admin' WHERE id=?", (kid,))
                    c.execute("DELETE FROM einladung WHERE abdruck=?", (e["abdruck"],))
                    self._ereignis(c, kid, "rolle-admin", wer=e["von"] or kid)
                else:
                    e = None
            if sprache in ("de", "en"):
                c.execute("UPDATE konto SET sprache=? WHERE id=?", (sprache, kid))
            self._sitzungen_weg(c, "bis<?", (jetzt,))
            hat = self._hat(c, kid)
            wort, bis, sid = self._sitzung_neu(c, kid, geraet_name(agent), kennzeichen, bleiben is not False, halb=bool(hat))
            if e and e["rolle"] == "admin" and not hat:
                c.execute("UPDATE konto SET anwaerter=? WHERE id=?", (sid, kid))      # gilt erst, wenn genau diese Anmeldung den zweiten Faktor einrichtet
        return {"schluessel": wort, "bis": int(bis), "halb": bool(hat), **({"faktoren": hat} if hat else {})}

    def _post_weg(self, c, mail):
        for w in ("code WHERE mail=?", "codezahl WHERE mail=?", "post WHERE an=? AND art='code'"):
            c.execute(f"DELETE FROM {w}", (mail,))

    def _sitzungen_weg(self, c, wo, was):
        """Beendet Anmeldungen und mit ihnen jeden Zugang, den andere Webseiten daraus haben."""
        n = c.execute(f"DELETE FROM sitzung WHERE {wo}", was).rowcount
        c.execute("DELETE FROM sitzung WHERE eltern<>'' AND eltern NOT IN (SELECT abdruck FROM sitzung)")
        c.execute("DELETE FROM weiter WHERE sitzung NOT IN (SELECT abdruck FROM sitzung)")
        return n

    def wer(self, wort):
        """Das Konto zu einer Anmeldung, mit den Angaben der Anmeldung unter s_… . «rolle» ist, was sie gerade darf: Admin nur mit zweitem Faktor aus den letzten zwölf Stunden und nur auf dem Server selbst."""
        if wort:
            jetzt = self.uhr()
            with self.db() as c:
                k = c.execute("SELECT konto.*, sitzung.* FROM sitzung JOIN konto ON konto.id=sitzung.konto WHERE abdruck=? AND bis>=? AND rolle<>'aus'", (self.abdruck("sitzung", wort), jetzt)).fetchone()
                if k and jetzt - k["gesehen"] > TAG:     # höchstens einmal am Tag, damit ein Mensch alte Geräte erkennt
                    c.execute("UPDATE sitzung SET gesehen=? WHERE abdruck=?", (jetzt, k["abdruck"]))
            if k:
                spalten = [d for d in k.keys()]
                n = spalten.index("abdruck")             # zuerst stehen die Spalten des Kontos, ab hier die der Anmeldung
                d = {**dict(zip(spalten[:n], tuple(k)[:n])), **{"s_" + x: w for x, w in zip(spalten[n:], tuple(k)[n:])}}
                d["echt"] = d["rolle"]
                if d["rolle"] == "admin" and (jetzt - d["s_stark"] > STARK or d["s_webseite"] or d["s_halb"]):
                    d["rolle"] = "mitglied"
                return d
        raise Nein(401, "anmelden")

    def abmelden(self, konto, wort, ueberall=False):
        with self.db() as c:
            if ueberall:
                self._sitzungen_weg(c, "konto=?", (konto["id"],))
                self._ereignis(c, konto["id"], "ueberall-ab")
            else:
                self._sitzungen_weg(c, "abdruck=?", (self.abdruck("sitzung", wort),))

    def ich(self, k):
        ja, d = json.loads(k["ja"]), {}
        if "s_abdruck" in k.keys():
            with self.db() as c:
                d = {"faktoren": self._hat(c, k["id"]), "halb": bool(k["s_halb"]), "frisch": int(k["s_frisch"]), "stark": int(k["s_stark"]),
                     "frisch_gilt": self.uhr() - k["s_frisch"] < FRISCH - 60, "stark_gilt": self.uhr() - k["s_stark"] < STARK - 60}
        return {"id": k["id"], "name": k["name"], "mail": k["mail"], "rolle": k["echt"] if "echt" in k.keys() else k["rolle"], "sprache": k["sprache"], "bild": k["bild"], "ziel": k["ziel"],
                "zustimmungen": {z: bool(ja.get(z)) for z in ZUSTIMMUNGEN}, **d}

    def zustimmen(self, k, neu):
        if not isinstance(neu, dict) or not neu or any(z not in ZUSTIMMUNGEN or not isinstance(w, bool) for z, w in neu.items()):
            raise Nein(400, "zustimmung")
        with self.db() as c:
            ja = json.loads(self._da(c, k)["ja"])
            ja.update(neu)
            c.execute("UPDATE konto SET ja=? WHERE id=?", (json.dumps(ja), k["id"]))

    def daten(self, k):
        """Alles, was der Server über diese Person weiss."""
        ich = {**self.ich(k), **self.zugang(k), **self.geraete(k), **self.verlauf(k)}
        with self.db() as c:
            von = c.execute("SELECT name FROM konto WHERE id=?", (k["eingeladen_von"],)).fetchone()
            return {**ich, "seit": int(k["zeit"]), "eingeladen_von": von["name"] if von else "",
                    "seiten": [self._seite(s, True) for s in c.execute("SELECT * FROM seite WHERE konto=?", (k["id"],))],
                    "fotos": [{"id": f["id"], "album": f["album"], "zeit": int(f["zeit"]), "gesperrt": bool(f["zu"])} for f in c.execute("SELECT *, EXISTS(SELECT 1 FROM sperre WHERE foto=id) zu FROM foto WHERE konto=?", (k["id"],))],
                    "gesperrt": [f["foto"] for f in c.execute("SELECT foto FROM sperre WHERE konto=?", (k["id"],))]}

    def menschen(self, k):
        self._admin(k)
        with self.db() as c:
            alle = c.execute("""SELECT konto.*, von.name von, r.ab hilfe, EXISTS(SELECT 1 FROM schluessel WHERE konto=konto.id) OR EXISTS(SELECT 1 FROM app WHERE konto=konto.id) faktor
                                FROM konto LEFT JOIN konto von ON von.id=konto.eingeladen_von LEFT JOIN ruecksetzung r ON r.konto=konto.id ORDER BY konto.name COLLATE NOCASE""").fetchall()
            self._angesehen(c, k, [m["id"] for m in alle])
            return {"menschen": [{"id": m["id"], "name": m["name"], "mail": m["mail"], "rolle": m["rolle"], "seit": int(m["zeit"]), "eingeladen_von": m["von"] or "", "ich": m["id"] == k["id"],
                                  "faktor": bool(m["faktor"]), "hilfe": "" if m["hilfe"] is None else "laeuft" if m["hilfe"] else "wartet"} for m in alle]}

    def rolle(self, k, kid, rolle):
        """Rolle geben, nehmen oder jemanden ausschliessen («aus»): sofort abgemeldet, Seiten und Fotos unsichtbar, nichts gelöscht, jederzeit umkehrbar."""
        self._admin(k)
        if rolle not in ("mitglied", "admin", "aus"):
            raise Nein(400, "rolle")
        with self.db() as c:
            self._admin(self._da(c, k))
            if kid == k["id"]:
                raise Nein(409, "selbst")                # so bleibt immer mindestens ein Admin
            if rolle == "admin" and c.execute("SELECT 1 FROM konto WHERE id=?", (kid,)).fetchone() and not self._hat(c, kid):
                raise Nein(409, "schritt-fehlt")         # sonst würde Admin, wer nur das Postfach dieses Menschen hat
            if not c.execute("UPDATE konto SET rolle=? WHERE id=?", (rolle, kid)).rowcount:
                raise Nein(404, "mensch")
            if rolle != "admin":                         # auch Einladungen mit mehr Rechten, die noch unterwegs sind
                c.execute("DELETE FROM einladung WHERE von=? AND (rolle='admin' OR ?='aus')", (kid, rolle))
            if rolle == "aus":
                self._sitzungen_weg(c, "konto=?", (kid,))
            self._ereignis(c, kid, "rolle-" + rolle, wer=k["id"])

    def _admin(self, k):
        if k["rolle"] != "admin":
            raise Nein(403, "stark" if "echt" in k.keys() and k["echt"] == "admin" and not k["s_webseite"] else "rolle")

    def konto_loeschen(self, k):
        with self.db() as c:
            if [z["id"] for z in c.execute("SELECT id FROM konto WHERE rolle='admin'")] == [k["id"]]:
                raise Nein(409, "letzter-admin")
            self._brief(c, k["id"], "konto-weg", {})
            seiten, fotos = self._konto_weg(c, k["id"])
            self._merken(c, "konto", k["id"])
        for s in seiten:
            for f in {s["fassung"], s["gezeigt"]} - {""}:
                self.weg("seiten", f)
        for f in fotos:
            self.weg("fotos", f["id"])

    def _konto_weg(self, c, kid):
        """Alles eines Menschen aus der Datenbank. Gibt zurück, welche Dateien danach wegmüssen."""
        mail = [m["mail"] for m in c.execute("SELECT mail FROM konto WHERE id=?", (kid,))]
        seiten = c.execute("SELECT name, fassung, gezeigt FROM seite WHERE konto=?", (kid,)).fetchall()
        fotos = c.execute("SELECT id FROM foto WHERE konto=?", (kid,)).fetchall()
        for s in seiten:
            self._seite_weg(c, s["name"])
        for f in fotos:
            self._foto_weg(c, f["id"])
        c.execute("DELETE FROM nachricht WHERE konto=?", (kid,))
        c.execute("INSERT OR IGNORE INTO sperre SELECT foto, 'geloescht' FROM sperre WHERE konto=?", (kid,))      # gesperrt bleibt gesperrt
        c.execute("DELETE FROM sperre WHERE konto=?", (kid,))
        c.execute("UPDATE konto SET eingeladen_von='' WHERE eingeladen_von=?", (kid,))
        c.execute("DELETE FROM einladung WHERE von=?", (kid,))
        self._sitzungen_weg(c, "konto=?", (kid,))
        for t in (*FAKTOREN, "aufgabe", "fehlversuch", "geraet", "ruecksetzung", "ereignis"):
            c.execute(f"DELETE FROM {t} WHERE konto=?", (kid,))
        c.execute("UPDATE ereignis SET wer='' WHERE wer=?", (kid,))
        c.execute("DELETE FROM nachricht WHERE art='zugang-verloren' AND bezug=?", (kid,))
        for m in mail:
            self._post_weg(c, m)
            c.execute("DELETE FROM post WHERE an=? AND art<>'konto-weg'", (m,))
        c.execute("DELETE FROM konto WHERE id=?", (kid,))
        return seiten, fotos

    def _seite_weg(self, c, name):
        c.execute("DELETE FROM seite WHERE name=?", (name,))
        c.execute("DELETE FROM nachricht WHERE art LIKE 'seite-%' AND bezug=?", (name,))      # der Name steht sonst noch bei den Admins

    def _foto_weg(self, c, fid):
        c.execute("INSERT OR IGNORE INTO sperrbild SELECT bild FROM foto WHERE id=?1 AND EXISTS(SELECT 1 FROM sperre WHERE foto=?1)", (fid,))      # gelöscht und nochmals hochgeladen ist kein Ausweg
        c.execute("DELETE FROM sperre WHERE foto=?", (fid,))
        c.execute("DELETE FROM nachricht WHERE bezug=?", (fid,))
        c.execute("DELETE FROM foto WHERE id=?", (fid,))

    def _merken(self, c, art, was):
        """Hält als Abdruck fest, dass etwas gelöscht wurde, damit eine alte Sicherung es nicht zurückbringt."""
        c.execute("DELETE FROM geloescht WHERE zeit<?", (self.uhr() - 2 * HALTEN,))
        c.execute("INSERT OR REPLACE INTO geloescht VALUES(?,?)", (self.abdruck("geloescht", art, was), self.uhr()))

    # --- Webseiten ---------------------------------------------------------------------------------------------------

    def _seite(self, s, eigen=False):
        d = {"name": s["name"], "titel": s["titel"], "zeit": int(s["zeit"]), "adresse": f"{self.seiten_adresse}/s/{s['name']}" if s["gezeigt"] else ""}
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
        if leser.aktiv:
            raise Nein(400, "skript")
        stamm = ""
        if leser.stammdaten.strip():
            try:
                d = json.loads(leser.stammdaten)
                stamm = json.dumps(d, ensure_ascii=False) if isinstance(d, dict) else ""
            except (ValueError, RecursionError):
                raise Nein(400, "stammdaten") from None
        # Die Stammdaten gehören der Person: gemerkt sind sie, in der Seite, die alle sehen, stehen sie nicht
        text = re.sub(r"<script\b.*?</script\s*>", "", text, flags=re.S | re.I)
        text = stile_heraus(text)
        nach = _Lesen()                                  # beim Herausschneiden darf nichts Verbotenes zusammenwachsen
        nach.feed(text)
        nach.close()
        if nach.aktiv or "<script" in text.lower() or "<![cdata[" in text.lower() or re.search(r"<style[\s/>]", text, re.I):
            raise Nein(400, "skript")
        daten = text.encode()
        fassung = secrets.token_hex(16)
        self.ablegen("seiten", fassung, daten)
        alt = ""
        try:
            with self.db() as c:
                self._da(c, k)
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

    def seite_stand(self, k, name, was, fassung="", satz=""):
        alt = ""
        with self.db() as c:
            k = self._da(c, k)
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
                self._melden(c, s["konto"], "seite-zurueckgegeben", name, einfach(satz, 300))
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
            self._seite_weg(c, name)
            self._merken(c, "fassung", s["fassung"])
        for f in {s["fassung"], s["gezeigt"]} - {""}:
            self.weg("seiten", f)

    def seite_lesen(self, name, k=None):
        """Ohne Konto: die freigegebene Fassung. Mit Konto: die eigene letzte Fassung (admin: jede eingereichte)."""
        with self.db() as c:
            s = c.execute("SELECT seite.* FROM seite JOIN konto ON konto.id=seite.konto WHERE seite.name=? AND rolle<>'aus'", (name,)).fetchone()
        f = s and (s["gezeigt"] if not k else s["fassung"] if s["konto"] == k["id"] or (k["rolle"] == "admin" and s["stand"] == "eingereicht") else "")
        if not f:
            raise Nein(404, "seite")
        return self._datei("seiten", f), f

    def _datei(self, art, name):
        """Offene Datei. Sie geht in kleinen Stücken hinaus, damit viele langsame Leser keinen Speicher füllen."""
        try:
            return open(self.pfad(art, name), "rb")
        except FileNotFoundError:                        # im selben Moment ersetzt oder gelöscht
            raise Nein(404, "weg") from None

    def seiten(self, k):
        with self.db() as c:
            eigene = [self._seite(s, True) for s in c.execute("SELECT * FROM seite WHERE konto=? ORDER BY zeit DESC", (k["id"],))]
            warten = [{**self._seite(s), "fassung": s["fassung"], "von": s["von"]} for s in c.execute("SELECT seite.*, konto.name von FROM seite JOIN konto ON konto.id=seite.konto WHERE stand='eingereicht' AND rolle<>'aus' ORDER BY seite.zeit")] if k["rolle"] == "admin" else []
        return {"eigene": eigene, **({"eingereicht": warten} if k["rolle"] == "admin" else {})}

    def ansehen(self, k, name):
        """Schein für genau eine eingereichte Fassung, fünf Minuten gültig. So läuft die Seite eingesperrt unter eigener Adresse."""
        self._admin(k)
        d, f = self.seite_lesen(name, k)
        with d:
            leser = _Lesen()
            leser.feed(d.read().decode())
            leser.close()
        wort, jetzt = secrets.token_urlsafe(24), self.uhr()
        with self.scheinschloss:
            self.scheine = {w: s for w, s in self.scheine.items() if s[1] >= jetzt}
            self.scheine[wort] = (f, jetzt + 300)
        return {"adresse": f"{self.e.get('seiten', '')}/ansehen/{wort}", "fassung": f, **leser.inhalt()}

    def schein(self, wort):
        f, bis = self.scheine.get(wort, ("", 0))
        if bis < self.uhr():
            raise Nein(404, "schein")
        return self._datei("seiten", f)

    def kosmos(self):
        with self.db() as c:
            return {"seiten": [self._seite(s) for s in c.execute("SELECT seite.* FROM seite JOIN konto ON konto.id=seite.konto WHERE gezeigt<>'' AND rolle<>'aus' ORDER BY seite.zeit DESC LIMIT 1000")]}

    # --- Fotoalben ---------------------------------------------------------------------------------------------------

    def foto_neu(self, k, album, daten, ohne_kinder):
        if not ALBUM.fullmatch(album):
            raise Nein(400, "album")
        if not ohne_kinder:
            raise Nein(400, "kinder")
        with self.bilder:
            bild, breite, hoehe, druck = neu_zeichnen(daten)
        fid = secrets.token_hex(16)
        with self.db() as c:
            if (c.execute("SELECT coalesce(sum(groesse),0) FROM foto WHERE konto=?", (k["id"],)).fetchone()[0]) + len(bild) > MAX_PLATZ_FOTOS:
                raise Nein(429, "platz")
        self.ablegen("fotos", fid, bild)
        try:
            with self.db() as c:
                self._da(c, k)
                zu = c.execute("SELECT bild FROM foto WHERE id IN (SELECT foto FROM sperre) UNION SELECT bild FROM sperrbild").fetchall()
                if any(gleich(druck, z["bild"]) for z in zu):
                    raise Nein(409, "gesperrt")
                c.execute("INSERT INTO foto(id,album,konto,zeit,groesse,breite,hoehe,bild) VALUES(?,?,?,?,?,?,?,?)", (fid, album, k["id"], self.uhr(), len(bild), breite, hoehe, druck))
        except BaseException:
            self.weg("fotos", fid)
            raise
        return {"id": fid, "breite": breite, "hoehe": hoehe}

    def alben(self):
        with self.db() as c:
            return {"alben": [{"album": a["album"], "fotos": a["n"]} for a in c.execute(f"SELECT album, count(*) n FROM foto WHERE {SICHTBAR} GROUP BY album ORDER BY max(zeit) DESC")]}

    def album(self, k, album):
        """Gesperrte Fotos sieht niemand. Nur wer gesperrt hat, sieht die Nummer, um es zurückzunehmen."""
        with self.db() as c:
            zeilen = c.execute(f"SELECT foto.*, konto.name FROM foto JOIN konto ON konto.id=foto.konto WHERE album=? AND {SICHTBAR} ORDER BY foto.zeit, foto.id", (album,)).fetchall()
            meine = [f["id"] for f in c.execute("SELECT id FROM foto JOIN sperre ON sperre.foto=id WHERE album=? AND sperre.konto=? ORDER BY zeit, id", (album, k["id"]))]
        return {"album": album, "fotos": [{"id": f["id"], "von": f["name"], "eigen": f["konto"] == k["id"], "zeit": int(f["zeit"]), "breite": f["breite"], "hoehe": f["hoehe"]} for f in zeilen],
                "von_mir_gesperrt": meine}

    def foto_lesen(self, fid):
        with self.db() as c:
            if not c.execute(f"SELECT 1 FROM foto WHERE id=? AND {SICHTBAR}", (fid,)).fetchone():
                raise Nein(404, "foto")
        return self._datei("fotos", fid)

    def sperren(self, k, fid, an):
        """Jede Person hat ihre eigene Sperre. Sichtbar ist ein Foto erst wieder, wenn alle zurückgenommen sind. Dasselbe Bild ein zweites Mal geht mit."""
        with self.db() as c:
            self._da(c, k)
            f = c.execute("SELECT bild FROM foto WHERE id=?", (fid,)).fetchone()
            if not f:
                raise Nein(404, "foto")
            if not an:
                if not c.execute("SELECT 1 FROM sperre WHERE foto=? AND konto=?", (fid, k["id"])).fetchone():
                    raise Nein(404, "foto")
                for g in c.execute("SELECT id, bild FROM foto JOIN sperre ON sperre.foto=id WHERE sperre.konto=?", (k["id"],)).fetchall():
                    if g["id"] == fid or gleich(f["bild"], g["bild"]):
                        c.execute("DELETE FROM sperre WHERE foto=? AND konto=?", (g["id"], k["id"]))
                return
            for g in c.execute("SELECT id, konto, bild, (SELECT count(*) FROM sperre WHERE foto=id AND sperre.konto<>foto.konto) n FROM foto").fetchall():
                if (g["id"] == fid or gleich(f["bild"], g["bild"])) and c.execute("INSERT OR IGNORE INTO sperre VALUES(?,?)", (g["id"], k["id"])).rowcount:
                    if g["konto"] != k["id"] and not g["n"]:
                        self._melden(c, g["konto"], "foto-gesperrt", g["id"])     # ohne den Namen der Person, die gesperrt hat

    def foto_loeschen(self, k, fid):
        with self.db() as c:
            if not c.execute("SELECT 1 FROM foto WHERE id=? AND konto=?", (fid, k["id"])).fetchone():
                raise Nein(404, "foto")
            self._foto_weg(c, fid)
            self._merken(c, "foto", fid)
        self.weg("fotos", fid)

    def _melden(self, c, konto, art, bezug, text=""):
        """Nachricht ins Profil. Wer Mails erlaubt hat, bekommt dazu einen Hinweis ohne Inhalt."""
        c.execute("INSERT INTO nachricht(konto,art,bezug,zeit,text) VALUES(?,?,?,?,?)", (konto, art, bezug, self.uhr(), text))
        z = c.execute("SELECT ja, brief FROM konto WHERE id=?", (konto,)).fetchone()
        if z and json.loads(z["ja"]).get("mail") and self.uhr() - z["brief"] > ABSTAND_NEUES:
            c.execute("UPDATE konto SET brief=? WHERE id=?", (self.uhr(), konto))
            self._brief(c, konto, "neues", {})

    def _brief(self, c, kid, art, daten):
        """Systemnachricht an ein Konto, in seiner Sprache."""
        k = c.execute("SELECT mail, sprache, ziel FROM konto WHERE id=?", (kid,)).fetchone()
        c.execute("DELETE FROM post WHERE bis<?", (self.uhr(),))      # auch solange noch kein Mailversand eingerichtet ist
        c.execute("INSERT INTO post(an,code,bis,art,sprache,daten) VALUES(?,'',?,?,?,?)", (k["mail"], self.uhr() + (GILT_CODE if art == "konto-weg" else GILT_BRIEF), art, k["sprache"], json.dumps({"zeit": self.uhr(), **daten, "_ziel": k["ziel"]})))

    def nachrichten(self, k, gelesen=False):
        with self.db() as c:
            z = [dict(n) for n in c.execute("SELECT id, art, bezug, zeit, gelesen, text FROM nachricht WHERE konto=? ORDER BY id DESC LIMIT 100", (k["id"],))]
            if gelesen:
                c.execute("UPDATE nachricht SET gelesen=1 WHERE konto=?", (k["id"],))
        return {"nachrichten": z}

    # --- Betrieb -----------------------------------------------------------------------------------------------------

    def stand(self):
        with self.db() as c:
            c.execute("SELECT 1 FROM konto LIMIT 1")
        frei = shutil.disk_usage(self.e["ordner"]).free
        return {"ok": frei > PLATZ_RESERVE, "fassung": FASSUNG, "mail": bool(self.e["smtp"]) and self.post_gut, "frei_gb": round(frei / 1e9, 1), "gesichert_vor_tagen": self._gesichert()}

    def _gesichert(self):
        """Alter der letzten gelungenen Sicherung in Tagen, None: noch nie."""
        try:
            return round(max(0, self.uhr() - os.path.getmtime(os.path.join(self.e["ordner"], "gesichert"))) / TAG, 1)
        except FileNotFoundError:
            return None

    def post_senden(self, senden=None):
        """Verschickt wartende Codes. Abgelaufene fallen weg, ein Fehler wird später nochmals versucht."""
        jetzt = self.uhr()
        with self.db() as c:
            c.execute("DELETE FROM post WHERE bis<?", (jetzt,))
            briefe = c.execute("SELECT * FROM post WHERE frei_ab<=? ORDER BY id LIMIT 50", (jetzt,)).fetchall()
        for b in briefe:
            try:
                senden(b["an"], b["code"]) if senden else self._smtp(b["an"], b["code"], b["art"], b["sprache"], json.loads(b["daten"]))
            except Exception as f:                       # ein kaputter Brief darf die anderen nie aufhalten
                print(f"post: {type(f).__name__}", file=sys.stderr, flush=True)      # ohne Adresse und Inhalt
                with self.db() as c:
                    c.execute("UPDATE post SET versuche=versuche+1, frei_ab=? WHERE id=?", (jetzt + 15 * 2 ** min(b["versuche"], 4), b["id"]))
            else:
                with self.db() as c:
                    c.execute("DELETE FROM post WHERE id=?", (b["id"],))

    def _smtp(self, an, code, art="code", sprache="de", daten=None):
        e, m, daten = self.e, EmailMessage(), dict(daten or {})
        ziel, wort = daten.pop("_ziel", ""), daten.pop("_wort", "")
        betreff, text, seite = briefe.brief(art, sprache, {**daten, **({"code": code} if code else {})},
                                            {"konto": e["adresse"] + "/konto", "profil": ziel or e["adresse"] + "/konto", "zurueck": f"{e['adresse']}/anmelden#zurueck={wort}", "hilfe": e["hilfe"].format(sprache=sprache), "logo": e["logo"]})
        absender = e.get("absender") or e["smtp_name"]
        m["From"], m["To"], m["Subject"] = f"TEIKEI <{absender}>", an, betreff
        m["Date"], m["Message-ID"] = formatdate(), make_msgid(domain=absender.partition("@")[2])
        m["Auto-Submitted"], m["X-Auto-Response-Suppress"] = "auto-generated", "All"      # keine Abwesenheitsnotizen zurück
        m["Content-Language"] = sprache
        m.set_content(text)
        m.add_alternative(seite, subtype="html")
        with self._postfach() as s:
            s.send_message(m)

    @contextlib.contextmanager
    def _postfach(self):
        import ssl
        e = self.e
        with smtplib.SMTP(e["smtp"], e["smtp_port"], timeout=20) as s:
            s.starttls(context=ssl.create_default_context())
            s.login(e["smtp_name"], e["smtp_wort"])
            yield s

    def post_proben(self):
        """Meldet sich am Postfach an, ohne etwas zu schicken. Nur daraus kommt «mail» in /stand."""
        try:
            with self._postfach() as s:
                self.post_gut = s.noop()[0] == 250
        except Exception as f:
            print(f"postfach: {type(f).__name__}", file=sys.stderr, flush=True)
            self.post_gut = False

    def sichern(self, ordner):
        os.makedirs(ordner, mode=0o700, exist_ok=True)
        salz = os.path.join(ordner, "salz")
        if os.path.exists(salz):
            with open(salz, "rb") as f:
                if f.read() != self.salz:                # ein neuer, leerer Server darf die Sicherung des alten nie anfassen
                    raise SystemExit("In diesem Ordner liegt die Sicherung eines anderen Servers. Ich ändere nichts daran. Zurückholen: zurueckspielen, sonst einen anderen Ordner nehmen.")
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
        shutil.copy2(os.path.join(self.e["ordner"], "salz"), salz)
        grenze = time.strftime("kern-%Y-%m-%d-%H%M%S.db", time.gmtime(self.uhr() - HALTEN))
        for n in staende(ordner):
            if n < grenze:
                os.unlink(os.path.join(ordner, n))
        for n in os.listdir(self.e["ordner"]):           # was beim Zurückspielen beiseitegelegt wurde, geht nach derselben Frist
            if n.startswith("vorher-") and n < grenze.replace("kern-", "vorher-").removesuffix(".db"):
                shutil.rmtree(os.path.join(self.e["ordner"], n))
        braucht = {"seiten": set(), "fotos": set()}      # was irgendein aufgehobener Stand noch braucht, bleibt; der Rest geht
        for n in staende(ordner):
            c = sqlite3.connect(f"file:{os.path.join(ordner, n)}?mode=ro", uri=True)
            braucht["seiten"] |= {x for z in c.execute("SELECT fassung, gezeigt FROM seite") for x in z if x}
            braucht["fotos"] |= {z[0] for z in c.execute("SELECT id FROM foto")}
            c.close()
        for art, namen in braucht.items():
            da = os.path.join(ordner, art)
            os.makedirs(da, mode=0o700, exist_ok=True)
            for n in namen - set(os.listdir(da)):
                with contextlib.suppress(FileNotFoundError):
                    shutil.copy2(self.pfad(art, n), os.path.join(da, n + ".neu"))
                    os.replace(os.path.join(da, n + ".neu"), os.path.join(da, n))
            for n in set(os.listdir(da)) - namen:
                os.unlink(os.path.join(da, n))
        marke = os.path.join(self.e["ordner"], "gesichert")
        with open(marke, "w"):
            pass
        os.utime(marke, (self.uhr(), self.uhr()))
        return ziel


def staende(ordner):
    return sorted(n for n in os.listdir(ordner) if re.fullmatch(r"kern-\d{4}-\d\d-\d\d-\d{6}\.db", n))


def zurueckspielen(e, stand):
    """Holt einen Stand aus der Sicherung. Was danach gesperrt oder gelöscht wurde, gilt weiter, soweit es ein neuerer Stand noch weiss. Der bisherige Stand bleibt daneben liegen."""
    ordner, name = os.path.split(os.path.abspath(stand))
    if name not in staende(ordner):
        raise SystemExit("Das ist kein Stand aus der Sicherung.")
    c = sqlite3.connect(f"file:{stand}?mode=ro", uri=True)
    gut = c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    c.close()
    if not gut:
        raise SystemExit("Dieser Stand ist beschädigt. Ich ändere nichts, nimm einen anderen.")
    da, alt = e["ordner"], os.path.join(e["ordner"], time.strftime("vorher-%Y-%m-%d-%H%M%S", time.gmtime()))
    os.makedirs(alt, mode=0o700)
    for n in ("kern.db", "kern.db-wal", "kern.db-shm", "salz", "seiten", "fotos"):
        if os.path.exists(os.path.join(da, n)):
            os.replace(os.path.join(da, n), os.path.join(alt, n))
    shutil.copy2(stand, os.path.join(da, "kern.db"))
    shutil.copy2(os.path.join(ordner, "salz"), da)
    k = Kern(e)
    fehlt = 0
    with k.db() as c:
        for z in c.execute("SELECT name, fassung, gezeigt FROM seite").fetchall():
            da_sind = [os.path.exists(os.path.join(ordner, "seiten", x)) for x in (z["fassung"], z["gezeigt"] or z["fassung"])]
            if all(da_sind):
                for x in {z["fassung"], z["gezeigt"]} - {""}:
                    shutil.copy2(os.path.join(ordner, "seiten", x), k.pfad("seiten", x))
            else:                                        # im Moment der Sicherung gelöscht oder ersetzt
                k._seite_weg(c, z["name"])
                fehlt += 1
        for z in c.execute("SELECT id FROM foto").fetchall():
            try:
                shutil.copy2(os.path.join(ordner, "fotos", z["id"]), k.pfad("fotos", z["id"]))
            except FileNotFoundError:
                k._foto_weg(c, z["id"])
                fehlt += 1
    # Nachführen, der Reihe nach: neuere Sicherungen, zuletzt der Stand, der bis eben lief, wenn er vom selben Server stammt
    quellen = [os.path.join(ordner, n) for n in staende(ordner) if n > name]
    with contextlib.suppress(FileNotFoundError), open(os.path.join(alt, "salz"), "rb") as f:
        quellen += [os.path.join(alt, "kern.db")] if f.read() == k.salz else []
    weg, n = [], 0
    for q in quellen:
        try:
            neu = sqlite3.connect(q)
            neu.row_factory = sqlite3.Row
            sperren = neu.execute("SELECT foto, konto FROM sperre").fetchall()
            fotos = [z["id"] for z in neu.execute("SELECT id FROM foto")]
            bilder = neu.execute("SELECT bild FROM sperrbild").fetchall()
            fort = {z["was"] for z in neu.execute("SELECT was FROM geloescht")}
            konten = neu.execute("SELECT rolle, ja, id FROM konto").fetchall()
            zu = neu.execute("SELECT name FROM seite WHERE gezeigt=''").fetchall()
            tabellen = {z[0] for z in neu.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            zugang = {t: [tuple(z) for z in neu.execute(f"SELECT * FROM {t}")] for t in FAKTOREN} if tabellen >= set(FAKTOREN) else None
            namen = neu.execute("SELECT mail, name, sprache, bild, ziel, id FROM konto").fetchall() if zugang is not None else []
            neu.close()
        except sqlite3.Error as f:
            print(f"Ein neuerer Stand ist nicht lesbar, Sperren daraus fehlen: {type(f).__name__}", file=sys.stderr)
            continue
        n += 1
        with k.db() as c:
            c.executemany("DELETE FROM sperre WHERE foto=?", [(x,) for x in fotos])
            c.executemany("INSERT OR IGNORE INTO sperre SELECT ?1, ?2 WHERE EXISTS(SELECT 1 FROM foto WHERE id=?1)", [(z["foto"], z["konto"]) for z in sperren])
            c.executemany("INSERT OR IGNORE INTO sperrbild VALUES(?)", [(z["bild"],) for z in bilder])
            c.executemany("UPDATE konto SET rolle=?, ja=? WHERE id=?", [tuple(z) for z in konten])       # Rechte und Zustimmungen, wie zuletzt
            c.executemany("UPDATE OR IGNORE konto SET mail=?, name=?, sprache=?, bild=?, ziel=? WHERE id=?", [tuple(z) for z in namen])
            for t, zeilen in (zugang or {}).items():     # ein entfernter Passkey lebt nicht wieder auf, ein neuer geht nicht verloren
                c.executemany(f"DELETE FROM {t} WHERE konto=?", [(z["id"],) for z in konten])
                for z in zeilen:
                    c.execute(f"INSERT OR IGNORE INTO {t} VALUES({','.join('?' * len(z))})", z)
                c.execute(f"DELETE FROM {t} WHERE konto NOT IN (SELECT id FROM konto)")
            c.executemany("UPDATE seite SET gezeigt='', stand='entwurf' WHERE name=?", [tuple(z) for z in zu])      # zurückgezogen bleibt zurückgezogen
            for z in c.execute("SELECT id FROM konto").fetchall():
                if k.abdruck("geloescht", "konto", z["id"]) in fort:
                    s, f = k._konto_weg(c, z["id"])
                    weg += [("seiten", x) for y in s for x in {y["fassung"], y["gezeigt"]} - {""}] + [("fotos", y["id"]) for y in f]
            for z in c.execute("SELECT id FROM foto").fetchall():
                if k.abdruck("geloescht", "foto", z["id"]) in fort:
                    k._foto_weg(c, z["id"])
                    weg.append(("fotos", z["id"]))
            for z in c.execute("SELECT name, fassung, gezeigt FROM seite").fetchall():
                if k.abdruck("geloescht", "fassung", z["fassung"]) in fort:
                    k._seite_weg(c, z["name"])
                    weg += [("seiten", x) for x in {z["fassung"], z["gezeigt"]} - {""}]
            c.executemany("INSERT OR IGNORE INTO geloescht VALUES(?,?)", [(x, k.uhr()) for x in fort])
    with k.db() as c:                                    # alte Anmeldungen, Codes und Einladungen leben nicht wieder auf
        for t in ("sitzung", "code", "codezahl", "post", "einladung", "aufgabe", "weiter", "ruecksetzung", "fehlversuch"):
            c.execute(f"DELETE FROM {t}")
    for art, x in weg:
        k.weg(art, x)
    return f"Zurückgespielt: {name}. Sperren und Löschungen aus {n} neueren Ständen nachgeführt, {fehlt} Dateien fehlten. Alle melden sich neu an. Der bisherige Stand liegt in {alt}."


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
    return aus.getvalue(), *rein.size, fingerabdruck(rein)


def fingerabdruck(b):
    """256 Helligkeitsvergleiche im ganzen Bild: bleibt beim Verkleinern und neu Speichern fast gleich. Erkennt keine Menschen, nur dasselbe Bild."""
    from PIL import Image
    g = b.convert("L").resize((17, 16), Image.LANCZOS).tobytes()
    return f"{sum(1 << i for i in range(256) if g[i // 16 * 17 + i % 16] > g[i // 16 * 17 + i % 16 + 1]):064x}"


def gleich(a, b):
    a, b = int(a, 16), int(b, 16)
    return a == b or (a ^ b).bit_count() <= AEHNLICH and 40 <= a.bit_count() <= 216      # fast leere Bilder nur, wenn sie ganz gleich sind


class Bremse:
    """Zählt Anfragen je Absender und Minute, nur im Speicher. Adressen werden nirgends aufgeschrieben."""

    def __init__(self):
        self.schloss, self.minute, self.zahl, self.offen = threading.Condition(), 0, {}, {}

    @contextlib.contextmanager
    def einer(self, wer, hoechstens=JE_MENSCH, warten=30):
        """So viele gleichzeitig und nicht mehr, weitere warten kurz. Ohne Zahl gilt es für grosse Uploads, sonst füllt ein Mensch den Speicher."""
        with self.schloss:
            if not self.schloss.wait_for(lambda: self.offen.get(wer, 0) < hoechstens, warten):
                raise Nein(429, "langsam")
            self.offen[wer] = self.offen.get(wer, 0) + 1
        try:
            yield
        finally:
            with self.schloss:
                self.offen[wer] -= 1
                if not self.offen[wer]:
                    del self.offen[wer]
                self.schloss.notify_all()

    @staticmethod
    def netze(wer):
        """Mit IPv6 hat jeder Anschluss Milliarden eigener Nummern (/64), ein Anbieter leicht viele davon (/48)."""
        try:
            ip = ipaddress.ip_address(wer)
        except ValueError:
            return [wer]
        ip = getattr(ip, "ipv4_mapped", None) or ip
        return [str(ip)] if ip.version == 4 else [f"{int(ip) >> 64:x}/64", f"{int(ip) >> 80:x}/48"]

    def darf_netz(self, wer, art, hoechstens):
        return all(self.darf(n, art, hoechstens * (5 if n.endswith("/48") else 1)) for n in self.netze(wer))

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
    timeout = 15
    kern = bremse = None

    def log_message(self, *a):
        pass                                             # kein Protokoll über Menschen

    def antwort(self, zahl, inhalt, art="application/json; charset=utf-8", kopf=None):
        datei = inhalt if hasattr(inhalt, "fileno") else None
        daten = b"" if datei else inhalt if isinstance(inhalt, bytes) else json.dumps(inhalt, ensure_ascii=False).encode()
        self.send_response(zahl)
        h = {"Content-Type": art, "Content-Length": str(os.fstat(datei.fileno()).st_size if datei else len(daten)), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
             "Referrer-Policy": "no-referrer", "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'", "Vary": "Origin", **(kopf or {})}
        if self.kern.e["adresse"].startswith("https://"):
            h["Strict-Transport-Security"] = "max-age=31536000"
        if self.darf_fragen():
            h.update({"Access-Control-Allow-Origin": self.headers["Origin"], "Access-Control-Allow-Headers": "Authorization, Content-Type",
                      "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE", "Access-Control-Max-Age": "600"})
        for n, w in h.items():
            self.send_header(n, w)
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            if datei:
                frist = time.monotonic() + FRIST_LANG
                while stueck := datei.read(65536):
                    if time.monotonic() > frist:
                        raise TimeoutError
                    self.wfile.write(stueck)
            else:
                self.wfile.write(daten)

    def darf_fragen(self):
        """Aus dem Browser: das Wiki, und für die Anmeldung und mit ihrem Zugang die Webseiten auf der Liste."""
        h, weg = self.headers.get("Origin"), urlsplit(self.path).path
        if not h:
            return False
        if weg.startswith(("/oauth/", "/.well-known/", "/api/")):
            return h in self.kern.e["herkunft"] or h in self.kern.herkuenfte()
        return h in self.kern.e["herkunft"]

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
        frist, daten = time.monotonic() + (FRIST_KURZ if hoechstens <= MAX_JSON else FRIST_LANG), bytearray()
        try:
            while len(daten) < n:                        # die Frist gilt für alles zusammen, nicht für jedes Tröpfchen
                rest = frist - time.monotonic()
                if rest <= 0:
                    raise TimeoutError
                self.connection.settimeout(min(rest, self.timeout))
                stueck = self.rfile.read1(min(65536, n - len(daten)))
                if not stueck:
                    raise Nein(400, "abgebrochen")
                daten += stueck
        finally:
            self.connection.settimeout(self.timeout)
        return bytes(daten)

    def json(self):
        try:
            d = json.loads(self.koerper(MAX_JSON) or b"{}")
            json.dumps(d, ensure_ascii=False).encode()   # halbe Zeichen (einzelne Surrogate) gibt es in keinem Text
        except (ValueError, RecursionError):
            raise Nein(400, "format") from None
        if not isinstance(d, dict):
            raise Nein(400, "format")
        return d

    def handle_any(self):
        self.gelesen, inhalt = False, None
        try:
            try:
                zahl, inhalt, art, kopf = self.weg()
            except Nein as n:
                zahl, inhalt, art, kopf = n.zahl, {"error": n.grund} if isinstance(n, OauthNein) else {"ok": False, "fehler": n.grund}, "application/json; charset=utf-8", None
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
        finally:
            if hasattr(inhalt, "close"):
                inhalt.close()

    def einlass(self):
        """Ohne Anmeldung wenige Anfragen gleichzeitig je Anschluss, sonst hält einer alle anderen draussen."""
        wer = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[-1].strip()
        kopf = self.headers.get("Authorization", "")
        self.ich = None
        if kopf.startswith("Bearer ") and self.command != "OPTIONS":
            with contextlib.suppress(Nein):
                self.ich = self.kern.wer(kopf[7:].strip())
        platz = ("konto " + self.ich["id"], JE_KONTO) if self.ich else (self.bremse.netze(wer)[0], JE_ANSCHLUSS)
        try:
            with self.bremse.einer("offen " + platz[0], platz[1], 3):
                self.handle_any()
        except Nein as n:
            self.close_connection = True
            with contextlib.suppress(ConnectionError, TimeoutError):
                self.antwort(n.zahl, {"ok": False, "fehler": n.grund})

    do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = do_OPTIONS = einlass

    def weg(self):
        k, m = self.kern, "GET" if self.command == "HEAD" else self.command
        js = "application/json; charset=utf-8"
        gut = lambda d=None, zahl=200: (zahl, {"ok": True, **(d or {})}, js, None)      # noqa: E731
        u = urlsplit(self.path)
        t = [unquote(x) for x in u.path.strip("/").split("/")]
        frage = {n: w[-1] for n, w in parse_qs(u.query).items()}
        wer = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[-1].strip()
        if not self.bremse.darf_netz(wer, "alles", 600):
            raise Nein(429, "langsam")
        if m == "OPTIONS":
            return 204, b"", js, None
        # Die Seiten der Menschen haben eine eigene Adresse, damit keine von ihnen neben der Anmeldung steht
        eigen = k.e.get("seiten") and urlsplit(k.e["seiten"]).netloc
        seite = t[0] in ("s", "ansehen") and len(t) == 2
        if eigen and seite != (self.headers.get("Host", "").lower() == eigen):
            raise Nein(404, "weg")
        sperre = {"wiki": " ".join(k.e["herkunft"])}
        if m == "GET" and t == ["stand"]:
            d = k.stand()
            return 200 if d["ok"] else 503, d, js, None
        if m == "GET" and len(t) == 2 and t[0] == "s":
            daten, f = k.seite_lesen(t[1])
            return 200, daten, "text/html; charset=utf-8", {"Content-Security-Policy": SPERRE_SEITE.format(**sperre, rahmen=sperre["wiki"]), "Cache-Control": "no-cache"}
        if m == "GET" and len(t) == 2 and t[0] == "ansehen":
            return 200, k.schein(t[1]), "text/html; charset=utf-8", {"Content-Security-Policy": SPERRE_SEITE.format(**sperre, rahmen=k.e["adresse"] if eigen else "'self'")}
        if m == "GET" and t in (["anmelden"], ["konto"], ["oauth", "authorize"], ["oauth", "abmelden"]):
            return 200, ANMELDEN, "text/html; charset=utf-8", {"Content-Security-Policy": SPERRE_ANMELDEN, "Cross-Origin-Opener-Policy": "same-origin"}
        if m == "GET" and t == ["willkommen.webp"]:
            return 200, BILD, "image/webp", {"Cache-Control": "max-age=86400"}
        if m == "GET" and t == [".well-known", "openid-configuration"]:
            return 200, k.oidc(), js, {"Cache-Control": "max-age=3600"}
        if m == "GET" and t == ["oauth", "jwks"]:
            return 200, {"keys": [k.jwk()]}, js, {"Cache-Control": "max-age=3600"}
        if t[0] == "oauth":
            return self.oauth(t[1:], m, wer)
        if m == "GET" and t == ["verwaltung"]:
            return 200, VERWALTUNG, "text/html; charset=utf-8", {"Content-Security-Policy": SPERRE_VERWALTUNG.format(seiten=k.e["seiten"] if eigen else "'self'")}
        if m == "GET" and t == ["geologica.woff2"]:
            return 200, SCHRIFT, "font/woff2", {"Cache-Control": "max-age=86400"}
        if t[0] != "api" or len(t) < 2:
            raise Nein(404, "weg")
        t = t[1:]
        if m == "GET" and t == ["kosmos"]:
            return gut(k.kosmos())
        # Codes, Passkeys und der eigene Zugang nur auf der Seite des Servers selbst: So lernt niemand, seinen Code woanders einzugeben
        nur_hier = t[0] in ("code", "anmelden", "schluessel", "bestaetigen", "oauth", "zugang", "geraete", "menschen", "mail-zurueck") or t[0] == "ich" and (len(t) > 1 and t[1] in ("mail", "daten", "verlauf") or m == "DELETE")
        if nur_hier and self.headers.get("Origin") not in (None, k.e["adresse"]):
            raise Nein(403, "herkunft")
        agent = self.headers.get("User-Agent", "")
        if m == "POST" and (t in (["code"], ["anmelden"]) or t[0] == "schluessel"):
            if not self.bremse.darf_netz(wer, "code", 10 if t[0] != "schluessel" else 30):
                raise Nein(429, "langsam")
            d = self.json()
            if t == ["code"]:
                an = time.monotonic()
                try:
                    k.code(d.get("mail"), d.get("einladung", ""), sprache=d.get("sprache"))
                finally:
                    time.sleep(max(0, GLEICH_LANG - (time.monotonic() - an)))
                return gut()
            if t == ["anmelden"]:
                return gut(k.anmelden(d.get("mail"), d.get("code"), d.get("einladung", ""), d.get("name", ""), d.get("sprache"), agent, d.get("kennzeichen"), d.get("bleiben")))
            if t == ["schluessel", "frage"]:
                return gut(k.schluessel_frage(self.ich if d.get("ich") else None))
            if t == ["schluessel", "anmelden"]:
                return gut(k.schluessel_anmelden(d, agent))
        if m == "POST" and t == ["mail-zurueck"]:
            if not self.bremse.darf_netz(wer, "zurueck", 10):
                raise Nein(429, "langsam")
            return gut(k.mail_zurueck(self.json().get("wort")))
        if m == "POST" and t == ["oauth", "weiter"]:
            return gut(k.oauth_weiter(self.json(), self.ich if self.ich and not self.ich["s_webseite"] else None))
        if m == "POST" and t == ["oauth", "abgang"]:
            return gut(k.abgang(self.json()))

        # Ab hier nur mit Anmeldung
        kopf = self.headers.get("Authorization", "")
        wort = kopf[7:].strip() if kopf.startswith("Bearer ") else ""
        ich = self.ich
        if not ich:
            raise Nein(401, "anmelden")
        if ich["s_webseite"] and ("api" not in ich["s_umfang"].split() or nur_hier):
            raise Nein(403, "webseite")                  # eine andere Webseite kommt an Seiten, Alben und Nachrichten, nie an den Zugang selbst
        if ich["s_halb"] and (m, t) not in (("GET", ["ich"]), ("POST", ["abmelden"]), ("POST", ["bestaetigen"]), ("POST", ["zugang", "hilfe"]), ("GET", ["zugang"])):
            raise Nein(403, "halb")
        if t == ["ich"] and m == "GET":
            return gut(k.ich(ich))
        if t == ["ich"] and m == "PUT":
            return gut(k.profil(ich, self.json()))
        if t == ["ich"] and m == "DELETE":
            k.frisch(ich)
            return gut(k.konto_loeschen(ich))
        if t == ["ich", "daten"] and m == "GET":
            return gut(k.daten(ich))
        if t == ["ich", "verlauf"] and m == "GET":
            return gut(k.verlauf(ich))
        if t == ["ich", "mail"] and m == "POST":
            return gut(k.mail_neu(ich, mail_rein(self.json().get("mail"))))
        if t == ["ich", "mail"] and m == "PUT":
            return gut(k.mail_fertig(ich, self.json().get("code")))
        if t == ["bestaetigen"] and m == "POST":
            d = self.json()
            if d.get("art") == "not" and not self.bremse.darf_netz(wer, "notfallcode", 10):
                raise Nein(429, "langsam")
            return gut(k.bestaetigen(ich, d, agent))
        if t == ["geraete"] and m == "GET":
            return gut(k.geraete(ich))
        if t[0] == "geraete" and len(t) == 2 and m == "DELETE":
            return gut(k.geraet_weg(ich, t[1]))
        if t[0] == "zugang":
            d = self.json() if m in ("POST", "PUT") else {}
            tun = {("GET",): k.zugang, ("POST", "hilfe"): k.hilfe_bitten, ("POST", "notcodes"): k.notcodes_neu, ("POST", "app"): k.app_frage, ("DELETE", "app"): k.app_weg,
                   ("PUT", "app"): lambda i: k.app_neu(i, d.get("code")), ("POST", "schluessel"): lambda i: k.schluessel_neu(i, d, geraet_name(agent))}.get((m, *t[1:]))
            if tun:
                return gut(tun(ich))
            if len(t) == 3 and t[1] == "schluessel" and m == "DELETE":
                return gut(k.schluessel_weg(ich, t[2]))
        if t == ["ich", "zustimmungen"] and m == "PUT":
            return gut(k.zustimmen(ich, self.json()))
        if t == ["abmelden"] and m == "POST":
            return gut(k.abmelden(ich, wort, self.json().get("ueberall") is True and not ich["s_webseite"]))
        if t == ["einladungen"] and m == "POST":
            return gut({"einladung": k.einladen(ich, "admin" if self.json().get("rolle") == "admin" else "mitglied")})
        if t == ["menschen"] and m == "GET":
            return gut(k.menschen(ich))
        if t == ["menschen", "hilfe"] and m == "GET":
            return gut(k.hilfe_liste(ich))
        if t[0] == "menschen" and len(t) == 2 and m == "PUT":
            d = self.json()
            k._admin(ich)
            k.frisch(ich)
            return gut(k.rolle(ich, t[1], d.get("rolle")))
        if t[0] == "menschen" and len(t) == 3 and t[2] == "hilfe" and m == "POST":
            return gut(k.hilfe_geben(ich, t[1], self.json().get("ja") is True))
        if t == ["nachrichten"] and m in ("GET", "POST"):
            return gut(k.nachrichten(ich, m == "POST"))
        if t == ["seiten"] and m == "GET":
            return gut(k.seiten(ich))
        if t[0] == "seiten" and len(t) == 2:
            if m == "GET":
                daten, f = k.seite_lesen(t[1], ich)
                return 200, daten, "text/html; charset=utf-8", {"Content-Security-Policy": SPERRE_SEITE.format(**sperre, rahmen="'none'")}
            if m == "PUT":
                with self.bremse.einer(ich["id"]):
                    return gut(k.seite_sichern(ich, t[1], self.koerper(MAX_SEITE)))
            if m == "DELETE":
                return gut(k.seite_loeschen(ich, t[1]))
        if t[0] == "seiten" and len(t) == 3 and t[2] == "ansehen" and m == "POST":
            return gut(k.ansehen(ich, t[1]))
        if t[0] == "seiten" and len(t) == 3 and m == "POST":
            d = self.json()
            return gut(k.seite_stand(ich, t[1], t[2], d.get("fassung", ""), d.get("satz", "")))
        if t == ["alben"] and m == "GET":
            return gut(k.alben())
        if t[0] == "alben" and len(t) == 2:
            if m == "GET":
                return gut(k.album(ich, t[1]))
            if m == "POST":
                with self.bremse.einer(ich["id"]):
                    return gut(k.foto_neu(ich, t[1], self.koerper(MAX_FOTO), frage.get("ohne_kinder") == "ja"), 201)
        if t[0] == "fotos" and len(t) == 2:
            if m == "GET":
                return 200, k.foto_lesen(t[1]), "image/jpeg", None
            if m == "DELETE":
                return gut(k.foto_loeschen(ich, t[1]))
        if t[0] == "fotos" and len(t) == 3 and t[2] == "sperre" and m in ("PUT", "DELETE"):
            return gut(k.sperren(ich, t[1], m == "PUT"))
        raise Nein(404, "weg")

    def oauth(self, t, m, wer):
        """Was andere Webseiten selbst aufrufen: Code tauschen, Angaben zum Menschen holen."""
        k, js, still = self.kern, "application/json; charset=utf-8", {"Pragma": "no-cache"}
        if t == ["token"] and m == "POST":
            if not self.bremse.darf_netz(wer, "token", 120):
                raise OauthNein(429, "slow_down")
            try:
                f = parse_qs(self.koerper(MAX_JSON).decode(), keep_blank_values=True, max_num_fields=30)
            except ValueError:
                raise OauthNein(400, "invalid_request") from None
            if any(len(w) > 1 for w in f.values()):
                raise OauthNein(400, "invalid_request")
            return 200, k.oauth_token({n: w[0] for n, w in f.items()}, self.headers.get("Authorization", "")), js, still
        if t == ["userinfo"] and m in ("GET", "POST"):
            if not self.ich or not self.ich["s_webseite"]:
                raise OauthNein(401, "invalid_token")
            return 200, k._angaben(self.ich, self.ich["s_umfang"]), js, still
        raise Nein(404, "weg")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 256                             # die Vorgabe 5 liess bei 40 gleichzeitigen Anfragen welche fallen

    def __init__(self, *a):
        super().__init__(*a)
        self.platz = threading.BoundedSemaphore(GLEICHZEITIG)

    def process_request(self, anfrage, adresse):
        if not self.platz.acquire(timeout=5):            # voll: diese Verbindung fällt weg, der Server bleibt stehen
            return self.shutdown_request(anfrage)
        try:
            super().process_request(anfrage, adresse)
        except BaseException:
            self.platz.release()
            raise

    def process_request_thread(self, anfrage, adresse):
        try:
            super().process_request_thread(anfrage, adresse)
        finally:
            self.platz.release()


def dienst(e):
    k = Kern(e)
    h = type("A", (Annahme,), {"kern": k, "bremse": Bremse()})
    s = Server(("127.0.0.1", e["port"]), h)
    if e["smtp"]:
        def bote():
            naechste = 0
            while True:
                if time.monotonic() >= naechste:
                    k.post_proben()
                    naechste = time.monotonic() + 600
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
    b.add_parser("zuruecksetzen").add_argument("mail")
    w = b.add_parser("webseite").add_subparsers(dest="tun", required=True)
    w.add_parser("liste")
    w.add_parser("weg").add_argument("id")
    n = w.add_parser("neu")
    n.add_argument("id")
    n.add_argument("name")
    n.add_argument("ziele", nargs="+", help="genaue Adressen, zu denen es nach dem Anmelden zurückgeht")
    for f, h in (("geheim", "gibt ein Geheimnis aus, für Webseiten mit eigenem Server (Wiki, Messenger)"), ("api", "darf im Namen des Menschen Seiten, Alben und Nachrichten benutzen"),
                 ("stark", "verlangt immer den zweiten Faktor"), ("ohne-pkce", "nur mit --geheim, für ältere Programme")):
        n.add_argument("--" + f, action="store_true", help=h)
    b.add_parser("loeschen").add_argument("mail")
    b.add_parser("sichern").add_argument("ordner")
    b.add_parser("zurueckspielen").add_argument("stand")
    a, e = p.parse_args(), einstellung()
    if a.was == "dienst":
        dienst(e)[0].serve_forever()
    elif a.was == "einladen":
        wort = Kern(e).einladen(rolle="admin" if a.admin else "mitglied")
        print(f"{e['adresse']}/anmelden{'?ziel=/verwaltung&brauch=stark' if a.admin else ''}#einladung={wort}")
    elif a.was == "code":
        print(Kern(e).code(a.mail, selbst=True))
    elif a.was == "webseite":
        k = Kern(e)
        if a.tun == "neu":
            try:
                wort = k.webseite_neu(a.id, a.name, a.ziele, a.geheim, a.api, a.stark, a.ohne_pkce)
            except Nein as n:
                raise SystemExit(f"Das geht so nicht: {n.grund}") from None
            print(f"{a.name} darf sich jetzt anmelden lassen, Kennung {a.id}." + (f"\nGeheimnis, nur jetzt zu sehen: {wort}" if wort else ""))
        elif a.tun == "weg":
            print("Entfernt." if k.webseite_weg(a.id) else "Diese Kennung gibt es nicht.")
        else:
            with k.db() as c:
                for z in c.execute("SELECT * FROM webseite ORDER BY id"):
                    print(z["id"], z["name"], *json.loads(z["ziele"]), *(n for n, w in (("geheim", z["geheim"]), ("api", z["darf"]), ("stark", z["stark"]), ("ohne-pkce", z["ohne_pkce"])) if w), sep="  ")
    elif a.was in ("loeschen", "zuruecksetzen"):
        k = Kern(e)
        with k.db() as c:
            z = c.execute("SELECT * FROM konto WHERE mail=?", (mail_rein(a.mail),)).fetchone()
        if not z:
            raise SystemExit("Dieses Konto gibt es nicht.")
        if a.was == "zuruecksetzen":
            with k.db() as c:
                k._faktoren_weg(c, z["id"])
            print("Der zweite Schritt ist weg. Anmelden geht wieder mit dem Code aus der Mail, danach gleich einen neuen einrichten.")
            if z["rolle"] == "admin":
                print("Die Admin-Rechte sind damit weg. Neu geben: einladen --admin, und den Link beim Einloggen mit derselben Mailadresse benutzen.")
            return
        k.konto_loeschen(z)
        print("Gelöscht, mit allen Seiten und Fotos.")
    elif a.was == "zurueckspielen":
        print(zurueckspielen(e, a.stand))
    else:
        print(Kern(e).sichern(a.ordner))


if __name__ == "__main__":
    main()
