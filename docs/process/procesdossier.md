# Procesdossier

Hoe de oplossing stap voor stap tot stand kwam (p9.1). Per laag: chronologie, ontwerpkeuzes met de reden, verworpen alternatieven of aannames, problemen en mislukte pogingen, de controle waarmee de laag "klaar" was, en verwijzingen naar commits, issues en test-ID's.

## VM's en Proxmox

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| 15/11/2026 | Ocean | **Stap 1: rollen en beslissingen.** We zijn met twee, dus we verdeelden de drie rollen uit p4 over twee personen: Ocean doet netwerk, infrastructuur, VPN en Minecraft, Nicolas doet Traefik, Authentik en de webapps. Authentik is het grootste onderdeel (17 van de 80 punten) en vraagt veel tijd. Om het werk eerlijk te verdelen, neemt Ocean naast netwerk en VPN ook alle infrastructuur en de firewall op zich, zodat Nicolas zich vanaf week 8 op Authentik kan concentreren. | Alternatief: Minecraft bij Nicolas, verworpen omdat Minecraft vooral netwerk en Tailscale is. Aannames: de open punten uit de opdracht (scope, Proxmox-adres, versie van de SSO-plugin, kaartoptie, publieke labzijde) hebben we als beslissingen en aannames vastgelegd in de charter, telkens met de paragraaf als reden. | We wisten eerst niet of Nicolas een gelicentieerde Minecraft-client had (nodig voor de playtester-test, p6.11). Charter en risico R02 eerst met "na te vragen" opgesteld; na bevestiging van Nicolas beide bijgestuurd in een aparte commit. | Charter bevat rollen, scope, planning, afspraken, Definition of Done en 8 beslissingen; risicoregister R01-R05; bijdragenota's voor beide studenten. | `3abf633`, `d685999`, `bf7920e`, `4cb7078`, `76eb8e9`, issue #1, PR #9 |
| 16/11/2026 | Ocean | **Stap 5: Proxmox verkennen.** Via NetBird ingelogd op de Proxmox-host en alleen leescommando's gedaan (`pveversion`, `nproc`, `free`, `pvesm`, `ip`, `qm list`) om te weten wat er al staat en wat de harde grenzen zijn (p4.1). Gevonden: Proxmox VE 9.2.2, 5 cores, 14 GiB RAM zonder swap, ZFS-opslag `local-zfs` met ± 67 GiB vrij, ZFS-cache max 1,3 GiB, `vmbr0` met `10.20.27.6/24`, gateway en DNS `10.20.0.1`, nog geen VM's. De managementinterface, `vmbr0`/`ens18` en de netwerkinstellingen van de host wijzigen we niet (p4.1), en op de host draaien geen applicaties. | Aanname: 14 GiB is de 15 GB uit p4.1 (andere eenheid), dus geen afwijking. Omdat er geen swap is, plannen we zonder ballooning of overcommit en houden we RAM vrij voor de ZFS-cache. | Het adres van de Proxmox-VM (`10.20.27.6`) ligt buiten ons groepsblok `10.20.27.150-159`, terwijl p5.2 vraagt dat het erbinnen ligt. Hypothese: de docent heeft de management-IP's los van de groepsblokken uitgedeeld. We mogen de managementinterface niet wijzigen (p4.1), dus we laten het adres staan, documenteren het als afwijking (charter, beslissing 3) en houden `.150` vrij. | Alle waarden genoteerd in `proxmox/network-plan.md` met de ruwe uitvoer (zonder wachtwoord); 5 cores, ± 15 GB RAM, ± 72 GB opslag en `vmbr0` bevestigd. | `d0273ea`, issue #5, issue #10 (afwijking) |
| 16/11/2026 | Ocean | **Stap 9: Debian-template.** Het officiële Debian 13-cloudimage (`genericcloud`, trixie) gedownload, de SHA-512-checksum gecontroleerd, en er template VM 9000 (`debian13-tpl`) van gemaakt: 1 vCPU, 1024 MB, ballooning uit, disk op `local-zfs`, cloud-init-drive en seriële console. De checksum controleren we omdat we een image van het internet als basis voor alle VM's gebruiken: zo weten we dat het bestand volledig en ongewijzigd is. Eén template met cloud-init maakt de drie VM's identiek en reproduceerbaar (p6.1). | Alternatieven: drie keer installeren met de ISO (meer werk, kans op verschillen) of de `generic`-variant (extra drivers voor fysieke hardware die we niet nodig hebben). Zie ADR 0001. Aanname: `latest` verandert in de tijd, dus we noteren de datum en het begin van de SHA-512. | Geen technisch probleem bij het bouwen. Wel een bewuste keuze: `SHA512SUMS` kwam via HTTPS van dezelfde server, maar de GPG-handtekening (`SHA512SUMS.sign`) hebben we niet gecontroleerd. In een labo aanvaarden we dat als restrisico; het staat in ADR 0001. | `sha512sum -c SHA512SUMS` gaf `OK`; `qm config 9000` toont `template: 1`. | `b873fec`, issue #11 |
| 16/11/2026 | Ocean | **Stap 10: drie VM's klonen.** edge01 (101), media01 (102) en game01 (103) als volledige klonen van template 9000 gemaakt, met één kleine shellfunctie `mkvm` die voor elke VM dezelfde commando's uitvoert: klonen, vCPU en RAM volgens het resourcebudget, ballooning uit, autostart aan, disk vergroten, en via cloud-init het IP-adres (`/16`, gateway en DNS `10.20.0.1`) en mijn eigen gebruiker `ocean` met mijn eigen SSH-sleutel. Zo zijn de drie VM's gelijk opgebouwd en kan iemand anders ze met dezelfde commando's opnieuw maken (p6.1). Op mijn laptop een `~\.ssh\config` met de drie VM's. Alles staat in `proxmox/vm-inventory.md`. | Alternatief: *linked clones* (sneller en minder opslag), verworpen omdat ze afhankelijk blijven van de template; volledige klonen staan los. Aanname: de gebruiker `nicolas` komt pas in stap 11 (baseline), omdat zijn publieke sleutel er nog niet was. NIC-naam en OS-versie vul ik pas in stap 11 in, als ik op de VM's ingelogd ben. | Bij de controle met ping antwoordden `.151` en `.152`, maar `.153` (game01) niet. Hypothese: game01 was als laatste gestart en nog bezig met de eerste boot (cloud-init vergroot de disk, maakt de SSH-hostkeys en zet het netwerk). Oplossing: een minuut gewacht en opnieuw gepingd: 3 van 3 antwoorden. Geleerd: na `qm start` eerst de eerste boot laten afwerken voor je controleert. | `qm list` toont 101-103 als `running`; ping naar `.151`, `.152` en `.153` geeft 3 keer `up`; `ssh edge01 hostname` vanaf mijn laptop geeft `edge01`. | `53a8ba9`, issue #12 |

