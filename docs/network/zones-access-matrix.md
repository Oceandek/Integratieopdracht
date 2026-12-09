# Zones en toegangsregelmatrix

De opdracht vraagt minstens zeven logische zones en een matrix met minstens twaalf verkeersstromen (p6.3). Elke stroom heeft een bron, doel, protocol/poort, actie, reden, enforcement point en test-ID.
Alles wat niet expliciet toegelaten is, wordt geweigerd: **deny by omission** (p6.3).

## Zones

| Zone | Leden | Waar afgedwongen |
|---|---|---|
| Staff | gewone medewerkers: tailnetleden en labclients met de Authentik-groep `pp-media-users` | Authentik (login + groep) |
| IT | beheerderswerkstations: de laptops van S1 (`T-IT1`) en S2 (`T-PT`), bron-IP's in het IP-plan (stap 17); Authentik-groep `pp-it-admins` | nftables (SSH alleen vanaf IT-IP's), sshd (`AllowGroups sshadmins`), Authentik |
| Media services | containers op `media01` (`10.20.27.152`): Jellyfin, Authentik, adminapp, uitnodigingspagina | nftables op media01, gescheiden Docker-netwerken |
| Game | Minecraft en de kaartbackend op `game01` (`10.20.27.153`) | nftables op game01, Tailscale-policy, Minecraft-whitelist |
| Management | SSH op de drie VM's, de beheerinterface van Authentik, de Proxmox-GUI | nftables, sshd, Authentik (superuser), docent (Proxmox) |
| Guest | niet-vertrouwde toestellen: een labclient zonder rol (`T-LAB`), een toestel buiten het lab (`T-OUT`) | deny by omission |
| DMZ/edge | Traefik en de interne DNS op `edge01` (`10.20.27.151`): het enige normale toegangspunt voor webdiensten | Traefik, daarna Authentik |

## Verkeersstromen

