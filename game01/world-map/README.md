# Wereldkaart op game01

Een statische kaart van onze Minecraft-labowereld (p6.10): één keer gerenderd met uNmINeD, geserveerd door de container `map` (nginx) op `10.20.27.153:8082`. Alleen edge01 bereikt die poort (nftables, F05/F06); gebruikers komen via Traefik en Authentik op `map.pixelpeak.test` (stap 41).

## Renderer

| | |
|---|---|
| Software | uNmINeD CLI `0.20.11-dev` (linux-x64), `https://unmined.net/downloads/` |
| Archief | `unmined-cli_0.20.11-dev_linux-x64.tar.gz`, 49 952 257 bytes, SHA-256 `2e557e28bc507acc0c0327f676f243f18133dc05e5840ba3fd9317ffb76234b2` |
| Licentie | closed source, gratis, geen commercieel gebruik, niet verspreiden of wijzigen. Daarom staat het programma **niet** in Git, alleen het script. |
| Ondersteunt | Minecraft Java tot 26.3 (onze serverversie) |
| Geïnstalleerd in | `/opt/unmined` (door `render.sh`, uit het archief in de home van `ocean`) |

## Renderen

```bash
sudo bash /opt/pixelpeak/game01/world-map/render.sh
```

Het script (`render.sh`) doet:

1. uNmINeD uitpakken naar `/opt/unmined` als het er nog niet staat. `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1`, anders vraagt uNmINeD het pakket `libicu`.
2. `docker compose stop minecraft`, de wereld kopiëren naar een tijdelijke map, en Minecraft altijd weer starten (ook bij een fout, via `trap`). Minecraft staat stil tijdens het kopiëren **en** het renderen: zo is de kopie consistent en heeft de renderer genoeg geheugen.
3. Renderen met een harde limiet:

```bash
systemd-run --scope -q -p CPUQuota=100% -p MemoryMax=1G \
  /opt/unmined/unmined-cli web render --world=<kopie> --output=/srv/map \
  --zoomin=4 --zoomout=3 --area="b((-256,-256),(256,256))" --imageformat=png --force
```

`--zoomin=4`: de eerste render met `--zoomin=1` was te klein om een bouwwerk te herkennen; met 4 kan je inzoomen tot losse blokken.

4. Controle: grootte van `/srv/map`, `index.html` bestaat, geen `unmined-cli`-proces meer.

## Herkenbaar in de kaart

- Zone: blokken `-256` tot `256` in X en Z, rond spawn (één beperkte zone, p6.10).
- Markering: een **PP** (PixelPeak) in diamantblokken (lichtblauw op de kaart), plat op de grond (de kaart is een bovenaanzicht), linkerbovenhoek bij **X -235, Z -217** (in de game met F3 en op de kaart met de muis op die hoek). Vlak bij het torentje van de persistentietest (`MC-01`) en de plek waar Nicolas op 27/11 joinde (`-225.5, 95, -213.5` in de serverlog).
- Gebouwd in creative: `FastmOcean` (S1, beheerder) is op via `ops.json` in het volume, want RCON staat uit (change-log, 27/11/2026).

## Limieten (p6.10)

| Wat | Limiet | Gemeten (27/11/2026) |
|---|---|---|
| Renderer | 1 vCPU (`CPUQuota=100%`), 1 GB RAM (`MemoryMax=1G`), draait alleen bij een handmatige render | 2e render (`--zoomin=4`, met de PP): 46 s, 3030 chunks, 0 fouten, daarna gestopt (1e render met `--zoomin=1`: 4 s, 422 chunks) |
| Uitvoer `/srv/map` | max. 1 GB | 8,8 MB (1e render: 1,5 MB) |
| Webcontainer `map` | 256 MB RAM, 0,25 vCPU | zie `docker stats` in de testmatrix (`MAP-03`) |

De kaart wordt niet live gerenderd en er draait geen renderer tijdens tests of de verdediging. Een nieuwe render is een bewuste, handmatige stap (en een regel in de change-log).
