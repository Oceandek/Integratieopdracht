# ADR 0005: Split-horizon DNS met CoreDNS op edge01

- Datum: 24/11/2026
- Status: aanvaard
- Beslist door: Ocean (S1)

## Context

Onze diensten hebben namen onder `pixelpeak.test` (p6.4). Een client in het lab moet `jellyfin.pixelpeak.test` naar het labadres van edge01 sturen. Een externe playtester zit alleen op de tailnet en kan het labnet niet bereiken (geen subnetrouter, ADR 0004). Die moet dus het Tailscale-adres van edge01 krijgen, anders lukt de verbinding niet of loopt ze niet door de tunnel. Eén DNS-server moet dus verschillende antwoorden geven voor dezelfde naam.

## Beslissing

1. **CoreDNS op edge01 met twee serverblokken voor dezelfde zone**, elk gebonden aan één adres (`bind`):
   - vraag op `10.20.27.151` (lab): antwoord uit `lab.zone` met labadressen;
   - vraag op het Tailscale-adres van edge01: antwoord uit `tailnet.zone` met 100.x-adressen.
2. **Zonebestanden met de `file`-plugin**, met een SOA. Een naam die niet bestaat geeft zo `NXDOMAIN`.
3. **`network_mode: host`**, zodat CoreDNS rechtstreeks op de twee adressen van de VM kan binden. Het Tailscale-adres komt uit `.env` (`EDGE_TS_IP`).
4. In de Tailscale-console zetten we Split DNS voor `pixelpeak.test` naar het Tailscale-adres van edge01 (stap 26). Een tailnetclient stelt zijn vraag dus altijd aan het tailnetblok.

## Alternatieven en waarom niet

- **Overal de labadressen teruggeven:** een playtester buiten het lab kan `10.20.27.x` niet bereiken, want we routeren het labnet niet via Tailscale (verboden in p6.4).
- **Overal de Tailscale-adressen teruggeven:** dan moet elke labclient Tailscale hebben, en verkeer binnen het lab loopt onnodig via de tunnel.
- **De `hosts`-plugin** (stond eerst in het stappenplan): die heeft geen SOA en geeft `SERVFAIL` voor een onbekende naam in plaats van `NXDOMAIN`. Een client denkt dan dat de server kapot is. Ook geprobeerd met `fallthrough` naar `template` (NXDOMAIN), maar CoreDNS voert plugins uit in een vaste volgorde en `template` komt vóór `hosts`, dus toen gaf alles `NXDOMAIN`.
- **De `view`-plugin** (één blok, antwoord volgens het bronadres): ook mogelijk, maar met twee `bind`-blokken is het eenvoudiger te lezen en te testen.

## Gevolgen

- Een nieuwe dienst of een nieuw IP = een regel in **beide** zonebestanden aanpassen en het serienummer verhogen. CoreDNS laadt de zone dan zelf opnieuw.
- Krijgt edge01 of game01 een nieuw Tailscale-adres, dan moeten `.env` en `tailnet.zone` mee aangepast worden.
- Tests die het bewijzen: `DNS-01` (zelfde naam, ander antwoord via lab en via Tailscale, onbekende naam `NXDOMAIN`).
