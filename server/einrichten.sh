#!/usr/bin/env bash
# Im Auftrag der Produktverantwortung Agora
# Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 01.01.2027
#
# Richtet den kleinen Server auf einem frischen Ubuntu 24.04 ein. Darf mehrmals laufen, Daten und Einstellungen bleiben.
#   curl -fsSL https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/server/einrichten.sh | sudo bash
# Ohne Adresse nimmt es für die Probe eine aus der Nummer des Servers. Mit eigenen Adressen: … | sudo bash -s -- <adresse> <adresse für die Seiten der Menschen>
set -euo pipefail

main() {
  QUELLE="${QUELLE:-https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/server}"
  ADRESSE="${1:-}"
  [ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
  grep -q '^VERSION_ID="24.04"' /etc/os-release || { echo "Dieses Skript ist nur für Ubuntu 24.04 geprüft."; exit 1; }
  [ -n "$ADRESSE" ] || ADRESSE="$(probeadresse)"
  SEITEN="${2:-seiten.$ADRESSE}"
  [[ "$ADRESSE $SEITEN" =~ ^[a-z0-9]([a-z0-9.-]*[a-z0-9])?\.[a-z0-9-]+\ [a-z0-9]([a-z0-9.-]*[a-z0-9])?\.[a-z0-9-]+$ && "$ADRESSE" != "$SEITEN" ]] || { echo "Die Adresse des Servers fehlt, zum Beispiel: sudo bash -s -- server.beispiel.org"; exit 1; }

  echo "1 von 5: Programme holen"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq caddy python3-pil python3-cryptography python3-qrcode curl ufw unattended-upgrades >/dev/null

  echo "2 von 5: Türen schliessen, ausser Anmeldung am Server und Webseite"
  ufw allow OpenSSH >/dev/null; ufw allow 80/tcp >/dev/null; ufw allow 443 >/dev/null
  ufw --force enable >/dev/null
  printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > /etc/apt/apt.conf.d/20auto-upgrades

  echo "3 von 5: Einstellungen"
  id teikei >/dev/null 2>&1 || useradd --system --home /var/lib/teikei-server --shell /usr/sbin/nologin teikei
  install -d -m 700 -o teikei -g teikei /var/lib/teikei-server /var/backups/teikei-server
  install -d -m 755 /opt/teikei-server
  install -d -m 700 /etc/teikei-server
  local env=/etc/teikei-server/einstellung.env
  [ -f "$env" ] || install -m 600 /dev/null "$env"
  chown root:root "$env"; chmod 600 "$env"      # das Mailpasswort liest nur systemd und gibt es dem Dienst mit
  sed -i '/^TEIKEI_ADRESSE=/d;/^TEIKEI_SEITEN=/d' "$env"; printf 'TEIKEI_ADRESSE=https://%s\nTEIKEI_SEITEN=https://%s\n' "$ADRESSE" "$SEITEN" >> "$env"

  cat > /etc/systemd/system/teikei-server.service <<'U'
[Unit]
Description=Kleiner TEIKEI Server
After=network-online.target
Wants=network-online.target
[Service]
User=teikei
EnvironmentFile=/etc/teikei-server/einstellung.env
ExecStart=/usr/bin/python3 -B /opt/teikei-server/kern.py dienst
Restart=always
RestartSec=2
UMask=0077
MemoryMax=75%
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
CapabilityBoundingSet=
ReadWritePaths=/var/lib/teikei-server
[Install]
WantedBy=multi-user.target
U
  zeitplan sichern "*-*-* 02:30:00"
  # Neue Fassungen holt er nie von selbst: Sonst bestimmte, wer im Repository schreiben darf, was hier läuft (siehe LIESMICH)
  systemctl disable -q --now teikei-aktualisieren.timer 2>/dev/null || true; rm -f /etc/systemd/system/teikei-aktualisieren.*

  cat > /etc/caddy/Caddyfile.neu <<U
{
	servers {
		timeouts {
			read_header 10s
			read_body 5m
			idle 2m
		}
	}
}
$ADRESSE, $SEITEN {
	request_body {
		max_size 30MB
	}
	reverse_proxy 127.0.0.1:8080 {
		header_up X-Forwarded-For {remote_host}
		transport http {
			keepalive 10s
		}
	}
}
U
  caddy validate --adapter caddyfile --config /etc/caddy/Caddyfile.neu >/dev/null 2>&1 || { echo "Die Einstellung des Webservers stimmt nicht."; exit 1; }
  mv /etc/caddy/Caddyfile.neu /etc/caddy/Caddyfile

  befehl
  systemctl daemon-reload
  systemctl enable -q teikei-server teikei-sichern.timer caddy

  echo "4 von 5: Server holen, prüfen und starten"
  sed -i '/^QUELLE=/d' "$env"; echo "QUELLE=$QUELLE" >> "$env"
  teikei-server aktualisieren ja
  systemctl start teikei-sichern.timer
  systemctl restart caddy

  echo "5 von 5: Von aussen nachsehen"
  local da=""
  for _ in $(seq "${WARTEN:-30}"); do curl -fsS -m 5 "https://$ADRESSE/stand" 2>/dev/null && { da=1; break; }; sleep 2; done
  echo
  if [ -n "$da" ]; then echo "Fertig. Der Server läuft unter https://$ADRESSE"
  else echo "Der Server läuft, ist unter https://$ADRESSE aber noch nicht erreichbar. Zeigt die Adresse auf diesen Server?"; fi
  echo "Als Nächstes: sudo teikei-server mail (Mailversand eintragen), danach sudo teikei-server einladen --admin"
}

probeadresse() {   # kostenlose Adresse aus der Nummer des Servers; auch seiten.<adresse> zeigt damit hierher
  local ip
  ip="$(ip -4 route get 1.1.1.1 | sed -n 's/.* src \([0-9.]*\).*/\1/p')"
  echo "${ip//./-}.sslip.io"
}

zeitplan() {   # Name, Zeit
  printf '[Unit]\nDescription=TEIKEI Server: %s\n[Service]\nType=oneshot\nExecStart=/usr/local/bin/teikei-server %s\n' "$1" "$1" > "/etc/systemd/system/teikei-$1.service"
  printf '[Unit]\nDescription=TEIKEI Server: %s\n[Timer]\nOnCalendar=%s\nRandomizedDelaySec=900\nPersistent=true\n[Install]\nWantedBy=timers.target\n' "$1" "$2" > "/etc/systemd/system/teikei-$1.timer"
}

befehl() {
  cat > /usr/local/bin/teikei-server.neu <<'U'
#!/usr/bin/env bash
# Befehle für den kleinen Server: stand, einladen [--admin], code <mail>, loeschen <mail>, zuruecksetzen <mail>, webseite liste|neu|weg, mail, sichern, zurueckspielen [stand], aktualisieren [kennung]
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
ENV=/etc/teikei-server/einstellung.env; DA=/opt/teikei-server; ORT=/var/lib/teikei-server; SICHER=/var/backups/teikei-server; TEILE="kern.py zugang.py briefe.py anmelden.html verwaltung.html geologica.woff2 willkommen.webp"; TESTS="test_kern.py test_zugang.py"
wert() { sed -n "s/^$1=//p" "$ENV" | tail -1; }
als() { runuser -u teikei -- env TEIKEI_ORDNER=$ORT TEIKEI_ADRESSE="$(wert TEIKEI_ADRESSE)" python3 -B "$@"; }
lebt() { for _ in $(seq 15); do curl -fsS -m 3 http://127.0.0.1:8080/stand 2>/dev/null && { echo; return 0; }; sleep 1; done; return 1; }
case "${1:-stand}" in
  stand) lebt ;;
  einladen) shift; echo "Einladung: $(als $DA/kern.py einladen "$@")" ;;
  code) als $DA/kern.py code "${2:?Mailadresse fehlt}" ;;
  loeschen|zuruecksetzen) als $DA/kern.py "$1" "${2:?Mailadresse fehlt}" ;;
  webseite) shift; als $DA/kern.py webseite "$@" ;;
  sichern) als $DA/kern.py sichern $SICHER ;;
  zurueckspielen)
    [ -n "${2:-}" ] || { echo "Diese Stände gibt es (Weltzeit):"; ls $SICHER | sed -n 's/^kern-\(.*\)\.db$/  \1/p'; echo "Zurückholen: sudo teikei-server zurueckspielen <stand>"; exit 0; }
    s="$SICHER/kern-$2.db"; [ -f "$s" ] || { echo "Diesen Stand gibt es nicht."; exit 1; }
    systemctl stop teikei-server
    als $DA/kern.py zurueckspielen "$s" || { systemctl start teikei-server; exit 1; }
    systemctl start teikei-server; lebt ;;
  mail)
    read -rp "Mailserver [mail.infomaniak.com]: " s </dev/tty; read -rp "Anmeldung am Postfach, ganze Mailadresse: " n </dev/tty; read -rp "Absender [$n]: " a </dev/tty; read -rsp "Passwort für dieses Gerät (bleibt unsichtbar): " w </dev/tty; echo
    case "$n$w$s$a" in *[\'\"\\]*) echo "Anführungszeichen und \\ gehen nicht. Bitte ein anderes Passwort erzeugen."; exit 1 ;; esac
    sed -i '/^TEIKEI_SMTP/d;/^TEIKEI_ABSENDER/d' "$ENV"
    printf "TEIKEI_SMTP='%s'\nTEIKEI_SMTP_NAME='%s'\nTEIKEI_SMTP_WORT='%s'\nTEIKEI_ABSENDER='%s'\n" "${s:-mail.infomaniak.com}" "$n" "$w" "${a:-$n}" >> "$ENV"
    systemctl restart teikei-server; lebt ;;
  aktualisieren)
    Q="$(wert QUELLE)"; NEU="$(mktemp -d)"; trap 'rm -rf "$NEU"' EXIT; chmod 755 "$NEU"
    for f in $TEILE $TESTS; do curl -fsSL -m 60 "$Q/$f" -o "$NEU/$f"; chmod 644 "$NEU/$f"; done
    gleich=1; for f in $TEILE; do cmp -s "$NEU/$f" "$DA/$f" || gleich=""; done
    if [ -n "$gleich" ] && systemctl is-active -q teikei-server; then echo "Schon aktuell."; exit 0; fi
    KENNUNG="$(cd "$NEU" && sha256sum $TEILE $TESTS | sha256sum | cut -d" " -f1)"
    if [ "${2:-}" != ja ] && [ "${2:-}" != "$KENNUNG" ]; then
      echo "Es gibt eine andere Fassung, Kennung $KENNUNG. Installiert ist noch nichts."
      echo "Steht genau diese Kennung als geprüft auf deiner Karte? Dann: sudo teikei-server aktualisieren $KENNUNG"; exit 2; fi
    # Die Prüfung läuft eingesperrt: eigener Nutzer, kein Netz, keine Daten, kein Mailpasswort
    systemd-run -q --wait --pipe --collect -p DynamicUser=yes -p PrivateNetwork=yes -p ProtectSystem=strict -p ProtectHome=yes -p PrivateTmp=yes -p PrivateDevices=yes -p NoNewPrivileges=yes \
      -p CapabilityBoundingSet= -p InaccessiblePaths="$ORT $SICHER /etc/teikei-server" -p BindReadOnlyPaths="$NEU:/run/pruefung" -p MemoryMax=50% -p RuntimeMaxSec=300 \
      sh -c 'cd /run/pruefung && python3 -B test_kern.py && python3 -B test_zugang.py' </dev/null >"$NEU.bericht" 2>&1 || { tail -20 "$NEU.bericht"; rm -f "$NEU.bericht"; echo "Die neue Fassung besteht die Prüfung nicht. Es bleibt alles, wie es ist."; exit 1; }
    rm -f "$NEU.bericht"; STAND=
    if [ -f $DA/kern.py ]; then   # anhalten, sichern, tauschen: So passt der gesicherte Stand genau, falls es zurück muss
      systemctl stop teikei-server
      STAND="$(als $DA/kern.py sichern $SICHER)" || { systemctl start teikei-server; echo "Die Sicherung ging nicht. Es bleibt alles, wie es ist."; exit 1; }
      rm -rf $DA/vorher; mkdir $DA/vorher; for f in $TEILE; do [ ! -f "$DA/$f" ] || cp -p "$DA/$f" $DA/vorher/; done
    fi
    for f in $TEILE; do install -m 644 "$NEU/$f" "$DA/$f"; done
    systemctl restart teikei-server
    lebt || { if [ -n "$STAND" ]; then systemctl stop teikei-server; cp -p $DA/vorher/* $DA/
        rm -f $ORT/kern.db-wal $ORT/kern.db-shm; install -m 600 -o teikei -g teikei "$STAND" $ORT/kern.db      # auch die Datenbank, falls die neue Fassung sie schon geändert hat
        systemctl reset-failed teikei-server 2>/dev/null || true; systemctl start teikei-server; lebt >/dev/null || true; echo "Die neue Fassung startet nicht, die vorherige läuft wieder."; fi; exit 1; } ;;
  *) sed -n 2p "$0"; exit 1 ;;
esac
U
  chmod 755 /usr/local/bin/teikei-server.neu
  mv /usr/local/bin/teikei-server.neu /usr/local/bin/teikei-server
}

main "$@"
