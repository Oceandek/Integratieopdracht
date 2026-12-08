# Architectuuroverzicht

Overzicht van de PixelPeak-omgeving: drie Debian-VM's (`edge01`, `media01`, `game01`) op één Proxmox-machine, met Tailscale, Traefik en Authentik (p5.1).
De zones en verkeersstromen (F01-F19) staan in `docs/network/zones-access-matrix.md`, de IP's in `docs/network/ip-plan.md`.

## Architectuurschema

Drie VM's op `vmbr0` in het labnetwerk `10.20.0.0/16`, elk ook een eigen Tailscale-node met een tag (p5.2, p6.4). Volle pijlen zijn toegelaten netwerkstromen, stippellijnen zijn controles door Authentik. Alles wat geen pijl heeft, is geweigerd (deny by omission, p6.3).

```mermaid
flowchart LR
  subgraph clients["Toestellen"]
    LAB["Labclient / Guest<br/>T-LAB, labnet 10.20.0.0/16"]
    IT1["T-IT1: laptop S1<br/>IT-beheerder, tailnetlid"]
    PT["T-PT: laptop S2<br/>tailnetlid + group:minecraft"]
  end

  TS{{"Tailscale-policy<br/>tailnet, deny by omission"}}

  subgraph pve["Proxmox-host 10.20.27.6, bridge vmbr0"]
    subgraph edge["edge01 10.20.27.151 / 100.126.61.51, tag:edge"]
      TR["Traefik :80<br/>entrypoints lab + tailnet"]
      DNS["CoreDNS :53"]
    end
    subgraph media["media01 10.20.27.152 / 100.99.233.108, tag:media"]
      AK["Authentik :9000<br/>server + worker"]
      PG[("PostgreSQL<br/>alleen Docker-netwerk db")]
      JF["Jellyfin :8096"]
      ADM["adminapp :8080"]
      JOIN["uitnodigingspagina :8081"]
    end
    subgraph game["game01 10.20.27.153 / 100.102.206.95, tag:game"]
      MC["Minecraft :25565<br/>whitelist + online-mode"]
      MAP["wereldkaart :8082"]
    end
  end

  LAB -->|"TCP/80 (F01)"| TR
  LAB -->|"TCP/25565 (F07)"| MC
  IT1 --> TS
  PT --> TS
  TS -->|"TCP/80 (F02)"| TR
  TS -->|"TCP+UDP/53 (F02)"| DNS
  TS -->|"TCP/25565, alleen group:minecraft (F08)"| MC
  TR -->|"8096, 9000, 8080, 8081 (F03)"| media
  TR -->|"8082 (F05)"| MAP
  JF -.->|"OIDC"| AK
  TR -.->|"forward auth: adminapp en kaart"| AK
  AK -->|"5432 (F14)"| PG
  IT1 -->|"SSH TCP/22 via het lab (F11)"| pve
```

## De vijf toegangspatronen (p3)

Elk patroon heeft een eigen keten. Netwerktoegang (Tailscale of het lab) geeft alleen de weg naar Traefik of Minecraft; Authentik beslist daarna over de webdiensten.

