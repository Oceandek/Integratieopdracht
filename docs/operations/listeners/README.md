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
