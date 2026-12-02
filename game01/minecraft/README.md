# Minecraft-server (game01)

Minecraft Java Edition in Docker op `game01` (`10.20.27.153`), stap 27 (p6.11). De compose staat in `game01/compose.yml`, de waarden in `game01/.env` op de VM (niet in Git, zie `game01/.env.example`).

## Versie

| Wat | Waarde | Waarom |
|---|---|---|
| Image | `itzg/minecraft-server:2026.11.0` | vaste release-tag en geen `latest`, zodat een herstart niet stilletjes een andere image ophaalt (p6.11). `2026.11.1` was pas een dag oud, dus we namen de vorige |
| Minecraft | `26.3` (release van 15/09/2026) | de laatste Java-release; de client kiest dezelfde versie in de launcher |
| Type | `VANILLA` | geen mods of plugins nodig voor de playtest, minder om te onderhouden en minder aanvalsoppervlak |

## Instellingen en reden

| Instelling | Waarde | Waarom |
|---|---|---|
| `EULA` | `TRUE` | de server start niet zonder dat je de EULA van Mojang aanvaardt |
| `MAX_PLAYERS` | `5` | limiet uit p6.11 |
| `MEMORY` (heap) | `1792M` | heap maximaal 2 GB (p6.11). De JVM gebruikt meer dan alleen de heap, dus we laten ongeveer 700 MB over binnen de containerlimiet, anders doodt de kernel de container (OOM-kill) |
| `mem_limit` | `2560m` | maximaal 2,5 GB voor de container (p6.11); past in het RAM-budget van game01 (zie `docs/architecture/resource-budget.md`) |
| `cpus` | `1.5` | de server mag niet alle CPU van game01 gebruiken |
| `ONLINE_MODE` | `TRUE` | elke speler moet een echt Minecraft-account hebben; Mojang controleert de login (p6.11) |
| `ENABLE_WHITELIST`, `ENFORCE_WHITELIST` | `TRUE` | alleen spelers op de lijst mogen binnen; wie van de lijst gaat, wordt meteen buitengezet |
| `WHITELIST` + `EXISTING_WHITELIST_FILE: SYNCHRONIZE` | uit `.env` | de lijst staat op één plaats; `whitelist.json` volgt bij elke start de `.env` |
| `ENABLE_RCON` | `FALSE` | RCON is beheer op afstand met een wachtwoord en niet nodig; poort 25575 blijft ook dicht in nftables (F10) |
| `VIEW_DISTANCE` / `SIMULATION_DISTANCE` | `6` / `4` | minder chunks laden, dus minder RAM en CPU op een kleine VM |
| `SPAWN_PROTECTION` | `0` | de playtesters mogen bij de spawn bouwen; de whitelist beperkt al wie er binnen kan |
| `stop_grace_period` | `60s` | tijd om de wereld netjes op te slaan bij `docker compose down` |
| `ports` | `25565:25565` | lokale spelers verbinden rechtstreeks op het labadres (F07), playtesters op het Tailscale-adres van game01 (F08). Wie remote mag, beslist de Tailscale-policy (`group:minecraft`) |

## Whitelist aanpassen

1. Controleer dat de naam een Java-account is: `https://api.mojang.com/users/profiles/minecraft/<naam>` moet een profiel geven en geen 404. De image zoekt elke naam op bij het starten en stopt met een fout als hij een naam niet vindt. Let op: de Xbox- of Bedrock-naam is niet altijd dezelfde als de Java-naam.
2. Op game01, in `/opt/pixelpeak/game01`: pas `MC_WHITELIST=` aan in `.env` (namen gescheiden door een komma).
3. `sudo docker compose up -d`: de container start opnieuw en `whitelist.json` wordt gesynchroniseerd.
4. Controle: `sudo docker compose exec minecraft cat /data/whitelist.json`.

### Goedkeuring en offboarding (S1)

De whitelist is één van de twee sloten voor Minecraft; het andere is `group:minecraft` in de Tailscale-policy. Bij een goedkeuring of offboarding pas je **altijd allebei** aan, en zet je beide in het change-log. De volledige procedure staat in `docs/access/tailscale-policy.md` (*Goedkeuring en offboarding van een playtester*).

| | Whitelist (hier) | Tailscale | Controle |
|---|---|---|---|
| goedkeuring | naam toevoegen aan `MC_WHITELIST`, `sudo docker compose up -d` | login in `group:minecraft`, `tests` op `accept` | `Test-NetConnection <GAME_TS> -Port 25565` → `True`, joinen lukt |
| offboarding | naam weg uit `MC_WHITELIST`, `sudo docker compose up -d` | login uit `group:minecraft`, `tests` op `deny` | `False`, en "You are not white-listed on this server!" |

Na `up -d` altijd `sudo docker compose exec minecraft cat /data/whitelist.json` om te zien dat de lijst gevolgd is.

## Persistentie

De wereld, `server.properties` en `whitelist.json` staan in het Docker-volume `mc-data` (`/data` in de container). Een herstart of een nieuwe container (`docker compose down` en `up -d`) houdt de wereld. Gebruik **nooit** `docker compose down -v`: dan is het volume en dus de wereld weg.