| Patroon | Keten | Controles | Stromen | Tests |
|---|---|---|---|---|
| Jellyfin (p3.1) | medewerker -> Tailscale (`100.126.61.51`) of lab (`10.20.27.151`) -> Traefik `jellyfin.pixelpeak.test` -> Jellyfin op `10.20.27.152:8096` -> OIDC naar Authentik `auth.pixelpeak.test` | Tailscale-policy, Traefik, Authentik-groep `pp-media-users`; 8096 niet rechtstreeks | F01, F02, F03, F04, F16 | `VPN-01`, `JEL-01`, `JEL-02`, `PRX-02` |
| Minecraft (p3.2) | playtester -> Tailscale (`group:minecraft`) -> `game01` `100.102.206.95:25565`; lokaal rechtstreeks `10.20.27.153:25565` | Tailscale-policy (enige gebruikersregel), whitelist, `online-mode`; geen Traefik, geen Authentik | F07, F08, F09, F10 | `VPN-02`, `VPN-03`, `MC-01`, `MC-02`, `DNS-01` |
| Adminapp (p3.3) | IT-beheerder -> Tailscale -> Traefik `admin.pixelpeak.test` -> forward auth (Authentik-outpost) -> adminapp `10.20.27.152:8080` | groep `pp-it-admins` + TOTP; identity-headers alleen van Traefik | F02, F03, F04, F16 | `IAM-01`, `IAM-02` |
| Uitnodigingspagina (p3.4) | kandidaat -> lab (`10.20.27.151`) of Tailscale -> Traefik `join.pixelpeak.test` -> statische pagina `10.20.27.152:8081` | geen login; backendpoort alleen vanaf `edge01` | F01, F02, F03, F04 | `WEB-01`, `WEB-02` |
| Wereldkaart (p3.5) | kaartgebruiker -> Tailscale -> Traefik `map.pixelpeak.test` -> forward auth -> kaart `10.20.27.153:8082` | groep `pp-map-viewers`; backendpoort alleen vanaf `edge01`; draait op `game01`, niet op `edge01` | F02, F05, F06, F16 | `MAP-01`, `MAP-02`, `MAP-03` |

Per patroon de positieve en negatieve tests en wat er bij uitval gebeurt: [Samenhang van de vijf toegangspatronen](../testing/acceptance-tests.md#samenhang-van-de-vijf-toegangspatronen-eindtoestand) in de testmatrix.

## Trust boundaries

Een trust boundary is een grens waar verkeer gecontroleerd wordt voor het verder mag. Elke grens beslist over iets anders. Geen enkele grens geeft op zichzelf toegang tot de hele omgeving (p1.1, p2).

| Grens | Waar | Wat wordt gecontroleerd | Wat het NIET beslist | Stromen |
|---|---|---|---|---|
| Netwerktoegang | Tailscale-policy | welk tailnetlid welke node en poort bereikt: elk lid alleen DNS en Traefik op `edge01`, alleen `group:minecraft` TCP/25565 op `game01` (p6.4) | of iemand een webdienst mag gebruiken | F02, F08, F09, F13 |
| Webtoegang | `edge01` (Traefik) | het enige normale toegangspunt voor webdiensten, lokaal en via Tailscale; host-based routing naar de juiste backend (p5.2, p6.5) | wie de gebruiker is | F01, F03, F05 |
| Identiteit | Authentik op `media01` | wie de gebruiker is (login, TOTP) en of zijn groep de dienst mag gebruiken: OIDC voor Jellyfin, forward auth voor de kaart en de adminapp (p6.6, p6.8-p6.10) | Minecraft en SSH | F16, F18 |
| Backends | nftables op `media01` en `game01` | de webbackends aanvaarden alleen verkeer vanaf `edge01`; PostgreSQL is alleen bereikbaar voor Authentik (p5.3, p6.3) | | F03-F06, F14, F15, F17 |
| Beheer | sshd + nftables op elke VM | SSH alleen vanaf IT-toestellen, met een sleutel en een account in de beheerdersgroep; los van Authentik (p6.1, p6.4) | | F11, F12 |
| Applicatie | Minecraft (whitelist, `online-mode`) | tweede controle voor Minecraft, na de Tailscale-policy (p3.2, p6.11) | | F07, F08, F10 |

**Belangrijkste regels:**

- Een verbinding met de tailnet is geen login: Traefik is bereikbaar, maar Authentik beslist over de applicatie.
- Een login is geen autorisatie: zonder de juiste Authentik-groep wordt de gebruiker geweigerd (F16).
- `edge01` is de grens voor webverkeer, maar niet de gateway of NAT-router van `media01` en `game01` (p5.2).
- De backends vertrouwen alleen `edge01`. De adminapp en de kaart vertrouwen identity-headers alleen als ze via Traefik en de Authentik-outpost komen; een zelf meegestuurde header omzeilt de controle niet (p6.9, p6.10, `IAM-02`, `MAP-03`).
- Minecraft gaat niet via Traefik of Authentik: de Tailscale-policy en de whitelist zijn daar de grenzen (p3.2).
