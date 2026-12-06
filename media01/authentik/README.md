# Authentik op media01

Authentik is de centrale identity provider voor de webdiensten (p6.6). Deze pagina beschrijft de basisconfiguratie uit stap 35. Geen wachtwoorden, tokens of uitnodigingslinks in dit bestand (p10).

## Versie en bereikbaarheid

- Image `ghcr.io/goauthentik/server:2026.8.5` (server en worker), vastgezet via `AUTHENTIK_TAG` in `.env` (zie Versietabel in de runbook).
- Luistert alleen op `10.20.27.152:9000`; de firewall laat alleen edge01 toe (F03/F04). Gebruikers komen via Traefik op `http://auth.pixelpeak.test/`.
- `AUTHENTIK_LISTEN__TRUSTED_PROXY_CIDRS=10.20.27.151/32` in `compose.yml`: alleen edge01 (Traefik) mag `X-Forwarded-*` zetten. De Events tonen daardoor het bron-IP `10.20.27.151` bij verkeer via edge01.

## Groepen

| Groep | Superuser | Voor wie | Waarom |
|---|---|---|---|
| `pp-pending-players` | nee | nieuwe kandidaten na registratie met een uitnodiging (stap 36) | mag niets tot IT de aanvraag goedkeurt (p6.6 punt 4) |
| `pp-playtesters` | nee | goedgekeurde Minecraft-playtesters | geeft op zich geen Jellyfin- of kaarttoegang; Minecraft zelf loopt via Tailscale en de whitelist, niet via Authentik |
| `pp-map-viewers` | nee | wie de wereldkaart mag zien | binding op de kaartapplicatie (stap 40) |
| `pp-media-users` | nee | Jellyfin-gebruikers | binding op de Jellyfin-applicatie (stap 37) |
| `pp-it-admins` | **ja** | IT-beheerders | alleen IT beheert Authentik (uitnodigingen, groepen, applicaties) |

Superuser staat alleen aan bij `pp-it-admins` (en bij de ingebouwde groep `authentik Admins` met `akadmin`). Een superuser-vinkje op een andere groep zou elke gebruiker in die groep beheerder van Authentik maken, ook een nieuwe kandidaat in `pp-pending-players` (least privilege, p6.6). Controle na elke wijziging: Directory → Groups, kolom *Superuser privileges*.

## Gebruikers

Alleen namen en groepen; de wachtwoorden staan niet in Git.

| User | Type | Groep | Doel |
|---|---|---|---|
| `t-player` | Internal | `pp-playtesters` | bewijst dat playtester geen Jellyfin- of kaarttoegang geeft |
| `t-media` | Internal | `pp-media-users` | Jellyfin |
| `t-map` | Internal | `pp-map-viewers` | wereldkaart |
| `t-it` | Internal | `pp-it-admins` | adminapp en Authentik-beheer; heeft TOTP |
| `s1-admin` | Internal | `pp-it-admins` | persoonlijk beheeraccount van S1 (Ocean) |
| `s2-admin` | Internal | `pp-it-admins` | persoonlijk beheeraccount van S2 (Nicolas) |

- `t-pending` wordt niet handmatig aangemaakt: die ontstaat in stap 36 via de enrollmentflow met een uitnodiging (`IAM-03`).
- Authentik 2026.8.5 vraagt bij het aanmaken een *user type*; alle users zijn `Internal`, omdat ze de user-interface (`/if/user/`) nodig hebben en IT ook de admin-interface.
- Elke beheerder werkt met een eigen account, zodat de Events tonen wie wat deed. `s1-admin` kreeg een tijdelijk wachtwoord, persoonlijk doorgegeven; S1 heeft het zelf gewijzigd.
- Sinds 27/11/2026 hebben alle accounts hierboven en `akadmin` het labowachtwoord dat de docent opgaf, op vraag van de docent (zie change-log). Dat wachtwoord staat nooit in Git, een notitie of een screenshot (p10).

## TOTP

`t-it` heeft een TOTP-device (User interface → Settings → MFA Devices). Nodig voor de step-up bij de adminapp (stap 40, `IAM-01`). Geen screenshot van de QR-code.

