# Bijdrage en reflectie - Ocean Dekeyser (S1)

Rol: netwerk en infrastructuur (Proxmox, VM's, firewall, Tailscale, DNS, Minecraft, backend van de wereldkaart).

## Bijdrage per week

| Week | Wat ik deed | PR's / issues | Uren | Reviews voor de ander |
|---|---|---|---|---|
| 1 | Stap 1: rollen, scope en beslissingen in de charter, risicoregister R01-R05, bijdragenota's aangemaakt. Stap 2: privé repo met basisstructuur, labels, milestones, projectbord en een issue per stap, ruleset op `main` en een pre-commit-hook tegen secrets (negatief en positief getest). Stap 4 deel S1: sectie testtoestellen en testidentiteiten in de testmatrix, mijn rij in de README. Stap 5: Proxmox-host verkend met alleen leescommando's; het adres buiten ons groepsblok als afwijking vastgelegd. Stap 6: IP-plan en resourcebudget. | issues #1, #2, #4, #5, #6, #10; PR's #9, #17, #20, #21, #26 | 5 | PR #32 (stap 3), #33 (stap 4 deel S2), #34 (stap 7), #35 (stap 8) en #36 (fix stap 4) gereviewd en approved |
| 2 | Stap 9: Debian 13-template (VM 9000) uit het officiële cloudimage, SHA-512 gecontroleerd. Stap 10: `edge01`, `media01` en `game01` als volledige klonen met cloud-init (IP, gebruiker, sleutel). `game01` was bij de eerste start niet meteen bereikbaar; na een minuut wel (cloud-init). VM-inventaris. Stap 11: baseline-script op de 3 VM's (updates, tijdsync, automatische security-updates, account voor Nicolas, SSH alleen met sleutels), `MGT-01` deel S1. Stap 13: Docker Engine en Compose v2 uit de officiële repo, zonder `docker`-groep (ADR 0002). Stap 14: deployment vanaf Git met een read-only deploy key per VM en `pp-deploy`, listeners "voor", `PVE-01`. | issues #11, #12, #13, #14, #46; PR's #23, #27, #45, #48, #60 | 6 | PR #40 (stap 15), #43 (bijdragenota S2) en #52 (stap 12) gereviewd en approved |
| 3 | Stap 16 deel S1: stromen F01-F13 in de toegangsregelmatrix en de Proxmox-netwerken. | issue #16; PR #24 | 1 | PR #29 (stap 16 deel S2) gereviewd en approved |
| 4 | Stap 17 (samen): bron-IP's van onze laptops gemeten; via NetBird komen we allebei binnen als `10.21.2.100` (gedeeld, risico R07). Stap 18: nftables per VM in een eigen tabel `inet hostfw` (ADR 0003): backends alleen vanaf edge01 via een prerouting-chain vóór de Docker-DNAT, RCON dicht, SSH alleen vanaf het IT-bron-IP; systemd-override zodat een stop Docker en Tailscale niet wist; vangnet-timer bij het activeren. Stap 19: `SEC-01` en `SEC-02` vanaf `T-LAB`, `T-IT1`, `T-OUT` en edge01, listeners "na", risico R08 (Proxmox-GUI). | issues #51, #53, #55; PR's #61, #62, #67 | 5 | - |
| 5 | Stap 20: project-tailnet gekoppeld aan de GitHub-organisatie, Nicolas als reservebeheerder. Stap 22: de standaardpolicy vervangen door een eigen policy met twee regels en een `tests`-blok (ADR 0004). Stap 23: Tailscale op de drie VM's met hun tag, `--accept-dns=false`, key expiry uit; runbook en change-log. | issues #15, #18, #19; PR's #22, #25, #54 | 3 | PR #31 (stap 21) gereviewd en approved |
| 6 | Stap 25: CoreDNS op edge01 met split-horizon (ADR 0005); eerst SERVFAIL met de `hosts`-plugin, opgelost met zonebestanden. Stap 26: Split DNS in de Tailscale-console, `DNS-01`; uitgezocht waarom `nslookup` en `Resolve-DnsName -Server` op Windows misleiden. Stap 27: Minecraft 26.3 op game01 met vaste image-tag, whitelist uit `.env`, RCON uit, geheugen- en CPU-limiet; R09. Stap 28 (samen): `MC-01` lokaal, `MC-02` (RCON, whitelist), `VPN-03`, persistentietest, en de serverlog als bewijs voor `VPN-02` van Nicolas. Op vraag van de docent het labowachtwoord op mijn VM-accounts gezet (change-log). | issues #49, #50, #57, #73; PR's #64, #66, #68, #74 | 7 | PR #58 (voortest Authentik) en #63 (stap 31) gereviewd en approved |
| 7 | Stap 29: padanalyse zonder iets te forceren (thuis eerst DERP, daarna direct; op eduroam blijvend DERP), zichtbaarheidstabel, Tailscale-policy aangescherpt (R-TS-01 per protocol, extra deny-tests en een UDP-test). Conflicten van mijn open PR's met main opgelost (change-log, risicoregister, bronnen). | issue #70; PR #72 | 2 | PR #69 (stap 35) gereviewd en approved, met een opmerking over het `akadmin`-wachtwoord |
| 8 | Stap 34: wereldkaart met uNmINeD op game01, alles in `render.sh` (Minecraft stil tijdens kopie en render, systemd-limieten). Drie fouten opgelost (libicu, exitcode 255 van `--version`, crash in de JPEG-encoder: PNG). De eerste render was te klein om iets te herkennen: `--zoomin=4` en een PP in diamantblokken als markering (X -235, Z -217). Kaartcontainer `map` alleen op het labadres, `MAP-03` (deel backend). Vroeg al `PRX-02`, `PRX-03` en `WEB-02` getest (voortest stap 45); het Tailscale-deel opnieuw gedaan toen bleek dat Tailscale nog niet op mijn nieuwe laptop stond. Loggingafspraken aangevuld met de bewaartermijnen (Authentik 365 dagen, Tailscale 90 dagen) en TOTP op `s1-admin`. Weektags en releases `week-01` tot `week-07` gezet (p8). Taakverdeling met Nicolas herbekeken: ik neem stap 37 en 41 over. | issues #76, #79, #82; PR #81, #83 | 5,5 | PR #77 (stap 32, Traefik), #80 (bijdragenota S2) en #85 (stap 33, Jellyfin) gereviewd en approved |
| 9 | Stap 37 (overgenomen van S2): Jellyfin via Authentik met OIDC, policy `pp-allow-media-users` met execution logging; twee fouten opgelost (HTTPS-discovery in de plugin, `X-Frame-Options: DENY` brak de login: aparte middleware met `SAMEORIGIN` voor Jellyfin). Stap 48: incidentrapport over die login (9 punten van p6.12). Risico's R12-R14 toegevoegd. Schoollaptop klaar voor de verdediging (`T-IT1`): eigen SSH-sleutel op de 3 VM's, Tailscale-node, gratis Personal-plan na de proef. Stap 41 (overgenomen van S2): routes admin en map met forward auth. Afspraken over werkverdeling en reviewritme met Nicolas. | issues #88, #91, #93, #95, #97; PR's #90, #92, #94, #96 | 7 | PR #98 (stap 36, enrollment) gereviewd en approved, met opmerkingen over de chronologie van de change-log en de blueprint die de worker opnieuw toepast; PR #100 (stap 40, step-up) gereviewd en approved, met een vraag over de geldigheid (24 uur) van de outpostcookie voor de adminapp |
| 10 | Stap 38 (samen): kruistest `JEL-02` (`t-player` geweigerd door de policy, met de events). Stap 42 (samen): `MAP-03` via Traefik (vervalste headers zonder login: `302` naar de login), `IAM-02` zonder login, kruistest `MAP-02` (3 users geweigerd, `Passing: false` in de events); een dubbele redirect URI in de Jellyfin-provider gevonden en opgeruimd; de werkelijke resultaten in de identity-access-matrix. Stap 43 (samen): het Minecraft-deel van `IAM-05` en `IAM-06` (whitelist en `group:minecraft` bij goedkeuring, offboarding en herstel, de wissels gebundeld), de procedure voor goedkeuring, offboarding en opkuis in `tailscale-policy.md` en `game01/minecraft/README.md`. Stap 29: meting 5 (thuis direct naar game01, op eduroam via DERP). Alles in één PR (#110), met de conflicten na #108 opgelost; na de review van Nicolas een afgekapte kop hersteld. Tags en releases `week-08` en `week-09`. | issues #104, #105, #107; PR #110 | 7,5 | PR #103 (bijdragenota S2 week 9), #108 (stap 39, deactivatie en IdP-uitval), #113 (stap 44: uitgelegd waarom admin en kaart `500` geven bij een IdP-uitval en `404` bij een outpost-uitval) en #114 (bijdragenota S2 week 10, opmerking over de formulering bij `IAM-02`) gereviewd en approved |

## Kruistesten (werk van S2 dat ik testte)

| Test | Wat ik testte | Resultaat |
|---|---|---|
| `WEB-01` (labzijde) | de uitnodigingspagina via Traefik vanaf de labzijde zonder VPN en zonder login (`T-LAB`, stap 32) | PASS |
| `JEL-02` | Jellyfin-SSO als `t-player`: Authentik weigert, geen Jellyfin-account (stap 38) | PASS |
| `IAM-02` (zonder login) | vervalste `X-Authentik-*`-headers naar de adminapp, ook met underscores; backend 8080 dicht (stap 42) | PASS |
| `MAP-02` | de kaart als `t-player`, `t-media` en `t-pending`: login lukt, kaart geweigerd (stap 42) | PASS |
| groepsgoedkeuring `t-pending` (stap 38) | bij de review van #108 gezien dat de test als `t-media` liep (geen gebruiker `t-pending` in Jellyfin); test opnieuw gedaan | eerst ongeldig, daarna PASS |
| redirect URI Jellyfin (stap 38) | dubbele entry gevonden door S2; het duplicaat in mijn provider van stap 37 opgeruimd en SSO hertest | opgelost |

## Reflectie

**Wat ging goed**

- De basis lag er vroeg: VM's, firewall, Tailscale en DNS waren klaar voor Nicolas ze nodig had. Daardoor kon ik later stap 37 en 41 van hem overnemen zonder dat mijn eigen deel bleef liggen.
- Ik ontwierp eerst en bouwde daarna: de stromen in de toegangsregelmatrix en het `tests`-blok van de Tailscale-policy bestonden voor de regels actief werden. Bij elke negatieve test kan ik zeggen welke regel hem tegenhoudt.
- Bij een fout werkte ik met een hypothese en een gerichte controle, niet met gissen: de SERVFAIL van CoreDNS (de pluginvolgorde) en de Jellyfin-login (de Console van de browser toonde `X-Frame-Options`).

**Wat ik anders zou doen**

- Aannames eerst meten. Dat de disks dun toegewezen zijn (stap 14) en dat we via NetBird allebei als `10.21.2.100` binnenkomen (stap 17) zag ik pas toen een test anders uitkwam.
- Kleinere PR's maken. PR #110 had drie stappen en kreeg conflicten na #108; één stap per PR is sneller gereviewd.
- Mijn testtoestellen vooraf klaarzetten: op mijn nieuwe laptop stond Tailscale nog niet, waardoor ik het Tailscale-deel van de voortest van `PRX-02`, `PRX-03` en `WEB-02` opnieuw moest doen.

**Wat in productie beter moet**

- TLS met een interne CA (ADR 0007, R10), zodat cookies en tokens niet onversleuteld over het LAN gaan.
- SSH niet toelaten op een gedeeld bron-IP (R07), maar via een eigen beheernetwerk of bastion, met een bron-IP per beheerder.
- Back-ups van de Minecraft-wereld en de Authentik-database, met een hersteltest, en monitoring met waarschuwingen voor disk en RAM op game01 (R03, R14).
