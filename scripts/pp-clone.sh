#!/usr/bin/env bash
# Eenmalig per VM (stap 14): /opt/pixelpeak clonen met de read-only deploy key van deze VM.
# Git praat met GitHub via SSH over poort 443 (ssh.github.com): poort 22 naar GitHub werd vanaf edge01
# na een paar verbindingen geblokkeerd (timeout), poort 443 bleef werken.
# Gebruik: sudo bash /tmp/pp-clone.sh
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Start dit script met sudo." >&2; exit 1; }

# 1. Host key van GitHub alleen aanvaarden als de fingerprint klopt (docs.github.com, "GitHub's SSH key fingerprints")
VERWACHT='SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU'
ssh-keyscan -t ed25519 -p 443 ssh.github.com 2>/dev/null > /tmp/github.key
GEVONDEN=$(ssh-keygen -lf /tmp/github.key | awk '{print $2}')
if [ "$GEVONDEN" != "$VERWACHT" ]; then
  echo "STOP: fingerprint van ssh.github.com:443 is $GEVONDEN, verwacht $VERWACHT" >&2; exit 1
fi
touch /root/.ssh/known_hosts
grep -qF "$(cat /tmp/github.key)" /root/.ssh/known_hosts || cat /tmp/github.key >> /root/.ssh/known_hosts
echo "ssh.github.com:443 fingerprint OK: $GEVONDEN"

# 2. github.com = ssh.github.com poort 443, met de deploy key
printf 'Host github.com\n  HostName ssh.github.com\n  Port 443\n  IdentityFile /root/.ssh/pixelpeak_deploy\n' > /root/.ssh/config
chmod 600 /root/.ssh/config

# 3. Clonen (alleen als het nog niet bestaat), anders verbinding testen
if [ -d /opt/pixelpeak/.git ]; then
  timeout 30 git -C /opt/pixelpeak fetch --prune
else
  git clone git@github.com:Oceandek/Integratieopdracht.git /opt/pixelpeak
fi
git -C /opt/pixelpeak log --oneline -1
echo "OK clone $(hostname)"

# 4. Optioneel: sudo bash /tmp/pp-clone.sh <branch>  -> branch uitchecken en pp-deploy installeren en testen
if [ -n "${1:-}" ]; then
  git -C /opt/pixelpeak switch "$1" 2>/dev/null || git -C /opt/pixelpeak switch -c "$1" --track "origin/$1"
  install -m 755 /opt/pixelpeak/scripts/pp-deploy.sh /usr/local/bin/pp-deploy
  pp-deploy "$1"
fi
