# Procesdossier

Hoe de oplossing stap voor stap tot stand kwam (p9.1). Per laag: chronologie, ontwerpkeuzes met de reden, verworpen alternatieven of aannames, problemen en mislukte pogingen, de controle waarmee de laag "klaar" was, en verwijzingen naar commits, issues en test-ID's.

## VM's en Proxmox

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| 15/11/2026 | Ocean | **Stap 1: rollen en beslissingen.** We zijn met twee, dus we verdeelden de drie rollen uit p4 over twee personen: Ocean doet netwerk, infrastructuur, VPN en Minecraft, Nicolas doet Traefik, Authentik en de webapps. Authentik is het grootste onderdeel (17 van de 80 punten) en vraagt veel tijd. Om het werk eerlijk te verdelen, neemt Ocean naast netwerk en VPN ook alle infrastructuur en de firewall op zich, zodat Nicolas zich vanaf week 8 op Authentik kan concentreren. | Alternatief: Minecraft bij Nicolas, verworpen omdat Minecraft vooral netwerk en Tailscale is. Aannames: de open punten uit de opdracht (scope, Proxmox-adres, versie van de SSO-plugin, kaartoptie, publieke labzijde) hebben we als beslissingen en aannames vastgelegd in de charter, telkens met de paragraaf als reden. | We wisten eerst niet of Nicolas een gelicentieerde Minecraft-client had (nodig voor de playtester-test, p6.11). Charter en risico R02 eerst met "na te vragen" opgesteld; na bevestiging van Nicolas beide bijgestuurd in een aparte commit. | Charter bevat rollen, scope, planning, afspraken, Definition of Done en 8 beslissingen; risicoregister R01-R05; bijdragenota's voor beide studenten. | `3abf633`, `d685999`, `bf7920e`, `4cb7078`, `76eb8e9`, issue #1, PR #9 |

## Netwerk en firewall

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| | | | | | | |

## VPN (Tailscale)

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| 16/11/2026 | Ocean | **Stap 20: tailnet aanmaken.** Een nieuwe project-tailnet `pixelpeak-groep6.org.github`, gekoppeld aan een GitHub-organisatie (optie A). De opdracht vraagt één gecontroleerde project-tailnet met een eigen identiteit per persoon en geen gedeelde accounts (p6.4). Toegang = lid zijn van de GitHub-organisatie, dus Nicolas komt erbij met zijn eigen GitHub-account. Ocean is beheerder, Nicolas reservebeheerder. | Alternatief: de persoonlijke tailnet `oceandek.github` uit workshop Ch6 hergebruiken (optie B). Verworpen omdat daar nog `vm1` en `vm2` staan, met een subnetroute naar `10.20.0.0/16`, en subnetroutes zijn verboden (p6.4). Aanname: de Enterprise-proefperiode van 14 dagen valt daarna terug op het gratis plan; we gebruiken alleen functies die daar ook in zitten. | Bij de eerste login opende Tailscale meteen de oude persoonlijke tailnet. Hypothese: Tailscale had nog geen toegang tot de GitHub-organisatie, dus kon het alleen de persoonlijke tailnet tonen. Oplossing: op GitHub bij *Organization access* **Grant** gegeven voor `pixelpeak-groep6` (de knop *Authorize* bleef eerst even grijs omdat Tailscale al toegang had tot het account), daarna opnieuw aangemeld en de tailnet `pixelpeak-groep6` gekozen. De andere organisaties bewust niet aangeraakt. | De tailnet bestaat, Ocean is Owner, Nicolas is lid via de organisatie (later Admin, stap 21). `docs/access/tailscale-policy.md` beschrijft het beheer en de keuze. | `3671f52`, issue #15 |

## DNS

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| | | | | | | |

## Game (Minecraft en wereldkaart)

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| | | | | | | |

## Reverse proxy (Traefik)

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| | | | | | | |

## Identity (Authentik)

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| | | | | | | |

## Applicaties (Jellyfin, adminapp, uitnodigingspagina)

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| | | | | | | |

## Tests

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| 15/11/2026 | Ocean | **Stap 2: repo en werkwijze.** Privé repo met de basisstructuur, labels, milestones Week 1-12, projectbord en issues per stap. Ruleset `main-bescherming` op `main`: altijd via een PR met 1 approval van de andere student, alleen merge commits, verwijderen en force push geblokkeerd. Alleen merge commits omdat zo elke kleine commit zichtbaar blijft in de historiek: kleine, betekenisvolle commits (p4) die samen een controleerbaar verhaal vormen (p1). Een pre-commit-hook (`scripts/pre-commit`) blokkeert `.env`-bestanden en duidelijke secrets voor ze in Git komen (p10). | Alternatief: squash merging, verworpen omdat de kleine commits dan verdwijnen. Alleen `.gitignore` volstaat niet: die houdt `.env` tegen, maar geen wachtwoord dat per ongeluk in een ander bestand staat. Daarom de hook als tweede laag. | De eerste commit met de basisstructuur was al rechtstreeks op `main` gepusht voor de ruleset bestond. Die commit bevat geen secrets, dus we lieten hem staan in plaats van de historiek te herschrijven met een force push. Vanaf dan alles via PR. Risico bij de hook: met CRLF-regeleinden blokkeert hij alles; het bestand daarom met LF gemaakt en gecontroleerd. Bij het committen van deze dossierrij blokkeerde de hook onze eigen commit, omdat de testwaarde van de negatieve test er letterlijk in stond. Hypothese: de regex ziet elke wachtwoordvariabele met een ingevulde waarde als secret, ook in documentatie. Oplossing: in het dossier een placeholder gebruiken; de hook niet omzeilen. | Negatieve test: een commit met `PG_PASS=<nepwaarde>` werd geblokkeerd (STOP). Positieve test: de commit van de hook zelf lukte. `git check-ignore -v edge01/.env` toont `.gitignore:3:*.env`. | `073304b`, `d409d85`, `d9b5f87`, issue #2 (eigen controle, geen test-ID uit p7) |

## Bronnen

Wat we uit de workshops of documentatie hergebruiken, vermelden we hier: wat we overnamen, wat we aanpasten aan onze architectuur en met welke test we het opnieuw controleerden. De kolommen vullen we aan zodra we iets hergebruiken.

| Bron | Wat hergebruikt | Wat aangepast aan onze architectuur | Hertest (test-ID) |
|---|---|---|---|
| Workshop Ch5: VPN-concepten | _nog niet_ | | |
| Workshop Ch6: VPN-policy en routed access | _nog niet_ | | |
| Workshop Ch7: VPN-security, NAT traversal en zichtbaarheid | _nog niet_ | | |
| Workshop Ch8: reverse proxies | _nog niet_ | | |
| Workshop Ch9: Authentik en identity providers | _nog niet_ | | |
| Workshop Ch10: identity-aware access met Traefik en Authentik | _nog niet_ | | |

## Reflectie (team)

_Wat zouden we achteraf anders of beter doen? (week 11)_

## Slotvraag (p15)

_Waarom hebben de publieke uitnodigingspagina, Jellyfin, de groepsgebonden wereldkaart en Minecraft verschillende beveiligingslagen nodig, en hoe voorkomen we dat registratie, VPN-toegang, een reverse proxy of een geslaagde login onbedoeld te veel vertrouwen geeft? (antwoord in stap 50)_
