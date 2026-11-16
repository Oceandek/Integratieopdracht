# Risicoregister

Risico's van het project en de omgeving, met de maatregel en wat er daarna nog overblijft (restrisico).
Kans en impact: laag / middel / hoog. We werken dit register bij zodra we een nieuw risico zien.

| ID | Risico | Kans | Impact | Maatregel | Restrisico | Eigenaar | Status |
|---|---|---|---|---|---|---|---|
| R01 | Werkdruk: we zijn met twee in plaats van drie, terwijl de opdracht op drie studenten rekent (p4). | hoog | hoog | Duidelijke rolverdeling en planning per week (projectcharter); infrastructuur vroeg af zodat S2 tijd heeft voor Authentik; uitbreidingen pas als alle minimumtests slagen. | Een week vertraging bij één van ons schuift het identity-deel op. | Ocean + Nicolas | open |
| R02 | Geen werkende gelicentieerde Minecraft Java-client tijdens een test of de demo; p6.11 vraagt minstens één echte verbinding. | laag | middel | Ocean en Nicolas hebben allebei een gelicentieerde Minecraft Java-account, dus we hebben een reserveclient. We zetten de serverversie vast op een versie die beide clients ondersteunen. | Een storing bij de Mojang/Microsoft-login (online-mode) blokkeert nieuwe joins. | Ocean | open |
| R03 | De Proxmox-machine is een harde grens: 5 vCPU, 15 GB RAM, 75 GB opslag (p4.1). Te veel geheugen of disk laat de host swappen of vollopen. | middel | hoog | Resourcebudget per VM, ballooning uit, CPU- en geheugenlimieten op Jellyfin en Minecraft, minstens 15 GB vrij houden, maximaal één tijdelijke snapshot per VM. | Piekbelasting tijdens een test met Jellyfin en Minecraft tegelijk. | Ocean | open |
| R04 | Uitval van één student (ziekte, examens) houdt een deel van het werk tegen. | middel | hoog | Alles staat in Git en het procesdossier; elke PR wordt door de ander nagekeken, zodat we elkaars deel kennen; Nicolas is reservebeheerder van Tailscale. | Het deel van de afwezige student gaat trager. | Ocean + Nicolas | open |
| R05 | Een secret (wachtwoord, key, token, uitnodigingslink) belandt per ongeluk in Git (p10). | middel | hoog | `.env` staat in `.gitignore`; alleen `.env.example` met `CHANGE_ME`; een pre-commit-hook blokkeert `.env`-bestanden en duidelijke secrets; review in elke PR. Gebeurt het toch: secret intrekken, vervangen en het incident documenteren. | Een secret in een vorm die de hook niet herkent. | Ocean | open |
