#!/usr/bin/env bash
# Im Auftrag der Produktverantwortung Agora
# Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 01.01.2027
#
# Richtet den kleinen Server auf einem frischen Ubuntu 24.04 ein. Darf mehrmals laufen, Daten und Einstellungen bleiben.
#   curl -fsSL https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/server/einrichten.sh | sudo bash
# Ohne Adresse nimmt es für die Probe die Adresse, die der Anbieter dem Server gegeben hat. Mit eigener Adresse: … | sudo bash -s -- <adresse>
set -euo pipefail

main() {
  QUELLE="${QUELLE:-https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/server}"
  ADRESSE="${1:-}"
  [ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
  grep -q '^VERSION_ID="24.04"' /etc/os-release || { echo "Dieses Skript ist nur für Ubuntu 24.04 geprüft."; exit 1; }
  [ -n "$ADRESSE" ] || ADRESSE="$(probeadresse)"
  [[ "$ADRESSE" =~ ^[a-z0-9]([a-z0-9.-]*[a-z0-9])?\.[a-z0-9-]+$ ]] || { echo "Die Adresse des Servers fehlt, zum Beispiel: sudo bash -s -- server.beispiel.org"; exit 1; }

  echo "1 von 5: Programme holen"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq caddy python3-pil curl ufw unattended-upgrades >/dev/null

  echo "2 von 5: Türen schliessen, ausser Anmeldung am Server und Webseite"
  ufw allow OpenSSH >/dev/null; ufw allow 80/tcp >/dev/null; ufw allow 443 >/dev/null
  ufw --force enable >/dev/null
  printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > /etc/apt/apt.conf.d/20auto-upgrades

  echo "3 von 5: Einstellungen"
  id teikei >/dev/null 2>&1 || useradd --system --home /var/lib/teikei-server --shell /usr/sbin/nologin teikei
  install -d -m 700 -o teikei -g teikei /var/lib/teikei-server /var/backups/teikei-server
  install -d -m 755 /opt/teikei-server
  install -d -m 750 -g teikei /etc/teikei-server
  local env=/etc/teikei-server/einstellung.env
  [ -f "$env" ] || install -m 640 -g teikei /dev/null "$env"
  sed -i '/^TEIKEI_ADRESSE=/d' "$env"; echo "TEIKEI_ADRESSE=https://$ADRESSE" >> "$env"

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
  zeitplan aktualisieren "*-*-* 03:30:00"

  cat > /etc/caddy/Caddyfile.neu <<U
$ADRESSE {
	request_body {
		max_size 30MB
	}
	reverse_proxy 127.0.0.1:8080 {
		header_up X-Forwarded-For {remote_host}
	}
}
U
  caddy validate --adapter caddyfile --config /etc/caddy/Caddyfile.neu >/dev/null 2>&1 || { echo "Die Einstellung des Webservers stimmt nicht."; exit 1; }
  mv /etc/caddy/Caddyfile.neu /etc/caddy/Caddyfile

  befehl
  systemctl daemon-reload
  systemctl enable -q teikei-server teikei-sichern.timer teikei-aktualisieren.timer caddy

  echo "4 von 5: Server holen, prüfen und starten"
  sed -i '/^QUELLE=/d' "$env"; echo "QUELLE=$QUELLE" >> "$env"
  teikei-server aktualisieren
  systemctl start teikei-sichern.timer teikei-aktualisieren.timer
  systemctl restart caddy

  echo "5 von 5: Von aussen nachsehen"
  local da=""
  for _ in $(seq "${WARTEN:-30}"); do curl -fsS -m 5 "https://$ADRESSE/stand" 2>/dev/null && { da=1; break; }; sleep 2; done
  echo
  if [ -n "$da" ]; then echo "Fertig. Der Server läuft unter https://$ADRESSE"
  else echo "Der Server läuft, ist unter https://$ADRESSE aber noch nicht erreichbar. Zeigt die Adresse auf diesen Server?"; fi
  echo "Als Nächstes: sudo teikei-server mail (Mailversand eintragen), danach sudo teikei-server einladen --admin"
}

probeadresse() {   # die Adresse des Anbieters, wenn sie wirklich hierher zeigt, sonst eine aus der Nummer des Servers
  local ip name
  ip="$(ip -4 route get 1.1.1.1 | sed -n 's/.* src \([0-9.]*\).*/\1/p')"
  name="$(getent hosts "$ip" | awk '{print $2}' | head -1)"
  if [[ "$name" == *.* ]] && getent ahostsv4 "$name" | grep -q "^$ip "; then echo "$name"; else echo "${ip//./-}.sslip.io"; fi
}

zeitplan() {   # Name, Zeit
  printf '[Unit]\nDescription=TEIKEI Server: %s\n[Service]\nType=oneshot\nExecStart=/usr/local/bin/teikei-server %s\n' "$1" "$1" > "/etc/systemd/system/teikei-$1.service"
  printf '[Unit]\nDescription=TEIKEI Server: %s\n[Timer]\nOnCalendar=%s\nRandomizedDelaySec=900\nPersistent=true\n[Install]\nWantedBy=timers.target\n' "$1" "$2" > "/etc/systemd/system/teikei-$1.timer"
}

befehl() {
  cat > /usr/local/bin/teikei-server.neu <<'U'
#!/usr/bin/env bash
# Befehle für den kleinen Server: stand, einladen [--admin], code <mail>, mail, sichern, aktualisieren
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
ENV=/etc/teikei-server/einstellung.env; DA=/opt/teikei-server; TEILE="kern.py verwaltung.html geologica.woff2"
wert() { sed -n "s/^$1=//p" "$ENV" | tail -1; }
als() { runuser -u teikei -- env TEIKEI_ORDNER=/var/lib/teikei-server TEIKEI_ADRESSE="$(wert TEIKEI_ADRESSE)" python3 -B "$@"; }
lebt() { for _ in $(seq 15); do curl -fsS -m 3 http://127.0.0.1:8080/stand 2>/dev/null && { echo; return 0; }; sleep 1; done; return 1; }
case "${1:-stand}" in
  stand) lebt ;;
  einladen) shift; echo "Einladung: $(als $DA/kern.py einladen "$@")" ;;
  code) als $DA/kern.py code "${2:?Mailadresse fehlt}" ;;
  sichern) als $DA/kern.py sichern /var/backups/teikei-server ;;
  mail)
    read -rp "Mailserver [mail.infomaniak.com]: " s </dev/tty; read -rp "Absender, ganze Mailadresse: " n </dev/tty; read -rsp "Passwort für dieses Gerät (bleibt unsichtbar): " w </dev/tty; echo
    case "$n$w$s" in *[\'\"\\]*) echo "Anführungszeichen und \\ gehen nicht. Bitte ein anderes Passwort erzeugen."; exit 1 ;; esac
    sed -i '/^TEIKEI_SMTP/d' "$ENV"
    printf "TEIKEI_SMTP='%s'\nTEIKEI_SMTP_NAME='%s'\nTEIKEI_SMTP_WORT='%s'\n" "${s:-mail.infomaniak.com}" "$n" "$w" >> "$ENV"
    systemctl restart teikei-server; lebt ;;
  aktualisieren)
    Q="$(wert QUELLE)"; NEU="$(mktemp -d)"; trap 'rm -rf "$NEU"' EXIT; chmod 755 "$NEU"
    for f in $TEILE test_kern.py; do curl -fsSL -m 60 "$Q/$f" -o "$NEU/$f"; chmod 644 "$NEU/$f"; done
    gleich=1; for f in $TEILE; do cmp -s "$NEU/$f" "$DA/$f" || gleich=""; done
    if [ -n "$gleich" ] && systemctl is-active -q teikei-server; then echo "Schon aktuell."; exit 0; fi
    (cd "$NEU" && runuser -u teikei -- timeout 300 python3 -B test_kern.py >"$NEU/bericht" 2>&1) || { tail -20 "$NEU/bericht"; echo "Die neue Fassung besteht die Prüfung nicht. Es bleibt alles, wie es ist."; exit 1; }
    [ -f $DA/kern.py ] && { als $DA/kern.py sichern /var/backups/teikei-server >/dev/null; rm -rf $DA/vorher; mkdir $DA/vorher; for f in $TEILE; do cp -p "$DA/$f" $DA/vorher/; done; }
    for f in $TEILE; do install -m 644 "$NEU/$f" "$DA/$f"; done
    systemctl restart teikei-server
    lebt || { if [ -d $DA/vorher ]; then cp -p $DA/vorher/* $DA/; systemctl restart teikei-server; echo "Die neue Fassung startet nicht, die vorherige läuft wieder."; fi; exit 1; } ;;
  *) sed -n 2p "$0"; exit 1 ;;
esac
U
  chmod 755 /usr/local/bin/teikei-server.neu
  mv /usr/local/bin/teikei-server.neu /usr/local/bin/teikei-server
}

main "$@"
