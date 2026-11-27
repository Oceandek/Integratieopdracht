#!/usr/bin/env bash
# PixelPeak: eenmalige render van de wereldkaart met uNmINeD (stap 34, p6.10).
# Gebruik op game01: sudo bash /opt/pixelpeak/game01/world-map/render.sh [pad naar unmined-cli_*_linux-x64.tar.gz]
# Minecraft staat tijdens het kopiëren en renderen stil (consistente kopie, en geheugen vrij voor de renderer).
set -euo pipefail

TAR="${1:-/home/ocean/unmined.tar.gz}"
UM=/opt/unmined
OUT=/srv/map
AREA='b((-256,-256),(256,256))'      # beperkte zone rond spawn, met het torentje bij -231 96 -220

cd "$(dirname "$(readlink -f "$0")")/.."   # /opt/pixelpeak/game01, voor docker compose

# 1. uNmINeD installeren als het er nog niet staat (binaire software, niet in Git: de licentie verbiedt verspreiden)
if [ ! -x "$UM/unmined-cli" ]; then
  mkdir -p "$UM"
  tar -xzf "$TAR" -C "$UM" --strip-components=1
fi
export DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1   # zonder deze vlag vraagt uNmINeD het pakket libicu
"$UM/unmined-cli" --version 2>&1 | head -1 || true   # --version geeft exitcode 255, dat is hier geen fout

# 2. Consistente kopie van de wereld; Minecraft start altijd opnieuw, ook bij een fout
WORLD="$(docker volume inspect pixelpeak-game_mc-data -f '{{.Mountpoint}}')/world"
SNAP="$(mktemp -d /tmp/world-snapshot.XXXX)"
docker compose stop minecraft
trap 'rm -rf "$SNAP"; docker compose start minecraft' EXIT
cp -a "$WORLD/." "$SNAP/"

# 3. Renderen met een harde limiet: 1 vCPU en 1 GB RAM (p6.10)
mkdir -p "$OUT"
systemd-run --scope -q -p CPUQuota=100% -p MemoryMax=1G \
  "$UM/unmined-cli" web render --world="$SNAP" --output="$OUT" \
  --zoomin=4 --zoomout=3 --area="$AREA" --imageformat=png --force   # zoomin 4: tot 16 px per blok; JPEG (standaard) crasht in 0.20.11-dev

# 4. Controle: maximaal 1 GB uitvoer, de renderer is gestopt
du -sh "$OUT"
test -f "$OUT/index.html" && echo "index.html OK"
pgrep -f unmined-cli >/dev/null && echo "LET OP: renderer draait nog" || echo "renderer gestopt"
