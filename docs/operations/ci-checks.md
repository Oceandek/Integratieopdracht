# CI-checks (uitbreiding p13)

Bij elke pull request naar `main` en bij elke push op `main` controleert GitHub Actions automatisch of de configuratie in Git nog de afspraken van de opdracht volgt. Een PR met een fout krijgt een rode check en kan niet gemerged worden (ruleset op `main`, required status check `pp-checks`). Keuze en alternatieven: [ADR 0009](../architecture/decisions/0009-ci-checks.md). Test: `CI-01` in de [testmatrix](../testing/acceptance-tests.md).

- Workflow: [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), job `pp-checks`
- Checks: [`scripts/ci-checks.py`](../../scripts/ci-checks.py)
- Lokaal draaien (in de repomap, Python met PyYAML): `python scripts/ci-checks.py`

## Wat er gecontroleerd wordt

| Check | Wat faalt | Afspraak | Zou deze fout gevangen hebben |
|---|---|---|---|
| secrets | een `.env` in Git; Tailscale-keys, invite-tokens, `client_secret`, private keys, variabelen zoals `PASSWORD`, `SECRET`, `TOKEN` of `KEY` met een echte waarde, Authentik-sessiecookies, JWT's. De gevonden waarde wordt nooit getoond. | p10, `scripts/pre-commit` (nu ook afgedwongen op GitHub) | een secret dat iemand zonder de lokale hook commit |
| gitleaks | bekende secretformaten in de **hele** Git-geschiedenis, ook in een commit die later weer verwijderd is | p10, de handmatige scan van stap 51 | idem, ook in oudere commits |
| compose | image zonder vaste tag of met `latest`; geen `mem_limit`; `privileged`; `docker.sock` gemount; `network_mode: host`; een gepubliceerde poort zonder vast IP | p6.2, p6.3, resource-budget | een backend die op `0.0.0.0` luistert |
| nftables | chain `input` zonder `policy drop`; `flush ruleset`; een gepubliceerde backendpoort op media01 of game01 die niet in `@backend_tcp` staat; geen drop voor `@backend_tcp` vanaf iets anders dan edge01; syntaxfout (`nft -c`) | p6.3, ADR 0003, F04, F06 | een nieuwe backendpoort die rechtstreeks bereikbaar is |
| traefik | gelezen zoals Traefik ze laadt: elk `.yml`/`.yaml`-bestand in `edge01/traefik/dynamic/`, ook in submappen. Faalt bij: een naam die in twee bestanden staat (router, middleware of service); een `tcp`- of `udp`-router (gaat buiten headers en forward auth om); een `.toml`-bestand (niet gecontroleerd); een router zonder security headers; admin of map zonder `authentik-forward`; `strip-identity-headers` niet als eerste; security headers na de forward auth; een service die naar een poort wijst die de firewall edge01 niet laat bereiken | p6.5, p6.9, `IAM-02` | de volgorde van fix #123; een kaart die naar `8083` wijst (stap 47); een nieuwe router in een apart bestand |

### Bewuste uitzonderingen

Elke uitzondering staat in `scripts/ci-checks.py` in een lijst, met de reden. Een nieuwe uitzondering vraagt een PR met review.

| Uitzondering | Waarom |
|---|---|
| Minecraft `25565:25565` zonder IP (game01) | F07: lokaal op het labadres, remote beslist Tailscale (F08). De poort moet ook op het Tailscale-adres luisteren. |
| `network_mode: host` voor CoreDNS (edge01) | CoreDNS bindt zelf op het lab- en het Tailscale-adres (ADR 0005). |
| Poort op `${EDGE_TS_IP}` (alleen edge01, Traefik) | entrypoint `tailnet`: het Tailscale-adres komt uit `.env`. |
| Router `protected-outpost` zonder middlewares | het loginpad van de outpost; met forward auth zou de login een lus worden (stap 41). |
| Waarden `CHANGE_ME`, `<placeholder>`, `${VAR}` en `NEP...` | placeholders in `.env.example` en nepwaarden in tests (ADR 0006). |

## Hoe de workflow zelf beveiligd is

- `permissions: contents: read`: het token kan niets schrijven. In de repo staat ook de standaard op *Read repository contents* en mag Actions geen PR's maken of goedkeuren.
- Geen secrets: de workflow gebruikt geen GitHub-secrets en komt niet aan de VM's of de tailnet. Een kwaadaardige PR kan dus niets lekken of veranderen.
- Trigger `pull_request`, niet `pull_request_target`: code uit een PR draait zonder rechten.
- `actions/checkout` vastgepind op een volledige commit-SHA, en de repo eist dat voor elke action (*Require actions to be pinned to a full-length commit SHA*). Alleen `actions/checkout` is toegelaten (allow-list in de repo-instellingen): een andere action in een workflow start niet.
- `persist-credentials: false`: het token blijft niet achter in de checkout.
- gitleaks als vaste versie, met de SHA-256 uit de releasebestanden gecontroleerd voor het draait. PyYAML en nftables komen uit de gesigneerde Ubuntu-repo.
- Elke check draait, ook na een rode stap (`if: !cancelled()`), en `nft -c` controleert de drie bestanden apart: de stap is rood als er minstens een faalt.
- `timeout-minutes: 5`: een vastgelopen run kost geen minuten.

## Beperkingen

- De checks zien alleen wat in Git staat. Een lokale wijziging op een VM (zoals de fout van stap 47, `git status` op edge01) zien ze niet. Daarvoor blijft `git status` in `/opt/pixelpeak` en `pp-deploy` nodig.
- Patronen vangen bekende vormen van secrets, geen willekeurig wachtwoord in gewone tekst. De handmatige controle van screenshots (stap 51) blijft nodig: CI leest geen afbeeldingen.
- `nft -c` controleert de syntax en de structuur, niet of een regel inhoudelijk juist is. Dat doen de negatieve tests (`PRX-02`, `PRX-03`, `MAP-03`).
- Een PR die `ci.yml` of `ci-checks.py` wijzigt, wordt gecontroleerd door zijn eigen gewijzigde versie. Een groene check bewijst dan niets: de reviewer leest die diff zelf.
- Vindt gitleaks ooit iets in een oude commit, dan wordt elke PR rood, want we herschrijven de geschiedenis niet. Dan: het secret intrekken en vervangen (p10, R05), en de fingerprint uit de uitvoer via een PR in `.gitleaksignore` zetten, met de reden in de PR.