## Netwerk en firewall

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| 16/11/2026 | Ocean | **Stap 6: IP-plan en resourcebudget.** IP-plan gemaakt: edge01 `.151`, media01 `.152`, game01 `.153`, `.150` vrij gehouden voor de Proxmox-VM (p5.2), `.154-.159` reserve. Alle VM's krijgen het labmasker `/16` met gateway `10.20.0.1`: het blok van tien adressen is een administratieve grens, geen subnet (p5.2). Daarnaast een resourcebudget per VM (vCPU, RAM, disk) zonder ballooning, omdat de host geen swap heeft (p4.1). | Alternatief: een `/28` of `/29` rond ons blok, verworpen omdat de gateway `10.20.0.1` dan buiten het subnet valt. Disks: de maxima uit p5.1 (10/28/12 GiB) verworpen; we kozen 8/24/12 GiB. | Met de maximale disks bleef er op `local-zfs` maar ± 14,1 GiB (15,1 GB) vrij: net op de grens van 15 GB die vrij moet blijven, zonder marge voor een tijdelijke snapshot, omdat ZFS de volledige diskgrootte meteen reserveert. Oplossing: kleinere disks (p5.1 noemt een maximum), zodat er ± 20 GiB vrij blijft. Nieuw risico R06 (adresconflict) toegevoegd. | Conflictcontrole vanaf de Proxmox-host: geen enkel adres van `.150-.159` antwoordde op ping, en `ip neigh` toonde voor geen enkel adres een MAC-adres. Budget: 5 vCPU, 10,5 GiB RAM, ± 2,2 GiB over voor de host, ± 20 GiB disk vrij. | `0358deb`, `2f50453`, issue #6 |
| 16/11/2026 | Ocean | **Stap 16: zones en toegangsregelmatrix (deel S1).** Zeven zones en de stromen F01-F13 in `docs/network/zones-access-matrix.md`, elk met bron, doel, poort, actie, reden, enforcement point en test-ID (p6.3). Alles wat niet expliciet toegelaten is, wordt geweigerd (deny by omission). De matrix is de basis voor de firewall (stap 18) en de Tailscale-policy (stap 22). Daarnaast de sectie *Proxmox-netwerken*: één VirtIO-NIC per VM op `vmbr0`, geen extra bridge of VLAN (p5.2). Het moeilijkst waren F04 en F06 ("alles behalve edge01 naar de backends"): Docker publiceert poorten met eigen NAT-regels, die het verkeer omleiden vóór de gewone input-regels van de firewall. Daarom staat als enforcement point "nftables (prerouting)". | Alternatief: zones scheiden met aparte bridges of VLAN's, verworpen omdat p5.2 dat verbiedt; de scheiding gebeurt met nftables, de Tailscale-policy en Authentik. Aanname: F14-F18 (database, groepsautorisatie, Guest en Staff naar beheer) voegt Nicolas toe na de merge van deze PR, om een merge-conflict te vermijden. | Geen probleem bij het schrijven. Aandachtspunt voor stap 18: controleren dat een gepubliceerde Docker-poort op media01 echt geweigerd wordt vanaf een ander toestel dan edge01, en niet alleen in de regels staat. | 13 stromen, elk met alle kolommen; controletabel tegen de minimale policy van p6.3 (elke regel komt in minstens één stroom terug). Op de host: elke VM heeft één `net0` op `vmbr0`, en `vmbr0` is de enige bridge. | `18e3a1c`, `7f32211`, issue #16 |

