# Projectcharter - PixelPeak Studios (groep 6)

## Doel

We bouwen voor de fictieve studio PixelPeak een kleine enterprise-omgeving op één Proxmox-machine: drie Debian-VM's met Jellyfin, Minecraft, een uitnodigingspagina, een wereldkaart en een adminpagina.
Elke dienst krijgt zijn eigen toegangspad en beveiligingslaag (Tailscale, Traefik, Authentik), en we tonen met positieve en negatieve tests dat netwerktoegang of een geslaagde login niet automatisch toegang tot alles geeft.

## Team en rollen

We zijn met twee in plaats van drie studenten. Daarom verdelen we de drie rollen uit de opdracht (p4) over twee personen:

| Student | Rol | Hoofdtaken |
|---|---|---|
| Ocean Dekeyser (S1) | netwerk en infrastructuur | Proxmox, VM's, IP-plan, firewall, Tailscale, DNS, Minecraft, backend van de wereldkaart |
| Nicolas Hongerloot (S2) | platform, applicaties en identity | Traefik, Authentik, Jellyfin, adminapp, uitnodigingspagina |

- **Tailscale-beheerder:** Ocean. **Reservebeheerder:** Nicolas.
- Authentik is het grootste onderdeel (17 van de 80 punten) en vraagt veel tijd. Om het werk eerlijk te verdelen, doet S1 naast netwerk en VPN ook alle infrastructuur en de firewall, zodat S2 zich vanaf week 8 op Authentik kan concentreren. In week 9-10 voert S1 de kruistesten van het identity-deel uit.
- Elke technische wijziging wordt via een pull request door de andere student nagekeken (p4).

## Scope

**Wel:** alles wat de minimumopdracht vraagt:

- drie Debian-VM's (`edge01`, `media01`, `game01`) binnen het resourcebudget van de Proxmox-machine;
- host-firewall, Tailscale met een beperkte policy, interne DNS met Split DNS;
- Traefik als enig toegangspunt voor de webdiensten;
- Authentik met uitnodigingen, groepen, Jellyfin via OIDC, forward auth en TOTP;
- Jellyfin, Minecraft, de uitnodigingspagina, de wereldkaart en de adminapp;
- alle 28 acceptatietests, het procesdossier, het incidentrapport en het risicoregister.

**Niet** (buiten scope volgens p14):

- publicatie op het echte internet;
- e-mail, een aanvraagformulier of volledig open zelfregistratie;
- transcoding, hardware acceleration of tv- en gsm-apps voor Jellyfin;
- een grote wereld, mods of een live kaart;
- Kubernetes, clusters of high availability;
- aanpassingen aan campusrouters, access points of centrale firewalls.

Uitbreidingen (p13) doen we pas als alle minimumtests slagen.

## Planning

We volgen de wekelijkse mijlpalen uit de opdracht (p8). Elke week eindigt met bijgewerkte documentatie, de tests van die week en een Git-tag `week-NN`.

| Week | Mijlpaal | Wie vooral |
|---|---|---|
| 1 | projectcharter, rollen, IP-plan, resourcebudget, eerste architectuurschets en risico's | samen |
| 2 | de drie VM's bouwen, SSH-toegang, Docker, listeners "voor" | Ocean (Nicolas schrijft de compose van media01) |
| 3 | zones, trust boundaries en de toegangsregelmatrix | samen |
| 4 | host-firewall en de eerste negatieve tests | Ocean |
| 5 | Tailscale op de drie VM's, tags en policy | Ocean |
| 6 | DNS, Split DNS, Minecraft-server en VPN-tests | Ocean |
| 7 | padanalyse van de VPN, zichtbaarheidstabel; Traefik-config voorbereiden | Ocean / Nicolas |
| 8 | Traefik, Jellyfin, uitnodigingspagina; backend van de wereldkaart | Nicolas / Ocean |
| 9 | Authentik, uitnodigingen, Jellyfin via OIDC, SSO | Nicolas (Ocean test mee) |
| 10 | forward auth voor admin en kaart, TOTP, lifecycle, uitvaltests | Nicolas (Ocean test mee) |
| 11 | alle eindtests, procesdossier, incidentrapport, demo-oefening | samen |
| 12 | verdediging | samen |

We rekenen op ongeveer 25 tot 30 uur per student (p4).

## Gepland versus werkelijk

Bijgewerkt in stap 52 (08/12/2026), na de mijlpaal van week 11. "Af" is de datum van de commit met de tag `week-NN`.