| # | Bron | Doel | Proto/poort | Actie | Reden | Enforcement point | Test |
|---|---|---|---|---|---|---|---|
| F01 | labnet `10.20.0.0/16` | edge01 `10.20.27.151` | TCP/80, TCP+UDP/53 | allow | publieke uitnodigingspagina en lokale webtoegang; beschermde diensten vragen daarna een login. DNS voor `pixelpeak.test` (lab-view van CoreDNS) | Traefik, daarna Authentik; nftables op edge01 (poort 53 alleen op `eth0` en `tailscale0`) | `WEB-01`, `PRX-01`, `DNS-01`, `SEC-01` |
| F02 | elk tailnetlid | edge01 (Tailscale-IP) | TCP/80, TCP+UDP/53 | allow | webtoegang van buitenaf en Split DNS; netwerktoegang geeft nog geen applicatierechten | Tailscale-policy | `VPN-01`, `DNS-01` |
| F03 | edge01 | media01 | TCP/8096, 9000, 8080, 8081 | allow | Traefik moet de webbackends bereiken | nftables op media01 | `PRX-01`, `WEB-02` |
| F04 | alles behalve edge01 | media01 | TCP/8096, 9000, 8080, 8081 | deny | backends nooit rechtstreeks voor eindgebruikers (Jellyfin niet via 8096) | nftables op media01 (prerouting) | `PRX-02`, `PRX-03`, `WEB-02` |
| F05 | edge01 | game01 | TCP/8082 | allow | Traefik moet de kaartbackend bereiken | nftables op game01 | `MAP-01` |
| F06 | alles behalve edge01 | game01 | TCP/8082 | deny | de kaartbackend aanvaardt alleen verkeer vanaf edge01 (p6.3, p6.10) | nftables op game01 (prerouting) | `MAP-03` |
| F07 | labnet | game01 `10.20.27.153` | TCP/25565 | allow | lokale spelers verbinden rechtstreeks met Minecraft | Docker-publicatie + whitelist + online-mode | `MC-01` |
| F08 | Tailscale-groep `group:minecraft` | game01 (Tailscale-IP) | TCP/25565 | allow | externe playtesters, alleen met de Minecraft-groep (de enige gebruikersregel in Tailscale, p6.4) | Tailscale-policy + whitelist | `VPN-02`, `MC-01` |
| F09 | tailnetlid zonder Minecraft-groep | game01 (Tailscale-IP) | TCP/25565 | deny | media-only gebruikers krijgen geen Minecraft | Tailscale-policy (deny by omission) | `VPN-03`, `MC-02` |
| F10 | iedereen | game01 | TCP/25575 | deny | RCON is uitgeschakeld en de poort blijft dicht (p6.3) | Minecraft-config (`enable-rcon=false`) + nftables | `MC-02` |
| F11 | IT-toestellen (bron-IP's uit stap 17) | edge01, media01, game01 | TCP/22 | allow | beheer met een SSH-sleutel, alleen voor de IT-rol (p6.1) | nftables + sshd (`AllowGroups sshadmins`) | `MGT-01` |
| F12 | Guest, Staff, playtester | edge01, media01, game01 | TCP/22 | deny | geen beheertoegang voor gewone gebruikers (p6.1, p6.3) | nftables (lab); via het gedeelde NetBird-IP `10.21.2.100` komt TCP/22 wel door (R07) en weigert sshd (alleen sleutel, `AllowGroups sshadmins`); Tailscale-policy (tailnet) | `SEC-02`, `VPN-04` |
| F13 | elk tailnetlid | media01, game01 (Tailscale-IP) | alles behalve TCP/25565 op game01 | deny | lid zijn van de tailnet geeft geen toegang tot alle nodes of poorten (p6.3) | Tailscale-policy (deny by omission) | `VPN-04`, `MC-02` |
| F14 | Authentik server en worker (media01) | PostgreSQL (media01) | TCP/5432 op het Docker-netwerk `db` | allow | Authentik is de enige gebruiker van de database (p5.3, p6.3) | Docker-netwerk `db` met `internal: true`, alleen Authentik en PostgreSQL zijn lid | `PRX-03` |
| F15 | iedereen (lab, tailnet, andere containers) | PostgreSQL | TCP/5432 | deny | de databasepoort wordt niet op de VM gepubliceerd (p5.3) | geen `ports:` voor PostgreSQL in `media01/compose.yml` | `PRX-03` |
| F16 | aangemelde gebruiker zonder de juiste Authentik-groep | Jellyfin, wereldkaart, adminapp (via edge01) | HTTP (TCP/80 via Traefik) | deny | aanmelden (authenticatie) geeft nog geen toegang (autorisatie): Jellyfin alleen `pp-media-users`, kaart alleen `pp-map-viewers`, admin alleen `pp-it-admins` + TOTP (p6.6, p6.9, p6.10) | Authentik (groepsbindingen op de applicaties en de forward-auth-outpost) | `JEL-02`, `MAP-02`, `IAM-05` |
| F17 | Guest: labclient zonder rol (`T-LAB`) | media01, game01 (labadres) | alles behalve TCP/25565 op game01, ICMP en UDP/41641 (bewuste uitzonderingen in de input-chain: diagnose en het directe Tailscale-pad, [ADR 0003](../architecture/decisions/0003-nftables-prerouting.md)) | deny | Guest bereikt geen interne zone; alleen de publieke route via edge01 (F01) en lokaal Minecraft (F07) zijn open (p6.3) | nftables op media01 en game01 (input policy drop + prerouting voor Docker-poorten) | `SEC-01` |
| F18 | Staff of playtester (lab of tailnet) | Authentik-beheer (`/if/admin/`), SSH op de VM's, Proxmox-GUI | HTTP (TCP/80 via Traefik), TCP/22, TCP/8006 | deny | Staff en playtesters krijgen geen beheer (p6.1, p6.3) | Authentik (beheerrechten alleen `pp-it-admins`), nftables + sshd (SSH), Proxmox-login van de docent; Proxmox is niet via de tailnet bereikbaar (geen subnetroutes) | `SEC-02`; Proxmox via de tailnet: geen subnetroute (controle 07/12, [tailscale-policy.md](../access/tailscale-policy.md)); in het lab alleen de login van de docent (R08) |
| F19 | IT (`pp-it-admins`, met TOTP), lab of tailnet | adminapp (`admin.`) en Authentik-beheer (`/if/admin/`) via edge01 | HTTP (TCP/80 via Traefik) | allow | IT beheert gebruikers, uitnodigingen en goedkeuringen in de browser (p6.1, p6.9) | Authentik: forward auth met step-up (TOTP) voor de adminapp, beheerrechten alleen voor `pp-it-admins` | `IAM-01`, `IAM-06` |

## Controle tegen de minimale policy (p6.3)

| Regel uit p6.3 | Stroom |
|---|---|
| Guest bereikt geen interne of managementzone | F04, F06, F12, F17 |
| Staff bereikt geen managementinterfaces | F12, F18 |
| De DMZ/edge bereikt alleen de noodzakelijke backendpoorten | F03, F05 |
| Alleen Traefik op edge01 bereikt de webbackends | F03, F04, F05, F06 |
| De kaartbackend aanvaardt alleen verkeer vanaf edge01 | F05, F06 |
| Alleen Authentik bereikt PostgreSQL | F14, F15 |
| Jellyfin niet rechtstreeks via 8096 | F04 |
| Minecraft rechtstreeks op het labadres en via Tailscale | F07, F08 |
| RCON uit, poort 25575 dicht | F10 |
| Tailnetlidmaatschap geeft geen toegang tot alle nodes of poorten | F09, F13 |
| Ontbrekende toegang = deny by omission | F09, F13 en de standaardregel |

## Managementpolicy

Mijlpaal week 4 (p6.1, p6.3). Beheer is alleen voor de IT-rol: Ocean (S1) en Nicolas (S2).

| Wat | Afspraak | Afgedwongen door |
|---|---|---|
| Wie beheert de VM's | alleen de accounts `ocean` en `nicolas`, elk met een eigen account en een eigen sleutel, nooit gedeeld; allebei in de groep `sshadmins`, `sudo` vraagt het wachtwoord | sshd (`AllowGroups sshadmins`), stap 11 |
| Hoe | SSH met een ed25519-sleutel, alleen vanaf het IT-bron-IP `10.21.2.100` (NetBird, stap 17); geen wachtwoorden, geen root, `MaxAuthTries 3` | nftables (F11, F12), sshd, `MGT-01`, `SEC-02` |
| Wijzigingen | configuratie alleen via Git: branch, PR met review van de ander, merge, dan `sudo pp-deploy main` op de VM; elke wijziging in de change-log | ruleset `main-bescherming`, `docs/operations/change-log.md` |
| Containers | `sudo docker`, niemand zit in de groep `docker` | ADR 0002 |
| Tailscale | Ocean is Owner, Nicolas is Admin (reserve); alleen admins mogen tags geven | Tailscale-console, ADR 0004 |
| Authentik-beheer | alleen de groep `pp-it-admins`, met de persoonlijke accounts `s1-admin` en `s2-admin`, elk met TOTP op een eigen authenticator (seed nergens bewaard); `akadmin` alleen als break-glass | Authentik: een ingesteld TOTP-toestel maakt de code verplicht bij het inloggen (stap 35, 29/11) |
| Proxmox | de host en de GUI (8006) worden beheerd door de docent; wij gebruiken alleen onze VM's en hun console | Proxmox-login van de docent (F18), risico in het risicoregister |
| Break-glass | geraakt SSH niet meer binnen (bv. een fout in de firewall): console van de VM in de Proxmox-GUI, inloggen met het lokale wachtwoord, `sudo nft delete table inet hostfw`. Bij het activeren van de firewall gebruiken we een timer die de tabel na 3 minuten zelf verwijdert (ADR 0003) | Proxmox-console |

**Wat niet:** geen Tailscale SSH en geen SSH via de tailnet (ADR 0004), geen SSH met een wachtwoord of als root, geen gedeelde accounts of sleutels, geen beheer vanaf een Guest- of Staff-toestel (via het gedeelde NetBird-IP bereikt zo'n toestel poort 22 wel, maar sshd weigert: R07, `VPN-04`).

## Loggingafspraken

Mijlpaal week 4 (p6.1, p6.5). Logs blijven op de VM's; er gaat niets naar een externe dienst.

| Wat | Waar | Hoe lang |
|---|---|---|
| SSH-logins, `sudo`, systeemdiensten | journald: `journalctl -u ssh`, `journalctl _COMM=sudo` | persistent in `/var/log/journal`, standaard tot 10% van de schijf |
| Geweigerde pakketten van de firewall | kernellog met prefix `hostfw-in-drop:` (max. 10 per minuut): `journalctl -k \| grep hostfw-in-drop`; de tellers met `sudo nft list table inet hostfw` | zoals journald; de tellers tot een herstart |
| Containers | `sudo docker compose logs <service>` in `/opt/pixelpeak/<vm>` | log-driver `local`, 3 bestanden van 10 MB per container (stap 13) |
| Traefik-accesslog | JSON naar stdout, dus via `docker compose logs traefik` op edge01; zonder request-pad en zonder headers | zoals de containers |
| DNS-vragen | CoreDNS (`log`-plugin): `docker compose logs dns` op edge01 | zoals de containers |
| Authentik | Admin-interface, **Events** (logins, mislukte logins, wijzigingen) | 365 dagen: *Event retention* `days=365` (standaard, gecontroleerd op 29/11 onder System > Settings); geldt per event vanaf het moment dat het geschreven wordt |
| Tailscale | admin console, **Logs** (wijzigingen aan policy en nodes) | 90 dagen, niet aan te passen (configuration audit logs, Tailscale-docs); langer bewaren kan alleen via export, dat doen we niet |

**Wat niet in een log, in Git, in een screenshot of in het dossier mag (p10):** wachtwoorden, tokens en API-keys, cookies, TOTP-seeds, uitnodigings- en loginlinks, en Jellyfin-paden met een `api_key`. Daarom staat het pad uit in de accesslog (ADR 0006). Uitvoer die we als bewijs gebruiken, maken we eerst schoon.
