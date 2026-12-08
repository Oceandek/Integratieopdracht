# Listener-inventaris

Luisterpoorten per VM vóór en na de installatie van de diensten (p6.1 punt 8). Opgenomen met `sudo ss -tulpnH` en ongewijzigd opgeslagen als `<vm>-voor.txt` en later `<vm>-na.txt`.

## Voor (20/11/2026, stap 14)

Na de baseline (stap 11), Docker (stap 13) en Tailscale (stap 23), maar vóór er een container draait. Op de drie VM's luistert hetzelfde:

| Poort | Adres | Proces | Waarom | Nodig? |
|---|---|---|---|---|
| TCP 22 | `0.0.0.0`, `[::]` | `sshd` | beheer via SSH, alleen met sleutel en groep `sshadmins` (stap 11) | ja |
| UDP 41641 | `0.0.0.0`, `[::]` | `tailscaled` | WireGuard-verkeer van Tailscale (directe verbindingen) | ja |
| TCP (willekeurig) | alleen het eigen Tailscale-adres (`100.x`, `fd7a:...`) | `tailscaled` | peerAPI van Tailscale, alleen bereikbaar via de tailnet | ja (onderdeel van Tailscale) |
| TCP/UDP 53 | `127.0.0.53`, `127.0.0.54` | `systemd-resolved` | lokale DNS-stub van de VM, alleen op loopback | ja (alleen lokaal) |
| TCP/UDP 5355 | `0.0.0.0`, `[::]` | `systemd-resolved` | LLMNR (namen opzoeken op het lokale netwerk zonder DNS-server) | **nee**, uitgezet (zie hieronder) |

Docker zelf opent geen poort zolang er geen container met `ports:` draait.

**LLMNR (5355):** stond standaard aan in `systemd-resolved` van het Debian-cloudimage en luisterde op alle interfaces. We gebruiken het niet (DNS via `10.20.0.1`), dus het is software die niet nodig is (p6.1 punt 6). Op 20/11/2026 uitgezet met `/etc/systemd/resolved.conf.d/90-pixelpeak.conf` (`LLMNR=no`, `MulticastDNS=no`); daarna gaf `ss -tulpnH | grep -c :5355` op elke VM `0`. Stap 6 van `scripts/vm-baseline.sh` doet dit nu ook, zodat een nieuwe VM meteen goed staat. De bestanden `*-voor.txt` tonen de toestand vóór die wijziging.

## Na: media01 (24/11/2026, stap 31)

`media01-na.txt`, opgenomen met `sudo ss -tulpnH` nadat de stack van stap 31 draaide (alle zes containers `healthy`). Ten opzichte van "voor" zijn er alleen vier poorten bijgekomen, allemaal van Docker en allemaal op het labadres:

| Poort | Adres | Proces | Waarom | Nodig? |
|---|---|---|---|---|
| TCP 9000 | `10.20.27.152` | `docker-proxy` | Authentik (server), alleen voor Traefik op edge01 (F03/F04) | ja |
| TCP 8096 | `10.20.27.152` | `docker-proxy` | Jellyfin, alleen voor Traefik op edge01 | ja |
| TCP 8080 | `10.20.27.152` | `docker-proxy` | adminapp, alleen voor Traefik op edge01 | ja |
| TCP 8081 | `10.20.27.152` | `docker-proxy` | join-pagina (nginx), alleen voor Traefik op edge01 | ja |

- Geen enkele nieuwe poort op `0.0.0.0`, `[::]` of het Tailscale-adres: Compose publiceert alleen op `10.20.27.152` (stap 15).
- PostgreSQL (5432) heeft geen hostpoort: het staat alleen op het interne Docker-netwerk `db`.
- LLMNR (5355) is weg sinds stap 14.
- Dat alleen edge01 deze poorten bereikt, regelt de firewall (stap 18-19). Gecontroleerd vanaf edge01 (9000 → 302, 8096 → 302, 8080 → 200, 8081 → 200) en vanaf de laptop van S2 (`Test-NetConnection` op de vier poorten: `False`).

## Na de firewall: edge01 en game01 (24/11/2026, stap 19)

`edge01-na-firewall.txt` en `game01-na-firewall.txt`, opgenomen met `sudo ss -tulpnH` na de firewall (stap 18) en de tests van stap 19. Op game01 draaide Minecraft toen nog niet (stap 27). Voor media01 zie `media01-na.txt` hierboven (stap 31).

| VM | Verschil met "voor" | Waarom |
|---|---|---|
| edge01 | erbij: TCP/UDP 53 op `10.20.27.151` en op `100.126.61.51` (`coredns`) | CoreDNS van stap 25, met `network_mode: host` op precies die twee adressen; niet op `0.0.0.0` |
| edge01, game01 | weg: TCP/UDP 5355 (LLMNR) | uitgezet in stap 14 |

Een luisterende poort is nog niet bereikbaar: de firewall beslist wie erbij mag. Op edge01 laat de input-chain poort 53 alleen toe op `eth0` (F01) en `tailscale0` (F02), en SSH alleen vanaf `10.21.2.100` (F11). De peerAPI van Tailscale (willekeurige TCP-poort op het Tailscale-adres) luistert wel, maar wordt door de input-chain geweigerd; Tailscale werkt zonder.

## Eind (03/12/2026, stap 45)

`edge01-eind.txt`, `media01-eind.txt` en `game01-eind.txt`, opgenomen met `sudo ss -tulpnH` op de volledige omgeving, 7 minuten na een herstart van de 3 VM's (`PVE-01`, 03/12). Apart van de vorige bestanden: `media01-na.txt` blijft het bewijs van stap 31.

| VM | Verschil met de vorige meting | Waarom |
|---|---|---|
| edge01 | erbij t.o.v. `edge01-na-firewall.txt`: TCP 80 op `10.20.27.151` en `100.126.61.51` (`docker-proxy`) | Traefik (stap 32), alleen op de twee adressen van edge01, niet op `0.0.0.0` |
| media01 | geen t.o.v. `media01-na.txt` (stap 31) | sindsdien geen nieuwe gepubliceerde poort; Authentik, Jellyfin, adminapp en join blijven op `10.20.27.152` |
| game01 | erbij t.o.v. `game01-na-firewall.txt`: TCP 25565 op `0.0.0.0` en `[::]`, TCP 8082 op `10.20.27.153` (`docker-proxy`) | Minecraft (stap 27) moet via het lab én via de tailnet bereikbaar zijn, dus op alle adressen; de kaart (stap 34) alleen op het labadres |

Elke poort staat met de firewallregel in de poorttabel van de runbook (sectie 12). Niet in de lijst: PostgreSQL 5432 (geen hostpoort, F15), RCON 25575 (uit, F10) en LLMNR 5355 (uit sinds stap 14).
