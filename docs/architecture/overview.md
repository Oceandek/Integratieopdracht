# Architectuuroverzicht

Overzicht van de PixelPeak-omgeving: drie Debian-VM's (`edge01`, `media01`, `game01`) op één Proxmox-machine, met Tailscale, Traefik en Authentik (p5.1).
Het architectuurschema volgt in stap 4. De zones en verkeersstromen staan in `docs/network/zones-access-matrix.md`.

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
