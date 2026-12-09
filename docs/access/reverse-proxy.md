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
| `admin.pixelpeak.test` + `map.pixelpeak.test`, pad `/outpost.goauthentik.io/` | `protected-outpost` (prioriteit 100) | `http://10.20.27.152:9000` (embedded outpost, media01; het pad `/outpost.goauthentik.io/` komt uit het request, Traefik voegt niets toe) | geen | geen: dit pad **is** de login (start, callback) |
| `admin.pixelpeak.test` | `admin` | `http://10.20.27.152:8080` (adminapp, media01) | `strip-identity-headers`, `security-headers`, `authentik-forward` | forward auth via Authentik (stap 41) |
| `map.pixelpeak.test` | `map` | `http://10.20.27.153:8082` (wereldkaart, game01) | `strip-identity-headers`, `security-headers`, `authentik-forward` | forward auth via Authentik (stap 41) |

Een onbekende host krijgt een `404` van Traefik zelf. De backendpoorten op media01 zijn alleen bereikbaar vanaf edge01 (nftables, F03/F04); een eindgebruiker komt er dus alleen langs Traefik (p6.5).

## Middlewares

| Middleware | Wat | Waar |
|---|---|---|
| `security-headers` | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-XSS-Protection` | op alle routes behalve Jellyfin (eigen variant hieronder) en `protected-outpost`: die route heeft bewust geen middlewares, want ze is het loginpad van de outpost (zie hieronder) (p6.5) |
| `security-headers-jellyfin` | dezelfde headers, maar `X-Frame-Options: SAMEORIGIN` | alleen Jellyfin (stap 37): de SSO-plugin laadt Jellyfin in een iframe van dezelfde site om de login te bewaren; met `DENY` bleef de login hangen op *Logging in...*. Andere sites mogen Jellyfin nog altijd niet inbedden (clickjacking) |
| `strip-identity-headers` | verwijdert `X-Authentik-*`-headers die een client zelf meestuurt | admin en map |
| `authentik-forward` | forward auth naar de embedded outpost (`10.20.27.152:9000`); geeft alleen username, groups, name, meta-app en meta-provider door, niet email en uid (p6.9) | admin en map |

## Forward auth: outpostroute en volgorde (stap 41)

**Outpostroute met prioriteit 100, zonder forward auth.** Bij een eerste bezoek aan admin of map stuurt `authentik-forward` de browser naar de login van Authentik (`auth.pixelpeak.test/application/o/authorize/`), met als `redirect_uri` het pad `/outpost.goauthentik.io/callback` op **dezelfde** host (bv. `http://admin.pixelpeak.test/outpost.goauthentik.io/callback`). Na de login komt de browser daar terug, en de outpost zet dan zijn cookie voor die host. Dat pad moet naar de outpost gaan, niet naar de adminapp of de kaart, en het mag zelf geen forward auth hebben: anders vraagt de login om een login, een redirectlus. Traefik kiest bij twee passende routers de hoogste prioriteit; standaard is dat de lengte van de regel. De outpostregel is ook langer, maar met een expliciete `priority: 100` hangt het niet af van hoe lang de regels toevallig zijn.

