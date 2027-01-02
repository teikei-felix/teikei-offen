# Im Auftrag der Produktverantwortung Agora
# Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 02.01.2027
"""Alle Systemnachrichten des Servers, Deutsch und Englisch, im Aussehen der TEIKEI Mails 2027 (teikei-wiki-wartung, _werkzeuge/mail_kleid.py).

Niemand antwortet auf diese Mails: Jede führt ins Profil, dort lässt sich alles regeln. In keiner stehen Namen anderer Menschen oder Inhalte.
    python3 briefe.py <ordner>     schreibt alle als Ansicht, mit erfundenen Angaben
"""
import html
import sys
import time

WAS = {"de": {"schluessel-neu": "Ein Passkey ist dazugekommen, das ist Einloggen mit Gesicht, Finger oder PIN", "app-neu": "Codes aus einer App sind eingerichtet", "schluessel-weg": "Ein Passkey ist entfernt", "app-weg": "Die Codes aus der App sind entfernt",
              "zurueckgesetzt": "Dein zweiter Schritt ist zurückgesetzt"},
       "en": {"schluessel-neu": "A passkey has been added: logging in with face, finger or PIN", "app-neu": "Codes from an app are set up", "schluessel-weg": "A passkey has been removed", "app-weg": "The codes from the app have been removed",
              "zurueckgesetzt": "Your second step has been reset"}}
NICHT_DU = {"de": "Warst du das nicht? Dann log dich ein, wähle «Überall abmelden» und entferne unter «Zweiter Schritt», was nicht von dir ist. Kommst du nicht mehr hinein, tipp beim Einloggen auf «Alles verloren», dann hilft dir ein Mensch.", "en": "Wasn’t you? Then log in, choose “Log out everywhere” and remove anything under “Second step” that is not yours. If you can no longer get in, tap “I lost everything” when logging in, and a person will help you."}

