# Resourcebudget

## Beschikbaar op de Proxmox-machine (gemeten in stap 5)

| Resource | Beschikbaar | Grens uit de opdracht (p4.1) |
|---|---:|---:|
| CPU | 5 cores | 5 |
| RAM | 14 GiB (= 15 GB), geen swap | 15 GB |
| Opslag `local-zfs` | 67,1 GiB vrij (pool 72 GiB) | 75 GB, waarvan minstens 15 GB vrij blijft |

## Budget per VM

| VM | vCPU | RAM | Disk | Ballooning | Gemeten (week 2) | Gemeten (week 11) |
|---|---:|---:|---:|---|---|---|
| edge01 | 1 | 1,5 GiB | 8 GiB | uit | 1 vCPU, 1536 MB, balloon 0, 8 GiB (1,8 GiB in gebruik) | 2,24 GiB disk in gebruik; Traefik 134 MiB / 256 MiB, CoreDNS 55 MiB / 128 MiB |
| media01 | 2 | 5,5 GiB | 24 GiB | uit | 2 vCPU, 5632 MB, balloon 0, 24 GiB (2,1 GiB in gebruik) | 7,12 GiB disk; 6 containers samen 1,42 GiB, waarvan Jellyfin 401 MiB / 2 GiB tijdens het afspelen en Authentik-server 515 MiB / 1,17 GiB |
| game01 | 2 | 3,5 GiB | 12 GiB | uit | 2 vCPU, 3584 MB, balloon 0, 12 GiB (1,9 GiB in gebruik) | 3,55 GiB disk (wereld 136 MB); Minecraft 1,64 GiB / 2,5 GiB tijdens een sessie, kaart 10 MiB / 256 MiB |
| template 9000 | - | - (staat altijd uit) | ± 3 GiB | - | | |
| **Totaal** | **5** | **10,5 GiB** | **± 47 GiB** | | **5 vCPU, 10,5 GiB; `local-zfs` 6,6 GiB gebruikt, 60,4 GiB vrij** (20/11/2026, `PVE-01`) | **`local-zfs` 13,8 GiB gebruikt, 53,2 GiB vrij; host 9,4 GiB RAM gebruikt, 5,2 GiB beschikbaar, swap 0** (03/12/2026, `PVE-01`) |

## Wat er overblijft voor de host

| RAM | GiB |
|---|---:|
| Totaal | 14,0 |
| 3 VM's | − 10,5 |
| ZFS-cache (ARC, maximaal) | − 1,3 |
| **Over voor Proxmox zelf** | **± 2,2** |

| Opslag | GiB |
|---|---:|
| Vrij op `local-zfs` | 67,1 |
| VM-disks + template | − 47 |
| **Vrij in het slechtste geval** (alle disks vol) | **± 20** (= 21,5 GB) |
| Gemeten vrij op 20/11/2026 | 60,4 |
| Gemeten vrij op 03/12/2026 (eindtests) | 53,2 |

## Keuzes en reden

- **Geen ballooning en geen geheugenovercommit** (p4.1). De host heeft geen swap: te veel geheugen toewijzen laat dan geen swap toe, maar laat processen of VM's crashen.
- **ZFS-cache meegerekend.** ZFS gebruikt tot 1,3 GiB RAM van de host als cache. Daarom wijzen we niet meer dan 10,5 GiB aan VM's toe.
- **Disks onder of op de maxima uit p5.1** (10 / 28 / 12 GB; we lezen de GB uit de opdracht als de G van Proxmox, dus GiB): edge01 en media01 kleiner, game01 op het maximum. We rekenden met het slechtste geval: elke disk helemaal vol. Met de maxima en de template bleef er dan maar ± 14,1 GiB (15,1 GB) vrij: net de grens van 15 GB, en een tijdelijke snapshot kan daar nog van afsnoepen. Met 8 / 24 / 12 GiB blijft er ook in het slechtste geval ± 20 GiB vrij. Dat is ruim genoeg voor de diensten: edge01 draait alleen CoreDNS en Traefik, en media01 heeft maximaal 1 GB testmedia (p6.8). p5.1 noemt een *maximale* disk, dus kleiner mag.
- **Correctie na de meting (stap 14, `PVE-01`).** In stap 6 namen we aan dat ZFS de volledige diskgrootte meteen reserveert. Dat klopt niet: `local-zfs` staat al op `sparse` (thin provisioning, ingesteld door de docent; `refreservation none` op elke disk). Een disk neemt dus alleen de ruimte die echt gebruikt wordt (samen 6,6 GiB). We houden toch de kleinere disks en rekenen verder met het slechtste geval, zodat er ook bij volle disks minstens 15 GB vrij blijft. We wijzigen niets aan de storage-instellingen van de host (p4.1).
- **Meting bij de eindtests (stap 45, `PVE-01`).** Alles draait en wordt gebruikt (video en Minecraft tegelijk), en elke container blijft onder zijn limiet. De host had vóór een herstart van de VM's 12 GiB RAM in gebruik (2,4 GiB beschikbaar), erna 9,4 GiB: een herstarte VM heeft zijn geheugen nog niet aangeraakt, en zonder ballooning geeft een VM het nooit terug. Het gebruik groeit dus weer naar de 10,5 GiB van de VM's plus de ZFS-cache, zoals hierboven berekend; swap was er nooit nodig. De disks samen gingen van 6,6 GiB (20/11) naar 13,8 GiB, vooral media01 (images, Authentik, testfilm); er blijft 53,2 GiB vrij, ruim boven 15 GB.

