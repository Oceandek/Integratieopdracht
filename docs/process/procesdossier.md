# Procesdossier

Hoe de oplossing stap voor stap tot stand kwam (§9.1). Per laag: chronologie, ontwerpkeuzes met de reden, verworpen alternatieven, problemen en mislukte pogingen, de controle waarmee de laag "klaar" was, en verwijzingen naar commits, issues en test-ID's.

## VM's en Proxmox

| Datum | Wie | Wat / waarom | Probleem en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|
| 15/11/2026 | Ocean | **Stap 1: rollen en beslissingen.** We zijn met twee, dus we verdeelden de drie rollen uit p4 over twee personen: Ocean doet netwerk, infrastructuur, VPN en Minecraft, Nicolas doet Traefik, Authentik en de webapps. Authentik is het grootste onderdeel (17 van de 80 punten) en vraagt veel tijd. Om het werk eerlijk te verdelen, neemt Ocean naast netwerk en VPN ook alle infrastructuur en de firewall op zich, zodat Nicolas zich vanaf week 8 op Authentik kan concentreren. Alternatief: Minecraft bij Nicolas, verworpen omdat Minecraft vooral netwerk en Tailscale is. De open punten uit de opdracht (scope, Proxmox-adres, versie van de SSO-plugin, kaartoptie, publieke labzijde) hebben we als beslissingen en aannames vastgelegd in de charter, telkens met de paragraaf als reden. | We wisten eerst niet of Nicolas een gelicentieerde Minecraft-client had (nodig voor de playtester-test, p6.11). Charter en risico R02 eerst met "na te vragen" opgesteld; na bevestiging van Nicolas beide bijgestuurd in een aparte commit. | Charter bevat rollen, scope, planning, afspraken, Definition of Done en 8 beslissingen; risicoregister R01-R05; bijdragenota's voor beide studenten. | `3abf633`, `d685999`, `bf7920e`, `4cb7078`, issue #1 |

## Netwerk en firewall

| Datum | Wie | Wat / waarom | Probleem en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|
| | | | | | |

## VPN (Tailscale)

| Datum | Wie | Wat / waarom | Probleem en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|
| | | | | | |

## DNS

| Datum | Wie | Wat / waarom | Probleem en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|
| | | | | | |

## Game (Minecraft en wereldkaart)

| Datum | Wie | Wat / waarom | Probleem en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|
| | | | | | |

## Reverse proxy (Traefik)

| Datum | Wie | Wat / waarom | Probleem en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|
| | | | | | |

## Identity (Authentik)

| Datum | Wie | Wat / waarom | Probleem en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|
| | | | | | |

## Applicaties (Jellyfin, adminapp, uitnodigingspagina)

| Datum | Wie | Wat / waarom | Probleem en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|
| | | | | | |

## Tests

| Datum | Wie | Wat / waarom | Probleem en oplossing | Controle "klaar" | Commit / issue / test |
|---|---|---|---|---|---|
| | | | | | |

## Bronnen

| Bron | Waarvoor gebruikt |
|---|---|
| Cursus Ch8 (reverse proxies) | basis voor de Traefik-config |
| Cursus Ch9 (Authentik) | Authentik-compose, OIDC |
| Cursus Ch10 (identity-aware access) | forward auth, outpostroute, step-up-blueprint |

## Reflectie

_Wat zouden we achteraf anders of beter doen? (week 11)_
