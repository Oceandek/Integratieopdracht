# Installatierunbook

Reproduceerbare installatie per laag (p6.1 punt 9, p6.2). De secties 0 tot 12 bouwen samen de volledige omgeving opnieuw op, laag per laag (Proxmox, VM-baseline, Docker, firewall, Tailscale, DNS, diensten, deployment en herstartcontrole).

## 0. Proxmox: template en klonen (stap 9 en 10)

Op de Proxmox-host (`10.20.27.6`), als root. Waarom één template met cloud-init: [ADR 0001](../architecture/decisions/0001-cloud-init-template.md). De gebruikte versie (datum en begin van de SHA-512) staat daar ook.

```bash
cd /root
wget https://cloud.debian.org/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2
wget -q https://cloud.debian.org/images/cloud/trixie/latest/SHA512SUMS
sha512sum -c SHA512SUMS --ignore-missing          # -> OK
qm create 9000 --name debian13-tpl --ostype l26 --cpu host --cores 1 --memory 1024 --balloon 0 \
  --net0 virtio,bridge=vmbr0 --scsihw virtio-scsi-single \
  --serial0 socket --vga serial0 --agent enabled=1
qm set 9000 --scsi0 local-zfs:0,import-from=/root/debian-13-genericcloud-amd64.qcow2,discard=on
qm set 9000 --ide2 local-zfs:cloudinit --boot order=scsi0
qm template 9000
rm /root/debian-13-genericcloud-amd64.qcow2 /root/SHA512SUMS
```

Controle: `qm config 9000 | grep template` geeft `template: 1`.

Daarna de drie VM's als volledige klonen (stap 10). Eerst de publieke sleutel van S1 naar de host (`scp ...\id_ed25519.pub root@10.20.27.6:/root/s1.pub`):

```bash
mkvm () {  # id naam cores ram_mb disk ip
  qm clone 9000 $1 --name $2 --full
  qm set $1 --cores $3 --memory $4 --balloon 0 --onboot 1 \
    --ipconfig0 ip=$6/16,gw=10.20.0.1 --nameserver 10.20.0.1 \
    --ciuser ocean --sshkeys /root/s1.pub
  qm resize $1 scsi0 $5
  qm start $1
}
mkvm 101 edge01  1 1536 8G  10.20.27.151
mkvm 102 media01 2 5632 24G 10.20.27.152
mkvm 103 game01  2 3584 12G 10.20.27.153
```

Controle: `qm list` toont 101-103 als `running`, `ping` naar `.151`-`.153` antwoordt (wacht na `qm start` tot de eerste boot klaar is), en `ssh edge01 hostname` geeft `edge01`. De waarden staan in [`proxmox/vm-inventory.md`](../../proxmox/vm-inventory.md) en passen in het [resourcebudget](../architecture/resource-budget.md).

## 1. VM-baseline (stap 11)

Voor elke VM, na het klonen (stap 10). Het script `scripts/vm-baseline.sh` maakt de drie VM's gelijk (p6.1):

1. updates (`full-upgrade`) en alleen de nodige pakketten (o.a. `qemu-guest-agent`, `nftables`, `unattended-upgrades`);
2. tijdsynchronisatie aan (`chrony` als die er al is, anders `systemd-timesyncd`);
3. automatische security-updates aan (`/etc/apt/apt.conf.d/20auto-upgrades`);
4. groep `sshadmins`, account voor S2 in `sudo` en `sshadmins` met zijn eigen publieke sleutel; de eerste gebruiker komt ook in `sshadmins`;
5. SSH-hardening in `/etc/ssh/sshd_config.d/10-pixelpeak.conf`: geen root, geen wachtwoorden, alleen groep `sshadmins`, `MaxAuthTries 3`. Het script controleert de config met `sshd -t` voor het SSH herlaadt.

### Uitvoeren (per VM, eerst edge01, dan media01, dan game01)

Vanaf de laptop van S1, in de repomap:

```text
scp scripts/vm-baseline.sh <vm>:/tmp/
ssh <vm>
```

Op de VM, **één regel tegelijk** (`passwd` vraagt om invoer):

```bash
sed -i 's/\r$//' /tmp/vm-baseline.sh          # CRLF van Windows -> LF
sudo passwd <S1>                               # EERST: eigen sudo-wachtwoord (labowachtwoord, niet in Git)
sudo bash /tmp/vm-baseline.sh <S2> "<publieke sleutel S2 op één regel>"
sudo passwd <S2>                               # wachtwoord voor S2, persoonlijk doorgeven
sudo rm /etc/sudoers.d/90-cloud-init-users     # sudo zonder wachtwoord uit
sudo -k; sudo true                             # moet om het wachtwoord vragen
```

De volgorde is belangrijk: zet het wachtwoord **voor** je `90-cloud-init-users` verwijdert, anders kan je geen `sudo` meer doen. Sluit de SSH-sessie pas nadat een **nieuwe** sessie gelukt is: het script zet SSH strenger. Vraagt `/var/run/reboot-required` om een herstart (nieuwe kernel), herstart dan met `ssh -t <vm> sudo reboot`.

### Controles

