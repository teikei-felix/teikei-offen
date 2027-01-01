#!/usr/bin/env python3
"""TEIKEI Intelligence Light – bauen und pruefen.

Eine Quelle, keine Abweichung: Die Einzeldateien (Skills, Standard) sind die Quelle.
Daraus entstehen die Sammeldateien, die Zip-Dateien und die Fassungsliste.

  python3 _werkzeug/light_bauen.py bauen     erzeugt alles Abgeleitete neu
  python3 _werkzeug/light_bauen.py pruefen   prueft, ohne etwas zu aendern (Ende 1 bei Befund)

Braucht nur Python 3, kein Netz, keine Zusatzpakete.
Fassung W1.0 vom 2026-12-25 · erstellt mit der TEIKEI Intelligence
(technischer Begriff: TEIKEI Ethical Artificial Intelligence)
"""
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

LIGHT = Path(__file__).resolve().parent.parent
KONNEKTOR = LIGHT.parent
ROH = "https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/konnektor/light/"

SKILLS = ["teikei-leitplanken", "foerderantrag", "dokument-pdf", "html-seite",
          "code-uebergabe", "lernbrief"]
STANDARD_DE = LIGHT / "standard" / "koordinationsstandard-light.md"
STANDARD_EN = LIGHT / "standard" / "coordination-standard-light-en.md"
PAKET_EN = LIGHT / "skills" / "teikei-light-paket" / "SKILL.md"
PAKET_DE = LIGHT / "skills" / "teikei-light-paket" / "SKILL-de.md"
SAMMEL_DE = LIGHT / "light-wissen-komplett.md"
SAMMEL_EN = LIGHT / "light-knowledge-complete-en.md"
LISTE = LIGHT / "fassungen.json"

# Dateien, die ein Gast oder seine KI braucht (Reihenfolge = Reihenfolge in der Liste)
GEFUEHRT = [
    "LIESMICH.md", "LIESMICH-en.md", "agent-anweisung.md", "anweisung-en.txt",
    "light-wissen-komplett.md", "light-knowledge-complete-en.md",
    "leitplanken.md", "katalog.md", "profil-vorlage.md", "aufgaben-vorlagen.md",
    "wiki-verzeichnis.md",
    "standard/koordinationsstandard-light.md", "standard/coordination-standard-light-en.md",
    "standard/produzentenstammdatensatz.md", "standard/koordinationsstammdatensatz.md",
    "skills/teikei-light-paket/SKILL.md", "skills/teikei-light-paket/SKILL-de.md",
] + [f"skills/{s}/SKILL.md" for s in SKILLS] + ["skills/visitenkarte/SKILL.md", "skills/wissensgartenbank/SKILL.md"]

FASSUNG = re.compile(r"(?i)(?:Fassung|Version|Entwurf|Draft|Package|Beta)[:\s*]+((?:[A-Z]{1,2})?\d+\.\d+(?:\.\d+)?)")
DATUM = re.compile(r"(20\d\d-\d\d-\d\d)")


def ohne_kopf(text: str) -> str:
    """Entfernt den YAML-Kopf (--- ... ---) eines Skills."""
    if text.startswith("---"):
        ende = text.find("\n---", 3)
        return text[ende + 4:].lstrip("\n")
    return text


def fassung_von(pfad: Path):
    """Erste Fassung und erstes Datum in den ersten Zeilen der Datei (ohne YAML-Kopf)."""
    kopf = "\n".join(ohne_kopf(pfad.read_text(encoding="utf-8")).splitlines()[:8])
    f = FASSUNG.search(kopf)
    d = DATUM.search(kopf)
    return (f.group(1) if f else None, d.group(1) if d else None)