## Monitoring

p4.1 vraagt om CPU, RAM en opslag te monitoren tijdens de tests van Jellyfin en Minecraft. We monitoren op drie niveaus, met wat Proxmox en Docker zelf bieden. Een aparte monitoringstack (bv. Prometheus en Grafana) zou RAM kosten die het budget hierboven niet heeft; een stack met waarschuwingen staat bij de verbeteringen voor productie (procesdossier, reflectie).

| Niveau | Wat | Hoe | Drempel |
|---|---|---|---|
| Proxmox-host | RAM, swap, opslag | `free -h`, `pvesm status`, `zfs get used` | minstens 1 GiB RAM beschikbaar; swap 0; minstens 15 GB vrij op `local-zfs` (p4.1) |
| VM | CPU, RAM en disk, ook over tijd | Proxmox: VM → *Summary* (grafieken voor CPU, geheugen, netwerk en disk-IO); in de VM `uptime`, `free -h`, `df -h /` | load average (15 min, `uptime`) onder het aantal vCPU's van de VM (edge01 1, media01 en game01 2), en de CPU-grafiek niet blijvend op 100 %; `/` onder 80 % |
| Container | CPU en RAM tegenover de eigen limiet | `docker stats --no-stream` | onder 90 % van `mem_limit` |

| Moment | Belasting | Host en VM's | Containers (hoogste waarden) | Bewijs |
|---|---|---|---|---|
| 03/12/2026 ± 18:28 (stap 45) | een video in Jellyfin (`t-media`) en een Minecraft-sessie tegelijk | host 9,4 GiB gebruikt, 5,2 GiB beschikbaar, swap 0; `local-zfs` 53,2 GiB vrij; `/` op edge01 29 %, game01 30 % | Authentik-server 34,7 % CPU en 515 MiB / 1,17 GiB; PostgreSQL 22,0 % CPU; Minecraft 13,9 % CPU en 1,64 / 2,5 GiB (65 %); Jellyfin 401 MiB / 2 GiB | `PVE-01` (03/12), [uitvoer](../testing/acceptance-tests.md#eindtests-s1-03122026-stap-45-ocean-vpn-02-sec-02-en-mgt-01-ook-nicolas) |
| 04/12/2026 21:15 (stap 51) | geen (rust) | load 0,00-0,38; RAM beschikbaar: edge01 1,1 GiB, media01 3,4 GiB, game01 1,3 GiB; `/` 29-30 % | Minecraft 1,70 / 2,5 GiB (68 %); adminapp 47 / 64 MiB (74 %); Authentik-server 769 MiB / 1,17 GiB (64 %); Traefik 139 / 256 MiB (54 %) | [uitvoer](../testing/acceptance-tests.md#aanvullende-metingen-s1-04122026-stap-51-ocean) |
| 27/11-04/12/2026 (stap 51) | de hele week, met de eindtests van 03/12 | Proxmox-grafieken per VM (*Summary*, periode *Week*, maximum): CPU-pieken edge01 ± 10 % van 1 vCPU, media01 ± 29 % en game01 ± 15 % van 2 vCPU; de herstart op 03/12 is zichtbaar als dip in het geheugen. Proxmox telt de page cache van de VM mee (game01 86 %); in de VM zelf bleef 1,3 GiB beschikbaar (`free -h`) | zie de rijen hierboven | [edge01](../testing/evidence/PVE-01-monitoring-edge01.png), [media01](../testing/evidence/PVE-01-monitoring-media01.png), [game01](../testing/evidence/PVE-01-monitoring-game01.png) |

Geen enkele drempel werd geraakt: de host hield altijd ruim 1 GiB RAM beschikbaar zonder swap (laagste meting 2,4 GiB, vlak voor de herstarttest op 03/12), er bleef ruim meer dan 15 GB vrij, en geen container kwam boven 75 % van zijn limiet. De adminapp zit in rust het dichtst bij zijn (kleine) limiet van 64 MiB; dat is de eerste limiet die we zouden verhogen als hij groeit.

## Limieten op containers

| Container | CPU | RAM | Reden |
|---|---:|---:|---|
| CoreDNS (edge01) | 0,25 | 128 MB | klein en voorspelbaar |
| Traefik (edge01) | 0,5 | 256 MB | één proxy voor alle webdiensten |
| PostgreSQL (media01) | - | 512 MB | alleen Authentik |
| Authentik-server (media01) | - | 1,2 GB | p6.2 |
| Authentik-worker (media01) | - | 1 GB | p6.2 |
| Jellyfin (media01) | 1,5 | 2 GB | p6.2 |
| adminapp (media01) | - | 64 MB | klein Python-script (`app.py`) |
| uitnodigingspagina (media01) | - | 64 MB | statische pagina (nginx) |
| Minecraft (game01) | 1,5 | 2,5 GB (heap ≤ 2 GB) | p6.11 |
| wereldkaart, web (game01) | 0,25 | 256 MB | p6.10 |
| kaartrenderer (game01, eenmalig; geen container maar een `systemd-run`-scope in `render.sh`) | 1 | 1 GB | p6.10 |

De waarden komen uit `mem_limit` en `cpus` in de drie `compose.yml`-bestanden. Een `-` betekent: geen CPU-limiet.

## Snapshots

Maximaal één tijdelijke snapshot per VM, alleen vlak voor een risicovolle wijziging, en meteen verwijderd na de test (p4.1).
