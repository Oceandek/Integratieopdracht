# Incidentrapport: Jellyfin-login via Authentik werkt niet

Eén incident over meerdere lagen (p6.12). Geen tokens, codes, client ID's of secrets in dit rapport (p10); de logs zijn ingekort tot de regels die ertoe doen.

| | |
|---|---|
| Datum | 29/11/2026, ± 22.25 tot 22.33 (de Jellyfin-log toont UTC: 21:25 tot 21:33) |
| Gemeld en onderzocht door | Ocean (S1), tijdens stap 37 |
| Dienst | Jellyfin met SSO via Authentik (OIDC) |
| Issue / PR | issue #88, PR #90; fix in commit `51607ad` |
| Lagen | browser, Traefik (edge01), SSO-plugin in Jellyfin (media01), Authentik (media01) |

## 1. Symptoom en impact

Na het instellen van de SSO-plugin in Jellyfin lukte de login met Authentik niet. Er waren twee symptomen na elkaar:

1. `http://jellyfin.pixelpeak.test/sso/OID/start/authentik` gaf meteen **"Error processing request."**: de browser ging niet eens naar Authentik.
2. Na de eerste oplossing ging de browser wel naar Authentik, de login als `t-media` lukte, maar daarna bleef Jellyfin **hangen op "Logging in..."**. Herladen gaf geen login.

Impact: geen enkele gebruiker kon via SSO in Jellyfin. Er waren nog geen echte gebruikers (labo), alleen de testuser `t-media`. De lokale Jellyfin-accounts (`pp-breakglass`, `s1-admin`) bleven werken, en de andere diensten (join, Authentik, Minecraft) waren niet geraakt.

## 2. Verwachte werking

De keten voor Jellyfin (p6.12):

```text
DNS -> edgeadres (lab of Tailscale) -> Traefik -> OIDC -> Authentik -> Jellyfin
```

1. De gebruiker klikt in Jellyfin op de SSO-knop; de plugin haalt het discovery document van Authentik op en stuurt de browser naar Authentik.
2. De gebruiker logt in bij Authentik. De policy `pp-allow-media-users` laat `t-media` toe (groep `pp-media-users`).
3. Authentik stuurt de browser terug naar `http://jellyfin.pixelpeak.test/sso/OID/redirect/authentik` met een eenmalige code.
4. De plugin wisselt die code server-to-server in bij Authentik, maakt of zoekt de Jellyfin-gebruiker en logt de browser in.

## 3. Hypothesen in logische volgorde

We volgden de keten van voor naar achter, telkens met de goedkoopste controle eerst. DNS, het edgeadres en de Traefik-route hebben we niet apart getest: de Jellyfin-pagina en de SSO-knop laadden via `jellyfin.pixelpeak.test`, dus die schakels werkten al. We zochten daarom eerst in de stappen van de login zelf (OIDC, Authentik, plugin). Dat Traefik toch meespeelde, via een security header en niet via de route, zagen we pas in de browser (H5).

| # | Hypothese | Controle | Resultaat |
|---|---|---|---|
| H1 | DNS of de route naar Authentik werkt niet vanuit de Jellyfin-container | discovery document opvragen **vanuit** de container | verworpen: JSON met de juiste `issuer` |
| H2 | Fout in de provider of de redirect URI in Authentik (verkeerde client, URI niet exact) | Jellyfin-log bij het klikken op de SSO-knop | verworpen voor symptoom 1: de fout zat vóór de redirect, in de plugin zelf |
| H3 | De plugin weigert discovery over HTTP | zelfde log: `HTTPS required` | **bevestigd** (symptoom 1) |
| H4 | Na de login: de code wordt niet aanvaard (verkeerde redirect URI of secret) | Jellyfin-log na de login | verworpen: de eerste inwisseling lukte (`Is request linking: False`); de `invalid_grant`-regels kwamen pas door het herladen |
| H5 | De plugin werkt, maar de browser blokkeert de laatste stap | console van de browser (F12) | **bevestigd** (symptoom 2): `X-Frame-Options: deny` |

