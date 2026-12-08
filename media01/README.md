# media01

Diensten op media01 (`10.20.27.152`): PostgreSQL, Authentik (server en worker), Jellyfin, adminapp en join-pagina. Alles staat in `compose.yml`; de keuzes staan in het procesdossier (stap 15 en 31).

## Testmedia

Jellyfin krijgt één kleine testfilm die we legaal mogen gebruiken (p6.8).

| Gegeven | Waarde |
|---|---|
| Titel | Brementown Musicians (1935), Ub Iwerks, ComiColor |
| Bron | Internet Archive, item `pdcartooncollection` ("PD Cartoon Collection"), bestand `Brementown Musicians UB Iwerks ComiColor.mp4` |
| Licentie | Public Domain Mark 1.0 (publiek domein) |
| Formaat en duur | MPEG-4, ongeveer 8 minuten |
| Grootte | 69 553 394 bytes (67 MiB), ruim onder de grens van 1 GB |
| sha256 | `1f2b214ad77b304330fd9d139b81dda9f8e60893a996935db7f0a8d42cca6c5e` |
| Pad op media01 | `/srv/media/films/Brementown Musicians (1935)/Brementown Musicians (1935).mp4` |

Controle (24/11/2026, op media01): `sudo sha256sum /srv/media/films/*/*.mp4` geeft dezelfde sha256 als de download op de laptop (17/11), en `du -sh /srv/media` geeft `67M`. Het Internet Archive vermeldt ook md5 en sha1; die kwamen op 17/11 overeen met de download.

De film staat **niet** in Git (`*.mp4` staat in `.gitignore`): alleen de bron en de controlewaarde.

### Read-only mount

Jellyfin ziet de map als `/media`, alleen-lezen (`/srv/media:/media:ro` in `compose.yml`). Jellyfin kan de film dus afspelen maar niet wijzigen of verwijderen, ook niet als iemand de Jellyfin-container zou overnemen. Metadata en cache bewaart Jellyfin in zijn eigen volumes, niet naast de film.

## Jellyfin

Ingesteld op 29/11/2026 (stap 33) via `http://jellyfin.pixelpeak.test`, dus al via Traefik.