**Volgorde van de middlewares: `strip-identity-headers` -> `security-headers` -> `authentik-forward`** (sinds fix [#123](https://github.com/Oceandek/Integratieopdracht/issues/123), 06/12/2026; daarvoor stond `security-headers` als laatste).

1. `strip-identity-headers` eerst: een client kan zelf `X-Authentik-Username: t-it` meesturen. Die header moet weg **voor** forward auth.
2. `security-headers` daarna, **voor** forward auth: zonder geldige sessie antwoordt `authentik-forward` zelf met een `302` naar de login, en de middlewares die na hem komen, worden dan niet meer uitgevoerd. Stond `security-headers` als laatste (zoals tot 06/12), dan kreeg die `302` geen security headers (#123). Op deze plek zet hij de headers op elk antwoord: de `302` van de forward auth en de pagina van de backend (`nosniff`, `X-Frame-Options: DENY`, referrer). `DENY` breekt de login hier niet: forward auth werkt met redirects naar `auth.pixelpeak.test`, niet met een iframe zoals de Jellyfin-plugin (zie incidentrapport).
3. `authentik-forward` als laatste: na een geldige login zet de outpost de echte `X-authentik-*`-headers op het verzoek. Stond de strip ná forward auth, dan verwijderde hij ook de echte headers en zag de backend geen gebruiker.

Getest na de fix: `PRX-01`, `IAM-02` en `MAP-03` (06/12): de `302` naar de login heeft `X-Frame-Options: DENY`, een vervalste header geeft nog altijd geen toegang. De volledige login testte S1 in stap 42.

Controle na de deploy (edge01): `curl -s -o /dev/null -w "%{http_code}\n" -H "Host: admin.pixelpeak.test" http://10.20.27.151/outpost.goauthentik.io/ping` geeft `204`, en `curl -sI -H "Host: admin.pixelpeak.test" http://10.20.27.151/` geeft `302` naar `http://auth.pixelpeak.test/application/o/authorize/` met `redirect_uri` `http://admin.pixelpeak.test/outpost.goauthentik.io/callback` (zelfde voor map). De `client_id` en `state` in die URL horen niet in Git (p10).

## Logging

- Accesslog in JSON naar stdout: `sudo docker compose logs traefik` in `/opt/pixelpeak/edge01`.
- Bewaard: bron-IP (`ClientHost`), host (`RequestHost`), router, entrypoint, status, duur.
- **Niet** bewaard: het request-pad (dus ook geen query met tokens) en alle requestheaders (geen cookies, geen `Authorization`). Zie ADR 0006. Gecontroleerd op 27/11/2026 met een nep-token en een nep-cookie: 0 keer in de log (`PRX-01`).
- Een foute route onderzoeken:

```bash
cd /opt/pixelpeak/edge01
sudo docker compose logs traefik --since 15m --no-log-prefix | grep RouterName \
  | jq -r '[.ClientHost,.RequestHost,.RouterName,.entryPointName,.DownstreamStatus]|@tsv'
sudo docker compose logs traefik --since 15m | grep -E 'ERR|WRN'   # geen spaties rond ERR: het niveau is gekleurd (ANSI)
```

  Geen regel voor een verzoek: de host matcht geen router (404) of het verzoek kwam niet bij Traefik (DNS, firewall, Tailscale). `502`: de backend op media01 antwoordt niet. Het veld heet `entryPointName` (kleine e), niet `EntryPointName`.

## Dashboard

`api.dashboard: false`. Er is geen dashboard en dus ook geen onbeveiligd dashboard (p6.5). Controle: `Test-NetConnection 10.20.27.151 -Port 8080` geeft `False`, en ook de ping-poort 8082 is van buiten niet bereikbaar.

## Publieke buitenzijde

"Publiek" betekent in deze opdracht niet het internet (p6.5, p14). Onze afspraak (charter, beslissing 7):

- **Publieke buitenzijde = elke client in het labnet `10.20.0.0/16`** zonder Tailscale en zonder login. Die bereikt alleen `10.20.27.151:80` (Traefik) en `:53` (DNS) op edge01 (F01) en lokaal Minecraft (F07), geen backendpoort (F17).
- **Testclient: `T-LAB`**, de shell van de Proxmox-host (`10.20.27.6`). Dat is een benadering van een gast: de host is een vertrouwde machine, maar staat wel in het labnet zonder Tailscale.
- Alleen `join.pixelpeak.test` is zonder login bruikbaar. Auth en Jellyfin zijn bereikbaar, maar tonen pas inhoud na een login via Authentik.
- Niets wordt op het internet gepubliceerd: geen portforwarding, geen publieke DNS, geen Tailscale Funnel.
