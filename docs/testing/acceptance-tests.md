# Acceptatietests

Centrale testmatrix (p7). Een screenshot zonder testcontext is geen bewijs. Bewaar bewijs in `evidence/<ID>-<kort>.png` of plak geredigeerde uitvoer onder de tabel.

Status: `PASS`, `FAIL` of `BLOCKED`. Bij een afwijking hoort een issue.

## Testtoestellen en testidentiteiten

We zijn met twee studenten, terwijl de opdracht er drie veronderstelt. Eén student speelt daarom soms meerdere rollen (p6.4). Elke rol heeft een eigen toestel of een eigen identiteit, en in de kolom *Identiteit/toestel* van de matrix staat telkens welke. Zo is elke test controleerbaar: wie testte, vanaf welk toestel en met welke identiteit.

### Testtoestellen

| ID | Toestel | Gebruikt als |
|---|---|---|
| `T-IT1` | laptop S1 (NetBird + Tailscale) | IT-beheerder; Tailscale-gebruiker **zonder** Minecraft-groep; Authentik-users `t-media`, `t-map` |
| `T-PT` | laptop S2 (NetBird + Tailscale) | Tailscale-gebruiker **in** `group:minecraft` (de playtester); ook IT-beheerder |
| `T-LAB` | shell op de Proxmox-host `10.20.27.6` | publieke labzijde / Guest: labclient zonder Tailscale en zonder SSH-rechten op de VM's. Alleen `curl`, `ping` en poorttests, niets installeren |
| `T-OUT` | smartphone op 4G zonder Tailscale | Guest buiten het lab |

### Testidentiteiten

| Laag | Identiteit | Rol in de tests |
|---|---|---|
| Linux | `ocean` (S1), `nicolas` (S2) | eigen account en eigen SSH-sleutel per student; nooit gedeeld |
| Tailscale | `<S1_LOGIN>` op `T-IT1` | gewone tailnetgebruiker: DNS en Traefik wel, Minecraft niet |
| Tailscale | `<S2_LOGIN>` op `T-PT` | lid van `group:minecraft`: ook TCP/25565 op `game01` |
| Authentik | `t-pending` (`pp-pending-players`) | aangemaakt via de uitnodiging; mag niets |
| Authentik | `t-player` (`pp-playtesters`) | bewijst dat playtester niet gelijk is aan Jellyfin- of kaarttoegang |
| Authentik | `t-media` (`pp-media-users`) | Jellyfin |
| Authentik | `t-map` (`pp-map-viewers`) | wereldkaart |
| Authentik | `t-it` (`pp-it-admins` + TOTP) | adminapp en Authentik-beheer |
| Jellyfin | `pp-breakglass` (lokaal) | noodtoegang tot Jellyfin |
| Authentik | `akadmin` (superuser) | break-glass voor Authentik |

De echte Tailscale-logins staan niet in Git. Wachtwoorden, TOTP-seeds en uitnodigingslinks van de testusers ook niet (p10).

## Testmatrix