# Art: (Betreff, Überschrift, Absätze, Knopf, wohin). {code}, {geraet}, {was}, {rest}, {ab} füllt der Server.
BRIEFE = {
    "code": {"de": ("{code} ist dein Code für TEIKEI", "Dein Code", ["Gib ihn auf der Seite ein, auf der du dich gerade einloggst. Er gilt eine Stunde.", "Gib ihn niemandem weiter, auch nicht uns: Wir fragen nie danach. Warst du das nicht, musst du nichts tun."], "", ""),
             "en": ("{code} is your code for TEIKEI", "Your code", ["Enter it on the page where you are logging in. It is valid for one hour.", "Never pass it on, not even to us: we never ask for it. If you did not request it, there is nothing you need to do."], "", "")},
    "ohne-konto": {"de": ("Zu dieser Adresse gibt es noch kein Profil", "Schön, dass du da bist.", ["Gerade wollte sich jemand mit dieser Mailadresse bei TEIKEI einloggen. Ein Profil gibt es dazu noch nicht.", "Bist du schon dabei? Dann versuch es mit deiner anderen Adresse. Bist du neu? Ins Netzwerk kommst du mit einer Einladung von jemandem, der schon dabei ist.", "Warst du das nicht, musst du nichts tun."], "So kommst du dazu", "hilfe"),
                   "en": ("There is no profile for this address yet", "Great to have you here.", ["Someone just tried to log in to TEIKEI with this email address. There is no profile for it yet.", "Already part of it? Then try your other address. New here? You join the network with an invitation from someone who is already in.", "If this was not you, there is nothing you need to do."], "How to join", "hilfe")},
    "neues-geraet": {"de": ("Neuer Login in deinem Profil", "Neues Gerät?", ["Jemand hat sich in dein Profil eingeloggt: {geraet}, {zeit}.", "Warst du das, musst du nichts tun. " + NICHT_DU["de"]], "Meine Geräte ansehen", "konto"),
                     "en": ("New login to your profile", "New device?", ["Someone logged in to your profile: {geraet}, {zeit}.", "If it was you, there is nothing you need to do. " + NICHT_DU["en"]], "See my devices", "konto")},
    "faktor-neu": {"de": ("Dein Profil ist besser geschützt", "Doppelt sicher.", ["{was}. Ab jetzt reicht der Code aus der Mail allein nicht mehr.", NICHT_DU["de"]], "Mein Zugang", "konto"),
                   "en": ("Your profile is better protected", "Extra secure.", ["{was}. From now on, the code from the email is no longer enough on its own.", NICHT_DU["en"]], "Login and security", "konto")},
    "faktor-weg": {"de": ("Beim Einloggen hat sich etwas geändert", "Jetzt genügt weniger zum Einloggen.", ["{was}. Richte am besten gleich einen neuen ein, unter «Mein Zugang».", NICHT_DU["de"]], "Mein Zugang", "konto"),
                   "en": ("Your login settings have changed", "Logging in now takes less.", ["{was}. It is best to set up a new one right away, under “Login and security”.", NICHT_DU["en"]], "Login and security", "konto")},
    "notcode": {"de": ("Ein Notfallcode wurde benutzt", "Notfallcode benutzt.", ["Jemand hat sich mit einem deiner Notfallcodes eingeloggt. Es bleiben {rest}.", "Hast du dein Gerät verloren, entferne es unter «Mein Zugang» und richte ein neues ein. " + NICHT_DU["de"]], "Mein Zugang", "konto"),
                "en": ("A recovery code was used", "Recovery code used.", ["Someone logged in with one of your recovery codes. You have {rest} left.", "If you lost your device, remove it under “Login and security” and set up a new one. " + NICHT_DU["en"]], "Login and security", "konto")},
    "mail-neu": {"de": ("Deine Mailadresse ist geändert", "Neue Adresse.", ["Dein Profil gehört jetzt zu einer anderen Mailadresse. An diese hier kommt nichts mehr.", "Warst du das nicht? Dann tipp in den nächsten sieben Tagen auf den Knopf. Diese Adresse gilt dann wieder, und alle Geräte werden abgemeldet."], "Das war ich nicht", "zurueck"),
                 "en": ("Your email address has been changed", "New address.", ["Your profile now belongs to a different email address. Nothing will arrive at this one any more.", "Wasn’t you? Then tap the button within the next seven days. This address will be valid again, and all devices will be logged out."], "This was not me", "zurueck")},
    "mail-fest": {"de": ("Deine neue Mailadresse ist bestätigt", "Neue Adresse, bestätigt.", ["Dein TEIKEI Profil gehört jetzt zu deiner neuen Mailadresse. An diese alte hier kommt nichts mehr.", "Der Wechsel wurde schon einmal rückgängig gemacht und jetzt mit dem zweiten Schritt nochmals bestätigt. Darum hat diese Mail keinen Knopf zum Zurücknehmen mehr.", "Warst du das nicht? Dann sag es bitte gleich der Person, die dich eingeladen hat."], "", ""),
                  "en": ("Your new email address is confirmed", "New address, confirmed.", ["Your TEIKEI profile now belongs to your new email address. Nothing will arrive at this old one any more.", "The change was undone once before and has now been confirmed again with the second step. That is why this email no longer has a button to undo it.", "Wasn’t you? Then please tell the person who invited you straight away."], "", "")},
    "mail-weg": {"de": ("Diese Mailadresse gehört nicht mehr zu deinem Profil", "Die frühere Adresse gilt wieder.", ["Dein TEIKEI Profil gehört wieder zu deiner früheren Mailadresse: Jemand hat den Wechsel von dort aus rückgängig gemacht. Alle Geräte sind abgemeldet, und an diese Adresse hier kommt nichts mehr.", "Warst du das, musst du nichts tun.", "Warst du das nicht? Dann hat wohl jemand Fremdes Zugang zu deinem früheren Postfach. Ändere zuerst das Passwort dieses Postfachs. Log dich danach bei TEIKEI mit der früheren Adresse ein und ändere sie nochmals. Geht das nicht, sag es der Person, die dich eingeladen hat."], "", ""),
                 "en": ("This email address no longer belongs to your profile", "Your previous address is valid again.", ["Your TEIKEI profile belongs to your previous email address again: someone undid the change from there. All devices are logged out, and nothing will arrive at this address any more.", "If it was you, there is nothing you need to do.", "Wasn’t you? Then someone else probably has access to your previous inbox. First change the password of that inbox. Then log in to TEIKEI with the previous address and change it again. If that does not work, tell the person who invited you."], "", "")},
    "geraten": {"de": ("Jemand gibt falsche Codes ein", "Bist du das?", ["Jemand hat den Code aus deiner Mail und rät jetzt deinen zweiten Schritt. Hinein ist er damit nicht gekommen.", "Bist du das, nimm deinen Passkey oder einen Notfallcode.", "Bist du das nicht? Dann kommt jemand in dein Postfach. Ändere dort gleich das Passwort."], "Mein Zugang", "konto"),
                "en": ("Someone is entering wrong codes", "Is that you?", ["Someone has the code from your email and is now guessing your second step. They have not got in this way.", "If it is you, use your passkey or a recovery code.", "Not you? Then someone can get into your inbox. Change its password right away."], "Login and security", "konto")},
    "hilfe-verlangt": {"de": ("Kommst du nicht mehr in dein Profil?", "Warst du das?", ["Gerade hat jemand um Hilfe gebeten, weil zweiter Schritt und Notfallcodes verloren sind.", "Warst du das, musst du jetzt nur warten: Ein Mensch aus dem Netzwerk meldet sich bei dir. Dauert es dir zu lange, frag die Person, die dich eingeladen hat.", "Warst du das nicht? Dann log dich mit deinem zweiten Schritt ein, damit ist die Anfrage beendet."], "Einloggen", "konto"),
                       "en": ("Can’t get into your profile?", "Was it you?", ["Someone just asked for help because the second step and the recovery codes are lost.", "If it was you, just wait: a person from the network will get in touch. If it takes too long, ask the person who invited you.", "Wasn’t you? Then log in with your second step, and the request ends."], "Log in", "konto")},
    "hilfe-ja": {"de": ("Morgen kommst du wieder hinein", "Noch ein Tag.", ["Deine Bitte um Hilfe ist angenommen: Dein zweiter Schritt wird zurückgesetzt. Ab {ab} loggst du dich nur mit dem Code aus der Mail ein. Danach richtest du einen neuen zweiten Schritt ein.", "Der Tag dazwischen schützt dich. Warst du das nicht? Dann log dich mit deinem zweiten Schritt ein, und nichts wird zurückgesetzt."], "Einloggen", "konto"),
                 "en": ("Tomorrow you can get back in", "One more day.", ["Your request for help has been accepted: your second step will be reset. From {ab} you log in with just the code from the email. Then you set up a new second step.", "The day in between protects you. Wasn’t you? Then log in with your second step, and nothing will be reset."], "Log in", "konto")},
    "hilfe-nein": {"de": ("Dein Zugang bleibt, wie er ist", "Nichts geändert.", ["Die Anfrage, deinen zweiten Schritt zurückzusetzen, ist abgelehnt. Brauchst du noch Hilfe? Frag die Person, die dich eingeladen hat."], "Einloggen", "konto"),
                   "en": ("Your login stays as it is", "Nothing changed.", ["The request to reset your second step has been declined. Still need help? Ask the person who invited you."], "Log in", "konto")},
    "neues": {"de": ("Neu in deinem Profil", "Es gibt etwas Neues.", ["In deinem Profil wartet eine Nachricht auf dich. Dort kannst du auch gleich antworten.", "Solche Mails kommen nur, weil du sie eingeschaltet hast, höchstens zweimal am Tag. Ausschalten kannst du sie unter «Mein Zugang»."], "Mein Profil öffnen", "profil"),
              "en": ("New in your profile", "There is something new.", ["A message is waiting for you in your profile. You can answer it right there.", "These emails only come because you switched them on, twice a day at most. Switch them off under “Login and security”."], "Open my profile", "profil")},
    "konto-weg": {"de": ("Dein Konto ist gelöscht", "Mach’s gut.", ["Dein Konto, deine Seiten und deine Fotos sind gelöscht. In den Sicherungen verschwinden sie nach 14 Tagen.", "Wolltest du das nicht? Dann sag es bitte gleich der Person, die dich eingeladen hat.", "Das ist die letzte Mail, deine Adresse haben wir nicht mehr. Du bist jederzeit wieder willkommen."], "", ""),
                  "en": ("Your account has been deleted", "Take care.", ["Your account, your pages and your photos have been deleted. They disappear from the backups after 14 days.", "Did you not want this? Then please tell the person who invited you straight away.", "This is the last email, we no longer have your address. You are always welcome back."], "", "")},
}
FUSS = {"de": ("Diese Nachricht kommt von selbst. Antworten liest hier niemand, alles regelst du in deinem Profil.", "Mein Zugang"),
        "en": ("This message is sent automatically. Nobody reads replies here, you manage everything in your profile.", "Login and security")}