```bash
hostnamectl --static                                   # juiste naam
ip -br a                                               # 10.20.27.15x/16 op eth0
ip route                                               # default via 10.20.0.1
timedatectl | grep -E 'synchronized|NTP service'       # yes / active
id <S2>                                                # sudo, sshadmins
apt-config dump | grep -E 'Periodic::(Update-Package-Lists|Unattended-Upgrade) '   # beide "1"
sudo sshd -T | grep -E '^(permitrootlogin|passwordauthentication|allowgroups)'      # no / no / sshadmins
sudo cat /home/<S2>/.ssh/authorized_keys | ssh-keygen -lf -                          # vingerafdruk van S2
```

Vanaf de laptop moeten `ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password <vm>` en `ssh root@<lab-IP>` allebei `Permission denied (publickey)` geven (`MGT-01`).

## 2. Docker (stap 13)

Na de baseline, op elke VM. Het script `scripts/install-docker.sh` installeert Docker uit de **officiële apt-repository van Docker** (niet het Debian-pakket `docker.io`), zie ADR 0002:

1. de GPG-sleutel van Docker in `/etc/apt/keyrings/docker.asc` en de repo in `/etc/apt/sources.list.d/docker.list`;
2. `docker-ce`, `docker-ce-cli`, `containerd.io`, `docker-buildx-plugin` en `docker-compose-plugin`;
3. logrotatie in `/etc/docker/daemon.json`: log-driver `local`, maximaal 3 bestanden van 10 MB per container. Zonder limiet kunnen containerlogs de kleine disks (8, 24 en 12 GiB) vullen.

Niemand zit in de groep `docker`: lid zijn van die groep is gelijk aan root. Docker bedien je altijd met `sudo docker ...` (ADR 0002).

### Uitvoeren (vanaf de laptop van S1, in de repomap)

```text
scp scripts/install-docker.sh <vm>:/tmp/
ssh -t <vm> "sed -i 's/\r$//' /tmp/install-docker.sh && sudo bash /tmp/install-docker.sh"
```

Het script eindigt met `OK docker <vm>`.

### Versies (19/11/2026)

| VM | Docker Engine | Compose-plugin |
|---|---|---|
| edge01, media01, game01 | 29.10.0 (`5:29.10.0-1~debian.13~trixie`) | v5.8.0 |

"Compose v2" in de opdracht is de plugin-generatie (`docker compose` in plaats van het oude losse `docker-compose`). v5.8.0 is de huidige versie van datzelfde plugin.

### Controles

```bash
docker --version; docker compose version
cat /etc/docker/daemon.json                               # log-driver local, 10m, 3
getent group docker                                       # geen leden
sudo docker run --rm hello-world | grep 'Hello from Docker' && sudo docker image rm hello-world
```

## 3. Deployment vanaf Git (stap 14)

De configuratie (Compose-bestanden, Traefik-config, scripts) komt op elke VM uit Git, in `/opt/pixelpeak`. De secrets (`.env`) staan alleen op de VM, naast `compose.yml`, nooit in Git (p6.2, p10). Zo kan je altijd aantonen welke versie er draait: `sudo git -C /opt/pixelpeak log --oneline -1`.

### Deploy key per VM (read-only)

Op elke VM een eigen sleutel zonder passphrase, alleen voor root:

```bash
sudo install -d -m 700 /root/.ssh
sudo ssh-keygen -q -t ed25519 -N '' -f /root/.ssh/pixelpeak_deploy -C deploy-<vm>
sudo cat /root/.ssh/pixelpeak_deploy.pub
```

Op GitHub: repo → Settings → Deploy keys → Add, met titel `deploy-<vm>` en **zonder** write access. Een VM kan de repo dus lezen maar nooit iets pushen: wie een VM overneemt, kan de code in Git niet aanpassen.

### Clonen (`scripts/pp-clone.sh`, eenmalig per VM)

Git praat met GitHub via SSH over **poort 443** (`ssh.github.com`). Vanaf edge01 gaf poort 22 naar GitHub na een paar verbindingen een timeout; poort 443 bleef werken. Uitvoeren: vanaf de laptop `scp scripts/pp-clone.sh <vm>:/tmp/`, dan op de VM `sudo bash /tmp/pp-clone.sh main`. Met een branch als argument checkt het script die branch uit en installeert het ook `pp-deploy`; zonder argument alleen de clone. De host key van GitHub wordt alleen aanvaard als de fingerprint `SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU` is (docs.github.com, "GitHub's SSH key fingerprints"). Het script doet:

```bash
ssh-keyscan -t ed25519 -p 443 ssh.github.com > /tmp/github.key   # fingerprint controleren met ssh-keygen -lf
cat /tmp/github.key >> /root/.ssh/known_hosts
printf 'Host github.com\n  HostName ssh.github.com\n  Port 443\n  IdentityFile /root/.ssh/pixelpeak_deploy\n' > /root/.ssh/config
git clone git@github.com:Oceandek/Integratieopdracht.git /opt/pixelpeak
# alleen met een branch als argument (bv. main):
install -m 755 /opt/pixelpeak/scripts/pp-deploy.sh /usr/local/bin/pp-deploy
pp-deploy main
```

