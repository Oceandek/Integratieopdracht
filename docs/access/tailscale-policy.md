# Tailscale: beheer, policy en toegang

## Beheer

| Wat | Keuze |
|---|---|
| Tailnet | `pixelpeak-groep6.org.github`: een aparte tailnet voor dit project, gekoppeld aan de GitHub-organisatie `pixelpeak-groep6` |
| Beheerder | Ocean (S1), GitHub-account `Oceandek` |
| Reservebeheerder | Nicolas (S2), GitHub-account `nicolashongerloot`, heeft de rol *Admin* sinds 16/11/2026 (stap 21) |
| Leden | alleen de twee studenten, elk met een **eigen** GitHub-identiteit. Geen gedeelde accounts of inloggegevens (p6.4) |
| Toegang tot de tailnet | via lidmaatschap van de GitHub-organisatie `pixelpeak-groep6`; Ocean beheert dat lidmaatschap |

### Waarom een nieuwe tailnet (optie A)

De opdracht vraagt één gecontroleerde project-tailnet voor het team (p6.4). We hadden twee mogelijkheden:

- **A (gekozen): een nieuwe tailnet via een GitHub-organisatie.** De tailnet bevat alleen wat bij dit project hoort, de policy begint leeg, en na de opdracht is opkuisen eenvoudig. Nicolas komt erbij met zijn eigen GitHub-account, zonder gedeelde login.
- **B (verworpen): de persoonlijke tailnet van Ocean uit de workshop van Ch6 hergebruiken** (`oceandek.github`). Daar staan nog `vm1` en `vm2`, en `vm2` adverteert een subnetroute naar `10.20.0.0/16`. Subnetroutes en brede regels naar het labnetwerk zijn in deze opdracht verboden (p6.4). Hergebruik zou dus eerst opkuis vragen, en het risico geven dat oude regels of routes blijven hangen.

### Aandachtspunten

- **Proefperiode:** de nieuwe tailnet startte met een *Enterprise trial* van 14 dagen (vanaf 16/11/2026). We kiezen geen betalend plan; daarna valt de tailnet terug op het gratis plan. We gebruiken alleen functies die ook in het gratis plan zitten (tags, groepen in de policy, policy-tests, Split DNS, MagicDNS). Na de proefperiode controleren we dat de policy en de tests nog werken.
- **Oude tailnet:** de oude tailnet `oceandek.github` bestaat nog, met een subnetroute via `vm2`. Het toestel waarmee Ocean test, mag alleen in de project-tailnet aangemeld zijn. In stap 24 controleren we dat labverkeer niet via de oude subnetroute loopt.

## Policy

De policy staat in de admin console (*Access controls*) van de tailnet. Ingevoerd op 16/11/2026 (stap 22). De logins staan hier als placeholder: `<S1_LOGIN>` = Ocean, `<S2_LOGIN>` = Nicolas.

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
    // R-TS-01 (F02): elk tailnetlid -> DNS en Traefik op edge01. Authentik beslist daarna.
    { "action": "accept", "src": ["autogroup:member"], "dst": ["tag:edge:53,80"] },
    // R-TS-02 (F08): alleen de Minecraft-groep -> TCP/25565 op game01.
    { "action": "accept", "src": ["group:minecraft"], "proto": "tcp", "dst": ["tag:game:25565"] }
    // Al de rest: deny by omission (F09, F12, F13).
  ],
  "tests": [
    { "src": "<S2_LOGIN>", "accept": ["tag:edge:80", "tag:edge:53", "tag:game:25565"],
      "deny": ["tag:game:22", "tag:game:8082", "tag:media:22", "tag:media:8096", "tag:media:9000"] },
    { "src": "<S1_LOGIN>", "accept": ["tag:edge:80", "tag:edge:53"],
      "deny": ["tag:game:25565", "tag:game:22", "tag:media:8096", "tag:edge:22"] }
  ]
}
```

### Regels en reden

| Regel | Bron | Doel | Reden | Stroom / test |
|---|---|---|---|---|
| R-TS-01 | elk tailnetlid (`autogroup:member`) | `tag:edge` poort 53 en 80 | iedere tailnetgebruiker mag de interne DNS en Traefik bereiken; dat geeft nog geen applicatierechten, want Authentik beslist daarna (p6.4) | F02, `VPN-01`, `DNS-01` |
| R-TS-02 | `group:minecraft` | `tag:game` TCP/25565 | de enige gebruikersautorisatie in Tailscale: alleen playtesters bereiken Minecraft (p6.4) | F08, `VPN-02` |
| (geen regel) | iedereen | al de rest, ook SSH en de backends | deny by omission: lid zijn van de tailnet geeft geen toegang tot alle nodes of poorten (p6.3) | F09, F12, F13, `VPN-03`, `VPN-04` |

- **Tags op nodes, de groep op gebruikers** (p6.4). Alleen admins (`autogroup:admin`) mogen een tag aan een node geven.
- **Verwijderd:** de standaard `grants`-regel van `*` naar `*` (iedereen mag alles) en het `ssh`-blok (Tailscale SSH). Regels tellen op, dus zolang de allow-all bestond, sloot de rest niets af. SSH loopt alleen via het labnet. Zie ADR 0004.
- **Het `tests`-blok** bevat positieve en negatieve tests per gebruiker (p6.4). Tailscale voert ze bij elke Save uit en weigert een policy die een test breekt. Bij de eerste Save slaagden alle tests.
- **Geen subnetroutes en geen exit node** (p6.4): geen enkele node adverteert routes.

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

_In te vullen in stap 29._

## Offboarding en opkuis na de opdracht

_In te vullen in stap 43._