| ID | Type | Eigenaar | Datum | Uitvoerder | Identiteit/toestel | Preconditie | Actie | Verwacht | Werkelijk | Status | Bewijs | Issue |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `PVE-01` | resource | S1 | | | | | | | | | | |
| `SEC-01` | negatief | S1 | | | | | | | | | | |
| `SEC-02` | negatief | S1 | | | | | | | | | | |
| `MGT-01` | positief | S1 | 19/11/2026 | Ocean | `ocean` met eigen ed25519-sleutel, `T-IT1` via NetBird | baseline van stap 11 op de 3 VM's; nog geen nftables (eerste uitvoering, opnieuw na stap 19) | `ssh <vm> hostname` voor edge01, media01, game01; negatief: `ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password <vm>` en `ssh root@<lab-IP>` | met sleutel: login lukt; met wachtwoord of als root: `Permission denied (publickey)` | met sleutel 3/3 binnen, juiste hostname; wachtwoord 3/3 geweigerd; root 3/3 geweigerd; `sudo` vraagt een wachtwoord | PASS | uitvoer hieronder (MGT-01, 19/11) | #13 |
| `VPN-01` | positief | S2 | | | | | | | | | | |
| `VPN-02` | positief | S1 | | | | | | | | | | |
| `VPN-03` | negatief | S1 | | | | | | | | | | |
| `VPN-04` | gelaagd | S2 | | | | | | | | | | |
| `DNS-01` | positief | S1 | 24/11/2026 | Ocean | `T-IT1` met Tailscale aan (`<S1_LOGIN>`, niet in `group:minecraft`); `ocean` op edge01 voor `dig` | CoreDNS draait op edge01 (stap 25); Split DNS `pixelpeak.test` naar `100.126.61.51` in de console (stap 26) | op `T-IT1`: `Resolve-DnsName <naam>.pixelpeak.test -Type A` voor jellyfin, map, minecraft, bestaatniet en `nslookup jellyfin.pixelpeak.test 10.20.27.151`; op edge01: `dig @10.20.27.151` en `dig @100.126.61.51` | via Tailscale: jellyfin en map `100.126.61.51`, minecraft `100.102.206.95`; via het lab: jellyfin `10.20.27.151`, minecraft `10.20.27.153`; onbekende naam `NXDOMAIN` | alles zoals verwacht. Eerst gaf een onbekende naam `SERVFAIL` (hosts-plugin), opgelost met zonebestanden (ADR 0005) | PASS | uitvoer hieronder (DNS-01, 24/11); screenshots buiten de repo | #49, #50 |
| `PRX-01` | positief | S2 | | | | | | | | | | |
| `PRX-02` | negatief | S1 | | | | | | | | | | |
| `PRX-03` | negatief | S1 | | | | | | | | | | |
| `WEB-01` | positief | S2 | | | | | | | | | | |
| `WEB-02` | segmentatie | S1 | | | | | | | | | | |
| `JEL-01` | positief | S2 | | | | | | | | | | |
| `JEL-02` | negatief | S2 | | | | | | | | | | |
| `IAM-01` | MFA | S2 | | | | | | | | | | |
| `IAM-02` | negatief | S2 | | | | | | | | | | |
| `IAM-03` | enrollment | S2 | | | | | | | | | | |
| `IAM-04` | negatief | S2 | | | | | | | | | | |
| `IAM-05` | least privilege | S2 | | | | | | | | | | |
| `IAM-06` | lifecycle | S2 | | | | | | | | | | |
| `MAP-01` | positief | S2 | | | | | | | | | | |
| `MAP-02` | negatief | S2 | | | | | | | | | | |
| `MAP-03` | segmentatie | S1 | | | | | | | | | | |
| `FAIL-01` | uitval | S2 | | | | | | | | | | |
| `MC-01` | positief | S1 | | | | | | | | | | |
| `MC-02` | negatief | S1 | | | | | | | | | | |

## Bewijs (geredigeerde uitvoer)

### DNS-01 (24/11/2026, Ocean, `T-IT1` en edge01)

```text
PS> Resolve-DnsName <naam>.pixelpeak.test -Type A -DnsOnly      (Tailscale aan, Split DNS)
jellyfin    -> 100.126.61.51
map         -> 100.126.61.51
minecraft   -> 100.102.206.95
bestaatniet -> DNS-naam bestaat niet (NXDOMAIN)
PS> nslookup jellyfin.pixelpeak.test 10.20.27.151              (rechtstreeks naar het labadres)
Name:    jellyfin.pixelpeak.test
Address: 10.20.27.151

ocean@edge01$ dig @<server> <naam>.pixelpeak.test
@10.20.27.151   jellyfin: 10.20.27.151    NOERROR
@10.20.27.151   minecraft: 10.20.27.153   NOERROR
@10.20.27.151   bestaatniet:              NXDOMAIN
@100.126.61.51  jellyfin: 100.126.61.51   NOERROR
@100.126.61.51  minecraft: 100.102.206.95 NOERROR
@100.126.61.51  bestaatniet:              NXDOMAIN
```

### MGT-01 (19/11/2026, Ocean, `T-IT1`)

```text
$ ssh edge01 hostname          ->  edge01
$ ssh media01 hostname         ->  media01
$ ssh game01 hostname          ->  game01
$ ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password edge01
ocean@10.20.27.151: Permission denied (publickey).      (media01 en game01: idem)
$ ssh root@10.20.27.151
root@10.20.27.151: Permission denied (publickey).       (.152 en .153: idem)
$ ssh edge01 'sudo -n true'
sudo: a password is required                             (media01 en game01: idem)
$ ssh edge01 'sudo sshd -T' | grep -E '^(permitrootlogin|passwordauthentication|allowgroups)'
permitrootlogin no
passwordauthentication no
allowgroups sshadmins                                    (media01 en game01: idem)
```
