# Bijdrage en reflectie - Ocean Dekeyser (S1)

Rol: netwerk en infrastructuur (Proxmox, VM's, firewall, Tailscale, DNS, Minecraft, backend van de wereldkaart).

## Bijdrage per week

| Week | Wat ik deed | PR's / issues | Uren | Reviews voor de ander |
|---|---|---|---|---|
| 1 | Stap 1: rollen, scope en beslissingen in de charter, risicoregister R01-R05, bijdragenota's aangemaakt. Stap 2: privé repo met basisstructuur, labels, milestones, projectbord en een issue per stap, ruleset op `main` en een pre-commit-hook tegen secrets (negatief en positief getest). Stap 4 deel S1: sectie testtoestellen en testidentiteiten in de testmatrix, mijn rij in de README. Stap 5: Proxmox-host verkend met alleen leescommando's; het adres buiten ons groepsblok als afwijking vastgelegd. Stap 6: IP-plan en resourcebudget. | issues #1, #2, #4, #5, #6, #10; PR's #9, #17, #20, #21, #26 | 5 | PR #32 (stap 3), #33 (stap 4 deel S2), #34 (stap 7), #35 (stap 8) en #36 (fix stap 4) gereviewd en approved |
| 2 | Stap 9: Debian 13-template (VM 9000) uit het officiële cloudimage, SHA-512 gecontroleerd. Stap 10: `edge01`, `media01` en `game01` als volledige klonen met cloud-init (IP, gebruiker, sleutel). `game01` was bij de eerste start niet meteen bereikbaar; na een minuut wel (cloud-init). VM-inventaris. | issues #11, #12; PR's #23, #27 | 2 | PR #40 (stap 15) gereviewd en approved |
| 3 | Stap 16 deel S1: stromen F01-F13 in de toegangsregelmatrix en de Proxmox-netwerken. | issue #16; PR #24 | 1 | PR #29 (stap 16 deel S2) gereviewd en approved |
| 5 | Stap 20: project-tailnet gekoppeld aan de GitHub-organisatie, Nicolas als reservebeheerder. Stap 22: de standaardpolicy vervangen door een eigen policy met twee regels en een `tests`-blok (ADR 0004). Tailscale op de drie VM's gezet met hun tag (documentatie volgt in stap 23). | issues #15, #18; PR's #22, #25 | 2 | PR #31 (stap 21) gereviewd en approved |

## Reflectie

_In te vullen in week 11: wat ging goed, wat zou ik anders doen, wat moet in productie beter._