### Een branch testen vóór de merge (`pp-deploy`)

```text
laptop: wijzigen in je branch -> push
VM:     sudo pp-deploy <branch>        # /opt/pixelpeak op die branch, dan testen
GitHub: PR -> review -> merge
VM:     sudo pp-deploy main            # terug op main
```

Zo test je een wijziging op de echte VM voor ze op `main` komt, en draait na de merge altijd `main`. Zet een VM na je test terug op `main` voor de ander er een eigen branch op zet.

## 4. Firewall (stap 18)

Eén eigen tabel `inet hostfw` per VM, uit `<vm>/nftables.conf` in Git (ADR 0003). De tabellen van Docker en Tailscale blijven ongemoeid: nooit `nft flush ruleset`.

### Installeren (per VM, met de SSH-sessie open)

```bash
B=<branch of main>
sudo git -C /opt/pixelpeak fetch -q
sudo git -C /opt/pixelpeak show origin/$B:$(hostname)/nftables.conf | sudo tee /etc/nftables.conf >/dev/null
sudo nft -c -f /etc/nftables.conf && echo "syntax OK"
# Debian doet bij een stop 'nft flush ruleset' en wist dan ook Docker en Tailscale. Daarom deze override:
sudo mkdir -p /etc/systemd/system/nftables.service.d
printf '[Service]\nExecStop=\nExecStop=-/usr/sbin/nft delete table inet hostfw\nExecReload=\nExecReload=/usr/sbin/nft -f /etc/nftables.conf\n' \
  | sudo tee /etc/systemd/system/nftables.service.d/pixelpeak.conf >/dev/null
sudo systemctl daemon-reload
# Vangnet: na 3 minuten is onze tabel weer weg, tenzij je de timer stopt
sudo systemd-run -q --on-active=180 --unit=fw-vangnet /usr/sbin/nft delete table inet hostfw
sudo systemctl enable --now nftables && sudo systemctl restart nftables
```

### Veiligheidsprocedure

1. Laat de SSH-sessie waarin je de firewall aanzet open.
2. Open vanaf de laptop een **nieuwe** SSH-sessie naar de VM. Lukt die, dan pas: `sudo systemctl stop fw-vangnet.timer`.
3. Lukt ze niet: niets doen, na 3 minuten verwijdert de timer de tabel en kan je weer binnen. Zoek dan de fout in `nftables.conf`.
4. Laatste redmiddel: de console van de VM in de Proxmox-GUI, inloggen met het lokale wachtwoord, `sudo nft delete table inet hostfw`.

### Een regel aanpassen

`<vm>/nftables.conf` aanpassen in een branch, pushen, op de VM installeren zoals hierboven (met de timer) en `sudo systemctl reload nftables`.

### Controles

```bash
sudo nft list table inet hostfw          # onze regels en tellers
sudo nft list tables                     # ook 'ip filter' en 'ip nat' van Docker staan er nog
sudo systemctl restart docker && sudo docker run --rm hello-world | grep Hello
journalctl -k | grep hostfw-in-drop      # geweigerde pakketten (max. 10 per minuut gelogd)
```

## 5. Tailscale (stap 23)

Elke VM wordt een eigen node in de project-tailnet, met een tag. De Tailscale-policy (stap 22, `docs/access/tailscale-policy.md`) beslist op basis van die tags wie wat bereikt.

