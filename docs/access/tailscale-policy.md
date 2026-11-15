# Tailscale: beheer, policy en toegang

## Beheer

| Wat | Keuze |
|---|---|
| Tailnet | `pixelpeak-groep6.org.github`: een aparte tailnet voor dit project, gekoppeld aan de GitHub-organisatie `pixelpeak-groep6` |
| Beheerder | Ocean (S1), GitHub-account `Oceandek` |
| Reservebeheerder | Nicolas (S2), GitHub-account `nicolashongerloot`, krijgt de rol *Admin* zodra hij de tailnet joint (stap 21) |
| Leden | alleen de twee studenten, elk met een **eigen** GitHub-identiteit. Geen gedeelde accounts of inloggegevens (p6.4) |
| Toegang tot de tailnet | via lidmaatschap van de GitHub-organisatie `pixelpeak-groep6`; Ocean beheert dat lidmaatschap |

### Waarom een nieuwe tailnet (optie A)

De opdracht vraagt één gecontroleerde project-tailnet voor het team (p6.4). We hadden twee mogelijkheden:

- **A (gekozen): een nieuwe tailnet via een GitHub-organisatie.** De tailnet bevat alleen wat bij dit project hoort, de policy begint leeg, en na de opdracht is opkuisen eenvoudig. Nicolas komt erbij met zijn eigen GitHub-account, zonder gedeelde login.
- **B (verworpen): de persoonlijke tailnet van Ocean uit de workshop van Ch6 hergebruiken** (`oceandek.github`). Daar staan nog `vm1` en `vm2`, en `vm2` adverteert een subnetroute naar `10.20.0.0/16`. Subnetroutes en brede regels naar het labnetwerk zijn in deze opdracht verboden (p6.4). Hergebruik zou dus eerst opkuis vragen, en het risico geven dat oude regels of routes blijven hangen.

### Aandachtspunten

- **Proefperiode:** de nieuwe tailnet startte met een *Enterprise trial* van 14 dagen (vanaf 16/11/2026). We kiezen geen betalend plan; daarna valt de tailnet terug op het gratis plan. We gebruiken alleen functies die ook in het gratis plan zitten (tags, groepen in de policy, policy-tests, Split DNS, MagicDNS). Na de proefperiode controleren we dat de policy en de tests nog werken.
- **Oude tailnet:** de laptop van Ocean is ook nog lid van de oude tailnet `oceandek.github`, met een subnetroute via `vm2`. Voor de tests gebruikt de laptop alleen de project-tailnet. In stap 24 controleren we dat labverkeer niet via de oude subnetroute loopt.

## Policy

_In te vullen in stap 22._

## Split DNS

_In te vullen in stap 26._

## Padanalyse en zichtbaarheid

_In te vullen in stap 29._

## Offboarding en opkuis na de opdracht

_In te vullen in stap 43._
