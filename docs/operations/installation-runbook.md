# Installatierunbook

Reproduceerbare installatie per laag (p6.1 punt 9, p6.2). De secties per laag (VM-baseline, Docker, firewall, deployment, ...) worden per stap aangevuld.

## Versietabel

Elke image staat vast op een versie, nooit op `latest` (p6.2). Een nieuwe versie is een bewuste wijziging: hier aanpassen, in Compose aanpassen en hertesten.

### media01

| Image | Tag | Waarom deze versie | Gecontroleerd op |
|---|---|---|---|
| `ghcr.io/goauthentik/server` (server en worker) | `2026.8.5` | recentste stabiele release van Authentik (GitHub releases, 21/10/2026). Tag via `AUTHENTIK_TAG` in `.env`. | 17/11/2026 |
| `docker.io/library/postgres` | `16.16-alpine` | laatste patch van PostgreSQL 16: patch-updates wel, geen sprong naar een nieuwe hoofdversie (dat vraagt een migratie van de data). | 17/11/2026 |
| `jellyfin/jellyfin` | `10.11.11` | de versie volgt de SSO-plugin (charter, beslissing 5): `9p4/jellyfin-plugin-sso` v4.0.0.4 (laatste release) heeft `targetAbi 10.11.0.0`. Jellyfin 12.x bestaat al, maar de plugin ondersteunt die nog niet. 10.11.11 is de laatste patch van 10.11. Tag via `JELLYFIN_TAG` in `.env`. | 17/11/2026 |
| `docker.io/library/python` (adminapp) | `3.12.16-alpine` | laatste patch van Python 3.12; de adminapp gebruikt alleen de standaardbibliotheek. | 17/11/2026 |
| `docker.io/library/nginx` (join-pagina) | `1.30.6-alpine` | huidige *stable*-tak van nginx (de tag `stable-alpine` wijst naar dezelfde image); 1.31 is mainline. | 17/11/2026 |

### Healthchecks

| Dienst | Healthcheck | Waar |
|---|---|---|
| Authentik server en worker | `ak healthcheck` | in de image (`HEALTHCHECK` in de Dockerfile van Authentik), daarom niet in `compose.yml` |
| Minecraft (`game01`, `itzg/minecraft-server`) | `mc-health` | in de image (`HEALTHCHECK` in de Dockerfile), daarom niet in compose |
| PostgreSQL | `pg_isready` | in `compose.yml`; server en worker starten pas als de database `healthy` is (`depends_on: service_healthy`) |
| Jellyfin | `curl` naar `/health` | in `compose.yml` (de image bevat zelf ook een healthcheck en `curl`) |
| adminapp | Python `urllib` naar `/healthz` | in `compose.yml` (de Python-image heeft geen healthcheck) |
| join-pagina | `wget --spider` naar `/` | in `compose.yml` (de nginx-image heeft geen healthcheck) |
