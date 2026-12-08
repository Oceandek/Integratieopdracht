# Tailscale: beheer, policy en toegang

## Beheer

| Wat | Keuze |
|---|---|
| Tailnet | `pixelpeak-groep6.org.github`: een aparte tailnet voor dit project, gekoppeld aan de GitHub-organisatie `pixelpeak-groep6` |
| Beheerder | Ocean (S1), GitHub-account `Oceandek` |
| Reservebeheerder | Nicolas (S2), GitHub-account `nicolashongerloot`, heeft de rol *Admin* sinds 16/11/2026 15:22 (configuratielog van Tailscale: *Update role for user*, door Ocean) |
| Leden | alleen de twee studenten, elk met een **eigen** GitHub-identiteit. Geen gedeelde accounts of inloggegevens (p6.4) |
| Toegang tot de tailnet | via lidmaatschap van de GitHub-organisatie `pixelpeak-groep6`; Ocean beheert dat lidmaatschap |

### Waarom een nieuwe tailnet (optie A)

De opdracht vraagt één gecontroleerde project-tailnet voor het team (p6.4). We hadden twee mogelijkheden:

- **A (gekozen): een nieuwe tailnet via een GitHub-organisatie.** De tailnet bevat alleen wat bij dit project hoort, de policy begint leeg, en na de opdracht is opkuisen eenvoudig. Nicolas komt erbij met zijn eigen GitHub-account, zonder gedeelde login.
- **B (verworpen): de persoonlijke tailnet van Ocean uit de workshop van Ch6 hergebruiken** (`oceandek.github`). Daar staan nog `vm1` en `vm2`, en `vm2` adverteert een subnetroute naar `10.20.0.0/16`. Subnetroutes en brede regels naar het labnetwerk zijn in deze opdracht verboden (p6.4). Hergebruik zou dus eerst opkuis vragen, en het risico geven dat oude regels of routes blijven hangen.

### Aandachtspunten