def links_umhaengen(text: str, herkunft: Path) -> str:
    """Relative Links eines Teils so umschreiben, dass sie aus der Sammeldatei heraus stimmen."""
    import os

    def neu(m):
        ziel = m.group(1)
        if ziel.startswith(("http://", "https://", "mailto:")):
            return m.group(0)
        absolut = (herkunft.parent / ziel).resolve()
        return m.group(0).replace(ziel, os.path.relpath(absolut, LIGHT).replace(os.sep, "/"))

    return re.sub(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", neu, text)


def sammel_de() -> str:
    alt = SAMMEL_DE.read_text(encoding="utf-8") if SAMMEL_DE.exists() else ""
    kopfzeile = alt.split("\n---\n")[0].rstrip() if alt else "# TEIKEI Intelligence Light – Wissen komplett"
    teile = [kopfzeile]
    for s in SKILLS:
        t = ohne_kopf((LIGHT / "skills" / s / "SKILL.md").read_text(encoding="utf-8")).rstrip()
        zeilen = t.split("\n")
        zeilen[0] = f"# Skill «{s}» – {zeilen[0].lstrip('# ').strip()}"
        teile.append("\n".join(zeilen))
    teile.append(links_umhaengen(STANDARD_DE.read_text(encoding="utf-8"), STANDARD_DE).rstrip())
    return "\n\n---\n\n".join(teile) + "\n"


def sammel_en() -> str:
    alt = SAMMEL_EN.read_text(encoding="utf-8") if SAMMEL_EN.exists() else ""
    kopfzeile = alt.split("\n---\n")[0].rstrip() if alt else "# TEIKEI Intelligence Light – knowledge, complete (English)"
    teile = [kopfzeile,
             ohne_kopf(PAKET_EN.read_text(encoding="utf-8")).rstrip(),
             links_umhaengen(STANDARD_EN.read_text(encoding="utf-8"), STANDARD_EN).rstrip()]
    return "\n\n---\n\n".join(teile) + "\n"


def zip_inhalt(name_im_zip: str, quelle: Path) -> bytes:
    """Zip mit festem Zeitstempel, damit gleiche Quelle gleiche Datei ergibt."""
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        info = zipfile.ZipInfo(name_im_zip, date_time=(2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        z.writestr(info, quelle.read_bytes())
    return puffer.getvalue()


def zip_plan():
    plan = [(LIGHT / "skills" / "zip" / f"{s}.zip", f"{s}/SKILL.md", LIGHT / "skills" / s / "SKILL.md")
            for s in SKILLS]
    plan.append((LIGHT / "skills" / "zip" / "teikei-light-paket.zip", "SKILL.md", PAKET_EN))
    plan.append((LIGHT / "skills" / "zip" / "teikei-light-paket-de.zip", "SKILL.md", PAKET_DE))
    return plan


def zip_stimmt(zip_pfad: Path, name_im_zip: str, quelle: Path) -> bool:
    if not zip_pfad.exists():
        return False
    with zipfile.ZipFile(zip_pfad) as z:
        if z.namelist() != [name_im_zip]:
            return False
        return z.read(name_im_zip) == quelle.read_bytes()


def liste_bauen(stand: str) -> str:
    dateien = []
    for rel in GEFUEHRT:
        p = LIGHT / rel
        if not p.exists():
            continue
        f, d = fassung_von(p)
        dateien.append({
            "datei": rel,
            "fassung": f,
            "datum": d,
            "sprache": "en" if (rel.endswith("-en.md") or rel.endswith("-en.txt")
                                or rel == "skills/teikei-light-paket/SKILL.md") else "de",
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "adresse": ROH + rel,
        })
    return json.dumps({
        "was": "Fassungsliste der TEIKEI Intelligence Light. Eine KI vergleicht damit, ob ihre Dateien aktuell sind.",
        "what": "Version list of TEIKEI Intelligence Light. An AI compares its files against it.",
        "stand": stand,
        "quelle": ROH + "fassungen.json",
        "regel": "Neue Fassungen fuegen hinzu, sie nehmen nichts weg; eine alte Fassung bleibt zwoelf Monate gueltig (Koordinationsstandard Light, Abschnitt 7).",
        "dateien": dateien,
    }, ensure_ascii=False, indent=2) + "\n"


def stand_der_liste() -> str:
    if LISTE.exists():
        try:
            return json.loads(LISTE.read_text(encoding="utf-8")).get("stand", "")
        except json.JSONDecodeError:
            return ""
    return ""


def bauen(stand: str):
    SAMMEL_DE.write_text(sammel_de(), encoding="utf-8")
    SAMMEL_EN.write_text(sammel_en(), encoding="utf-8")
    for zip_pfad, name, quelle in zip_plan():
        if not zip_stimmt(zip_pfad, name, quelle):
            zip_pfad.write_bytes(zip_inhalt(name, quelle))
            print("Zip neu:", zip_pfad.relative_to(LIGHT))
    LISTE.write_text(liste_bauen(stand), encoding="utf-8")
    print("Gebaut. Stand:", stand)


VERBOTEN = [
    (re.compile(r"Kooperationsst"), "«Kooperationsstandard» statt «Koordinationsstandard»"),
    (re.compile(r"ß"), "ß (Schweizer Schreibweise verlangt ss)"),
    (re.compile(r"dropbox\.com", re.I), "Dropbox-Link"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I), "Mailadresse"),
    (re.compile(r"\bPrompts?\b"), "«Prompt» statt «Wirkungsimpuls» / «Guiding Impulse»"),
    (re.compile(r"google\.com/url", re.I), "umgeleiteter Google-Link"),
]
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def pruefen() -> int:
    befunde = []

    # 1 Abgeleitetes stimmt mit der Quelle
    if SAMMEL_DE.read_text(encoding="utf-8") != sammel_de():
        befunde.append("light-wissen-komplett.md weicht von den Einzeldateien ab (bauen)")
    if not SAMMEL_EN.exists() or SAMMEL_EN.read_text(encoding="utf-8") != sammel_en():
        befunde.append("light-knowledge-complete-en.md weicht von den Einzeldateien ab (bauen)")
    for zip_pfad, name, quelle in zip_plan():
        if not zip_stimmt(zip_pfad, name, quelle):
            befunde.append(f"{zip_pfad.relative_to(LIGHT)} weicht von {quelle.relative_to(LIGHT)} ab (bauen)")
    if not LISTE.exists() or LISTE.read_text(encoding="utf-8") != liste_bauen(stand_der_liste()):
        befunde.append("fassungen.json stimmt nicht mit den Dateien ueberein (bauen)")

    for p in sorted(KONNEKTOR.rglob("*")):
        if p.suffix not in (".md", ".txt") or "_alt" in p.parts:
            continue
        rel = p.relative_to(KONNEKTOR)
        text = p.read_text(encoding="utf-8")

        # 2 Kopf und Fuss nennen dieselbe Fassung
        zeilen = [z for z in ohne_kopf(text).splitlines() if z.strip()]
        if len(zeilen) > 6 and p not in (SAMMEL_DE, SAMMEL_EN) and p.name != "wiki-verzeichnis.md":
            kopf = FASSUNG.search("\n".join(zeilen[:6]))
            fuss = FASSUNG.search(zeilen[-1])
            if kopf and fuss and kopf.group(1) != fuss.group(1):
                befunde.append(f"{rel}: Kopf nennt {kopf.group(1)}, Fusszeile {fuss.group(1)}")

        # 3 Links im Repository fuehren zu einer Datei
        for ziel in LINK.findall(text):
            if ziel.startswith(("http://", "https://", "mailto:")):
                continue
            if not (p.parent / ziel).exists():
                befunde.append(f"{rel}: Link ins Leere → {ziel}")

        # 4 Woerter, die oeffentlich nicht stehen sollen
        if p.name == "wiki-verzeichnis.md":
            continue  # gibt Seitentitel des Wiki wieder, wird dort gepflegt
        for nr, zeile in enumerate(text.splitlines(), 1):
            for muster, was in VERBOTEN:
                if muster.search(zeile):
                    befunde.append(f"{rel}:{nr}: {was}")

    if befunde:
        print(f"❌ {len(befunde)} Befund(e):")
        for b in befunde:
            print(" -", b)
        return 1
    print("✅ Light geprueft: Sammeldateien, Zips, Fassungsliste, Kopf/Fuss, Links und Woerter stimmen.")
    return 0


if __name__ == "__main__":
    befehl = sys.argv[1] if len(sys.argv) > 1 else "pruefen"
    if befehl == "bauen":
        bauen(sys.argv[2] if len(sys.argv) > 2 else stand_der_liste() or "unbekannt")
    elif befehl == "pruefen":
        sys.exit(pruefen())
    else:
        print(__doc__)
        sys.exit(2)