## VPN (Tailscale)

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| 16/11/2026 | Ocean | **Stap 20: tailnet aanmaken.** Een nieuwe project-tailnet `pixelpeak-groep6.org.github`, gekoppeld aan een GitHub-organisatie (optie A). De opdracht vraagt één gecontroleerde project-tailnet met een eigen identiteit per persoon en geen gedeelde accounts (p6.4). Toegang = lid zijn van de GitHub-organisatie, dus Nicolas komt erbij met zijn eigen GitHub-account. Ocean is beheerder, Nicolas reservebeheerder. | Alternatief: de persoonlijke tailnet `oceandek.github` uit workshop Ch6 hergebruiken (optie B). Verworpen omdat daar nog `vm1` en `vm2` staan, met een subnetroute naar `10.20.0.0/16`, en subnetroutes zijn verboden (p6.4). Aanname: de Enterprise-proefperiode van 14 dagen valt daarna terug op het gratis plan; we gebruiken alleen functies die daar ook in zitten. | Bij de eerste login opende Tailscale meteen de oude persoonlijke tailnet. Hypothese: Tailscale had nog geen toegang tot de GitHub-organisatie, dus kon het alleen de persoonlijke tailnet tonen. Oplossing: op GitHub bij *Organization access* **Grant** gegeven voor `pixelpeak-groep6` (de knop *Authorize* bleef eerst even grijs omdat Tailscale al toegang had tot het account), daarna opnieuw aangemeld en de tailnet `pixelpeak-groep6` gekozen. De andere organisaties bewust niet aangeraakt. | De tailnet bestaat, Ocean is Owner, Nicolas is lid via de organisatie (later Admin, stap 21). `docs/access/tailscale-policy.md` beschrijft het beheer en de keuze. | `3671f52`, issue #15 |
| 16/11/2026 | Ocean | **Stap 22: Tailscale-policy.** De standaardpolicy van de nieuwe tailnet volledig vervangen door een eigen policy met twee regels: elk tailnetlid naar DNS en Traefik op `tag:edge` (F02), en alleen `group:minecraft` naar TCP/25565 op `tag:game` (F08). Al de rest is deny by omission (p6.3, p6.4). Een `tests`-blok met positieve en negatieve tests per gebruiker, omdat Tailscale die bij elke Save uitvoert: een policy die verboden toegang toelaat, kan dan niet eens opgeslagen worden. | Alternatief: de standaardpolicy laten staan en er regels bij zetten, verworpen omdat regels optellen en de allow-all dan alles openlaat. Tailscale SSH (stond standaard aan) verworpen: SSH loopt alleen via het labnet (ADR 0004). Aanname: de tags bestaan al in de policy voor de VM's erin zitten (stap 23); de tests werken op de tags, niet op echte nodes. | De standaardpolicy bevatte een `grants`-regel van `*` naar `*` (iedereen mag alles) en een `ssh`-blok voor Tailscale SSH. We hebben die eerst bekeken en genoteerd, en daarna volledig vervangen. De nieuwe policy werd bij de eerste Save aanvaard: alle tests slaagden, er was geen aanpassing aan `proto` nodig. | Save gelukt (= alle tests in het `tests`-blok slagen). De policy staat met placeholders in `docs/access/tailscale-policy.md`; ADR 0004 legt de keuzes uit. | `0609f35`, `133f8fa`, issue #18 |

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
| Workshop Ch6: VPN-policy en routed access | de opbouw van een Tailscale-policy: tags op nodes met `tagOwners`, een smalle `dst` per regel, en een `tests`-blok met accept- en deny-tests (stap 22) | geen subnetrouter (de workshop gebruikte er een, p6.4 verbiedt het); `group:minecraft` alleen naar TCP/25565 op `tag:game`; iedereen alleen naar DNS en Traefik op `tag:edge`; allow-all en Tailscale SSH verwijderd | `tests`-blok slaagt bij Save; later `VPN-02`, `VPN-03`, `VPN-04` |
| Workshop Ch7: VPN-security, NAT traversal en zichtbaarheid | _nog niet_ | | |
| Workshop Ch8: reverse proxies | _nog niet_ | | |
| Workshop Ch9: Authentik en identity providers | _nog niet_ | | |
| Workshop Ch10: identity-aware access met Traefik en Authentik | _nog niet_ | | |
| Proxmox VE-documentatie (`pveversion`, `pvesm`, `qm`) | de leescommando's om de host te verkennen (stap 5) | alleen gelezen, niets gewijzigd op de host | controle in stap 5 (waarden in `proxmox/network-plan.md`) |
| Debian cloud images (`cloud.debian.org`, trixie) | het officiële `genericcloud`-image en `SHA512SUMS` als basis voor de template (stap 9) | eigen template VM 9000 met onze resources en `local-zfs`; versie vastgelegd met datum en SHA-512 | checksum `OK`, klonen starten (stap 10) |
| Proxmox VE-documentatie over cloud-init | hoe je een cloudimage als template gebruikt (`qm set` met cloud-init-drive en seriële console) | eigen waarden: VM-ID's, `local-zfs`, `/16`, gateway en DNS `10.20.0.1`, gebruiker `ocean` | `qm config 9000` toont `template: 1` |

## Reflectie (team)

_Wat zouden we achteraf anders of beter doen? (week 11)_

## Slotvraag (p15)

_Waarom hebben de publieke uitnodigingspagina, Jellyfin, de groepsgebonden wereldkaart en Minecraft verschillende beveiligingslagen nodig, en hoe voorkomen we dat registratie, VPN-toegang, een reverse proxy of een geslaagde login onbedoeld te veel vertrouwen geeft? (antwoord in stap 50)_
