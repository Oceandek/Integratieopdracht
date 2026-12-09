# PixelPeak Studios - Integratieopdracht Enterprise Networks (groep 6)

Een kleine enterprise-omgeving voor een fictieve game- en mediastudio. Ze draait op een Proxmox-machine met drie Debian-VM's:

| VM | Lab-IP | Rol |
|---|---|---|
| `edge01` | `10.20.27.151` | DNS, Traefik (trust boundary voor web), Tailscale |
| `media01` | `10.20.27.152` | Authentik + PostgreSQL, Jellyfin, adminapp, uitnodigingspagina, Tailscale |
| `game01` | `10.20.27.153` | Minecraft Java, wereldkaart, Tailscale |

Groepsblok: `10.20.27.150` - `10.20.27.159`, labnetwerk `10.20.0.0/16`.

## Team

| Student | Rol | Bijdrage |
|---|---|---|
| Ocean Dekeyser (S1, `Oceandek`) | netwerk en infrastructuur (Proxmox, VM's, IP-plan, nftables), VPN (Tailscale-beheerder), DNS, Minecraft, wereldkaart | [bijdrage](docs/process/bijdrage-ocean.md) |
| Nicolas Hongerloot (S2, `nicolashongerloot`) | platform en identity: Traefik, Authentik (uitnodigingen, groepen, OIDC, forward auth, TOTP), Jellyfin, adminapp, uitnodigingspagina; Tailscale-reservebeheerder (Admin) | [bijdrage](docs/process/bijdrage-nicolas.md) |

## Leesroute

Lees de repo in deze volgorde: eerst wat er draait, dan hoe het netwerk en de toegang werken, dan hoe je het installeert en test, en tot slot hoe het tot stand kwam. De opdracht zelf staat in [`opdracht/`](opdracht/ch11-enterprise-integratieopdracht-student.md). Taken, fouten en beslissingen staan in GitHub Issues en op het projectbord.

**Stappenplan en stapnummers.** In het procesdossier, de testmatrix, de ADR's en de bijdragenota's verwijzen we naar "stap N" en "het stappenplan". Dat is onze eigen planning: we hebben de opdracht (de weekmijlpalen van §8 en de eisen van §5 tot §7) bij de start opgedeeld in 53 stappen over 12 weken, met per stap wie het doet, welke tests erbij horen en wanneer ze klaar moet zijn. De planning zelf staat buiten de repo; het spoor in GitHub is het issue per stap (titel `Stap N: ...`, met milestone per week) en de rij **Stap N** in het procesdossier, die beschrijft wat we in die stap echt deden. "Afwijking van het stappenplan" betekent: anders gedaan dan we zelf gepland hadden, met de reden erbij.

### 1. Architectuur

| Bestand | Inhoud |
|---|---|
| [Projectcharter](docs/architecture/project-charter.md) | doel, rollen, scope, planning, afspraken, Definition of Done |
| [Architectuuroverzicht](docs/architecture/overview.md) | het schema, de trust boundaries en de vijf toegangspatronen |
| [Resourcebudget](docs/architecture/resource-budget.md) | budget per VM en het gemeten verbruik |
| [Beslissingen (ADR)](docs/architecture/decisions/) | [0001 template](docs/architecture/decisions/0001-cloud-init-template.md) · [0002 Docker](docs/architecture/decisions/0002-docker-zonder-docker-groep.md) · [0003 nftables](docs/architecture/decisions/0003-nftables-prerouting.md) · [0004 Tailscale](docs/architecture/decisions/0004-tailscale-zonder-subnetrouter.md) · [0005 DNS](docs/architecture/decisions/0005-split-horizon-dns.md) · [0006 accesslog](docs/architecture/decisions/0006-accesslog-zonder-pad.md) · [0007 geen TLS](docs/architecture/decisions/0007-geen-tls-in-minimum.md) · [0008 OIDC of forward auth](docs/architecture/decisions/0008-oidc-versus-forward-auth.md) · [0009 CI-checks](docs/architecture/decisions/0009-ci-checks.md) |

### 2. Proxmox en netwerk

| Bestand | Inhoud |
|---|---|
| [Netwerkplan Proxmox](proxmox/network-plan.md) | de uitgangssituatie, `vmbr0` en wat niet gewijzigd mag worden |
| [VM-inventaris](proxmox/vm-inventory.md) | VM's, resources, IP, NIC, OS |
| [IP-plan](docs/network/ip-plan.md) | adressen, conflictcontrole, IT-toestellen, Tailscale-IP's |
| [Zones en toegangsregelmatrix](docs/network/zones-access-matrix.md) | zones, de stromen F01-F19, managementpolicy, loggingafspraken |

### 3. Toegang

| Bestand | Inhoud |
|---|---|
| [Tailscale-policy](docs/access/tailscale-policy.md) | beheer, policy, Split DNS, padanalyse, zichtbaarheid, offboarding |
| [Reverse proxy](docs/access/reverse-proxy.md) | Traefik: entrypoints, routes, middlewares, logging |
| [Identity-access-matrix](docs/access/identity-access-matrix.md) | wie mag wat, en wie beslist |
| [Enrollment en lifecycle](docs/access/enrollment-lifecycle.md) | van uitnodiging tot offboarding: toestanden, overgangen, events |

### 4. Configuratie per VM (zonder secrets)

| VM | Bestanden |
|---|---|
| `edge01` | [compose.yml](edge01/compose.yml) · [.env.example](edge01/.env.example) · [dns/](edge01/dns/) · [traefik/](edge01/traefik/) · [nftables.conf](edge01/nftables.conf) |
| `media01` | [compose.yml](media01/compose.yml) · [.env.example](media01/.env.example) · [README](media01/README.md) · [authentik/README](media01/authentik/README.md) · [authentik/blueprints/](media01/authentik/blueprints/) · [adminapp/](media01/adminapp/) · [join-page/](media01/join-page/) · [nftables.conf](media01/nftables.conf) |
| `game01` | [compose.yml](game01/compose.yml) · [.env.example](game01/.env.example) · [minecraft/README](game01/minecraft/README.md) · [world-map/README](game01/world-map/README.md) · [nftables.conf](game01/nftables.conf) |
| alle VM's | [scripts/](scripts/): `vm-baseline.sh`, `install-docker.sh`, `pp-clone.sh`, `pp-deploy.sh`, `pre-commit` · [.env.example](.env.example) · [.gitignore](.gitignore) · [.gitattributes](.gitattributes) |

### 5. Operations

| Bestand | Inhoud |
|---|---|
| [Installatie-runbook](docs/operations/installation-runbook.md) | de installatie per laag, reproduceerbaar |
| [Change-log](docs/operations/change-log.md) | elke wijziging en elk probleem (p6.12) |
| [CI-checks](docs/operations/ci-checks.md) | uitbreiding p13: automatische checks bij elke PR (secrets, Compose, nftables, Traefik) |
| [Listeners](docs/operations/listeners/) | `ss -tulpn` voor en na, per VM |
| [Incidentrapport](docs/operations/incident-report.md) | één incident in 9 punten |

### 6. Tests

| Bestand | Inhoud |
|---|---|
| [Acceptatietests](docs/testing/acceptance-tests.md) | de 28 verplichte tests plus `CI-01` (uitbreiding), met testtoestellen, identiteiten, resultaat en bewijs |
| [Bewijs](docs/testing/evidence/) | de screenshots bij de tests |
| [Risicoregister](docs/testing/risk-register.md) | risico's, maatregelen en restrisico's |

### 7. Proces

| Bestand | Inhoud |
|---|---|
| [Procesdossier](docs/process/procesdossier.md) | per laag de chronologie, keuzes, problemen, controles, bronnen, reflectie en de slotvraag |
| [Bijdrage Ocean](docs/process/bijdrage-ocean.md) · [Bijdrage Nicolas](docs/process/bijdrage-nicolas.md) | bijdrage per week en reflectie per student |

## Werkafspraken

- Elke wijziging gaat via een branch en een pull request. De andere student reviewt.
- Kleine, betekenisvolle commits. Per mijlpaal een tag `week-NN`.
- Taken, fouten, risico's en beslissingen staan in GitHub Issues en op het projectbord.
- **Nooit in Git:** wachtwoorden, `.env`, Tailscale auth keys of loginlinks, Authentik-uitnodigingslinks, OIDC client secrets, cookies of tokens, TOTP-seeds en -QR's, mediabestanden en Minecraft-werelden. Elke VM heeft een lokale `.env` naast `compose.yml`; in Git staat alleen `.env.example`.

## Slotvraag (§15)

> Waarom hebben de publieke uitnodigingspagina, Jellyfin, de groepsgebonden wereldkaart en Minecraft verschillende beveiligingslagen nodig, en hoe voorkomen jullie dat registratie, VPN-toegang, een reverse proxy of een geslaagde login onbedoeld te veel vertrouwen geeft?

Elke laag beantwoordt een andere vraag: **kan je verbinden?** (Tailscale en nftables), **wie ben je?** (de Authentik-login), **mag je dit?** (groepen en policies) en **mag je in deze app?** (de Jellyfin-rol, de Minecraft-whitelist).

- De **uitnodigingspagina** is publiek en zonder login, want een kandidaat heeft nog geen account. Ze bevat geen geheimen en geeft geen rechten; de backend aanvaardt alleen Traefik.
- **Jellyfin** heeft lab of VPN, Traefik, OIDC en de groep `pp-media-users` nodig: netwerktoegang alleen is geen toestemming.
- De **wereldkaart** heeft zelf geen login, dus Traefik vraagt Authentik via forward auth, en alleen `pp-map-viewers` ziet ze (plus `pp-it-admins`, die de kaartdienst beheert: ADR 0008).
- **Minecraft** is geen HTTP: de controle zit in de Tailscale-policy (`group:minecraft`) en in de whitelist van de server.

Zo geeft registratie alleen `pending`, VPN alleen DNS en Traefik, Traefik zelf niets, en een login zonder de juiste groep niets. Het volledige antwoord staat aan het einde van het [procesdossier](docs/process/procesdossier.md#slotvraag-p15).
