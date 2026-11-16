# ADR 0001: één Debian-cloudimage als template, VM's klonen met cloud-init

- Datum: 16/11/2026
- Status: aanvaard
- Beslist door: Ocean (S1)

## Context

We hebben drie Debian-VM's nodig (`edge01`, `media01`, `game01`). De opdracht vraagt een schone Debian-omgeving of een kloon van een minimale template, met een correcte hostname en netwerkidentiteit, en een reproduceerbare installatie (p6.1). De Proxmox-machine is klein (p4.1), dus we willen geen overbodige software of grote disks.

## Beslissing

We downloaden het officiële Debian 13-cloudimage (`debian-13-genericcloud-amd64.qcow2`, trixie), controleren de checksum, en maken er één template van in Proxmox (VM 9000, `debian13-tpl`). De drie VM's worden daar volledige klonen van. Hostname, IP-adres, gateway, DNS, gebruiker en SSH-sleutel geven we per VM mee via cloud-init.

Gebruikte versie (16/11/2026):

| Gegeven | Waarde |
|---|---|
| Bron | `https://cloud.debian.org/images/cloud/trixie/latest/` |
| Bestand | `debian-13-genericcloud-amd64.qcow2`, 326 MiB, virtuele disk 3 GiB |
| SHA-512 (begin) | `3247873136ba09b0...` |
| Checksumcontrole | `sha512sum -c SHA512SUMS` → `OK` |
| Template | VM 9000, 1 vCPU, 1024 MB, ballooning uit, disk op `local-zfs`, cloud-init op `ide2`, seriële console |

De commando's staan in het installatie-runbook.

## Alternatieven en waarom niet

- **Drie keer installeren met de Debian-ISO:** meer werk, meer kans op kleine verschillen tussen de VM's, en moeilijker reproduceerbaar.
- **Een ISO-installatie omzetten naar een template:** kan, maar het cloudimage is al minimaal, heeft cloud-init ingebouwd, en is veel kleiner.
- **De `genericcloud`- versus de `generic`-variant:** `generic` bevat extra drivers voor fysieke hardware die we in een VM niet nodig hebben. `genericcloud` is kleiner.

## Gevolgen

- De drie VM's zijn identiek opgebouwd, en een VM opnieuw maken kost een paar commando's.
- De template neemt ± 3 GiB op `local-zfs` in; dat zit in het resourcebudget.
- `latest` verandert in de tijd. Daarom noteren we de datum en het begin van de SHA-512 van het image dat we gebruikten.
- De checksum bewijst dat het bestand intact is. Het bestand `SHA512SUMS` kwam van dezelfde server via HTTPS, maar we controleerden de GPG-handtekening (`SHA512SUMS.sign`) niet. Dat is een bewust restrisico in een labo.
- Test die het bewijst: `qm config 9000` toont `template: 1` (stap 9); de klonen starten en zijn bereikbaar (stap 10).
