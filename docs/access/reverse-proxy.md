# Reverse proxy: Traefik op edge01

Traefik op `edge01` is het enige normale toegangspunt voor de webdiensten (p6.5). Configuratie in `edge01/traefik/`, container in `edge01/compose.yml`. Versie: zie Versietabel in de runbook.

## Static en dynamic config

| Deel | Bestand | Wat erin staat | Wijzigen |
|---|---|---|---|
| static | `edge01/traefik/traefik.yml` | entrypoints, file provider, ping, dashboard uit, logging | herstart van de container nodig |
| dynamic | `edge01/traefik/dynamic/routers.yml` | routers (hostnames) en services (backends) | zonder herstart: de file provider leest de map opnieuw (`watch: true`) |
| dynamic | `edge01/traefik/dynamic/middlewares.yml` | security headers, strip van identity-headers, forward auth | idem |

Beide mappen zijn read-only in de container gemount, de container zelf is `read_only` met `no-new-privileges`. Geen `docker.sock` en geen Docker-provider: de backends draaien op andere VM's, dus Docker-labels op edge01 kunnen ze niet beschrijven (keuze uit stap 30, zie procesdossier).

## Entrypoints

| Entrypoint | In de container | Gepubliceerd op | Voor wie |
|---|---|---|---|
| `lab` | `:80` | `10.20.27.151:80` | labclients (F01) |
| `tailnet` | `:8081` | `100.126.61.51:80` (Tailscale-adres van edge01, uit `EDGE_TS_IP` in `.env`) | tailnetleden (R-TS-01, F02) |
| `ping` | `127.0.0.1:8082` | niet gepubliceerd | alleen de healthcheck (`traefik healthcheck --ping`) |

Elke router luistert op `lab` en `tailnet`: lokaal en via Tailscale zijn de webroutes dezelfde (p6.5). In de accesslog toont `entryPointName` langs welke kant een verzoek binnenkwam. Op beide entrypoints staat `aliasHeadersStrategy: delete`, zodat een client geen `X_Authentik_Username` (met underscores) kan meesturen die een backend als `X-Authentik-Username` leest (stap 30, `IAM-02`).

## Routes

| Hostname | Router | Backend | Middlewares | Login |
|---|---|---|---|---|
| `join.pixelpeak.test` | `join` | `http://10.20.27.152:8081` (nginx, media01) | `security-headers` | geen, bewust publiek (p6.7) |
| `auth.pixelpeak.test` | `authentik` | `http://10.20.27.152:9000` (Authentik, media01) | `security-headers` | flows van Authentik zelf |
| `jellyfin.pixelpeak.test` | `jellyfin` | `http://10.20.27.152:8096` (Jellyfin, media01) | `security-headers-jellyfin` | OIDC via Authentik (stap 37) |
| `admin.pixelpeak.test` | - | adminapp op media01 | forward auth | **volgt in stap 41** |
| `map.pixelpeak.test` | - | kaart op game01 | forward auth | **volgt in stap 41** |

Een onbekende host krijgt een `404` van Traefik zelf. De backendpoorten op media01 zijn alleen bereikbaar vanaf edge01 (nftables, F03/F04); een eindgebruiker komt er dus alleen langs Traefik (p6.5).

## Middlewares

| Middleware | Wat | Waar |
|---|---|---|
| `security-headers` | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-XSS-Protection` | op alle routes behalve Jellyfin (p6.5) |
| `security-headers-jellyfin` | dezelfde headers, maar `X-Frame-Options: SAMEORIGIN` | alleen Jellyfin (stap 37): de SSO-plugin laadt Jellyfin in een iframe van dezelfde site om de login te bewaren; met `DENY` bleef de login hangen op *Logging in...*. Andere sites mogen Jellyfin nog altijd niet inbedden (clickjacking) |
| `strip-identity-headers` | verwijdert `X-Authentik-*`-headers die een client zelf meestuurt | komt op admin en map (stap 41) |
| `authentik-forward` | forward auth naar de embedded outpost (`10.20.27.152:9000`); geeft alleen username, groups, name, meta-app en meta-provider door, niet email en uid (p6.9) | komt op admin en map (stap 41) |

## Logging

- Accesslog in JSON naar stdout: `sudo docker compose logs traefik` in `/opt/pixelpeak/edge01`.
- Bewaard: bron-IP (`ClientHost`), host (`RequestHost`), router, entrypoint, status, duur.
- **Niet** bewaard: het request-pad (dus ook geen query met tokens) en alle requestheaders (geen cookies, geen `Authorization`). Zie ADR 0006. Gecontroleerd op 27/11/2026 met een nep-token en een nep-cookie: 0 keer in de log (`PRX-01`).
- Een foute route onderzoeken:

```bash
cd /opt/pixelpeak/edge01
sudo docker compose logs traefik --since 15m --no-log-prefix | grep RouterName \
  | jq -r '[.ClientHost,.RequestHost,.RouterName,.entryPointName,.DownstreamStatus]|@tsv'
sudo docker compose logs traefik | grep -E ' (ERR|WRN) '
```

  Geen regel voor een verzoek: de host matcht geen router (404) of het verzoek kwam niet bij Traefik (DNS, firewall, Tailscale). `502`: de backend op media01 antwoordt niet. Het veld heet `entryPointName` (kleine e), niet `EntryPointName`.

## Dashboard

`api.dashboard: false`. Er is geen dashboard en dus ook geen onbeveiligd dashboard (p6.5). Controle: `Test-NetConnection 10.20.27.151 -Port 8080` geeft `False`, en ook de ping-poort 8082 is van buiten niet bereikbaar.

## Publieke buitenzijde

"Publiek" betekent in deze opdracht niet het internet (p6.5, p14). Onze afspraak (charter, beslissing 7):

- **Publieke buitenzijde = elke client in het labnet `10.20.0.0/16`** zonder Tailscale en zonder login. Die bereikt alleen `10.20.27.151:80` (Traefik, F01) en lokaal Minecraft (F07), geen backendpoort (F17).
- **Testclient: `T-LAB`**, de shell van de Proxmox-host (`10.20.27.6`). Dat is een benadering van een gast: de host is een vertrouwde machine, maar staat wel in het labnet zonder Tailscale.
- Alleen `join.pixelpeak.test` is zonder login bruikbaar. Auth en Jellyfin zijn bereikbaar, maar tonen pas inhoud na een login via Authentik.
- Niets wordt op het internet gepubliceerd: geen portforwarding, geen publieke DNS, geen Tailscale Funnel.
