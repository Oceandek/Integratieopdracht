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