## 4. Gebruikte commando's, logs en events

Op media01, in `/opt/pixelpeak/media01`:

```bash
# H1: bereikt de container Authentik? (zelfde naam en route als de plugin)
sudo docker compose exec jellyfin curl -s -m5 \
  http://auth.pixelpeak.test/application/o/jellyfin/.well-known/openid-configuration | head -c 200
# -> {"issuer":"http://auth.pixelpeak.test/application/o/jellyfin/", ...}

# H2-H4: de log van Jellyfin, gefilterd op de SSO-regels
sudo docker compose logs jellyfin --since 5m
```

Symptoom 1 (ingekort):

```text
[21:25:50] [ERR] Duende.IdentityModel.OidcClient.OidcClient: Error loading discovery document:
           Error connecting to http://auth.pixelpeak.test/application/o/jellyfin/.well-known/openid-configuration. HTTPS required.
[21:25:50] [ERR] Jellyfin.Api.Middleware.ExceptionMiddleware: Error processing request. URL GET /sso/OID/start/authentik.
```

Symptoom 2 (ingekort):

```text
[21:27:59] [INF] Duende.IdentityModel.OidcClient.OidcClient: Processing response.
[21:28:02] [INF] Jellyfin.Plugin.SSO_Auth.Api.SSOController: Is request linking: False
[21:28:16] [ERR] Duende.IdentityModel.OidcClient.OidcClient: Error redeeming code: invalid_grant / The provided authorization grant ... is invalid, expired, revoked ...
[21:28:21] [ERR] ... Error redeeming code: invalid_grant ...
```

Console van de browser (F12) op de pagina "Logging in...":

```text
Refused to display 'http://jellyfin.pixelpeak.test/' in a frame because it set 'X-Frame-Options' to 'deny'.
```

## 5. Root cause

Twee oorzaken, na elkaar:

1. **SSO-plugin (Jellyfin):** de OIDC-bibliotheek in de plugin (Duende OidcClient) haalt het discovery document standaard alleen over **HTTPS** op. Wij draaien zonder TLS (ADR 0007), dus de plugin stopte nog voor de redirect.
2. **Traefik (edge01), de echte oorzaak van "Logging in...":** de middleware `security-headers` zet op alle routes `X-Frame-Options: DENY` (`frameDeny: true`). Na de login laadt de SSO-plugin een Jellyfin-pagina **in een iframe** van dezelfde site om de login in de webclient te bewaren. Door `DENY` weigert de browser dat iframe, ook al komt het van dezelfde site. De code was op de server al ingewisseld (`Is request linking: False`), maar de webclient kreeg de login nooit binnen. Elke herlaadpoging stuurde dezelfde, al gebruikte code opnieuw in: een code werkt maar één keer, vandaar de `invalid_grant`.

Een fout in Authentik, de policy of de redirect URI was het dus niet: Authentik stuurde de browser na de login terug met een code, en de plugin kon die de eerste keer inwisselen.

## 6. Oplossing

1. In de plugin **"Disable OpenID HTTPS Discovery (Insecure)"** aangezet. Bewuste afwijking: zonder TLS kan het niet anders; de risico's van HTTP staan in ADR 0007 en R10, en `media01/README.md` vermeldt de afwijking.
2. In `edge01/traefik/dynamic/middlewares.yml` een aparte middleware **`security-headers-jellyfin`**: dezelfde headers, maar `customFrameOptionsValue: "SAMEORIGIN"` in plaats van `frameDeny: true`. Alleen de Jellyfin-router gebruikt ze; alle andere routes houden `DENY`. Gedeployed met `sudo pp-deploy s1/stap-37-jellyfin-via-oidc` op edge01, en na de merge van PR #90 met `sudo pp-deploy main`.