## Embedded outpost

Applications → Outposts → *authentik Embedded Outpost* → Advanced settings:

```yaml
authentik_host: http://auth.pixelpeak.test/
authentik_host_browser: http://auth.pixelpeak.test/
```

Zonder deze instelling neemt de outpost de eerste URL waarmee iemand Authentik opende (hier de SSH-tunnel), en sturen forward-auth-redirects de browser naar een verkeerd adres. Controle vanaf edge01: `curl -s -o /dev/null -w "%{http_code}\n" http://10.20.27.152:9000/outpost.goauthentik.io/ping` geeft `204`.

## Jellyfin OIDC (stap 37)

Jellyfin logt in via Authentik met OpenID Connect; de SSO-plugin in Jellyfin is de client (instellingen in `media01/README.md`). Client ID en client secret staan niet in Git, alleen in Authentik en in de plugin (p10).

| Onderdeel | Waarde |
|---|---|
| Application | `Jellyfin`, slug `jellyfin` |
| Provider | `Jellyfin`, type OAuth2/OpenID Connect, client type **Confidential** (Jellyfin draait op een server en kan een secret bewaren) |
| Redirect URI | één URI, **Strict**: `http://jellyfin.pixelpeak.test/sso/OID/redirect/authentik` |
| Scopes | `openid`, `email`, `profile` (`profile` levert de claim `groups`) |
| Issuer | `http://auth.pixelpeak.test/application/o/jellyfin/` |
| Binding | expression policy `pp-allow-media-users`: `return ak_is_group_member(request.user, name="pp-media-users")`, order 0, policy engine mode *any* |

**Waarom Strict:** met een regex of meerdere URI's kan een aanvaller een code laten doorsturen naar een ander adres. Eén vast adres is genoeg, want Jellyfin heeft maar één naam achter Traefik.

**Waarom een policy en geen groepsbinding:** de policy heeft **Execution logging** aan. Zo komt elke toelating én elke weigering als event `policy_execution` in de Events (p6.8: een deny is terug te vinden), met de user en het resultaat `true` of `false`. Standaard logt Authentik alleen fouten bij het uitvoeren van een policy, geen gewone weigering.

### Claims in het token

Gecontroleerd met Provider → Preview voor `t-media` (29/11/2026). Alleen de namen, geen token:

`iss`, `sub`, `aud`, `exp`, `iat`, `auth_time`, `acr`, `jti`, `email`, `email_verified`, `name`, `given_name`, `preferred_username`, `nickname`, `groups`

- `groups` bevat `pp-media-users`: daarop beslist de plugin (Role Claim `groups`, Roles `pp-media-users`).
- `preferred_username` is de Authentik-username (`t-media`); `email` en `name` zijn leeg bij de testusers (dataminimalisatie, niets ingevuld).
- `sub` is een hash, niet de username of het interne ID (subject mode van de provider).
- `iss` is exact de issuer hierboven; de plugin controleert die.

## Adminapp en wereldkaart: forward auth (stap 40)

De adminapp en de wereldkaart hebben zelf geen login. Traefik vraagt bij elke request aan de embedded outpost van Authentik of die mag (forward auth); pas als Authentik "ja" zegt, gaat de request door naar de backend. Waarom forward auth en geen OIDC, en waarom de step-up via een authorization flow: ADR 0008. De Traefik-routes zelf staan in `edge01` (stap 41).

| Onderdeel | Adminapp | Wereldkaart |
|---|---|---|
| Application (slug) | `PixelPeak Admin` (`pixelpeak-admin`) | `PixelPeak Map` (`pixelpeak-map`) |
| Provider | `Provider for PixelPeak Admin`, Proxy, **Forward auth (single application)** | `Provider for PixelPeak Map`, idem |
| External host | `http://admin.pixelpeak.test` | `http://map.pixelpeak.test` |
| Authorization flow | **`pp-admin-step-up`** (TOTP, zie hieronder) | `default-provider-authorization-implicit-consent` |
| Binding | expression policy `pp-allow-it-admins`, order 0 | expression policy `pp-allow-map`, order 0 |
| Expressie | `return ak_is_group_member(request.user, name="pp-it-admins")` | `return ak_is_group_member(request.user, name="pp-map-viewers") or ak_is_group_member(request.user, name="pp-it-admins")` |
| Policy engine mode | any | any |