| Instelling | Waarde | Waarom |
|---|---|---|
| Versie | `jellyfin/jellyfin:10.11.11` | vaste tag uit `.env` (`JELLYFIN_TAG`); 10.11 omdat de SSO-plugin nog niet met 12 werkt (issue #39) |
| Bibliotheek | *Films*, map `/media/films` | de testfilm hierboven, read-only gemount |
| Known proxies | `10.20.27.151` (edge01) | Jellyfin vertrouwt `X-Forwarded-For` alleen van Traefik en ziet zo het echte client-IP (p6.8) |
| LAN-netwerken | leeg (standaard: alle RFC1918-adressen) | tailnetadressen (`100.x`) zijn geen RFC1918, dus voor Jellyfin "extern" |
| Externe verbindingen toestaan | aan | anders weigert Jellyfin tailnetgebruikers |
| UPnP / automatische port mapping | bestaat niet meer in deze versie | niets in te stellen; edge01 is het enige toegangspunt |
| Hardwareversnelling | Geen | zou een GPU in de VM en extra configuratie vragen; niet nodig, want de testfilm (H264/AAC in mp4) speelt met Direct play, transcoding wordt niet beoordeeld |

### Noodaccount `pp-breakglass`

Lokaal Jellyfin-beheeraccount uit de setup-wizard, voor als Authentik (OIDC, stap 37) niet werkt. Het wachtwoord staat in de wachtwoordmanager van S2, nergens anders (niet in Git, een notitie of een screenshot). Elk gebruik komt in het change-log.

### Controle

- Dashboard → Activiteit: vóór de known proxy zag Jellyfin `10.20.27.151` (edge01) als IP van `pp-breakglass`, erna `100.118.113.78` (laptop van S2 via de tailnet).
- Afspeelinfo tijdens het afspelen: *Direct afspelen*; in de browser een `socket`-request met status `101` (websocket via Traefik).
- `sudo docker stats --no-stream pixelpeak-media-jellyfin-1` tijdens het afspelen: 321 MiB van 2 GiB.

Bewijs: `PRX-01` (deel 2) in `docs/testing/acceptance-tests.md`.

## SSO-plugin en OIDC (stap 37)

Gebruikers loggen in via Authentik (OpenID Connect) met de knop *Aanmelden met PixelPeak SSO*; de Authentik-kant staat in `media01/authentik/README.md`. Client ID en client secret staan alleen in Authentik en in de plugin, niet in Git (p10).

| Instelling | Waarde | Waarom |
|---|---|---|
| Plugin | *SSO Authentication* (`9p4/jellyfin-plugin-sso`) **4.0.0.4** | laatste release, `targetAbi 10.11`; vastgezet (charter, beslissing 5) |
| Automatisch bijwerken | uit: de geplande taak *Update Plugins* heeft geen triggers (sinds 08/12, issue #137) | de plugin staat in zijn `meta.json` op `"autoUpdate": true` (de interface toont daar geen schakelaar). Met de standaardtriggers (*bij opstarten*, *elke 24 uur*) installeert Jellyfin een nieuwe release dan zelf, en is de versie niet meer vast. Bijwerken gebeurt dus alleen met de hand, na een test; start de taak niet met de hand (R19) |
| Repository | `https://raw.githubusercontent.com/9p4/jellyfin-plugin-sso/manifest-release/manifest.json` (naam `SSO`) | officiële manifest van de plugin |
| Name of OID Provider | `authentik` | bepaalt de paden `/sso/OID/start/authentik` en `/sso/OID/redirect/authentik` (moet gelijk zijn aan de redirect URI in Authentik) |
| OID Endpoint | `http://auth.pixelpeak.test/application/o/jellyfin/` | de issuer van de provider; de container bereikt die naam via edge01 |
| Enabled, Enable Authorization by Plugin | aan | de plugin beslist wie binnen mag |
| Roles / Role Claim | `pp-media-users` / `groups` | alleen wie in die groep zit krijgt een Jellyfin-account (tweede controle na de policy in Authentik) |
| Enable All Folders | aan | er is maar één bibliotheek |
| Scheme Override | `http` | geen TLS in het minimum (ADR 0007): de plugin bouwt de redirect URI anders met `https` |
| Disable OpenID HTTPS Discovery (Insecure) | aan | zonder deze optie weigert de OIDC-bibliotheek een discovery-document via HTTP (`HTTPS required`); zie hieronder |
| Login disclaimer (Branding) | formulier met de knop naar `/sso/OID/start/authentik` | de knop op het loginscherm |

**Afwijking: discovery over HTTP.** Zonder TLS kan iemand op het lab-LAN het discovery-document in theorie vervalsen. Het verkeer van de container naar Authentik loopt via edge01 over het lab; via Tailscale is het verkeer van de gebruikers versleuteld. Zelfde restrisico als R10 (geen TLS); TLS met een interne CA is de uitbreiding (p13).

**Traefik: `X-Frame-Options: SAMEORIGIN` voor Jellyfin.** De pagina *Logging in...* van de plugin laadt Jellyfin in een iframe om de login te bewaren. Met `DENY` (de standaard van `security-headers`) blokkeerde de browser dat en bleef de login hangen. Alleen de Jellyfin-route krijgt daarom `security-headers-jellyfin` (`docs/access/reverse-proxy.md`).

### Accounts

- Wie via SSO inlogt, krijgt bij de eerste login automatisch een Jellyfin-account met de Authentik-username (bv. `t-media`). Geen apart wachtwoord in Jellyfin.
- `pp-breakglass`: lokaal noodaccount (zie hierboven), voor als Authentik niet werkt.
- `s1-admin`: persoonlijk lokaal beheeraccount van S1 (aangemaakt door S2 op 29/11/2026), om de plugin te installeren en in te stellen, zodat S1 het wachtwoord van `pp-breakglass` niet nodig heeft.