`SAMEORIGIN` en niet de header weglaten: andere sites mogen Jellyfin nog altijd niet in een frame laden (bescherming tegen clickjacking blijft).

## 7. Postchecks

| Controle | Resultaat |
|---|---|
| Login als `t-media` via de SSO-knop, zonder herladen | ingelogd in Jellyfin (29/11, ± 22.33) |
| `curl -s -o /dev/null -D - -H "Host: jellyfin.pixelpeak.test" http://10.20.27.151/` | `X-Frame-Options: SAMEORIGIN` |
| zelfde voor `Host: join.pixelpeak.test` | `X-Frame-Options: DENY` (andere routes ongewijzigd) |
| `sudo docker compose ps` op edge01 na `pp-deploy main` (30/11) | traefik `healthy`, dns `Up` |
| Login vanaf een ander toestel (schoollaptop, 30/11), via Tailscale: hosts-regel uit, `Resolve-DnsName jellyfin.pixelpeak.test` geeft `100.126.61.51`, dus entrypoint `tailnet` | lukt via SSO |

De negatieve test (een gebruiker buiten `pp-media-users` wordt geweigerd) is uitgevoerd in stap 38: `JEL-02` PASS (01/12, `policy_execution` met `false`), zie punt 9.

## 8. Preventieve maatregel

- Elke security header is nu een bewuste keuze **per route**: in `docs/access/reverse-proxy.md` staat welke route welke middleware gebruikt en waarom Jellyfin `SAMEORIGIN` krijgt.
- Bij een SSO-probleem eerst de **console van de browser** (F12) bekijken, niet alleen de serverlogs: een geblokkeerd frame zie je alleen daar.
- Een OIDC-code is **eenmalig**: bij "Logging in..." niet herladen, maar opnieuw beginnen vanaf de SSO-knop. Herladen geeft `invalid_grant` en vertroebelt de log.
- De keten van p6.12 van voor naar achter volgen en per laag één controle doen (zoals in punt 3).

## 9. Preventieve opvolging

| Wat | Wie | Wanneer | Status (06/12/2026) |
|---|---|---|---|
| Negatieve test `JEL-02` (gebruiker buiten `pp-media-users` geweigerd, `policy_execution` met `false`) | Ocean en Nicolas | stap 38 | **gedaan**: `JEL-02` PASS (01/12, #105), opnieuw gezien in `VPN-04` (05/12, `pp-allow-media-users` *Doorgeven: false*) |
| Bij de forward-auth-routes (admin, map) nakijken dat `DENY` daar geen login breekt | Ocean | stap 41 en 42 | **gedaan**: de login via `admin.` en `map.` werkt (`IAM-01`, `MAP-01`, 02/12) |
| Bij de eindtests `X-Frame-Options` per route opnieuw controleren | Ocean | stap 45 | **gedaan**: gemeten in stap 46 (05/12 14:21, `curl.exe -sI --resolve` op beide entrypoints): `join` en `auth` `DENY`, `jellyfin` `SAMEORIGIN`; `admin` en `map` gaven zonder login een `302` zonder deze header, want de forward auth antwoordde vóór de middleware `security-headers`. Opgelost met fix #123 (PR #124, 06/12): `security-headers` staat nu vóór `authentik-forward`, en de `302` van `admin` en `map` heeft `X-Frame-Options: DENY` op beide entrypoints (`PRX-01` 06/12). De header op de pagina na de login is niet apart gemeten |
| R10 aanvullen: ook de client secret en de code gaan onversleuteld van media01 via edge01 naar Authentik, en de discovery loopt over HTTP | Nicolas | stap 49 | **gedaan** in stap 46 (05/12): R10 in `docs/testing/risk-register.md` |
| TLS met een interne CA als uitbreiding: dan kan de HTTPS-discovery terug aan | team | buiten de minimumscope (p13), als restrisico R10 | **niet gedaan** (bewuste keuze, ADR 0007); blijft restrisico R10 |
