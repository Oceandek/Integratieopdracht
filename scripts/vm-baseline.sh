#!/usr/bin/env bash
# PixelPeak VM-baseline (p6.1): updates, tijdsync, tweede beheerder, SSH alleen met sleutels.
# Gebruik (als de eerste gebruiker, na "sudo passwd <eigen-user>"):
#   sudo bash vm-baseline.sh <S2-user> "<S2-pubkey>"
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "Gebruik: sudo bash $0 <S2-user> \"<S2-pubkey>\"" >&2
  exit 1
fi
S2="$1"; S2KEY="$2"
: "${SUDO_USER:?Start dit script met sudo vanuit je eigen account}"

# 1. Updates en alleen de nodige pakketten
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get -y full-upgrade
apt-get -y install qemu-guest-agent nftables curl ca-certificates gnupg jq \
  netcat-openbsd bind9-dnsutils git unattended-upgrades
systemctl start qemu-guest-agent || true

# 2. Tijdsynchronisatie: chrony als het image die al heeft, anders systemd-timesyncd
if dpkg -s chrony >/dev/null 2>&1; then
  systemctl enable --now chrony
else
  apt-get -y install systemd-timesyncd
  systemctl enable --now systemd-timesyncd
fi

# 3. Automatische security-updates echt aanzetten
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' \
  > /etc/apt/apt.conf.d/20auto-upgrades

# 4. Groep voor SSH-toegang, account voor S2 met sudo en eigen sleutel
groupadd -f sshadmins
id "$S2" >/dev/null 2>&1 || useradd -m -s /bin/bash "$S2"
usermod -aG sudo,sshadmins "$S2"
usermod -aG sshadmins "$SUDO_USER"
install -d -m 700 -o "$S2" -g "$S2" "/home/$S2/.ssh"
printf '%s\n' "$S2KEY" | tr -d '\r' > "/home/$S2/.ssh/authorized_keys"
chown "$S2:$S2" "/home/$S2/.ssh/authorized_keys"
chmod 600 "/home/$S2/.ssh/authorized_keys"

# 5. SSH-hardening (eerste bestand in sshd_config.d wint)
cat > /etc/ssh/sshd_config.d/10-pixelpeak.conf <<'EOF'
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
AllowGroups sshadmins
MaxAuthTries 3
X11Forwarding no
EOF
sshd -t
systemctl reload ssh

# 6. LLMNR en mDNS van systemd-resolved uit: niet nodig (DNS via 10.20.0.1) en anders open op 5355 op alle interfaces
if systemctl is-active --quiet systemd-resolved; then
  install -d /etc/systemd/resolved.conf.d
  printf '[Resolve]\nLLMNR=no\nMulticastDNS=no\n' > /etc/systemd/resolved.conf.d/90-pixelpeak.conf
  systemctl restart systemd-resolved
fi

echo "OK baseline $(hostname)"
