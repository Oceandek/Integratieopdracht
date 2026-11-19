# VM-inventaris

Alle VM's draaien op de Proxmox-machine van groep 6 (`10.20.27.6`), met één VirtIO-netwerkkaart op `vmbr0` (p5.2). Ze zijn volledige klonen van template 9000 (zie ADR 0001), aangemaakt op 16/11/2026 (stap 10).

| ID | Naam | vCPU | RAM | Disk | Ballooning | IP | NIC | OS | Autostart |
|---|---|---:|---:|---:|---|---|---|---|---|
| 101 | edge01 | 1 | 1536 MB | 8 GiB | uit | 10.20.27.151/16 | _stap 11_ | _stap 11_ | ja |
| 102 | media01 | 2 | 5632 MB | 24 GiB | uit | 10.20.27.152/16 | _stap 11_ | _stap 11_ | ja |
| 103 | game01 | 2 | 3584 MB | 12 GiB | uit | 10.20.27.153/16 | _stap 11_ | _stap 11_ | ja |
| 9000 | debian13-tpl (template) | 1 | 1024 MB | 3 GiB | uit | - | - | Debian 13 cloudimage | nee (template) |

Gemeenschappelijk voor de drie VM's:

- gateway en DNS `10.20.0.1`, masker `/16` (p5.2);
- disks op `local-zfs`, met `discard`;
- eerste gebruiker `ocean` (S1) met een eigen ed25519-sleutel, via cloud-init. De gebruiker `nicolas` (S2) volgt in stap 11;
- seriële console (`qm terminal <id>`) voor noodtoegang via de Proxmox-host.

## Aanmaakcommando's (stap 10)

```bash
mkvm () {  # id naam cores ram_mb disk ip
  qm clone 9000 $1 --name $2 --full
  qm set $1 --cores $3 --memory $4 --balloon 0 --onboot 1 \
    --ipconfig0 ip=$6/16,gw=10.20.0.1 --nameserver 10.20.0.1 \
    --ciuser ocean --sshkeys /root/s1.pub
  qm resize $1 scsi0 $5
  qm start $1
}
mkvm 101 edge01  1 1536 8G  10.20.27.151
mkvm 102 media01 2 5632 24G 10.20.27.152
mkvm 103 game01  2 3584 12G 10.20.27.153
```

## Controle

```text
$ qm list
      VMID NAME                 STATUS     MEM(MB)    BOOTDISK(GB)
       101 edge01               running    1536               8.00
       102 media01              running    5632              24.00
       103 game01               running    3584              12.00
      9000 debian13-tpl         stopped    1024               3.00
$ ping 10.20.27.151 / .152 / .153
151 up, 152 up, 153 eerst DOWN (nog aan het opstarten), een minuut later up (3/3 antwoorden)
$ ssh edge01 hostname      (vanaf de laptop van S1)
edge01
```
