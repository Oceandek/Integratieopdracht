# ADR 0009: CI-checks op de configuratie in Git (uitbreiding)

- Datum: 07/12/2026
- Status: aanvaard
- Beslist door: Ocean (S1), review Nicolas (S2)

## Context

Alle minimumtests slagen (stap 45 en 46), dus we mogen een uitbreiding doen (p13). De configuratie van de drie VM's staat in Git en wordt met `pp-deploy` uitgerold. Tot nu toe controleerden we die alleen met de hand: bij de review van een PR, met de lokale `pre-commit`-hook en met een handmatige secretscan (stap 51). Twee fouten toonden dat dit niet genoeg is: de volgorde van de middlewares die de `302` zonder security headers liet (issue #123), en een verkeerde poort voor de kaart (stap 47). Beide zijn regels die je automatisch kunt controleren.

## Beslissing

Een GitHub Actions-workflow (`.github/workflows/ci.yml`, job `pp-checks`) bij elke PR naar `main` en elke push op `main`, met:

1. `scripts/ci-checks.py`: secretpatronen (p10), Compose (vaste tags, `mem_limit`, poorten op een vast IP), nftables (deny by default, backendpoorten alleen vanaf edge01) en Traefik (security headers, volgorde strip, headers, forward auth; backends die de firewall doorlaat). De checks kijken ook over de bestanden heen: een poort in Compose of Traefik moet kloppen met de set `@backend_tcp` in nftables.
2. `nft -c` op de drie `nftables.conf`-bestanden.
3. gitleaks over de hele Git-geschiedenis.

De check `pp-checks` is verplicht in de ruleset van `main`: een rode PR kan niet gemerged worden.

## Alternatieven en waarom niet

- **Alleen de lokale `pre-commit`-hook:** werkt alleen als iedereen hem installeert en kan omzeild worden (`--no-verify`). Verworpen als enige controle; de hook blijft voor snelle feedback.
- **Live tests vanuit CI (curl naar de diensten via Tailscale):** vraagt een Tailscale-auth-key als GitHub-secret en geeft een runner toegang tot de tailnet. Verworpen: een secret buiten de VM's, en elke PR zou code kunnen draaien met toegang tot ons netwerk.
- **De gitleaks-action of andere actions van derden:** meer code van anderen met toegang tot de run. We gebruiken alleen `actions/checkout` (vastgepind op SHA) en laden de gitleaks-binary zelf met een checksumcontrole.
- **Een andere uitbreiding (TLS, monitoring, statuspagina):** TLS raakt Traefik, de OIDC-redirect-URI's, de outpost en alle tests opnieuw; te risicovol zo kort voor het einde. Monitoring en een statuspagina vragen een nieuwe dienst met een eigen aanvalsoppervlak.

## Gevolgen

- Elke PR toont een groene of rode check; reviewers moeten deze regels niet meer zelf nakijken.
- Een nieuwe uitzondering (bv. een extra poort) vraagt een aanpassing in `scripts/ci-checks.py`, dus een PR met review. Dat is bewust.
- Wat niet in Git staat (lokale wijzigingen op een VM, screenshots) ziet CI niet: zie de beperkingen in [`ci-checks.md`](../../operations/ci-checks.md).
- Kost: ± 30 s per run; gratis voor een publieke repo, ruim binnen de 2000 minuten per maand voor een private repo.
