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
| F01 | labnet `10.20.0.0/16` | edge01 `10.20.27.151` | TCP/80 | allow | publieke uitnodigingspagina en lokale webtoegang; beschermde diensten vragen daarna een login | Traefik, daarna Authentik | `WEB-01`, `PRX-01` |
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
| F12 | Guest, Staff, playtester | edge01, media01, game01 | TCP/22 | deny | geen beheertoegang voor gewone gebruikers (p6.1, p6.3) | nftables (lab), Tailscale-policy (tailnet) | `SEC-02`, `VPN-04` |
| F13 | elk tailnetlid | media01, game01 (Tailscale-IP) | alles behalve TCP/25565 op game01 | deny | lid zijn van de tailnet geeft geen toegang tot alle nodes of poorten (p6.3) | Tailscale-policy (deny by omission) | `VPN-04`, `MC-02` |
| F14 | Authentik server en worker (media01) | PostgreSQL (media01) | TCP/5432 op het Docker-netwerk `db` | allow | Authentik is de enige gebruiker van de database (p5.3, p6.3) | Docker-netwerk `db` met `internal: true`, alleen Authentik en PostgreSQL zijn lid | `PRX-03` |
| F15 | iedereen (lab, tailnet, andere containers) | PostgreSQL | TCP/5432 | deny | de databasepoort wordt niet op de VM gepubliceerd (p5.3) | geen `ports:` voor PostgreSQL in `media01/compose.yml` | `PRX-03` |
| F16 | aangemelde gebruiker zonder de juiste Authentik-groep | Jellyfin, wereldkaart, adminapp (via edge01) | HTTP (TCP/80 via Traefik) | deny | aanmelden (authenticatie) geeft nog geen toegang (autorisatie): Jellyfin alleen `pp-media-users`, kaart alleen `pp-map-viewers`, admin alleen `pp-it-admins` + TOTP (p6.6, p6.9, p6.10) | Authentik (groepsbindingen op de applicaties en de forward-auth-outpost) | `JEL-02`, `MAP-02`, `IAM-05` |
| F17 | Guest: labclient zonder rol (`T-LAB`) | media01, game01 (labadres) | alles behalve TCP/25565 op game01 | deny | Guest bereikt geen interne zone; alleen de publieke route via edge01 (F01) en lokaal Minecraft (F07) zijn open (p6.3) | nftables op media01 en game01 (input policy drop + prerouting voor Docker-poorten) | `SEC-01` |
| F18 | Staff of playtester (lab of tailnet) | Authentik-beheer (`/if/admin/`), SSH op de VM's, Proxmox-GUI | HTTP (TCP/80 via Traefik), TCP/22, TCP/8006 | deny | Staff en playtesters krijgen geen beheer (p6.1, p6.3) | Authentik (beheerrechten alleen `pp-it-admins`), nftables + sshd (SSH), Proxmox-login van de docent; Proxmox is niet via de tailnet bereikbaar (geen subnetroutes) | `SEC-02` |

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