### Uitvoeren (op elke VM, met de eigen naam en tag)

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --hostname=edge01 --advertise-tags=tag:edge --accept-dns=false --accept-routes=false
# media01: --hostname=media01 --advertise-tags=tag:media
# game01:  --hostname=game01  --advertise-tags=tag:game
```

Open de login-URL in de browser als beheerder van de tailnet. Neem er geen screenshot van: de link geeft toegang tot de tailnet (p10).

- `--advertise-tags`: de VM is van de tailnet, niet van een persoon. De policy werkt met tags (`tag:edge`, `tag:media`, `tag:game`).
- `--accept-dns=false`: de VM's houden hun eigen resolver (`10.20.0.1`). MagicDNS en later Split DNS zijn voor de toestellen van de gebruikers, niet voor de servers.
- `--accept-routes=false`: de VM's gebruiken geen routes van andere nodes. Er zijn ook geen subnetroutes en geen exit node (ADR 0004, p6.4).

Daarna in de admin console → Machines: elke VM toont zijn tag en **Expiry disabled**. Bij een getagde node zet Tailscale key expiry zelf uit; staat er toch een vervaldatum, kies dan **Disable key expiry**. Anders vervalt de sleutel van de node na een tijd en valt de VM zonder waarschuwing uit de tailnet.

Alleen op **edge01**: diensten (Traefik, CoreDNS) moeten aan het Tailscale-IP kunnen binden, ook als `tailscaled` na een herstart pas na Docker klaar is:

```bash
echo 'net.ipv4.ip_nonlocal_bind=1' | sudo tee /etc/sysctl.d/90-pixelpeak.conf
sudo sysctl --system | grep nonlocal       # net.ipv4.ip_nonlocal_bind = 1
```

### Controles

```bash
tailscale ip -4                                         # het 100.x-adres uit docs/network/ip-plan.md
tailscale debug prefs | grep -E '"(AdvertiseRoutes|ExitNodeID|RouteAll|CorpDNS)"'   # null / "" / false / false
tailscale status --json | jq -c '.Self.Tags'            # ["tag:edge"] (of media, game)
tailscale status --json | jq -r '.Self.KeyExpiry // "uit"'                         # uit
cat /proc/sys/net/ipv4/ip_nonlocal_bind                 # edge01: 1, andere VM's: 0
```

## 6. DNS (stap 25 en 26)

CoreDNS op edge01 met split-horizon (ADR 0005): op `10.20.27.151` antwoorden uit `edge01/dns/lab.zone`, op het Tailscale-adres uit `edge01/dns/tailnet.zone`.

### Starten (op edge01)

```bash
cd /opt/pixelpeak/edge01
echo "EDGE_TS_IP=$(tailscale ip -4)" | sudo tee .env >/dev/null && sudo chmod 600 .env
sudo docker compose up -d dns
sudo docker compose logs dns | tail     # "pixelpeak.test.:53 on 10.20.27.151" en "... on 100.126.61.51"
```

### Een naam toevoegen of wijzigen

Pas **beide** zonebestanden aan en verhoog het serienummer in de SOA (`JJJJMMDDnn`). CoreDNS laadt een zone met een nieuw serienummer zelf opnieuw. Een wijziging aan de Corefile vraagt `sudo docker compose restart dns`.

### Split DNS (Tailscale-console)

DNS → Nameservers → Add nameserver → Custom → `100.126.61.51` → Restrict to domain `pixelpeak.test`. MagicDNS aan. Details en valkuilen: `docs/access/tailscale-policy.md`.

### Controles

```bash
dig @10.20.27.151 jellyfin.pixelpeak.test +short     # 10.20.27.151
dig @100.126.61.51 jellyfin.pixelpeak.test +short    # 100.126.61.51
dig @10.20.27.151 bestaatniet.pixelpeak.test | grep status   # NXDOMAIN
```

Op een Windows-client met Tailscale: `Resolve-DnsName jellyfin.pixelpeak.test` (niet `nslookup`, dat negeert Split DNS).

## 7. Minecraft (stap 27)

Minecraft Java op game01, alle instellingen met de reden in `game01/minecraft/README.md`.

### Starten (op game01)

```bash
cd /opt/pixelpeak/game01
sudo cp .env.example .env && sudo chmod 600 .env
sudo nano .env       # MC_WHITELIST met de Java-namen (eerst nakijken bij Mojang)
sudo docker compose up -d
sudo docker compose logs -f minecraft    # wacht op "Done (...)!"
```

### Whitelist aanpassen

`MC_WHITELIST` in `.env` aanpassen en `sudo docker compose up -d`. Controle: `sudo docker compose exec minecraft cat /data/whitelist.json`.

### Controles

```bash
sudo docker compose ps                                   # healthy
sudo ss -tlnp | grep -E '25565|25575'                    # alleen 25565
sudo docker compose exec minecraft grep -E 'enable-rcon|white-list|online-mode|max-players' /data/server.properties
sudo docker stats --no-stream                            # limiet 2.5GiB
```

Nooit `docker compose down -v`: dan is de wereld weg.

## 8. media01 (stap 31)

Voorwaarden: baseline, Docker, deployment (sectie 1-3) en de firewall (stap 18-19): de backendpoorten mogen pas open als alleen edge01 ze bereikt.

### Code, mappen en testmedia

```bash
sudo pp-deploy <branch of main> && cd /opt/pixelpeak/media01
sudo mkdir -p authentik/data authentik/custom-templates
sudo chown -R 1000:1000 authentik/data authentik/custom-templates   # Authentik draait als uid 1000
sudo mkdir -p "/srv/media/films/Brementown Musicians (1935)"
sudo curl -L -o "/srv/media/films/Brementown Musicians (1935)/Brementown Musicians (1935).mp4" "https://archive.org/download/pdcartooncollection/Brementown%20Musicians%20UB%20Iwerks%20ComiColor.mp4"
sudo sha256sum /srv/media/films/*/*.mp4      # moet gelijk zijn aan de waarde in media01/README.md
du -sh /srv/media                            # ruim onder 1 GB (p6.8)
```

De `curl`-regel bewust op één regel: een regelbreuk bij het plakken kan een deel van een commando doen wegvallen.

### `.env` aanmaken (alleen op de VM, nooit in Git)

```bash
sudo cp .env.example .env && sudo chmod 600 .env
sudo sed -i "s|^PG_PASS=.*|PG_PASS=$(openssl rand -base64 36 | tr -d '\n/+=')|" .env
sudo sed -i "s|^AUTHENTIK_SECRET_KEY=.*|AUTHENTIK_SECRET_KEY=$(openssl rand -base64 60 | tr -d '\n')|" .env
sudo grep -c CHANGE_ME .env                  # 0: beide secrets ingevuld, zonder ze te tonen
ls -l .env                                   # -rw------- root root
sudo git -C /opt/pixelpeak status --short    # leeg: .env wordt door .gitignore genegeerd
```

| Variabele | Inhoud |
|---|---|
| `PG_DB`, `PG_USER` | naam van de database en de gebruiker (`authentik`), uit `.env.example` |
| `PG_PASS` | willekeurig wachtwoord van PostgreSQL, gemaakt met `openssl rand` |
| `AUTHENTIK_SECRET_KEY` | willekeurige sleutel van Authentik, gemaakt met `openssl rand`; nooit meer wijzigen, anders zijn sessies en tokens ongeldig |
| `AUTHENTIK_TAG`, `JELLYFIN_TAG` | vaste versies (zie Versietabel), al ingevuld in `.env.example` |

Toon de inhoud van `.env` nooit (geen `cat .env`, niet in een screenshot, p10).

### Starten

```bash
sudo docker compose config --quiet && echo "compose OK"
sudo docker compose up -d
```

De eerste keer duurt het downloaden van de images lang (24/11/2026: Authentik ± 9 minuten, Jellyfin ± 7 minuten). Daarna doet Authentik bij de eerste start de database-migraties en blueprints: tot die klaar zijn geeft poort 9000 een `503`. Wacht tot `docker compose ps` alles als `healthy` toont.

### Controles

```bash
sudo docker compose ps                                         # 6 containers healthy
sudo ss -tlnp | grep -E ':(9000|8096|8080|8081|5432) '         # alleen 10.20.27.152, geen 5432, geen 0.0.0.0
sudo docker network inspect pixelpeak-media_db -f '{{.Internal}} {{range .Containers}}{{.Name}} {{end}}'
#   true + alleen postgresql, server, worker
sudo docker stats --no-stream                                  # ruim onder de mem_limits
```

Vanaf edge01: `for p in 9000 8096 8080 8081; do curl -s -o /dev/null -w "$p %{http_code}\n" http://10.20.27.152:$p/; done` geeft `9000 302`, `8096 302`, `8080 200`, `8081 200`. Vanaf een laptop geeft `Test-NetConnection 10.20.27.152 -Port 8096` `False` (firewall).

**Na de eerste start:** Authentik staat op `/setup`. Wie die pagina als eerste opent, kiest het wachtwoord van `akadmin`. Doe de initial setup (stap 35) voor Traefik de route `auth.pixelpeak.test` opent (stap 32).

### Jellyfin en de SSO-plugin (stap 33 en 37)

De instellingen staan in [`media01/README.md`](../../media01/README.md): de setup-wizard, *Known proxies* = `10.20.27.151` ([Jellyfin](../../media01/README.md#jellyfin)), het noodaccount `pp-breakglass`, en de SSO-plugin 4.0.0.4 met *Disable OpenID HTTPS Discovery* en de loginknop ([SSO-plugin en OIDC](../../media01/README.md#sso-plugin-en-oidc-stap-37)). Zet daarna de triggers van de geplande taak *Update Plugins* uit (Dashboard → Scheduled Tasks, issue #137), zodat de vastgezette plugin niet vanzelf bijwerkt. De provider in Authentik staat in §11.

## 9. Traefik (stap 32)

Voorwaarden: CoreDNS draait op edge01 en `/opt/pixelpeak/edge01/.env` bevat `EDGE_TS_IP` (sectie 6); de media01-stack draait (sectie 8); de initial setup van Authentik is gedaan (sectie 11), anders opent Traefik `/setup` voor iedereen. Uitleg van de config: `docs/access/reverse-proxy.md`.

### Starten (op edge01)

```bash
sudo pp-deploy <branch of main> && cd /opt/pixelpeak/edge01
sudo grep -c '^EDGE_TS_IP=' .env          # 1: niet overschrijven met .env.example, anders luistert DNS niet meer op het Tailscale-adres
sudo docker compose up -d traefik         # alleen Traefik; geen --remove-orphans (CoreDNS draait in hetzelfde project)
sudo docker compose ps                    # dns Up, traefik healthy (na ± 30 s)
```

Een wijziging in `traefik/dynamic/` (routes, middlewares) pikt Traefik zonder herstart op na `pp-deploy` (`watch: true` in `traefik.yml`; `pp-deploy` wisselt alleen de Git-branch en herstart geen containers). Getest op 06/12 met fix #123: de nieuwe volgorde werkte ± 35 s na de deploy, Traefik bleef `Up`. Let op: op het moment van de deploy logde Traefik ± 2 s lang `ERR ... middleware ... does not exist` voor alle routers (vermoedelijk las hij `dynamic/` terwijl git de bestanden na elkaar schreef), daarna was de config volledig. Controleer na een wijziging dus de route zelf (`curl.exe --resolve`, zie `PRX-01`) en de log (hieronder); werkt de route niet, doe dan `sudo docker compose restart traefik` (alle webroutes ± 30 s onderbroken). Een wijziging in `traefik/traefik.yml` vraagt altijd die herstart.

### Controles

```bash
sudo docker compose logs traefik --since 15m | grep -E 'ERR|WRN'  # geen ERR; alleen WRN maxResponseBodySize voor authentik-forward (bij elke herlaadbeurt)
# Zonder spaties rond ERR: Traefik kleurt het niveau (ANSI-codes), ' (ERR|WRN) ' vindt dan nooit iets (06/12, #123)
sudo ss -tlnp | grep ':80 '                                        # alleen 10.20.27.151:80 en <EDGE_TS>:80
dig @10.20.27.151 jellyfin.pixelpeak.test +short                   # 10.20.27.151 (DNS werkt nog)
dig @<EDGE_TS> jellyfin.pixelpeak.test +short                      # <EDGE_TS>
sudo docker compose logs traefik --since 15m --no-log-prefix | grep RouterName \
  | jq -r '[.ClientHost,.RequestHost,.RouterName,.entryPointName,.DownstreamStatus]|@tsv'
```

Vanaf een laptop: `curl.exe -sI --resolve join.pixelpeak.test:80:10.20.27.151 http://join.pixelpeak.test/` geeft `200` met `X-Content-Type-Options: nosniff`; auth en jellyfin `302`; een onbekende host `404`; `Test-NetConnection 10.20.27.151 -Port 8080` `False` (geen dashboard).

Let op: `docker compose` werkt alleen in `/opt/pixelpeak/edge01`; elders geeft het "no configuration file provided". In de accesslog heet het veld `entryPointName`, met een kleine e.

## 10. Wereldkaart (stap 34)

Statische kaart van de labowereld op game01 (p6.10). Uitleg, versie, licentie en limieten: `game01/world-map/README.md`.

### Renderen (eenmalig, handmatig)

```bash
# op game01; het archief van uNmINeD staat in de home van ocean (niet in Git, licentie)
sudo bash /opt/pixelpeak/game01/world-map/render.sh
```

Minecraft staat tijdens het kopiëren en renderen stil (tot ongeveer een minuut, de wereld wordt eerst opgeslagen) en start daarna vanzelf. Een nieuwe render is een wijziging: regel in de change-log.

### Kaartcontainer starten

```bash
cd /opt/pixelpeak/game01
sudo docker compose up -d map
```

### Controles

```bash
# vanaf edge01: 200 OK
curl -sI http://10.20.27.153:8082/ | head -1
# vanaf een ander labtoestel of de laptop: timeout (nftables F06)
curl -m5 -sI http://10.20.27.153:8082/
# op game01
sudo ss -tlnp | grep 8082                 # alleen 10.20.27.153
sudo docker stats --no-stream             # map onder 256 MiB
du -sh /srv/map && pgrep -f unmined-cli   # max. 1 GB, geen renderer actief
```

## 11. Authentik (stap 35)

Voorwaarden: de media01-stack draait en Authentik staat op `/setup` (sectie 8). Traefik op edge01 heeft de route `auth.pixelpeak.test` nog **niet** open: zo kan niemand anders in het lab of op de tailnet de setup als eerste doen. De configuratie staat in de database van Authentik (niet in Git); de uitleg per groep en user staat in `media01/authentik/README.md`.

### Initial setup via een SSH-tunnel over edge01

Poort 9000 van media01 is alleen bereikbaar vanaf edge01 (firewall). Daarom een tunnel vanaf de laptop:

```powershell
ssh -N -L 127.0.0.1:9000:10.20.27.152:9000 edge01
```

Laat dat venster open en open in de browser `http://127.0.0.1:9000/`. Authentik stuurt door naar de setup. Kies het wachtwoord van `akadmin` en zet het meteen in de wachtwoordmanager (break-glass, R11).

Let op: in 2026.8.5 geeft de URL `/if/flow/initial-setup/` rechtstreeks de fout "Request has been denied. Access the authentik setup by navigating to http://127.0.0.1:9000/". Open dus `/` en niet die URL. Zet een automatische vertaling in de browser uit (die maakt van "authentik" "authentic" en verandert labels).

### Groepen, users, TOTP

1. Directory → Groups: `pp-pending-players`, `pp-playtesters`, `pp-map-viewers`, `pp-media-users` **zonder** superuser; `pp-it-admins` **met** superuser. Vink het vakje per groep bewust aan of uit.
2. Directory → Users → Create: user type `Internal`. `t-player`, `t-media`, `t-map`, `t-it`, `s1-admin`, `s2-admin`; ⋮ → Set password; elk in de groep uit de README. `t-pending` niet aanmaken (stap 36).
3. Het tijdelijke wachtwoord van `s1-admin` persoonlijk doorgeven; S1 wijzigt het zelf via `/if/user/`.
4. TOTP voor `t-it`: log in als `t-it` → `/if/user/` → Settings → MFA Devices → Enroll → TOTP. Geen screenshot van de QR-code.
5. Vanaf nu beheer met `s2-admin` of `s1-admin`, niet met `akadmin`.

### Embedded outpost

Applications → Outposts → *authentik Embedded Outpost* → Edit → Advanced settings:

```yaml
authentik_host: http://auth.pixelpeak.test/
authentik_host_browser: http://auth.pixelpeak.test/
```

### Applications, providers en policies (stap 37 en 40)

Niet als blueprint in Git (beslissing #102); alle waarden staan in `media01/authentik/README.md`. Volgorde, met `s2-admin` of `s1-admin`:

1. Eerst de blueprints laten toepassen: System → Blueprints → `pp-enrollment` en `pp-admin-step-up` op *Successful* (de flow `pp-admin-step-up` moet bestaan vóór de admin-provider).
2. Customization → Policies → Create → *Expression Policy*: `pp-allow-media-users`, `pp-allow-it-admins` en `pp-allow-map`, met de expressie uit de README en **Execution logging** aan.
3. Applications → Providers → Create:
   - `Jellyfin`: *OAuth2/OpenID Provider*, Confidential, één Strict redirect URI, scopes `openid`, `email`, `profile`. Client ID en secret daarna alleen in de SSO-plugin van Jellyfin (`media01/README.md`), nooit in Git.
   - `Provider for PixelPeak Admin`: *Proxy Provider*, **Forward auth (single application)**, external host `http://admin.pixelpeak.test`, authorization flow `pp-admin-step-up`, token validity `hours=1`.
   - `Provider for PixelPeak Map`: idem met `http://map.pixelpeak.test`, flow `default-provider-authorization-implicit-consent`, token validity standaard.
4. Applications → Applications → Create: `Jellyfin` (`jellyfin`), `PixelPeak Admin` (`pixelpeak-admin`) en `PixelPeak Map` (`pixelpeak-map`), elk met zijn provider. Per application → *Policy / Group / User Bindings* → de policy binden, order 0; policy engine mode *any*.
5. Applications → Outposts → *authentik Embedded Outpost* → Edit → `PixelPeak Admin` en `PixelPeak Map` selecteren (Jellyfin niet: OIDC). Daarna *Refresh* tot de outpost groen is.
6. Controle: `JEL-01`, `IAM-01`, `MAP-01` en `MAP-02` uit de testmatrix.

### Controles

```bash
# vanaf edge01
curl -s -o /dev/null -w "%{http_code}\n" http://10.20.27.152:9000/outpost.goauthentik.io/ping   # 204
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" http://10.20.27.152:9000/setup          # 302 naar /: setup is dicht
```

- Directory → Groups: kolom *Superuser privileges* alleen `Yes` bij `pp-it-admins` en `authentik Admins`.
- Events → Logs: `login`, `model_created` en `password_set` voor de acties hierboven; bron-IP `10.20.27.151` (edge01).

## 12. Herstart en eindcontrole (stap 45)

Een reproduceerbare herstart (p6.2): na een reboot moet alles vanzelf terugkomen, zonder handwerk.

### Uitvoeren (Proxmox-shell)

```bash
for id in 101 102 103; do qm listsnapshot $id; done     # alleen 'current'
for id in 101 102 103; do qm reboot $id; done
sleep 150; qm list                                        # 3x running
```

### Controles (per VM, via SSH)

```bash
cd /opt/pixelpeak/$(hostname)
sudo docker compose ps                       # alles Up, healthy waar een healthcheck bestaat
sudo nft list table inet hostfw | head -2    # onze tabel staat er
sudo ss -tulpn                               # edge01: coredns en docker-proxy (Traefik) op 10.20.27.151 en 100.126.61.51
```

Minecraft: joinen en het bouwwerk bij `-231 96 -220` nakijken (de wereld staat op het volume `mc-data`).

### Resultaat (03/12/2026)

Herstart 18:14:52-18:16:09. Om 18:22 draaiden alle 10 containers (healthy waar een healthcheck bestaat), stond `hostfw` op de 3 VM's, bonden CoreDNS en Traefik aan het lab- en het Tailscale-adres van edge01, en stond het bouwwerk er nog. Geen handmatige stap nodig. Details: `PVE-01` (03/12) in de testmatrix.

### Poorttabel (eindtoestand, 03/12/2026)

Uit `listeners/<vm>-eind.txt`, vergeleken met "voor" (stap 14) en de vorige "na" (stap 19 en 31). Elke luisterende poort, met wie erbij mag:

| VM | Poort | Adres | Proces | Dienst | Wie mag erbij |
|---|---|---|---|---|---|
| alle | TCP 22 | `0.0.0.0`, `[::]` | `sshd` | beheer | alleen IT-bron-IP `10.21.2.100` (F11); verder dicht (F12) |
| alle | UDP 41641 | `0.0.0.0`, `[::]` | `tailscaled` | WireGuard van Tailscale | Tailscale-peers (versleuteld) |
| alle | TCP willekeurig | eigen Tailscale-adres | `tailscaled` | peerAPI van Tailscale | geweigerd door de input-chain |
| alle | TCP/UDP 53 | `127.0.0.53`, `127.0.0.54` | `systemd-resolved` | lokale DNS-stub | alleen loopback |
| edge01 | TCP/UDP 53 | `10.20.27.151`, `100.126.61.51` | `coredns` | DNS `pixelpeak.test` (stap 25) | lab (F01) en tailnet (F02) |
| edge01 | TCP 80 | `10.20.27.151`, `100.126.61.51` | `docker-proxy` (Traefik) | enige webingang (stap 32) | lab (F01) en tailnet (F02) |
| media01 | TCP 8080, 8081, 8096, 9000 | `10.20.27.152` | `docker-proxy` | adminapp, join, Jellyfin, Authentik | alleen edge01 (F03/F04) |
| game01 | TCP 25565 | `0.0.0.0`, `[::]` | `docker-proxy` | Minecraft | lab (F07) en `group:minecraft` via Tailscale (F08) |
| game01 | TCP 8082 | `10.20.27.153` | `docker-proxy` | wereldkaart | alleen edge01 (F05/F06) |

Niet in de tabel, want ze luisteren niet: PostgreSQL 5432 (geen hostpoort, F15), RCON 25575 (uit, F10), LLMNR 5355 (uit sinds stap 14).

## Versietabel

Elke image staat vast op een versie, nooit op `latest` (p6.2). Een nieuwe versie is een bewuste wijziging: hier aanpassen, in Compose aanpassen en hertesten.

### edge01

| Image | Tag | Waarom deze versie | Gecontroleerd op |
|---|---|---|---|
| `docker.io/library/traefik` | `v3.7.19` | recentste stabiele v3-release op het moment van stap 30 (13/11/2026); met deze versie de config lokaal getest (stap 30). Het stappenplan gaf `v3.1.7` als voorbeeld. | 17/11/2026 |
| `docker.io/coredns/coredns` | `1.11.3` | versie uit het stappenplan; heeft de plugins `bind` en `file` die we nodig hebben. | 24/11/2026 |

### game01

| Image | Tag | Waarom deze versie | Gecontroleerd op |
|---|---|---|---|
| `docker.io/itzg/minecraft-server` | `2026.11.0` | vaste release van 09/11/2026; `2026.11.1` was pas een dag oud. Tag via `MC_IMAGE_TAG` in `.env`. | 24/11/2026 |
| Minecraft Java (server) | `26.3` | laatste Java-release (15/09/2026), dezelfde versie als onze clients. Via `MC_VERSION` in `.env`. | 24/11/2026 |
| `docker.io/library/nginx` (kaart) | `1.30.6-alpine` | dezelfde stabiele versie als de join-pagina op media01: één nginx-versie om bij te houden. | 27/11/2026 |
| uNmINeD CLI (renderer, geen container) | `0.20.11-dev` | nieuwste build, ondersteunt Minecraft Java tot 26.3. Niet in Git (licentie); SHA-256 in `game01/world-map/README.md`. | 27/11/2026 |

### media01

| Image | Tag | Waarom deze versie | Gecontroleerd op |
|---|---|---|---|
| `ghcr.io/goauthentik/server` (server en worker) | `2026.8.5` | recentste stabiele release van Authentik (GitHub releases, 21/10/2026). Tag via `AUTHENTIK_TAG` in `.env`. | 17/11/2026 |
| `docker.io/library/postgres` | `16.16-alpine` | laatste patch van PostgreSQL 16: patch-updates wel, geen sprong naar een nieuwe hoofdversie (dat vraagt een migratie van de data). | 17/11/2026 |
| `jellyfin/jellyfin` | `10.11.11` | de versie volgt de SSO-plugin (charter, beslissing 5): `9p4/jellyfin-plugin-sso` v4.0.0.4 (laatste release) heeft `targetAbi 10.11.0.0`. Jellyfin 12.x bestaat al, maar de plugin ondersteunt die nog niet. 10.11.11 is de laatste patch van 10.11. Tag via `JELLYFIN_TAG` in `.env`. | 17/11/2026 |
| `docker.io/library/python` (adminapp) | `3.12.16-alpine` | laatste patch van Python 3.12; de adminapp gebruikt alleen de standaardbibliotheek. | 17/11/2026 |
| `docker.io/library/nginx` (join-pagina) | `1.30.6-alpine` | huidige *stable*-tak van nginx (de tag `stable-alpine` wijst naar dezelfde image); 1.31 is mainline. | 17/11/2026 |

### Healthchecks

| Dienst | Healthcheck | Waar |
|---|---|---|
| Authentik server en worker | `ak healthcheck` | in de image (`HEALTHCHECK` in de Dockerfile van Authentik), daarom niet in `compose.yml` |
| Minecraft (`game01`, `itzg/minecraft-server`) | `mc-health` | in de image (`HEALTHCHECK` in de Dockerfile), daarom niet in compose |
| PostgreSQL | `pg_isready` | in `compose.yml`; server en worker starten pas als de database `healthy` is (`depends_on: service_healthy`) |
| Jellyfin | `curl` naar `/health` | in `compose.yml` (de image bevat zelf ook een healthcheck en `curl`) |
| adminapp | Python `urllib` naar `/healthz` | in `compose.yml` (de Python-image heeft geen healthcheck) |
| join-pagina | `wget --spider` naar `/` | in `compose.yml` (de nginx-image heeft geen healthcheck) |
| kaart (`game01`) | `wget --spider` naar `/` | in `compose.yml`, zelfde reden |
| Traefik (`edge01`) | `traefik healthcheck --ping` | in `compose.yml`; gebruikt het entrypoint `ping` op `127.0.0.1:8082` in de container, dat niet gepubliceerd is |
| CoreDNS (`edge01`) | geen | de image heeft geen shell en geen `curl`, dus een `healthcheck` in compose kan niets uitvoeren. We controleren met `dig` (zie sectie 6); `restart: unless-stopped` start hem opnieuw als het proces stopt. |
