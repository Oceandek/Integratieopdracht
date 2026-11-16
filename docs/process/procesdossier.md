# Procesdossier

Hoe de oplossing stap voor stap tot stand kwam (p9.1). Per laag: chronologie, ontwerpkeuzes met de reden, verworpen alternatieven of aannames, problemen en mislukte pogingen, de controle waarmee de laag "klaar" was, en verwijzingen naar commits, issues en test-ID's.

## VM's en Proxmox

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| 15/11/2026 | Ocean | **Stap 1: rollen en beslissingen.** We zijn met twee, dus we verdeelden de drie rollen uit p4 over twee personen: Ocean doet netwerk, infrastructuur, VPN en Minecraft, Nicolas doet Traefik, Authentik en de webapps. Authentik is het grootste onderdeel (17 van de 80 punten) en vraagt veel tijd. Om het werk eerlijk te verdelen, neemt Ocean naast netwerk en VPN ook alle infrastructuur en de firewall op zich, zodat Nicolas zich vanaf week 8 op Authentik kan concentreren. | Alternatief: Minecraft bij Nicolas, verworpen omdat Minecraft vooral netwerk en Tailscale is. Aannames: de open punten uit de opdracht (scope, Proxmox-adres, versie van de SSO-plugin, kaartoptie, publieke labzijde) hebben we als beslissingen en aannames vastgelegd in de charter, telkens met de paragraaf als reden. | We wisten eerst niet of Nicolas een gelicentieerde Minecraft-client had (nodig voor de playtester-test, p6.11). Charter en risico R02 eerst met "na te vragen" opgesteld; na bevestiging van Nicolas beide bijgestuurd in een aparte commit. | Charter bevat rollen, scope, planning, afspraken, Definition of Done en 8 beslissingen; risicoregister R01-R05; bijdragenota's voor beide studenten. | `3abf633`, `d685999`, `bf7920e`, `4cb7078`, `76eb8e9`, issue #1, PR #9 |
| 16/11/2026 | Ocean | **Stap 5: Proxmox verkennen.** Via NetBird ingelogd op de Proxmox-host en alleen leescommando's gedaan (`pveversion`, `nproc`, `free`, `pvesm`, `ip`, `qm list`) om te weten wat er al staat en wat de harde grenzen zijn (p4.1). Gevonden: Proxmox VE 9.2.2, 5 cores, 14 GiB RAM zonder swap, ZFS-opslag `local-zfs` met ± 67 GiB vrij, ZFS-cache max 1,3 GiB, `vmbr0` met `10.20.27.6/24`, gateway en DNS `10.20.0.1`, nog geen VM's. De managementinterface, `vmbr0`/`ens18` en de netwerkinstellingen van de host wijzigen we niet (p4.1), en op de host draaien geen applicaties. | Aanname: 14 GiB is de 15 GB uit p4.1 (andere eenheid), dus geen afwijking. Omdat er geen swap is, plannen we zonder ballooning of overcommit en houden we RAM vrij voor de ZFS-cache. | Het adres van de Proxmox-VM (`10.20.27.6`) ligt buiten ons groepsblok `10.20.27.150-159`, terwijl p5.2 vraagt dat het erbinnen ligt. Hypothese: de docent heeft de management-IP's los van de groepsblokken uitgedeeld. We mogen de managementinterface niet wijzigen (p4.1), dus we laten het adres staan, documenteren het als afwijking (charter, beslissing 3) en houden `.150` vrij. | Alle waarden genoteerd in `proxmox/network-plan.md` met de ruwe uitvoer (zonder wachtwoord); 5 cores, ± 15 GB RAM, ± 72 GB opslag en `vmbr0` bevestigd. | `d0273ea`, issue #5, issue #10 (afwijking) |
| 16/11/2026 | Ocean | **Stap 9: Debian-template.** Het officiële Debian 13-cloudimage (`genericcloud`, trixie) gedownload, de SHA-512-checksum gecontroleerd, en er template VM 9000 (`debian13-tpl`) van gemaakt: 1 vCPU, 1024 MB, ballooning uit, disk op `local-zfs`, cloud-init-drive en seriële console. De checksum controleren we omdat we een image van het internet als basis voor alle VM's gebruiken: zo weten we dat het bestand volledig en ongewijzigd is. Eén template met cloud-init maakt de drie VM's identiek en reproduceerbaar (p6.1). | Alternatieven: drie keer installeren met de ISO (meer werk, kans op verschillen) of de `generic`-variant (extra drivers voor fysieke hardware die we niet nodig hebben). Zie ADR 0001. Aanname: `latest` verandert in de tijd, dus we noteren de datum en het begin van de SHA-512. | Geen technisch probleem bij het bouwen. Wel een bewuste keuze: `SHA512SUMS` kwam via HTTPS van dezelfde server, maar de GPG-handtekening (`SHA512SUMS.sign`) hebben we niet gecontroleerd. In een labo aanvaarden we dat als restrisico; het staat in ADR 0001. | `sha512sum -c SHA512SUMS` gaf `OK`; `qm config 9000` toont `template: 1`. | `b873fec`, issue #11 |