| Week | Gepland | Af | Wat anders liep |
|---|---|---|---|
| 1 | charter, rollen, IP-plan, budget, schets, risico's | 18/11 | - |
| 2 | VM's, SSH, Docker | 24/11 | - |
| 3 | zones, trust boundaries, toegangsregelmatrix | 16/11 | voor week 1 en 2 af: de matrix en de stromen F01-F18 stonden er voor we bouwden |
| 4 | host-firewall, eerste negatieve tests | 27/11 | - |
| 5 | Tailscale, tags en policy | 24/11 | - |
| 6 | DNS, Minecraft, VPN-tests | 27/11 | - |
| 7 | padanalyse VPN, zichtbaarheid; Traefik-config | 27/11 | de Traefik-config (stap 30) was al op 17/11 klaar |
| 8 | Traefik, Jellyfin, uitnodigingspagina, kaart | 29/11 | - |
| 9 | Authentik, uitnodigingen, Jellyfin via OIDC | 02/12 | het Authentik-deel liep achter: Ocean nam stap 37 (Jellyfin via OIDC) over ([#86](https://github.com/Oceandek/Integratieopdracht/issues/86)) |
| 10 | forward auth, TOTP, lifecycle, uitvaltests | 04/12 | Ocean nam ook stap 41 (Traefik-routes met forward auth) over (#86) |
| 11 | eindtests, dossier, incidentrapport, demo-oefening | 08/12 | uitbreiding p13 erbij: CI-checks ([ADR 0009](decisions/0009-ci-checks.md)) |
| 12 | verdediging | - | - |

- **Tempo:** gestart op 12/11, mijlpaal 11 af op 08/12. We werkten in blokken en niet een mijlpaal per kalenderweek. Daardoor zetten we de tags `week-01` tot `week-07` pas op 29/11, en niet na de laatste PR van elke week zoals afgesproken.
- **Rollen:** de verdeling bleef. Alleen stap 37 en 41 gingen van S2 naar S1 (week 9 en 10). De kruistests van S1 op het identity-deel gebeurden zoals gepland (bv. `JEL-02`, stap 38).
- **Scope:** alles uit *Wel* is gebouwd en getest, niets uit *Niet*. Gepland waren 28 acceptatietests; het werden er 29: `CI-01` kwam erbij met de uitbreiding, die we pas na de eindtests van stap 45 en 46 deden (zoals afgesproken in *Scope*).
- **Uren:** gepland 25 tot 30 per student. Werkelijk, tot en met week 11: Ocean 63 uur, Nicolas 39,5 uur (bijdragenota's). Het meeste ging naar week 9 tot 11: Authentik, de eindtests en het dossier.

## Afspraken

- **Communicatie:** via `Discord`. Wie op de ander wacht, laat dat meteen weten.
- **Werkwijze in Git:** elke stap in een eigen branch, daarna een pull request. De andere student reviewt binnen 24 uur. Niemand pusht rechtstreeks op `main`.
- **Commits:** klein en met een duidelijke boodschap. Een fout herstellen we met een nieuwe `fix`-commit, nooit door de geschiedenis te herschrijven.
- **Issues:** per stap een issue op het projectbord, plus aparte issues voor fouten (`bug`), beslissingen (`beslissing`) en risico's (`risico`).
- **Tags:** wie de laatste PR van de week merget, zet de tag `week-NN`.
- **Secrets:** wachtwoorden, keys, tokens en uitnodigingslinks komen nooit in Git, screenshots of het dossier (p10). Elk wachtwoord is uniek en alleen voor dit labo (p6.8).

## Definition of Done

Een stap is pas klaar als:

1. de controle uit die stap exact het verwachte resultaat geeft;
2. de andere student de pull request heeft nagekeken en goedgekeurd;
3. het procesdossier en, waar nodig, de testmatrix zijn bijgewerkt;
4. het issue gesloten is.

## Beslissingen en aannames

| # | Onderwerp | Beslissing of aanname | Reden |
|---|---|---|---|
| 1 | Scope | We bouwen de volledige scope uit de opdracht. | Er is ons geen beperktere scope meegedeeld voor een groep van twee (p4). |
| 2 | Groepsblok | Groep 6 gebruikt `10.20.27.150` t.e.m. `10.20.27.159`. Alle VM's krijgen het masker `/16`. | Toegewezen in de lijst "CH11 - IP-adressen per groep". Het blok is geen subnet (p5.2). |
| 3 | Adres van de Proxmox-VM | We controleren het in stap 5. Ligt het buiten het blok, dan wijzigen we het niet en documenteren we het als afwijking. `.150` houden we vrij. | P5.2 wil het in het blok, maar p4.1 verbiedt ons de managementinterface of uplink te wijzigen. |
| 4 | Gateway en lab-DNS | We lezen ze af op de Proxmox-host (stap 5). | Dat zijn de netwerkgegevens van het lab (p4.2). |
| 5 | Jellyfin SSO-plugin | We nemen de recentste stabiele versie van `9p4/jellyfin-plugin-sso` die past bij onze Jellyfin-versie, en zetten die vast. | Er is ons geen goedgekeurde versie meegedeeld (p6.8). |
| 6 | Wereldkaart | Eén keer een beperkte statische kaart genereren en die met een lichte webcontainer aanbieden. Er draait geen renderer in de omgeving. | Dat is de eerste toegelaten optie in p6.10, en die vraagt geen voorafgaande goedkeuring. |
| 7 | Publieke labzijde | "Publiek" = elke client in het labnet `10.20.0.0/16` zonder Tailscale en zonder login. We testen vanaf de Proxmox-host. | P3.4 en p6.5 vragen dat we dit exact beschrijven. De Proxmox-host is maar een benadering van een echte gast; die beperking noteren we. |
| 8 | Minecraft-client | Ocean en Nicolas hebben allebei een gelicentieerde Minecraft Java-account. Nicolas is in de tests de playtester via Tailscale; Ocean de gebruiker zonder Minecraft-toegang. | P6.11 vraagt minstens één echte verbinding met een gelicentieerde client. |