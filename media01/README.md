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