- **Proefperiode:** de nieuwe tailnet startte met een *Enterprise trial* van 14 dagen (vanaf 16/11/2026). We gingen ervan uit dat de tailnet daarna vanzelf terugvalt op het gratis plan. Dat klopte niet helemaal: op 30/11/2026 bleven de bestaande toestellen werken, maar een nieuw toestel (de schoollaptop) kon niet verbinden ("your trial has ended") tot we een plan kozen. We kozen het gratis *Personal*-plan, zonder betaalgegevens (issue #93). We gebruiken alleen functies die daarin zitten (tags, groepen in de policy, policy-tests, Split DNS, MagicDNS). Controle na de keuze: de laptop verbindt, `Resolve-DnsName jellyfin.pixelpeak.test` geeft `100.126.61.51`, en `tailscale status` op edge01 staat op `Running` met alle toestellen online. De policy is daarna opnieuw getest: `VPN-01` en `VPN-04` op 02/12/2026, `VPN-04` nog eens op 05/12/2026 (eindtest S2), allemaal PASS.
- **Oude tailnet:** de oude tailnet `oceandek.github` bestaat nog, met een subnetroute via `vm2`. Het toestel waarmee Ocean test, mag alleen in de project-tailnet aangemeld zijn. Die controle stond voor stap 24, maar die stap is overgeslagen (zie het procesdossier). Ze gebeurde op 07/12/2026 op de pc van Ocean: `tailscale switch --list` toont de project-tailnet `pixelpeak-groep6.org.github` als actief profiel (`*`); `oceandek.github` staat er niet meer bij, alleen een tweede, persoonlijk profiel dat niet actief is. `tailscale status` toont alleen toestellen van de project-tailnet: geen `vm1` of `vm2`, dus ook geen route via `vm2`. Tailscale gebruikt altijd maar één profiel tegelijk. Op de VM's zelf staat `--accept-routes=false` (`"RouteAll": false`, controle van 19/11/2026) en adverteert geen enkele node routes (hercontrole van 04/12/2026), allebei in `docs/network/ip-plan.md`.

## Policy

De policy staat in de admin console (*Access controls*) van de tailnet. Ingevoerd op 16/11/2026 (stap 22), aangescherpt op 27/11/2026 (stap 29, zie *Aanscherping* hieronder). In de policy hieronder staan de logins als placeholder: `<S1_LOGIN>` = het GitHub-account van Ocean, `<S2_LOGIN>` = dat van Nicolas (zie *Beheer* hierboven). In de console staan de echte logins.

```jsonc
{
  "groups": {
    "group:minecraft": ["<S2_LOGIN>"]
  },
  "tagOwners": {
    "tag:edge":  ["autogroup:admin"],
    "tag:media": ["autogroup:admin"],
    "tag:game":  ["autogroup:admin"]
  },
  "acls": [
    // R-TS-01 (F02): elk tailnetlid -> DNS (TCP en UDP 53) en Traefik (alleen TCP 80) op edge01. Authentik beslist daarna.
    { "action": "accept", "src": ["autogroup:member"], "proto": "tcp", "dst": ["tag:edge:53,80"] },
    { "action": "accept", "src": ["autogroup:member"], "proto": "udp", "dst": ["tag:edge:53"] },
    // R-TS-02 (F08): alleen de Minecraft-groep -> TCP/25565 op game01.
    { "action": "accept", "src": ["group:minecraft"], "proto": "tcp", "dst": ["tag:game:25565"] }
    // Al de rest: deny by omission (F09, F12, F13).
  ],
  "tests": [
    { "src": "<S2_LOGIN>", "accept": ["tag:edge:80", "tag:edge:53", "tag:game:25565"],
      "deny": ["tag:game:22", "tag:game:8082", "tag:game:25575", "tag:media:22", "tag:media:8096",
               "tag:media:9000", "tag:media:5432", "tag:edge:22"] },
    { "src": "<S1_LOGIN>", "accept": ["tag:edge:80", "tag:edge:53"],
      "deny": ["tag:game:25565", "tag:game:22", "tag:game:8082", "tag:media:8096", "tag:media:9000", "tag:edge:22"] },
    { "src": "<S1_LOGIN>", "proto": "udp", "accept": ["tag:edge:53"], "deny": ["tag:edge:80"] }
  ]
}
```

### Regels en reden

| Regel | Bron | Doel | Reden | Stroom / test |
|---|---|---|---|---|
| R-TS-01 | elk tailnetlid (`autogroup:member`) | `tag:edge` TCP 53 en 80, UDP 53 | iedere tailnetgebruiker mag de interne DNS en Traefik bereiken; dat geeft nog geen applicatierechten, want Authentik beslist daarna (p6.4) | F02, `VPN-01`, `DNS-01` |
| R-TS-02 | `group:minecraft` | `tag:game` TCP/25565 | de enige gebruikersautorisatie in Tailscale: alleen playtesters bereiken Minecraft (p6.4) | F08, `VPN-02` |
| (geen regel) | iedereen | al de rest, ook SSH en de backends | deny by omission: lid zijn van de tailnet geeft geen toegang tot alle nodes of poorten (p6.3) | F09, F12, F13, `VPN-03`, `VPN-04` |

- **Tags op nodes, de groep op gebruikers** (p6.4). Alleen admins (`autogroup:admin`) mogen een tag aan een node geven.
- **Verwijderd:** de standaard `grants`-regel van `*` naar `*` (iedereen mag alles) en het `ssh`-blok (Tailscale SSH). Regels tellen op, dus zolang de allow-all bestond, sloot de rest niets af. SSH loopt alleen via het labnet. Zie ADR 0004.
- **Het `tests`-blok** bevat positieve en negatieve tests per gebruiker (p6.4). Tailscale voert ze bij elke Save uit en weigert een policy die een test breekt. Bij de eerste Save slaagden alle tests.
- **Geen subnetroutes en geen exit node** (p6.4): geen enkele node adverteert routes.

### Aanscherping (stap 29, 27/11/2026)

Controle van de policy in de console: identiek aan de versie hierboven van stap 22. Geen `*`, geen `autogroup:internet`, geen `autoApprovers` (subnetroutes of exit node), geen `ssh`-blok. Toch twee zwakke plekken:

| | Voor (stap 22) | Na (stap 29) | Waarom |
|---|---|---|---|
| R-TS-01 | één regel zonder `proto` naar `tag:edge:53,80`: elk protocol op beide poorten, dus ook UDP/80 | twee regels: TCP 53 en 80, UDP alleen 53 | DNS gebruikt UDP en TCP op 53, Traefik alleen TCP op 80. UDP/80 hebben we niet nodig (least privilege, p6.3). |
| tests S2 | deny op 5 poorten | ook `tag:game:25575` (RCON), `tag:media:5432` (database), `tag:edge:22` | de poorten die sinds stap 18 en 27 bestaan, en SSH op edge01: lid zijn geeft er geen toegang toe |
| tests S1 | deny op 4 poorten | ook `tag:game:8082` (kaart), `tag:media:9000` (Authentik) | backends alleen via edge01, nooit rechtstreeks via de tailnet |
| test UDP | - | `proto: udp`: UDP/53 accept, UDP/80 deny | bewijst dat de opsplitsing van R-TS-01 werkt |

Bij Save voerde Tailscale alle tests uit; de policy werd aanvaard. Controle na de wijziging vanaf de laptop van S1: `nslookup jellyfin.pixelpeak.test 100.126.61.51` geeft `100.126.61.51` (UDP 53 werkt). `curl http://100.126.61.51/` geeft `000`, maar op edge01 luistert nog niets op poort 80 (`ss -tln`): Traefik start pas in stap 32. TCP/80 via de tailnet testen we daar met `VPN-01`.

## Split DNS

Ingesteld op 24/11/2026 in de admin console onder **DNS** (stap 26). Hoe CoreDNS per adres een ander antwoord geeft, staat in ADR 0005.

| Instelling | Waarde | Waarom |
|---|---|---|
| Nameserver (Custom) | `100.126.61.51`, het Tailscale-adres van edge01 | daar luistert het tailnetblok van CoreDNS, dat Tailscale-adressen teruggeeft |
| Restrict to domain | `pixelpeak.test` (Split DNS) | alleen onze namen gaan naar edge01, al de rest gebruikt gewoon de DNS van de client |
| MagicDNS | aan | de client stuurt de vragen naar de resolver van Tailscale (`100.100.100.100`), en die stuurt ze voor `pixelpeak.test` door naar edge01 |
| Global nameservers, Override DNS servers | niet ingesteld, uit | we willen de rest van het DNS-verkeer van een playtester niet via ons laten lopen |

De policy laat dit toe via R-TS-01 (elk tailnetlid naar `tag:edge` poort 53). Een playtester moet dus niets instellen op zijn pc: Tailscale aanzetten is genoeg. Op Windows maakt Tailscale daarvoor een NRPT-regel `.pixelpeak.test` naar `100.100.100.100` (controle: `Get-DnsClientNrptPolicy`).

**Valkuilen bij het testen op Windows:**

- `nslookup jellyfin.pixelpeak.test` (zonder server) vraagt het rechtstreeks aan de gewone DNS-server van de netwerkkaart en negeert de NRPT-regel. Dat gaf "Non-existent domain", terwijl Split DNS wel werkte. Gebruik `Resolve-DnsName`: dat volgt de regel zoals een browser.
- Omgekeerd: `Resolve-DnsName ... -Server 10.20.27.151` volgt de NRPT-regel **toch** zolang Tailscale aan staat, en gaf zo het Tailscale-adres in plaats van het labadres. Het labantwoord test je met `nslookup jellyfin.pixelpeak.test 10.20.27.151` of met `dig` op een VM.
- De juiste tailnet: de laptop zat eerst in een andere tailnet (persoonlijk account). Daar gelden onze Split DNS en policy niet. Controle: `tailscale status` toont `edge01`.

## Padanalyse en zichtbaarheid

Gemeten op 27/11/2026 (stap 29) zonder een pad af te dwingen: geen DERP-regio's uitgezet, geen poorten op een router opengezet, geen peer relay ingesteld (p6.4, p14). Publieke IP's staan hier als `x.x.x.x` (p10).

### Metingen

| # | Van → naar | NAT volgens `tailscale netcheck` | Pad volgens `tailscale ping` |
|---|---|---|---|
| 1 | pc thuis S1 (`T-IT1`, node `ocean`, achter de thuisrouter) → edge01 | pc: UDP aan, `MappingVariesByDestIP: false`, geen portmapping, dichtste DERP `ams` | 6 pings `via DERP(fra)`, geen direct pad |
| 2 | edge01 (lab, achter de campus-NAT) → pc thuis S1 (node `ocean`) | edge01: UDP aan, `MappingVariesByDestIP: false`, geen portmapping, dichtste DERP `ams`, home-DERP `fra`, geen peer relay | 4 pings `via DERP(ams)`, daarna `via x.x.x.x:41641` (direct) |
| 3 | pc thuis S1 → edge01, meteen na meting 2 | idem 1 | `via x.x.x.x:41641` in 25 ms; `tailscale status`: `active; direct` (via DERP was het 42 ms) |
| 4 | laptop S2 (`T-PT`, campus op eduroam, NetBird uit) → game01, tijdens `VPN-02` | laptop S2: `UDP: false`, geen publiek adres gevonden, `MappingVariesByDestIP` en PortMapping leeg, dichtste DERP `ams`; game01: home-DERP `ams` | heel de speelsessie `relay "ams"` (`tailscale status` op game01), nooit direct |
| 5 | laptop S2 (`T-PT`, thuis, NetBird uit) → game01, tijdens een Minecraft-sessie (01/12/2026 ± 18:30) | niet opnieuw gemeten (geen `netcheck`) | `tailscale status` op game01: `active; direct x.x.x.x:23873`, dus geen relay; `ss -uanp` op game01: `tailscaled` luistert op UDP `41641` (`UNCONN`) |

```text
T-IT1> tailscale ping edge01                  (meting 1)
pong from edge01 (100.126.61.51) via DERP(fra) in 133ms
pong from edge01 (100.126.61.51) via DERP(fra) in 46ms
...
pong from edge01 (100.126.61.51) via DERP(fra) in 42ms

edge01$ tailscale status --json | grep -m2 Relay
    "Relay": "fra",
    "PeerRelay": "",
edge01$ tailscale ping -c 10 ocean               (meting 2)
pong from ocean (100.120.166.90) via DERP(ams) in 95ms
pong from ocean (100.120.166.90) via DERP(ams) in 32ms
pong from ocean (100.120.166.90) via DERP(ams) in 31ms
pong from ocean (100.120.166.90) via DERP(ams) in 40ms
pong from ocean (100.120.166.90) via x.x.x.x:41641 in 40ms

T-IT1> tailscale ping edge01                  (meting 3)
pong from edge01 (100.126.61.51) via x.x.x.x:41641 in 25ms
T-IT1> tailscale status
100.126.61.51   edge01  tagged-devices  linux    active; direct x.x.x.x:41641

T-PT> tailscale netcheck                (meting 4, eduroam, door S2)
        * UDP: false
        * IPv4: (no addr found)
        * IPv6: (no addr found)
        * MappingVariesByDestIP:
        * PortMapping:
        * Nearest DERP: Amsterdam
game01$ tailscale status                (tijdens de join van S2)
100.118.113.78  nicolaslaptop  <S2_LOGIN>          windows  active; relay "ams", tx 3000316 rx 1498516

game01$ tailscale status                (meting 5, S2 thuis, tijdens Minecraft)
100.118.113.78  nicolaslaptop  <S2_LOGIN>          windows  active; direct x.x.x.x:23873, tx 1448132 rx 105204
game01$ sudo ss -unp | grep tailscaled          (geen uitvoer)
game01$ sudo ss -uanp | grep tailscaled
UNCONN 0 0   0.0.0.0:41641   0.0.0.0:*   users:(("tailscaled",pid=657,fd=20))
UNCONN 0 0      [::]:41641      [::]:*   users:(("tailscaled",pid=657,fd=19))
```

`tailscale ping game01` vanaf de laptop van S1 geeft `no such host`: S1 zit niet in `group:minecraft`, dus game01 staat niet in de netmap van S1. Dat is de policy die werkt (zelfde reden als `VPN-03`), geen fout. Het pad naar game01 is daarom gemeten bij S2, die wel in `group:minecraft` zit (meting 4).

### Verklaring

- **Twee situaties, twee uitkomsten:** thuis eerst DERP en daarna direct (meting 1-3), op eduroam blijvend DERP (meting 4). Beide zijn normaal en niets is geforceerd.
- **Thuis en in het lab: een "makkelijke" NAT.** `MappingVariesByDestIP: false` betekent dat de NAT voor elke bestemming dezelfde externe poort gebruikt. Een direct pad is dan mogelijk.
- **Waarom eerst DERP:** Tailscale start altijd via DERP en probeert ondertussen een direct pad (hole punching). Een DERP-pakket gaat naar de home-DERP van de **ontvanger**: naar edge01 via `fra`, naar de laptop via `ams`. Daarom zag de laptop `fra`, al ligt `ams` dichter.
- **Waarom het direct pad pas na meting 2 kwam:** vanaf de laptop alleen lukte het niet. Toen edge01 zelf pingde, lukte het na 4 pings, en daarna bleef het pad ook vanaf de laptop direct. Hypothese: de campusfirewall laat geen ongevraagd inkomend UDP toe, maar wel antwoorden zodra edge01 eerst zelf UDP naar buiten stuurt. De metingen passen daarbij; bewijzen kunnen we het niet, want de campusfirewall is niet van ons (p14).
- **Waarom eduroam altijd DERP geeft:** `UDP: false` betekent dat eduroam geen uitgaand UDP doorlaat. Zonder UDP geen STUN (daarom geen publiek adres en lege NAT-velden) en geen WireGuard over UDP, dus ook geen hole punching. Tailscale valt dan terug op DERP over HTTPS (TCP 443), naar de home-DERP van game01, `ams`. Minecraft werkte toch gewoon (`VPN-02` PASS).
- **Meting 5: dezelfde laptop, ander netwerk.** Thuis ging `T-PT` wel direct naar game01, op eduroam nooit (meting 4). Het verschil zit dus in het netwerk (eduroam blokkeert UDP), niet in de laptop of in game01.
- **Waarom `ss -unp` niets toonde:** zonder `-a` toont `ss` alleen verbonden sockets. `tailscaled` gebruikt één niet-verbonden UDP-socket (`UNCONN`) op poort 41641 voor alle peers, dus pas `ss -uanp` toont hem. Dat is de poort die nftables op game01 openzet (`udp dport 41641 accept`, stap 18).
- **Poort 41641:** de campus-NAT behoudt de bronpoort 41641 van edge01. Onze nftables-regel `udp dport 41641 accept` op edge01 (stap 18) laat de directe pakketten binnen.
- **Direct of DERP maakt voor de beveiliging geen verschil:** het verkeer is in beide gevallen end-to-end versleuteld met WireGuard. DERP is alleen trager (hier 42 ms tegen 25 ms).

### Zichtbaarheid

| Waarnemer | Ziet | Ziet niet |
|---|---|---|
| lokaal netwerk (thuisrouter, campusnetwerk) | verbindingen naar de Tailscale-coördinatieserver en naar DERP (HTTPS), of UDP naar een peer-endpoint (bij ons poort 41641); de poorten, het tijdstip en de hoeveelheid | de inhoud, met welk tailnetadres of welke dienst we praten, dat het Minecraft is |
| ISP | de buitenste IP's (thuis-IP, campus-IP of een DERP-server), het tijdstip en de hoeveelheid | de inhoud en de dienst |
| Tailscale-coördinatie | wie we zijn (GitHub-login), onze devices en hun public keys, de endpoints (publieke IP's en poorten), wie online is, de policy | de inhoud van het verkeer: de private keys blijven op het toestel |
| DERP-relay (`fra`, `ams`) | welke twee nodes (public keys) verkeer uitwisselen, de versleutelde WireGuard-pakketten, het tijdstip en de hoeveelheid | de inhoud |
| bestemmingsdienst (game01, Minecraft) | de Minecraft-dienst: het Tailscale-IP (`100.x`) van de speler, de Minecraft-naam, joins en leaves, wat de speler in het spel doet. De host game01 (`tailscaled`): bij een direct pad ook het publieke IP en de poort van de speler (meting 5) | het lokale IP van de speler; de Minecraft-dienst zelf ziet het publieke IP niet, alleen het `100.x`-adres |

Gevolg voor het ontwerp: omdat de coördinatieserver de identiteit ziet, werkt elk lid met een eigen GitHub-account en niet met een gedeelde login (p6.4).

## Goedkeuring en offboarding van een playtester

Authentik-groepen geven **nooit** Minecraft-toegang. Voor Minecraft zijn er twee aparte sloten, allebei bij S1: de Tailscale-policy (`group:minecraft`, R-TS-02) en de whitelist op game01. De rest van de levenscyclus (Authentik) doet S2, zie `enrollment-lifecycle.md`.

### Goedkeuring (pending → goedgekeurd), S1

Voorwaarde: S2 heeft de kandidaat in Authentik goedgekeurd (`pp-playtesters`), en de kandidaat heeft een eigen Tailscale-login in onze tailnet (via lidmaatschap van de GitHub-organisatie `pixelpeak-groep6`, zie *Beheer*).

| # | Wat | Waar en hoe |
|---|---|---|
| 1 | login in `group:minecraft` | admin console → *Access controls*: de login toevoegen aan `group:minecraft`; in het `tests`-blok `tag:game:25565` bij die login van `deny` naar `accept` zetten. *Save*: Tailscale voert de tests uit en weigert de policy als ze niet kloppen |
| 2 | Minecraft-naam op de whitelist | op game01, zie `game01/minecraft/README.md` (*Whitelist aanpassen*) |
| 3 | change-log | beide wijzigingen, met tijd en wie |

**Controle:** vanaf het toestel van de speler `Test-NetConnection <GAME_TS> -Port 25565` → `True`, en joinen lukt. In de admin console staat de policywijziging onder *Logs → Configuration*.

### Offboarding (goedgekeurd → gedeactiveerd), S1

| # | Wat | Waar en hoe |
|---|---|---|
| 1 | login uit `group:minecraft` | *Access controls*: de login uit `group:minecraft` halen en in het `tests`-blok `tag:game:25565` naar `deny` verplaatsen (anders weigert Tailscale de *Save*) |
| 2 | naam van de whitelist | op game01, zie `game01/minecraft/README.md`. Door `ENFORCE_WHITELIST` wordt wie nog speelt meteen buitengezet |
| 3 | (bij definitief vertrek) uit de tailnet | lidmaatschap van de GitHub-organisatie intrekken, daarna in de admin console *Users* → de gebruiker → *Remove*; de toestellen van die gebruiker verdwijnen mee |
| 4 | change-log | alle wijzigingen, met tijd en wie |

**Controle:** `Test-NetConnection <GAME_TS> -Port 25565` → `False`, en Minecraft meldt "You are not white-listed on this server!". Wat **niet** verandert: R-TS-01 blijft gelden zolang de login in de tailnet zit, dus DNS en Traefik op edge01 blijven bereikbaar. Dat is geen lek: Authentik weigert daarna elke dienst (S2 deactiveert de user en trekt de sessies in).

Waarom twee sloten: de whitelist alleen is niet genoeg, want dan bereikt iedereen in de tailnet de poort nog en kan een fout in de server misbruikt worden zonder op de lijst te staan. De policy alleen ook niet, want lokale spelers in het lab (F07) passeren Tailscale niet; voor hen is de whitelist het enige slot. Samen zijn ze defense in depth.

## Opkuis na de opdracht

Na de verdediging en de puntenbekendmaking (stap 53) ruimen we alles op wat voor dit project is aangemaakt (p6.4). In stap 53 noteren we hier alleen nog de datum per regel.

| Wat | Hoe | Wie | Gedaan op |
|---|---|---|---|
| de 3 VM-nodes (edge01, media01, game01) | op elke VM `sudo tailscale logout`, daarna in de admin console *Machines* → *Remove* | S1 | |
| de testtoestellen (laptop S1, pc thuis S1, laptop S2) | op het toestel *Log out*, daarna *Machines* → *Remove* | S1 (eigen toestellen), S2 (eigen laptop) | |
| de *Admin*-rol en het lidmaatschap van `group:minecraft` van S2 | *Users* → S2 → rol terug naar *Member*; login uit `group:minecraft` en uit het `tests`-blok | S1 | |
| de tailnet en de GitHub-organisatie `pixelpeak-groep6` | tailnet verwijderen (*Settings* → *General*), daarna de organisatie op GitHub | S1 | |
| de Authentik-testusers (`t-media`, `t-player`, `t-pending`, `t-map`, `t-it`) en de TOTP-toestellen | *Directory* → *Users* → verwijderen (vervalt ook met de VM's) | S2 | |
| de deploy keys | GitHub → repo → *Settings* → *Deploy keys*: `deploy-edge01`, `deploy-media01`, `deploy-game01` verwijderen | S1 | |
| de VM's en het template | op de Proxmox-host `qm stop` en `qm destroy` voor 101, 102, 103 en het template 9000, na akkoord van de docent | S1 | |

De repo zelf blijft bestaan: dat is het dossier.