- Beide policies hebben **Execution logging** aan, net als `pp-allow-media-users`: elke toelating en weigering komt als `policy_execution` in de Events (p6.8).
- `pp-it-admins` mag ook de kaart zien: IT moet de dienst kunnen controleren zonder zichzelf in `pp-map-viewers` te zetten (p6.10, motivatie in ADR 0008).
- Beide applications zitten in de **embedded outpost** (Applications → Outposts → Edit → Applications). Jellyfin niet: dat gebruikt OIDC en praat zelf met Authentik.
- Token validity: admin-provider **`hours=1`**, kaart-provider `hours=24` (standaard). Na de step-up zet de outpost een eigen cookie voor `admin.pixelpeak.test`; zolang die geldig is, komt er geen nieuwe TOTP-vraag. Korter = een gestolen cookie werkt minder lang (ADR 0008, review #100).
- De applications, providers en policies (admin, kaart en Jellyfin) staan bewust **niet** als blueprint in Git, maar in de tabellen van dit bestand: dat is onze Authentik-configuratie zonder secrets (p9). Waarom: een blueprint in `blueprints/` past de worker automatisch toe op het draaiende systeem, dus een export die we aan het einde toevoegen kan de geteste configuratie ongemerkt wijzigen, en de Jellyfin-provider bevat een client secret dat niet in Git mag (p10). Wat gedrag bepaalt (enrollment en step-up) staat wel als blueprint. Herbouwen gaat met het klikpad in de runbook (sectie 11, *Applications, providers en policies*). Beslissing: issue #102.

### Step-up flow `pp-admin-step-up`

Staat als code in `media01/authentik/blueprints/pp-admin-step-up.yaml` (hergebruikt uit Ch10). De worker past het bestand zelf toe (blueprint-instance *PixelPeak - Admin step-up authorization flow*, pad `custom/pp-admin-step-up.yaml`); wijzigen dus alleen via Git.

| Instelling | Waarde | Waarom |
|---|---|---|
| Designation | authorization | draait wanneer een user toegang vraagt tot een application, niet bij de gewone login |
| Authentication | `require_authenticated` | alleen wie al ingelogd is |
| Stage | `pp-admin-totp-validation` (Authenticator Validation), order 10 | de enige stage |
| Device classes | `totp` | alleen een TOTP-code, geen statische codes |
| Not configured action | `deny` | wie geen TOTP-toestel heeft, komt er niet in (geen setup tijdens de flow) |
| Last auth threshold | `seconds=0` | een eerdere TOTP-code (bv. bij de login) telt niet: elke autorisatie vraagt een nieuwe code |

### Hoe controleren

- Customization → Blueprints: de instance staat op *Successful*.
- Applications → Outposts: de embedded outpost toont beide providers en *Last seen* is groen.
- Controle vanaf edge01: `curl -s -o /dev/null -w "%{http_code}\n" http://10.20.27.152:9000/outpost.goauthentik.io/ping` geeft `204`.

## `akadmin` (break-glass)

- `akadmin` is het eerste account uit de initial setup (groep `authentik Admins`). We gebruiken het **niet** voor gewoon beheer, alleen als noodtoegang: als geen enkel persoonlijk IT-account meer kan inloggen (bijvoorbeeld TOTP kwijt of een fout in een flow).
- Sinds 27/11/2026 is het wachtwoord het labowachtwoord dat de docent opgaf (op vraag van de docent); het team en de docent kennen het. Nooit in Git, een notitie of een screenshot (p10).
- Na gebruik: reden in de change-log, Events nakijken, wachtwoord vervangen.
- Risico: zie R11 in `docs/testing/risk-register.md`.

## Hoe controleren

- Events → Logs: `login`, `model_created`, `password_set` per actie, met de user en het bron-IP. Daar controleren we ook elke identity-test.
- Directory → Groups: aantal leden en kolom *Superuser privileges*.