## Netwerk en firewall

| Datum | Wie | Wat / waarom | Alternatief of aanname | Probleem, hypothese en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|---|
| 16/11/2026 | Ocean | **Stap 6: IP-plan en resourcebudget.** IP-plan gemaakt: edge01 `.151`, media01 `.152`, game01 `.153`, `.150` vrij gehouden voor de Proxmox-VM (p5.2), `.154-.159` reserve. Alle VM's krijgen het labmasker `/16` met gateway `10.20.0.1`: het blok van tien adressen is een administratieve grens, geen subnet (p5.2). Daarnaast een resourcebudget per VM (vCPU, RAM, disk) zonder ballooning, omdat de host geen swap heeft (p4.1). | Alternatief: een `/28` of `/29` rond ons blok, verworpen omdat de gateway `10.20.0.1` dan buiten het subnet valt. Disks: de maxima uit p5.1 (10/28/12 GiB) verworpen; we kozen 8/24/12 GiB. | Met de maximale disks bleef er op `local-zfs` maar ± 14,1 GiB (15,1 GB) vrij: net op de grens van 15 GB die vrij moet blijven, zonder marge voor een tijdelijke snapshot, omdat ZFS de volledige diskgrootte meteen reserveert. Oplossing: kleinere disks (p5.1 noemt een maximum), zodat er ± 20 GiB vrij blijft. Nieuw risico R06 (adresconflict) toegevoegd. | Conflictcontrole vanaf de Proxmox-host: geen enkel adres van `.150-.159` antwoordde op ping, en `ip neigh` toonde voor geen enkel adres een MAC-adres. Budget: 5 vCPU, 10,5 GiB RAM, ± 2,2 GiB over voor de host, ± 20 GiB disk vrij. | `0358deb`, `2f50453`, issue #6 |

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
| 16/11/2026 | Ocean | **Stap 4: testmatrix en testidentiteiten (deel S1).** De testmatrix bestaat al vanaf week 1, zodat we elke test meteen kunnen noteren met preconditie, identiteit en bewijs, en niet achteraf moeten reconstrueren wat we deden (p7). Bovenaan de matrix een sectie *Testtoestellen en testidentiteiten* gezet: met twee studenten speelt één persoon soms meerdere rollen, en per test moet controleerbaar zijn met welk toestel en welke identiteit getest werd (p6.4). Eigen naam en rol in de teamtabel van de README. Voor SSH gebruik ik mijn bestaande `id_ed25519` (niet overschreven). | Alternatief: de tests pas aan het einde uitschrijven, verworpen omdat je dan resultaten en toestellen vergeet. Aanname: de echte Tailscale-logins staan als placeholder in Git (`<S1_LOGIN>`, `<S2_LOGIN>`), zoals in de Tailscale-policy. Mijn testtoestel `T-IT1` krijgt de Tailscale-client pas later. | We hadden het S1-deel van stap 4 eerst overgeslagen, omdat de infrastructuurstappen vooruitliepen. We merkten het aan de placeholder `<naam S1>` in de README. Oplossing: alsnog in een eigen branch. Verwacht probleem: de rijen van S1 en S2 in de teamtabel staan onder elkaar, dus de tweede merge (stap 3 van Nicolas) geeft waarschijnlijk een conflict; dan beide rijen behouden. Ook de notatie gelijkgetrokken: `§7` werd `(p7)`, zoals in de rest van de repo. | De 28 test-ID's in de matrix automatisch vergeleken met de tabel in p7: identiek. De sectie staat boven de matrix. De README toont mijn naam en een link naar mijn bijdragenota. | `f36bf1f`, `b5a5775`, issue #4 (eigen controle, geen test-ID uit p7) |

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
| Proxmox VE-documentatie (`pveversion`, `pvesm`, `qm`) | de leescommando's om de host te verkennen (stap 5) | alleen gelezen, niets gewijzigd op de host | controle in stap 5 (waarden in `proxmox/network-plan.md`) |
| Debian cloud images (`cloud.debian.org`, trixie) | het officiële `genericcloud`-image en `SHA512SUMS` als basis voor de template (stap 9) | eigen template VM 9000 met onze resources en `local-zfs`; versie vastgelegd met datum en SHA-512 | checksum `OK`, klonen starten (stap 10) |
| Proxmox VE-documentatie over cloud-init | hoe je een cloudimage als template gebruikt (`qm set` met cloud-init-drive en seriële console) | eigen waarden: VM-ID's, `local-zfs`, `/16`, gateway en DNS `10.20.0.1`, gebruiker `ocean` | `qm config 9000` toont `template: 1` |

## Reflectie (team)

_Wat zouden we achteraf anders of beter doen? (week 11)_

## Slotvraag (p15)

_Waarom hebben de publieke uitnodigingspagina, Jellyfin, de groepsgebonden wereldkaart en Minecraft verschillende beveiligingslagen nodig, en hoe voorkomen we dat registratie, VPN-toegang, een reverse proxy of een geslaagde login onbedoeld te veel vertrouwen geeft? (antwoord in stap 50)_
