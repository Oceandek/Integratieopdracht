# IP-plan - groep 6

Groepsblok: `10.20.27.150` t.e.m. `10.20.27.159` (toegewezen in de lijst "CH11 - IP-adressen per groep").
Labnetwerk: `10.20.0.0/16`. Gateway en DNS van het lab: `10.20.0.1` (gemeten op de Proxmox-host, stap 5).

| Adres | Host | Rol | Masker | Gateway |
|---|---|---|---|---|
| 10.20.27.6 | Proxmox (buitenste VM, beheerd door de docent) | hypervisor, niet wijzigen | /24 (zo ingesteld door de docent) | 10.20.0.1 |
| 10.20.27.150 | - | vrij gehouden voor de buitenste Proxmox-VM (p5.2) | | |
| 10.20.27.151 | edge01 | DNS, Traefik, Tailscale | /16 | 10.20.0.1 |
| 10.20.27.152 | media01 | Authentik, Jellyfin, adminapp, uitnodigingspagina, Tailscale | /16 | 10.20.0.1 |
| 10.20.27.153 | game01 | Minecraft, wereldkaart, Tailscale | /16 | 10.20.0.1 |
| 10.20.27.154 - .159 | - | reserve | | |

Het blok van tien adressen is een administratieve grens, geen subnet. Daarom krijgen alle VM's het labmasker `/16` en geen `/28`, `/29` of `/24` (p5.2). Met `/16` ligt de gateway `10.20.0.1` in hetzelfde subnet als de VM's.

## Conflictcontrole

Uitgevoerd op 16/11/2026 vanaf de Proxmox-host (stap 6), voor er een VM bestond:

```text
$ for i in $(seq 150 159); do ping -c1 -W1 10.20.27.$i ... ; done
10.20.27.150 vrij
10.20.27.151 vrij
10.20.27.152 vrij
10.20.27.153 vrij
10.20.27.154 vrij
10.20.27.155 vrij
10.20.27.156 vrij
10.20.27.157 vrij
10.20.27.158 vrij
10.20.27.159 vrij
$ ip neigh | grep '10.20.27.15'
10.20.27.150-157 dev vmbr0 FAILED
10.20.27.158-159 dev vmbr0 INCOMPLETE
```

Geen enkel adres antwoordde op ping, en geen enkel adres had een MAC-adres (`FAILED`/`INCOMPLETE` = geen antwoord op ARP). Een toestel dat ping blokkeert, zou toch een MAC-adres tonen. Resultaat: het hele blok is vrij.

## Afwijking: adres van de Proxmox-VM

De opdracht (p5.2) vraagt dat ook het adres van de buitenste Proxmox-VM binnen het groepsblok ligt. De Proxmox-VM staat op `10.20.27.6`, dus buiten het blok.
Dat is de managementinterface/uplink van de Proxmox-machine, die we niet mogen wijzigen (p4.1).
Beslissing: niet gewijzigd en als afwijking gedocumenteerd; `.150` blijft vrij. Zie de projectcharter, beslissing 3.

## IT-toestellen (bron-IP's voor SSH)

Met dit bron-IP komen onze laptops via NetBird in het lab aan. Alleen dit adres mag straks SSH doen naar de VM's (F11, nftables in stap 18-19). Het is een labadres, geen publiek IP.

| Toestel | Student | Bron-IP in het lab | Hoe bepaald |
|---|---|---|---|
| `T-IT1` | Ocean (S1) | `10.21.2.100` | `echo $SSH_CLIENT` na login op edge01 (24/11/2026) |
| `T-PT` | Nicolas (S2) | `10.21.2.100` | sshd-log op de 3 VM's bij zijn eerste login (stap 12, 24/11/2026): `Accepted publickey for nicolas from 10.21.2.100` |

- **Allebei hetzelfde adres.** NetBird zet het verkeer van alle gebruikers om naar één adres (NAT). Andere NetBird-gebruikers, ook van andere groepen, komen dus waarschijnlijk met hetzelfde IP binnen. Een regel op bron-IP onderscheidt ons dus niet van hen. Zie risico R07 in `docs/testing/risk-register.md`.
- **Controle:** `10.21.2.100` is niet `10.20.27.6` (de Proxmox-host, `T-LAB`) en ligt niet in ons blok `10.20.27.150-159`. Onze laptops komen dus niet via de Proxmox-host binnen, en een SSH-poging vanaf `T-LAB` moet straks geweigerd worden (`SEC-02`).

## Tailscale-adressen

Elke VM is een eigen Tailscale-node met een tag (stap 23). De 100.x-adressen komen uit de CGNAT-reeks van Tailscale; het zijn geen publieke adressen. MagicDNS-namen eindigen op `.tail7a7787.ts.net`.

| VM | Tailscale-IP | Tag | Subnetroutes | Exit node | Key expiry |
|---|---|---|---|---|---|
| edge01 | 100.126.61.51 | `tag:edge` | geen | nee | uit |
| media01 | 100.99.233.108 | `tag:media` | geen | nee | uit |
| game01 | 100.102.206.95 | `tag:game` | geen | nee | uit |

Controle (19/11/2026, per VM): `tailscale ip -4`; `tailscale debug prefs` toont `"AdvertiseRoutes": null`, `"ExitNodeID": ""`, `"RouteAll": false` en `"CorpDNS": false`; `tailscale status --json | jq .Self.Tags` toont de tag; `.Self.KeyExpiry` is leeg (expiry uit). Hercontrole 04/12/2026 (stap 51) met `tailscale status --json` per VM: `.Self.Tags` is `tag:edge`, `tag:media` en `tag:game`, en geen enkele node adverteert subnetroutes (uitvoer in de [testmatrix](../testing/acceptance-tests.md#aanvullende-metingen-s1-04122026-stap-51-ocean)).
