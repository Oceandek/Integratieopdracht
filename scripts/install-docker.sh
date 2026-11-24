#!/usr/bin/env bash
# PixelPeak: Docker Engine + Compose v2 via de officiële Docker-apt-repo (p6.2).
# Gebruik: sudo bash install-docker.sh   (na vm-baseline.sh)
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Start dit script met sudo." >&2; exit 1; }

# 1. GPG-sleutel en repository van Docker
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  > /etc/apt/sources.list.d/docker.list

# 2. Engine, CLI, containerd, buildx en het Compose v2-plugin
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get -y install \
  docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 3. Logrotatie: max. 3 x 10 MB per container, zodat de kleine disks niet vollopen
cat > /etc/docker/daemon.json <<'EOF'
{ "log-driver": "local", "log-opts": { "max-size": "10m", "max-file": "3" } }
EOF
systemctl restart docker

# 4. Controle
docker version --format 'Engine {{.Server.Version}}'
docker compose version
echo "OK docker $(hostname)"