MONATE = {"de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(),
          "en": "January February March April May June July August September October November December".split()}
GEO = "Geologica,Arial,Helvetica,sans-serif"


def zeit(t, sprache):
    """Zeit in Mitteleuropa, mit Sommerzeit, unabhängig davon, wie der Server eingestellt ist."""
    from zoneinfo import ZoneInfo
    from datetime import datetime
    d = datetime.fromtimestamp(t, ZoneInfo("Europe/Zurich"))
    return f"{d.day}. {MONATE['de'][d.month - 1]}, {d:%H:%M} Uhr" if sprache == "de" else f"{d.day} {MONATE['en'][d.month - 1]}, {d:%H:%M} (Zurich time)"


def brief(art, sprache, daten, links):
    """Gibt (Betreff, Text, HTML). links: konto, hilfe, profil, logo."""
    s = sprache if sprache in ("de", "en") else "de"
    d = {k: str(w) for k, w in daten.items()}
    if "code" in d:
        d["code"] = " ".join(d["code"][i:i + 3] for i in range(0, 12, 3))
    if "was" in d:
        d["was"] = WAS[s][d["was"]]
    for f in ("ab", "zeit"):
        if f in d:
            d[f] = zeit(float(d[f]), s)
    if "geraet" in d:
        d["geraet"] = d["geraet"] or {"de": "unbekanntes Gerät", "en": "unknown device"}[s]
    betreff, titel, absaetze, knopf, wohin = BRIEFE[art][s]
    ein = lambda t: t.format_map(d)                      # noqa: E731
    betreff, absaetze, ziel = ein(betreff), [ein(a) for a in absaetze], links.get(wohin, "")
    hinweis, zugang = FUSS[s]
    if art in ("ohne-konto", "konto-weg", "mail-fest", "mail-weg"):       # hier gibt es kein Profil, in dem sich etwas regeln liesse
        hinweis = hinweis.split(",")[0] + "."
    fuss_link = "" if art in ("ohne-konto", "konto-weg", "mail-neu", "mail-fest", "mail-weg", "code") else links["konto"]
    text = "\n\n".join([titel, *([d["code"]] if art == "code" else []), *absaetze, *([f"{knopf}: {ziel}"] if knopf else []), "--\n" + hinweis + (f"\n{zugang}: {fuss_link}" if fuss_link and wohin != "konto" else "")]) + "\n"
    e, tab = html.escape, 'role="presentation" cellpadding="0" cellspacing="0" border="0"'
    teile = [f'<div style="display:none;max-height:0;overflow:hidden">{e(absaetze[0])}</div>',
             f'<div style="margin:0 0 20px"><img src="{e(links["logo"])}" width="40" height="40" alt="TEIKEI" style="display:block;border:0;width:40px;height:40px;border-radius:9px"></div>',
             f'<h1 style="margin:0 0 16px;font-family:{GEO};font-size:30px;line-height:1.1;font-weight:800">{e(titel)}</h1>']
    if art == "code":
        teile.append(f'<table {tab} style="margin:0 0 18px"><tr><td bgcolor="#eaff5a" style="background-color:#eaff5a;color:#101312;border-radius:16px;padding:18px 22px;font-family:{GEO};font-size:28px;line-height:1.2;font-weight:800;letter-spacing:1px;white-space:nowrap">{d["code"]}</td></tr></table>')
    teile += [f'<p style="margin:0 0 14px;font-size:17px;line-height:1.5">{e(a)}</p>' for a in absaetze]
    if knopf:
        teile.append(f'<table {tab} style="margin:22px 0 8px"><tr><td bgcolor="#eaff5a" style="background-color:#eaff5a;border:1px solid #eaff5a;border-radius:12px"><a href="{e(ziel)}" style="display:inline-block;padding:13px 21px;color:#101312;text-decoration:none;font-family:{GEO};font-weight:800;font-size:16px;line-height:1.25">{e(knopf)}</a></td></tr></table>')
    teile.append(f'<div style="margin:30px 0 0;padding:14px 0 0;border-top:1px solid #9a9a9a;font-size:14px;line-height:1.45;color:#808080">{e(hinweis)}'
                 + (f' <a href="{e(fuss_link)}" style="color:#1769ff;text-decoration:underline">{zugang}</a>' if fuss_link and wohin != "konto" else "") + "</div>")
    seite = (f'<!doctype html><html lang="{s}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="color-scheme" content="light dark"><title>{e(betreff)}</title></head>'
             f'<body style="margin:0;padding:0"><table {tab} width="100%"><tr><td align="center" style="padding:24px 18px"><table {tab} width="100%" style="max-width:560px"><tr><td align="left" style="font-family:{GEO};font-size:17px;line-height:1.5">'
             + "".join(teile) + "</td></tr></table></td></tr></table></body></html>")
    return betreff, text, seite


def main():
    import os
    o = sys.argv[1]
    os.makedirs(o, exist_ok=True)
    probe = {"code": "123456789012", "geraet": "iPhone, Safari", "was": "schluessel-neu", "rest": 9, "ab": time.time() + 86400, "zeit": time.time()}
    links = {"konto": "https://server.example/konto", "hilfe": "https://wiki.teikei.us/de/home/mitschreiben", "profil": "https://server.example/konto", "zurueck": "https://server.example/anmelden#zurueck=Beispiel", "logo": "https://wiki.teikei.us/home/logo/teikei-favicon-180.png"}
    for art in BRIEFE:
        for s in ("de", "en"):
            b, t, h = brief(art, s, {**probe, **({"was": "app-weg"} if art == "faktor-weg" else {})}, links)
            with open(os.path.join(o, f"{art}-{s}.html"), "w") as f:
                f.write(h)
            with open(os.path.join(o, f"{art}-{s}.txt"), "w") as f:
                f.write(f"{b}\n\n{t}")


if __name__ == "__main__":
    main()
