# ADR 0002: Docker via de officiële repo, beheer met `sudo docker` (geen docker-groep)

- Datum: 16/11/2026
- Status: aanvaard
- Beslist door: Ocean (S1)

## Context

Alle applicaties draaien als containers via Docker Compose (p6.2). We moeten Docker Engine en Compose v2 op een reproduceerbare manier installeren op de drie VM's, en beslissen wie Docker mag bedienen. Beheertoegang is alleen voor de IT-beheerders (p6.1).

## Beslissing

1. **Installatie via de officiële Docker-apt-repository** met het script `scripts/install-docker.sh`: `docker-ce`, `containerd.io`, `docker-buildx-plugin` en `docker-compose-plugin` (Compose v2 als `docker compose`). De apt-repo is ondertekend met de GPG-sleutel van Docker.
2. **Logrotatie** in `/etc/docker/daemon.json`: log-driver `local`, maximaal 3 bestanden van 10 MB per container.
3. **Geen gebruiker in de groep `docker`.** We bedienen Docker altijd met `sudo docker ...`.

## Alternatieven en waarom niet

- **Het Debian-pakket `docker.io`:** loopt achter op de versie van Docker zelf, en Compose v2 zit er niet altijd bij als plugin. De officiële repo geeft een recente, ondersteunde versie.
- **Het gemaksscript `get.docker.com`:** Docker raadt het zelf af voor productie; het is minder controleerbaar dan expliciete apt-stappen.
- **Onze accounts in de groep `docker`:** lid zijn van die groep is gelijk aan root-rechten, want je kan een container starten die het hele bestandssysteem van de host mount, zonder sudo-wachtwoord. Met `sudo docker` vraagt het systeem het wachtwoord en komt elke actie in de sudo-log.
- **Geen logrotatie (standaard `json-file` zonder limiet):** logs kunnen de kleine disks (8-24 GiB) vullen.

## Gevolgen

- Elke Docker-opdracht vraagt `sudo`, en dus een wachtwoord. Dat is iets trager, maar zichtbaar en controleerbaar.
- Een andere VM installeren = `vm-baseline.sh` en daarna `install-docker.sh`.
- Test die het bewijst (stap 13): `sudo docker run --rm hello-world` werkt op elke VM, `docker compose version` toont v2, en `id ocean` / `id nicolas` tonen geen groep `docker`.
