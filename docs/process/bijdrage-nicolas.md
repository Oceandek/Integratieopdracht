# Bijdrage en reflectie - Nicolas Hongerloot (S2)

Rol: platform, applicaties en identity (Traefik, Authentik, Jellyfin, adminapp, uitnodigingspagina).

## Bijdrage per week

| Week | Wat ik deed | PR's / issues | Uren | Reviews voor de ander |
|---|---|---|---|---|
| 1 | Stap 3: eigen rij in de teamtabel van de README, pre-commit-hook geïnstalleerd en getest (negatief: commit met nep-secret geblokkeerd; positief: gewone commit lukt). Stap 4 deel S2: SSH-sleutel ed25519 met passphrase, pubkey naar Ocean; Mermaid-architectuurschets met de vijf toegangspatronen. Stap 7: statische uitnodigingspagina en gedragsregels (eigen ontwerp). Stap 8: adminapp uit Ch10 (email en uid geschrapt, p6.9), identity-access-matrix v1, hosts-regel klaargezet. PR's #31-#34 gemerged; bij #33 viel mijn dossierrij weg bij het oplossen van een conflict, hersteld via #36. | issues #3, #4, #7, #8, #37; PR's #32, #33, #34, #35, #36 | 4 | PR #9 (stap 1) en PR #17 (stap 2) gereviewd en approved |
| 2 | Stap 15: `media01/compose.yml` geschreven (drie netwerken, `db` intern, alle poorten op het lab-IP van media01, geheugenlimieten, geen `latest`), `.env.example` met alleen `CHANGE_ME`, versietabel in de installation-runbook. Beslissing: Jellyfin blijft op 10.11 omdat de SSO-plugin nog niet met 12 werkt. Voortest: de hele stack lokaal in Docker gestart, alle containers healthy, `db`-netwerk nagekeken; fout gevonden (poort 9000 bezet door Portainer op mijn laptop). | issues #38, #39; PR #40 | 2 | - |
| 3 | Stap 16 deel S2: stromen F14-F18 in de toegangsregelmatrix, trust boundaries in `docs/architecture/overview.md`, beslissing over logging. Afwijking van het stappenplan bij F18 (Proxmox-GUI): niet door Authentik of nftables te beschermen, wel door de Proxmox-login en geen subnetroutes. | issues #16, #28; PR #29 | 2 | PR #24 (stap 16 deel S1, comment over F04/F06), PR #26 (stap 4 deel S1) en PR #27 (stap 10) gereviewd en approved |
| 5 | Stap 21: op mijn laptop toegetreden tot de project-tailnet met mijn eigen GitHub-account, rol Admin (reservebeheerder). `tailscale status` gecontroleerd: alleen `edge01` en `game01` zichtbaar, zoals de policy van stap 22 bedoelt. Procesdossierrij in de laag VPN. | issue #30 | 1 | PR #25 (stap 22, Tailscale-policy) gereviewd en approved |
| 7 | Stap 30: Traefik-config voor edge01 geschreven (static en dynamic gescheiden, entrypoints `lab` en `tailnet`, dashboard uit), ADR 0006 (accesslog zonder pad en headers), middlewares en routers voor join, auth en jellyfin. Lokaal getest met Traefik in Docker; daarbij een warning gevonden over `aliasHeadersStrategy` (spoofing van identity-headers) en opgelost met `delete`. | issue #41; PR #42 | 2 | - |

## Reflectie

_In te vullen in week 11: wat ging goed, wat zou ik anders doen, wat moet in productie beter._
