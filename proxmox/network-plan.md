# Proxmox - netwerkplan en uitgangssituatie

## Uitgangssituatie (gemeten op 16/11/2026, stap 5)

De Proxmox-machine van groep 6 is een geneste Proxmox-VM die door de docent beheerd wordt. We bereiken ze via NetBird met `ssh root@10.20.27.6`.

| Onderdeel | Gemeten | Grens uit de opdracht (p4.1) |
|---|---|---|
| Proxmox-versie | `pve-manager/9.2.2` (kernel `7.0.2-6-pve`) | - |
| CPU | 5 cores | 5 processorkernen |
| RAM | 14 GiB (= 15 GB), geen swap | 15 GB |
| Opslag | ZFS-pool `rpool`: 72 GB, 68 GB vrij | 75 GB |
| Storage voor VM-disks | `local-zfs` (zfspool); `local` (dir) voor ISO's en templates | - |
| ZFS-cache (ARC) | maximaal 1,3 GiB RAM | telt mee in het RAM van de host |
| Netwerk | bridge `vmbr0` op fysieke NIC `ens18`, `10.20.27.6/24` | - |
| Gateway | `10.20.0.1` | labgateway |
| DNS | `10.20.0.1`, zoekdomein `lan` | lab-DNS |
| Bestaande VM's | geen | - |

Uitvoer van de commando's:

```text
$ pveversion
pve-manager/9.2.2/b9984c6d90a4bd80 (running kernel: 7.0.2-6-pve)
$ nproc
5
$ free -h
               total        used        free      shared  buff/cache   available
Mem:            14Gi       2.1Gi        12Gi        32Mi       212Mi        12Gi
Swap:             0B          0B          0B
$ pvesm status
Name             Type     Status     Total (KiB)      Used (KiB) Available (KiB)        %
local             dir     active        70364672             128        70364544    0.00%
local-zfs     zfspool     active        70364756              96        70364660    0.00%
$ df -h /
Filesystem        Size  Used Avail Use% Mounted on
rpool/ROOT/pve-1   72G  4.6G   68G   7% /
$ ip -br a
lo               UNKNOWN        127.0.0.1/8 ::1/128
ens18            UP
vmbr0            UP             10.20.27.6/24 fe80::be24:11ff:fe67:8948/64
$ ip route | grep default
default via 10.20.0.1 dev vmbr0 proto kernel onlink
$ cat /etc/resolv.conf
search lan
nameserver 10.20.0.1
$ qm list
(leeg)
$ ZFS ARC max (/proc/spl/kstat/zfs/arcstats, c_max)
ARC max: 1.3 GiB
```

## Wat we niet wijzigen

- De managementinterface en uplink: `vmbr0` met `10.20.27.6`, en de fysieke NIC `ens18` (p4.1).
- De gateway- en DNS-instellingen van de host.
- Er draaien geen applicaties rechtstreeks op de Proxmox-host (p4.1). We gebruiken de host alleen om VM's te beheren en als testclient `T-LAB` (alleen `curl`, `ping` en poorttests, niets installeren).

## Afwijking: adres van de Proxmox-VM

De opdracht (p5.2) vraagt dat ook het adres van de buitenste Proxmox-VM binnen ons groepsblok `10.20.27.150` - `10.20.27.159` ligt. De Proxmox-VM staat op `10.20.27.6`, dus buiten het blok.
Dit is de managementinterface die we volgens p4.1 niet mogen wijzigen. We laten het adres dus zoals het is, documenteren het als afwijking, en houden `10.20.27.150` vrij (zie de projectcharter, beslissing 3).

## Gevolgen voor ons ontwerp

- **Geen swap:** te veel geheugen toewijzen laat de host niet swappen, maar laat processen of VM's crashen. Daarom geen ballooning en geen geheugenovercommit (p4.1). Het RAM-budget houdt rekening met de ZFS-cache van 1,3 GiB.
- **ZFS:** VM-disks komen op `local-zfs`. Snapshots zijn daar mogelijk (maximaal één tijdelijke per VM, p4.1).
- **Masker:** de host zelf staat op `/24`, maar onze VM's krijgen het labmasker `/16` (p5.2). De gateway `10.20.0.1` ligt binnen dat `/16`.

## Proxmox-netwerken (stap 16)

De opdracht vraagt één VirtIO-netwerkkaart per VM, rechtstreeks op de bestaande bridge `vmbr0`, en geen extra bridge of VLAN (p5.2).

| VM | NIC | Bridge | VLAN |
|---|---|---|---|
| 101 edge01 | `net0`, VirtIO | `vmbr0` | geen |
| 102 media01 | `net0`, VirtIO | `vmbr0` | geen |
| 103 game01 | `net0`, VirtIO | `vmbr0` | geen |

Controle op de Proxmox-host (16/11/2026):

```text
$ for i in 101 102 103; do echo "VM $i:"; qm config $i | grep -E '^net'; done
VM 101:
net0: virtio=BC:24:11:88:DA:70,bridge=vmbr0
VM 102:
net0: virtio=BC:24:11:4A:ED:75,bridge=vmbr0
VM 103:
net0: virtio=BC:24:11:63:A3:F3,bridge=vmbr0
$ ls /sys/class/net | grep -E '^vmbr'
vmbr0
```

Elke VM heeft precies één netwerkkaart, en `vmbr0` is de enige bridge op de host.

**Waarom geen extra bridge of VLAN:**

- De opdracht verbiedt het (p5.2), en `vmbr0` is de uplink van de docent, die we niet wijzigen (p4.1).
- De drie VM's delen hetzelfde laag-2-netwerk `10.20.0.0/16`. De scheiding tussen de zones maken we niet met aparte netwerken, maar met nftables op elke VM (alleen `edge01` mag de backendpoorten bereiken), de Tailscale-policy en Authentik. Zie `docs/network/zones-access-matrix.md`.
- `edge01` is de trust boundary voor webtoegang, maar niet de gateway of NAT-router: `media01` en `game01` gebruiken zelf de labgateway `10.20.0.1` (p5.2).
- De Proxmox-firewall gebruiken we niet (`net0` heeft geen `firewall=1`). Alle filtering gebeurt in de VM's zelf, zodat de regels in Git staan en per VM getest kunnen worden.
