# Identity-access-matrix

Welke testidentiteit welke dienst mag gebruiken, en welke component dat beslist. Eerst het ontwerp (opgesteld in stap 8, 17/11), daarna de werkelijke resultaten van de tests (p6.6-p6.11, p7). De testidentiteiten staan in `docs/testing/acceptance-tests.md`.

Twee regels gelden overal:

- Netwerktoegang is geen applicatietoegang: wie Traefik bereikt (lab of tailnet), moet voor beschermde diensten nog door Authentik (p6.4).
- Een login is geen autorisatie: zonder de juiste Authentik-groep volgt een weigering (F16).

## Matrix

| Identiteit | Groepen | join | Authentik-admin | Jellyfin | map | admin | Minecraft |
|---|---|---|---|---|---|---|---|
| anoniem (geen login) | - | allow | deny | login vereist | login vereist | login vereist | deny (1) |
| `t-pending` | `pp-pending-players` | allow | deny | deny | deny | deny | deny |
| `t-player` | `pp-playtesters` | allow | deny | deny | deny | deny | allow (2) |
| `t-media` | `pp-media-users` | allow | deny | allow | deny | deny | deny |
| `t-map` | `pp-map-viewers` | allow | deny | deny | allow | deny | deny |
| `t-it` | `pp-it-admins` | allow | allow | deny | allow (3) | allow na TOTP | deny |

## Wie beslist per kolom

| Kolom | Beslist door | Hoe |
|---|---|---|
| join | Traefik | publieke route zonder login, naar de statische pagina op `media01` (p6.7) |
| Authentik-admin | Authentik (superuser of groep `pp-it-admins`) | alleen IT krijgt de beheerinterface `/if/admin/` (p6.5, F18) |
| Jellyfin | Authentik-binding op de Jellyfin-applicatie + de SSO-plugin van Jellyfin | OIDC: alleen `pp-media-users` krijgt een sessie; Traefik routeert alleen (p6.8) |
| map | Traefik forward auth + Authentik-binding | alleen `pp-map-viewers` (en `pp-it-admins`, zie (3)) (p6.10) |
| admin | Traefik forward auth + Authentik-binding + TOTP | alleen `pp-it-admins`, met step-up TOTP (p6.9) |
| Minecraft | Tailscale-policy + Minecraft-whitelist | geen Authentik: `group:minecraft` in Tailscale en de whitelist worden apart toegekend (p6.4, p6.6 punt 6) |

## Opmerkingen

1. **Minecraft voor anoniem:** via Tailscale weigert de policy de verbinding (F09). Lokaal is TCP/25565 wel bereikbaar op het labadres van `game01` (F07, p6.11); daar weigert de whitelist wie er niet op staat (`online-mode`).
2. **Minecraft voor `t-player`:** de Authentik-groep `pp-playtesters` geeft zelf geen netwerktoegang. De speler moet apart in `group:minecraft` (Tailscale) en op de whitelist staan (p6.6 punt 6).
3. **Kaart voor IT:** p6.10 laat `pp-it-admins` alleen toe "indien zo gemotiveerd". Motivatie: IT moet na een wijziging of storing kunnen controleren of de kaartroute werkt, zonder een extra testaccount. IT krijgt geen Jellyfin en geen Minecraft, omdat dat voor beheer niet nodig is (least privilege, p2).

## Werkelijke resultaten (stap 38 tot 46, 01/12 tot 05/12/2026)

Gemeten met de echte routes en providers (stap 37, 40, 41). Per cel het resultaat en de test; "-" = niet apart getest. Details en bewijs in `docs/testing/acceptance-tests.md`.

| Identiteit | join | Authentik-admin | Jellyfin | map | admin | Minecraft |
|---|---|---|---|---|---|---|
| anoniem (geen login) | `200` (`WEB-01`) | - | `302` (curl zonder login, 02/12) | `302` naar de login, ook met vervalste headers (`MAP-03`) | `302` naar de login, ook met vervalste headers (`IAM-02`) | via Tailscale geen pad (`VPN-03`) |
| `t-pending` | - | geen beheer: `/if/admin/` stuurt naar `/if/user/`, "No Applications available" (`IAM-05`) | geweigerd door Authentik (`IAM-05`) | geweigerd (`MAP-02`, `IAM-05`) | geweigerd (`IAM-05`) | via Tailscale geen pad, lokaal "not white-listed" (`IAM-05`) |
| `t-player` | `200` (`VPN-04`) | geen beheer: doorgestuurd naar `/if/user/`, "No Applications available" (`SEC-02`, 03/12) | geweigerd door Authentik, geen Jellyfin-account (`JEL-02`, `VPN-04`) | geweigerd (`MAP-02`), ook met een zelf meegestuurde `X-Authentik-Groups: pp-map-viewers` (`MAP-03`, 05/12) | - | via `group:minecraft` + whitelist (`VPN-02`, `MC-01`) |
| `t-media` | - | geen beheer: `/if/admin/` stuurt naar `/if/user/`, geen knop *Admin interface* (`SEC-02`, 09/12) | toegang, film speelt met *Direct playing* (`JEL-01`, `VPN-01`) | geweigerd (`MAP-02`) | geweigerd (`IAM-01`) | - |
| `t-map` | - | - | - | toegang, kaart met de markering (`MAP-01`) | ook als lid van `pp-it-admins` geweigerd: geen TOTP-toestel (`IAM-01`) | - |
| `t-it` | - | toegang (`/if/admin/`, `IAM-01` eerste poging) | geweigerd door Authentik (`pp-allow-media-users` `False`, `FAIL-01`, 03/12) | login via `map.` gebruikt voor de step-up-test (`IAM-01`) | toegang na TOTP, en een **nieuwe** TOTP-vraag na een login via `map.` (`IAM-01`); een vervalste `X-Authentik-Username` na login verandert niets (`IAM-02`) | - |

**Afwijkingen van het ontwerp:** geen. Elke geteste cel geeft wat de matrix hierboven verwacht. Wel twee kanttekeningen:

- **Jellyfin weigert al in Authentik.** `t-player` komt niet tot bij de rolcontrole van de SSO-plugin; de policy `pp-allow-media-users` weigert eerder. De plugin is dus een tweede slot dat in deze tests niet nodig was.
- **Een weigering in Authentik stopt geen bestaande sessie.** Na een Authentik-logout of een deactivatie blijft een open Jellyfin-sessie werken tot het Jellyfin-device verwijderd is (stap 38 en 39, R15). De matrix beschrijft nieuwe logins.

| Kolom | Tests |
|---|---|
| join | `WEB-01`, `WEB-02` |
| Authentik-admin | `SEC-02` |
| Jellyfin | `JEL-01`, `JEL-02`, `VPN-01`, `VPN-04` |
| map | `MAP-01`, `MAP-02`, `MAP-03` |
| admin | `IAM-01`, `IAM-02` |
| Minecraft | `VPN-02`, `VPN-03`, `MC-01`, `MC-02` |
| alle (pending, lifecycle) | `IAM-03`, `IAM-04`, `IAM-05`, `IAM-06` |
