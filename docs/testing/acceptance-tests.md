# Acceptatietests

Centrale testmatrix (p7). Een screenshot zonder testcontext is geen bewijs. Bewaar bewijs in `evidence/<ID>-<kort>.png` of plak geredigeerde uitvoer onder de tabel.

Status: `PASS`, `FAIL` of `BLOCKED`. Bij een afwijking hoort een issue.

Een test-ID kan meerdere rijen hebben, in volgorde van datum: de eerste uitvoering, een herhaling op de eindomgeving, of een aanvulling of regressietest na een fix. Alle rijen van een ID samen vormen de test; de laatste rij geeft de huidige status. Een zin als "volgt in stap N" in een oudere rij verwijst naar een latere rij van hetzelfde ID.

## Testtoestellen en testidentiteiten

We zijn met twee studenten, terwijl de opdracht er drie veronderstelt. Eén student speelt daarom soms meerdere rollen (p6.4). Elke rol heeft een eigen toestel of een eigen identiteit, en in de kolom *Identiteit/toestel* van de matrix staat telkens welke. Zo is elke test controleerbaar: wie testte, vanaf welk toestel en met welke identiteit.

### Testtoestellen

| ID | Toestel | Gebruikt als |
|---|---|---|
| `T-IT1` | schoollaptop S1 (NetBird + Tailscale); voor een deel van de tests een pc thuis van S1 (ook NetBird + Tailscale, zelfde rol) | IT-beheerder; Tailscale-gebruiker **zonder** Minecraft-groep |
| `T-PT` | laptop S2 (NetBird + Tailscale) | Tailscale-gebruiker **in** `group:minecraft` (de playtester); ook IT-beheerder |
| `T-LAB` | shell op de Proxmox-host `10.20.27.6` | publieke labzijde / Guest: labclient zonder Tailscale en zonder SSH-rechten op de VM's. Alleen `curl`, `ping` en poorttests, niets installeren |
| `T-OUT` | smartphone op 4G zonder Tailscale | Guest buiten het lab |

De Authentik-identiteiten hieronder zijn niet aan een toestel gebonden: we loggen ermee in op `T-IT1` of `T-PT` (meestal in een privévenster). Welke combinatie we per test gebruikten, staat in de kolom *Identiteit/toestel* van elke rij.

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
| Minecraft | `<MC_S1>` (S1), `<MC_S2>` (S2) | gelicentieerde Java-accounts; de echte namen staan alleen in `MC_WHITELIST` in `.env` op game01, niet in Git |
| Authentik | `akadmin` (superuser) | break-glass voor Authentik |

In de matrix staan de Tailscale-logins als placeholder (`<S1_LOGIN>`, `<S2_LOGIN>`); het zijn onze GitHub-accounts, zie [tailscale-policy.md](../access/tailscale-policy.md). Wachtwoorden, TOTP-seeds en uitnodigingslinks van de testusers ook niet (p10).

## Testmatrix

| ID | Type | Eigenaar | Datum | Uitvoerder | Identiteit/toestel | Preconditie | Actie | Verwacht | Werkelijk | Status | Bewijs | Issue |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `PVE-01` | resource | S1 | 20/11/2026 | Ocean | `root@pam` in de Proxmox-shell (GUI), `T-IT1` via NetBird | 3 VM's draaien, baseline + Docker + Tailscale, nog geen containers (eerste meting) | `qm config 101/102/103` (cores, memory, balloon, scsi0), `pvesm status`, `df -h /`, `zfs get volsize,refreservation,used` | samen 5 vCPU en 10,5 GiB RAM, ballooning uit, disks 8/24/12 GiB, minstens 15 GB vrij (p4.1) | 5 vCPU; 1536 + 5632 + 3584 MB = 10,5 GiB; `balloon: 0` 3/3; disks 8/24/12 GiB; `local-zfs` 6,6 GiB gebruikt en 60,4 GiB vrij (storage is `sparse`, zie resource-budget.md); `/` 61 GiB vrij | PASS | uitvoer hieronder (PVE-01, 20/11); screenshot buiten de repo | #46 |
| `PVE-01` | resource | S1 | 03/12/2026 | Ocean | `root@pam` in de Proxmox-shell (GUI); `T-IT1` (pc thuis) via NetBird voor SSH; `t-media` in Jellyfin en `<MC_S1>` in Minecraft voor de belasting | eindtoestand: alle stacks draaien (edge01 2, media01 6, game01 2 containers) | `qm listsnapshot`; herstarttest: `qm reboot 101/102/103`, na 150 s per VM `docker compose ps`, `nft list table inet hostfw`, `ss -tulpn` en de wereld nakijken; `docker stats --no-stream` op media01 en game01 tijdens een video en een Minecraft-sessie, en op edge01; `free -h`, `zfs get used`, `pvesm status`, `df -h` | per VM alleen `current`; na de herstart komt alles vanzelf terug (containers, firewall, binds op het Tailscale-adres van edge01, wereld); containers binnen hun limieten; swap ≈ 0; minstens 15 GB vrij | alleen `current`. Herstart 18:14:52-18:16:09; om 18:22 alle 10 containers `Up` (healthy waar een healthcheck bestaat), `hostfw` op de 3 VM's, CoreDNS en Traefik op `10.20.27.151` en `100.126.61.51`, bouwwerk bij `-231 96 -220` staat er nog. Tijdens de belasting: Jellyfin 401 MiB / 2 GiB, Minecraft 1,64 / 2,5 GiB, Authentik-server 515 MiB / 1,17 GiB, Traefik 134 / 256 MiB; host 9,4 GiB gebruikt, 5,2 GiB beschikbaar, swap 0; `local-zfs` 13,8 GiB gebruikt, 53,2 GiB vrij | PASS | uitvoer hieronder (eindtests S1, 03/12); [evidence/MC-01-markering-eindtest.png](evidence/MC-01-markering-eindtest.png); [`resource-budget.md`](../architecture/resource-budget.md#monitoring) (kolom *Gemeten (week 11)* en sectie *Monitoring*); runbook sectie 12 | #112 |
| `SEC-01` | negatief | S1 | 24/11/2026 | Ocean | `T-LAB` (Proxmox-shell, bash `/dev/tcp`), `T-OUT` (gsm op 4G, geen Tailscale), `T-IT1` (laptop, NetBird), `ocean` op edge01 | firewall van stap 18 actief; tijdelijke listeners `python3 -m http.server` op media01:8096 en game01:8082 (nog geen diensten) | vanaf T-LAB naar `.152:8096`, `.153:8082`, `.152:9000`, `.151/.152/.153:22` en `.151:53`; vanaf T-IT1 naar `.152:8096`, `.153:8082`, `.152:9000`; vanaf T-OUT `http://10.20.27.151`; vanaf edge01 (DMZ) naar de listeners en naar `.152:22`, `.153:22`, `.152:5432` | Guest en IT-laptop bereiken geen backendpoort; T-OUT bereikt het lab niet; edge01 bereikt de backends, maar niet SSH of 5432 van de andere VM's; DNS op edge01 open voor het lab | T-LAB: alle backends en SSH timeout, 53 open; T-IT1: backends geblokkeerd; T-OUT: pagina laadt niet; edge01: listeners succeeded, 22 en 5432 timeout. Tellers: F04 11 pakketten, F06 5 | PASS | uitvoer hieronder (SEC-01/SEC-02, 24/11); screenshot buiten de repo | #55 |
| `SEC-01` | negatief | S1 | 03/12/2026 | Ocean | `T-LAB` (Proxmox-shell, bash `/dev/tcp`); `T-OUT` (gsm op 4G, wifi en Tailscale uit) | eindtoestand na de herstart; firewall van stap 18 en alle diensten actief | vanaf T-LAB naar `.152` op 22, 8096, 9000, 8080, 8081, 5432; `.153` op 8082, 22, 25575; `.151` op 8080 en 22; ter controle `.151:80` en `.153:25565`. Vanaf T-OUT `http://join.pixelpeak.test` | alles dicht behalve Traefik (80) en Minecraft (25565); T-OUT vindt de naam niet | 11 keer `dicht`; `.151:80` en `.153:25565` `open` (18:19). T-OUT (18:37): Safari "can't open the page because the server can't be found". Dat toont vooral dat de naam niet resolvet (DNS); het pad op IP (`http://10.20.27.151`, laadt niet) testte ik vanaf T-OUT op 24/11, zie [SEC-01 en SEC-02 (24/11)](#sec-01-en-sec-02-24112026-ocean-t-lab-t-it1-t-out-edge01) | PASS | uitvoer hieronder (eindtests S1, 03/12); [evidence/SEC-01-tout-join.png](evidence/SEC-01-tout-join.png) | #112 |
| `SEC-02` | negatief | S1 | 24/11/2026 | Ocean | `T-LAB` (Proxmox-shell, geen IT-bron-IP) | firewall van stap 18 actief; SSH alleen vanaf `10.21.2.100` (F11) | `ssh ocean@10.20.27.151` en een poorttest op 22 naar de 3 VM's | geen SSH-verbinding: timeout | `ssh: connect to host 10.20.27.151 port 22: Connection timed out` (exit 255); poort 22 op `.151`, `.152`, `.153`: timeout | PASS | uitvoer hieronder (SEC-01/SEC-02, 24/11); screenshot buiten de repo | #55 |
| `SEC-02` | negatief | S1 | 03/12/2026 | Ocean; Nicolas (`T-PT`) | `T-LAB`; `T-IT1` (pc thuis) en `T-PT` met alleen Tailscale (NetBird uit); `t-player` in een privévenster | eindtoestand; F11/F12; Tailscale-policy zonder regel voor poort 22; `t-player` alleen in `pp-playtesters` | T-LAB `ssh ocean@10.20.27.151`; `Test-NetConnection` naar poort 22 op de 3 Tailscale-adressen vanaf T-IT1 en T-PT; als `t-player` naar `http://auth.pixelpeak.test/if/admin/` | geen SSH vanaf T-LAB of de tailnet; geen Authentik-beheer voor `t-player` | T-LAB `Connection timed out` (exit 255); poort 22: 3 keer `False` vanaf T-IT1 (18:34) en vanaf T-PT (18:29:52); `t-player` wordt doorgestuurd naar `/if/user/#/library`: "No Applications available", geen knop *Admin interface* | PASS | uitvoer hieronder (eindtests S1, 03/12); [evidence/SEC-02-t-player-admin-redirect.png](evidence/SEC-02-t-player-admin-redirect.png) | #112 |
| `SEC-02` | negatief | S1 | 09/12/2026 | Ocean | `T-IT1` (pc thuis), privévenster; Staff: `t-media` (alleen `pp-media-users`) | hercheck na `v1.0`: Staff (rol uit p6.3) was voor het Authentik-beheer nog niet apart getest, alleen `t-player` (03/12) | als `t-media` naar `http://auth.pixelpeak.test/if/admin/` (± 20:59) | geen Authentik-beheer voor Staff | doorgestuurd naar `/if/user/#/library` (*Application Dashboard*), aangemeld als `t-media`, geen knop *Admin interface*; de adminapp weigert Staff al (`IAM-01`, `t-media` geweigerd door de groep) | PASS | [evidence/SEC-02-staff-t-media-admin-redirect.png](evidence/SEC-02-staff-t-media-admin-redirect.png) | - |
| `MGT-01` | positief | S1 | 19/11/2026 | Ocean | `ocean` met eigen ed25519-sleutel, `T-IT1` via NetBird | baseline van stap 11 op de 3 VM's; nog geen nftables (eerste uitvoering, opnieuw na stap 19) | `ssh <vm> hostname` voor edge01, media01, game01; negatief: `ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password <vm>` en `ssh root@<lab-IP>` | met sleutel: login lukt; met wachtwoord of als root: `Permission denied (publickey)` | met sleutel 3/3 binnen, juiste hostname; wachtwoord 3/3 geweigerd; root 3/3 geweigerd; `sudo` vraagt een wachtwoord | PASS | uitvoer hieronder (MGT-01, 19/11) | #13 |
| `MGT-01` | positief | S2 | 24/11/2026 | Nicolas | `nicolas` met eigen ed25519-sleutel (passphrase), `T-PT` via NetBird | baseline van stap 11 op de 3 VM's; `~\.ssh\config` met `User nicolas`, `IdentitiesOnly yes`; nog geen nftables (opnieuw na stap 19) | `ssh <vm> 'hostname; id'` voor edge01, media01, game01; `sudo true` per VM; negatief: `ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password <vm>` en `ssh root@<lab-IP>` met eigen sleutel | met sleutel: login lukt, `id` toont `sudo` en `sshadmins`; met wachtwoord of als root: `Permission denied (publickey)` | met sleutel 3/3 binnen, juiste hostname, `id` toont `27(sudo)` en `sshadmins`; `sudo true` vraagt 3/3 een wachtwoord en lukt; wachtwoord 3/3 geweigerd; root 3/3 geweigerd | PASS | uitvoer hieronder (MGT-01, 24/11) | #47 |
| `MGT-01` | positief | S1 | 03/12/2026 | Ocean; Nicolas | `ocean` op `T-IT1` (pc thuis) en `nicolas` op `T-PT`, elk met de eigen sleutel via NetBird | eindtoestand na de herstart; F11 (SSH alleen vanaf `10.21.2.100`), `AllowGroups sshadmins` | `ssh <vm> 'hostname; id'` voor edge01, media01, game01 | login lukt met de eigen sleutel; beide in `sshadmins` | Ocean (18:22): `uid=1000(ocean)`, groepen o.a. `sudo` en `sshadmins`; Nicolas (18:32:54): `uid=1001(nicolas)`, `sudo` en `sshadmins`; op alle 3 de VM's | PASS | uitvoer hieronder (eindtests S1, 03/12) | #112 |
| `VPN-01` | positief | S2 | 02/12/2026 | Nicolas | `t-media` op `T-PT`: NetBird **uit**, hosts-regel uit, alleen Tailscale; Chrome-incognito | Split DNS (stap 24), R-TS-01 (F02), route `jellyfin` op entrypoint `tailnet` | eerst `Test-NetConnection 10.20.27.151 -Port 80` (labpad moet dicht zijn), dan Jellyfin-SSO als `t-media` en een film afspelen; Traefik-log op edge01 gefilterd op entrypoint `tailnet` | labpad `False`; SSO en afspelen lukken; in de log `ClientHost` = het Tailscale-adres van `T-PT` | labpad `False`; login 16:00, film speelt 16:04. Traefik-log 16:05:25-16:05:45: `ClientHost` `100.118.113.78`, `RequestHost` `jellyfin.pixelpeak.test`, `RouterName` `jellyfin@file`, entrypoint `tailnet`, `ServiceURL` `http://10.20.27.152:8096`, om de 10 s een `POST` `204` (afspeelvoortgang) | PASS | [evidence/VPN-01-jellyfin.png](evidence/VPN-01-jellyfin.png); log hieronder | #105 |
| `VPN-02` | positief | S1 | 27/11/2026 | Nicolas (join), Ocean (serverlog) | `T-PT` met Tailscale aan en NetBird **uit**, `<S2_LOGIN>` in `group:minecraft`, Java-naam `<MC_S2>` (op de whitelist) | Minecraft draait op game01 (stap 27); Split DNS (stap 26); R-TS-02 in de policy | DNS-opzoeking van `minecraft.pixelpeak.test`; poorttest 25565 via Tailscale; controle naar het labadres `10.20.27.153:25565`; joinen op `minecraft.pixelpeak.test` | DNS geeft het Tailscale-IP van game01; 25565 via Tailscale bereikbaar, het labadres niet; join lukt | DNS `100.102.206.95`; via Tailscale `True`, `10.20.27.153:25565` `False`; serverlog: `<MC_S2>[/100.118.113.78:58297] logged in`; pad `relay "ams"` (eduroam, stap 29) | PASS | uitvoer hieronder (Minecraft, 24/11 en 27/11); screenshots buiten de repo | #73 |
| `VPN-02` | positief | S1 | 03/12/2026 | Nicolas | `T-PT` met Tailscale aan en NetBird uit, `<S2_LOGIN>` in `group:minecraft` | eindtoestand na de herstart; R-TS-02 (F08) | `Test-NetConnection minecraft.pixelpeak.test -Port 25565` | `True` via Tailscale | 18:29:52: `RemoteAddress 100.102.206.95`, `InterfaceAlias Tailscale`, `TcpTestSucceeded True` | PASS | uitvoer hieronder (eindtests S1, 03/12) | #112 |
| `VPN-03` | negatief | S1 | 24/11/2026 | Ocean | `T-IT1` met Tailscale aan, `<S1_LOGIN>`: tailnetlid maar **niet** in `group:minecraft` (zelfde rechten als een media-only gebruiker) | Minecraft draait op game01; R-TS-02 alleen voor `group:minecraft` | `Test-NetConnection 100.102.206.95 -Port 25565`; controle `Test-NetConnection 100.126.61.51 -Port 53` | geen verbinding naar Minecraft via Tailscale; DNS op edge01 wel (R-TS-01) | 25565: `False`; 53: `True`. Op 27/11 ook `tailscale ping game01`: `no such host` (game01 niet in de netmap) | PASS | uitvoer hieronder (Minecraft, 24/11 en 27/11); screenshots buiten de repo | #73 |
| `VPN-03` | negatief | S1 | 03/12/2026 | Ocean | `T-IT1` (pc thuis) met alleen Tailscale (NetBird uit), `<S1_LOGIN>` niet in `group:minecraft` | eindtoestand na de herstart; F09 | `Test-NetConnection 100.102.206.95 -Port 25565`; controle `100.126.61.51:80` | 25565 `False`; controle `True` | 25565 `False`, 80 `True` (18:31-18:34) | PASS | uitvoer hieronder (eindtests S1, 03/12) | #112 |
| `VPN-04` | gelaagd | S2 | 02/12/2026 | Nicolas | `T-PT` als `t-player`: (1)-(3) NetBird uit, Tailscale aan; (4) NetBird aan | `t-player` in `pp-playtesters`, niet in `pp-media-users`; geen SSH-sleutel voor `t-player` op de VM's; R-TS-02 geeft alleen 25565 op game01 | (1) `curl.exe http://join.pixelpeak.test/` (2) Jellyfin-SSO als `t-player` (3) `Test-NetConnection 100.102.206.95 -Port 22` (4) `ssh t-player@10.20.27.153` | elke laag weigert apart: proxy bereikbaar (`200`), Authentik weigert, Tailscale laat poort 22 niet door, SSH weigert | ± 16:10: (1) `200` (2) Authentik "Permission denied" (3) `False` (4) `Permission denied` | PASS | geen screenshot | #105 |
| `VPN-04` | gelaagd | S2 | 05/12/2026 | Nicolas | `T-PT` als playtester (`<S2_LOGIN>` in `group:minecraft`), NetBird en Tailscale aan; Edge InPrivate (alle vensters eerst dicht) als `t-player`; `s2-admin` in Chrome voor Events | herhaling met exacte tijden en bewijs (de rij van 02/12 had "± 16:10" en geen screenshot); `t-player` in `pp-playtesters`, niet in `pp-media-users`; geen account `t-player` op de VM's | (1) 13:14:04 PowerShell: `curl.exe --resolve join.pixelpeak.test:80:100.126.61.51`; `Test-NetConnection 100.102.206.95` op **25565 en 22** in dezelfde run; `ssh -o BatchMode=yes t-player@10.20.27.153 exit` (2) 13:16 `jellyfin.pixelpeak.test` → SSO als `t-player` (3) Events → *Beleidsuitvoering* van `t-player` openklappen | proxy `200`; 25565 `True` en 22 `False` (er is een Tailscale-pad naar game01, de policy laat alleen 25565 door); SSH weigert; Authentik weigert Jellyfin met `passing: false` op `pp-allow-media-users` | (1) `join` `200`; poort 25565 `True` en poort 22 `False`, beide *via Tailscale*; `t-player@10.20.27.153: Permission denied (publickey).` (2) 13:16 "Toestemming geweigerd - t-player - Verzoek is geweigerd." (3) *Inloggen* `t-player` 13:16:09, *Beleidsuitvoering* 13:16:11, client-IP `100.118.113.78` (pad Tailscale): binding `Jellyfin #0` → `pp-allow-media-users`, *Doorgeven: false* | PASS | `evidence/VPN-04-netwerk.png`, `evidence/VPN-04-jellyfin-denied.png`, `evidence/VPN-04-event-false.png`; uitvoer hieronder (stap 46) | #115 |
| `DNS-01` | positief | S1 | 24/11/2026 | Ocean | `T-IT1` met Tailscale aan (`<S1_LOGIN>`, niet in `group:minecraft`); `ocean` op edge01 voor `dig` | CoreDNS draait op edge01 (stap 25); Split DNS `pixelpeak.test` naar `100.126.61.51` in de console (stap 26) | op `T-IT1`: `Resolve-DnsName <naam>.pixelpeak.test -Type A` voor jellyfin, map, minecraft, bestaatniet en `nslookup jellyfin.pixelpeak.test 10.20.27.151`; op edge01: `dig @10.20.27.151` en `dig @100.126.61.51` | via Tailscale: jellyfin en map `100.126.61.51`, minecraft `100.102.206.95`; via het lab: jellyfin `10.20.27.151`, minecraft `10.20.27.153`; onbekende naam `NXDOMAIN` | alles zoals verwacht. Eerst gaf een onbekende naam `SERVFAIL` (hosts-plugin), opgelost met zonebestanden (ADR 0005) | PASS | uitvoer hieronder (DNS-01, 24/11); screenshots buiten de repo | #49, #50 |
| `DNS-01` | positief | S1 | 03/12/2026 | Ocean | `T-IT1` (pc thuis) met alleen Tailscale; hosts-bestand zonder `pixelpeak`-regel | CoreDNS op edge01, Split DNS `pixelpeak.test` in de console | `Resolve-DnsName <naam>.pixelpeak.test -Type A` voor jellyfin, map, minecraft en auth | Tailscale-adressen (100.x) | jellyfin, map, auth `100.126.61.51` (edge01); minecraft `100.102.206.95` (game01) | PASS | uitvoer hieronder (eindtests S1, 03/12) | #112 |
| `PRX-01` | positief | S2 | 27/11/2026 | Nicolas | `T-PT`: labzijde via NetBird (bron `10.21.2.100`) en tailnet via Tailscale (`100.118.113.78`); `nicolas` op edge01 voor de log | Traefik v3.7.19 draait op edge01 (stap 32), media01-stack draait (stap 31); **deel 1**: join, auth, jellyfin (admin en map volgen in stap 41) | `curl.exe -sI --resolve <host>:80:<edge-IP>` voor join, auth, jellyfin en een onbekende host, op `10.20.27.151` en `100.126.61.51`; `Test-NetConnection 10.20.27.151` op 8080 en 8082; accesslog met `jq` | join `200`, auth `302` naar de login, jellyfin `302`, onbekend `404`, security headers op elke route; dashboard en ping niet bereikbaar; log met bron, host, router en entrypoint, zonder pad | lab en tailnet: join `200`, jellyfin `302` (`web/`); auth `302` naar `/flows/-/default/authentication/`; onbekend `404`; `nosniff` op elke route; 8080 en 8082 `False`; log: `lab` voor `10.21.2.100`, `tailnet` voor `100.118.113.78`; nep-token en nep-cookie 0 keer in de log (ADR 0006). Deel 1 van de test. | PASS | uitvoer hieronder (PRX-01, 27/11) | #71 |
| `PRX-01` | positief | S2 | 29/11/2026 | Nicolas | `T-PT` met Tailscale aan (`100.118.113.78`), Chrome; Jellyfin-account `pp-breakglass` (lokaal); `nicolas` op media01 | Traefik draait (stap 32); Jellyfin 10.11.11 op media01, setup-wizard gedaan (stap 33); **deel 2**: Jellyfin-route met forwarded headers, websocket en direct play | Dashboard → Activiteit voor en na *Bekende proxy's* = `10.20.27.151` (+ `docker compose restart jellyfin`); testfilm afspelen via `http://jellyfin.pixelpeak.test` met ⚙ → Afspeelinfo en F12 → Network → filter *Socket*; `sudo docker stats --no-stream pixelpeak-media-jellyfin-1` | na de known proxy toont Jellyfin het IP van de laptop, niet `10.20.27.151`; *Direct afspelen*; `socket`-request `101`; Jellyfin onder 2 GiB | voor (16:30): `10.20.27.151`; na (16:51): `100.118.113.78`; Afspeelmethode *Direct afspelen* (mp4, H264, AAC); `socket` `101` websocket; 321 MiB / 2 GiB. Chrome noemt de filter *Socket*, niet *WS*. Deel 2 van de test. | PASS | [evidence/PRX-01-jellyfin-known-proxy.png](evidence/PRX-01-jellyfin-known-proxy.png), [evidence/PRX-01-jellyfin-directplay-ws.png](evidence/PRX-01-jellyfin-directplay-ws.png), uitvoer hieronder (PRX-01 deel 2) | #84 |
| `PRX-01` | positief | S2 | 05/12/2026 | Nicolas | `T-PT`: NetBird aan (lab via `wt0`, bron `10.21.2.100`) en Tailscale aan (`100.118.113.78`); `nicolas` op edge01 voor de log | eindtoestand na de herstart van 03/12 (stap 45); **eindrij**: alle vijf de hosts, ook admin en map (die stonden nog in geen enkele `PRX-01`-rij) | 13:10:39 `curl.exe -s -o NUL -w "%{http_code} %{redirect_url}" --resolve <host>:80:<IP>` voor join, auth, jellyfin, admin, map en `onbekend`, op `10.20.27.151` en `100.126.61.51` (query van de redirect weggeknipt); daarna de accesslog op edge01 (`time`, `entryPointName`, `ClientHost`, `RequestHost`, `RouterName`, `DownstreamStatus`) | beide entrypoints geven per host hetzelfde antwoord via dezelfde router; beschermde hosts sturen door naar Authentik; onbekende host `404` zonder router | lab en tailnet identiek: join `200`; auth `302` → `/flows/-/default/authentication/`; jellyfin `302` → `/web/`; admin en map `302` → `auth.pixelpeak.test/application/o/authorize/`; onbekend `404`. Log 12:10:39-12:10:41 UTC: `join@file`, `authentik@file`, `jellyfin@file`, `admin@file`, `map@file` op `lab` (`10.21.2.100`) en `tailnet` (`100.118.113.78`); onbekend router `-` | PASS | `evidence/PRX-01-eind.png`; uitvoer hieronder (stap 46) | #115 |
| `PRX-01` | positief | S2 | 06/12/2026 | Nicolas (curl via Claude Code op `T-PT`) | `T-PT`: NetBird aan (lab, `10.20.27.151`) en Tailscale aan (`100.126.61.51`), zonder login; `nicolas` op edge01 voor de log | fix #123: op de routers `admin` en `map` staat `security-headers` nu vóór `authentik-forward` (`7b39077`); edge01 via `sudo pp-deploy s2/fix-xframe-forward-auth` om 14:54:57 (akkoord Ocean). Op 05/12 kwam de `302` van admin en map zonder security headers | 14:46:58 (voor de deploy) en 14:55:32 (erna): `curl.exe -s -o NUL -D - --resolve <host>:80:<IP>` voor admin en map op beide IP's; Traefik-log op edge01 sinds 13:50 UTC | ook de `302` van de forward auth krijgt de security headers; geen herstart van Traefik nodig (`watch: true`) | voor: 4 keer `302` zonder `X-Frame-Options`. Na: 4 keer `302` → `auth.pixelpeak.test/application/o/authorize/` met `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`; Traefik niet herstart (`Up 2 days`). Log: 13:54:56 UTC 10 keer `ERR` "middleware ... does not exist" voor alle routers, 13:54:58 config weer volledig (zie hieronder) | PASS | uitvoer hieronder (fix #123, 06/12) | #123 |
| `PRX-02` | negatief | S1 | 27/11 en 29/11/2026 | Ocean | `T-IT1` via NetBird (labpad, 27/11) en via Tailscale (`<S1_LOGIN>`, 29/11); `T-LAB` (Proxmox-shell); `ocean` op edge01 en media01 | Jellyfin draait op media01 (stap 31), Traefik op edge01 (stap 32), nftables F03/F04 (stap 18) | `Test-NetConnection` naar `10.20.27.152:8096` en naar het Tailscale-adres van media01 `100.99.233.108:8096`; T-LAB `timeout 3 bash -c "</dev/tcp/10.20.27.152/8096"`; controle vanaf edge01 `curl -sI http://10.20.27.152:8096/health` | 8096 dicht voor eindgebruikers (lab, laptop, tailnet); edge01 bereikt Jellyfin wel | laptop lab `False`, laptop Tailscale `False`, T-LAB `timeout`; edge01 `HTTP/1.1 200 OK`; op media01 luistert 8096 alleen op `10.20.27.152` | PASS | uitvoer hieronder (PRX-02, PRX-03, WEB-02, 27/11 en 29/11); screenshots buiten de repo | #79 |
| `PRX-02` | negatief | S1 | 03/12/2026 | Ocean | `T-LAB`; `T-IT1` (pc thuis) via NetBird (labpad) en met alleen Tailscale; `ocean` op edge01 | eindtoestand na de herstart; F03/F04 | 8096 op `.152` vanaf T-LAB en vanaf T-IT1 (labpad); op `100.99.233.108` vanaf T-IT1 (Tailscale); vanaf edge01 `curl -sI http://10.20.27.152:8096/health` | Jellyfin alleen via Traefik: dicht voor iedereen behalve edge01 | T-LAB `dicht`; labpad `False` (18:42); Tailscale `False`; edge01 `HTTP/1.1 200 OK` | PASS | uitvoer hieronder (eindtests S1, 03/12) | #112 |
| `PRX-03` | negatief | S1 | 27/11 en 29/11/2026 | Ocean | `T-IT1` via NetBird (labpad, 27/11) en via Tailscale (`<S1_LOGIN>`, 29/11); `T-LAB` (Proxmox-shell); `ocean` op edge01 en media01 | media01-stack (stap 31), kaart op game01 (stap 34), Traefik zonder dashboard (stap 32); nftables F04/F06 | vanaf laptop en T-LAB: `.152` op 5432, 8081, 9000 (en 8080), `.153:8082`, `.151:8080` en `:8082`, edge01 via Tailscale op 8080 en 8082, media01 via Tailscale op 8081, 9000, 8080, game01 via Tailscale op 8082; controle Traefik op `.151:80` en `100.126.61.51:80`; op media01 `ss -tlnp` en `docker ps` | database, join-backend, Authentik-backend, kaartbackend, dashboard en ping niet bereikbaar; alleen Traefik op 80 | laptop via lab en via Tailscale: alles `False`, behalve Traefik op `10.20.27.151:80` en `100.126.61.51:80` (`True`, controle); T-LAB: alles `timeout`, behalve `151:80 open`; edge01 naar `.152:5432`: dicht. Op media01 luistert 5432 nergens (postgresql: `5432/tcp`, niet gepubliceerd); 8080, 8081, 8096 en 9000 alleen op `10.20.27.152` | PASS | uitvoer hieronder (PRX-02, PRX-03, WEB-02, 27/11 en 29/11); screenshots buiten de repo | #79 |
| `PRX-03` | negatief | S1 | 03/12/2026 | Ocean | idem `PRX-02`; `ocean` op media01 | eindtoestand; F04, F06, F15 | 5432, 8081, 9000 en 8080 op `.152`, 8082 op `.153`, 8080 op `.151`, vanaf T-LAB, het labpad en Tailscale; op media01 `sudo ss -tlnp \| grep 5432` | alles dicht; 5432 luistert niet op de VM | T-LAB alles `dicht`; labpad en Tailscale alles `False`; media01: geen 5432 (alleen `10.20.27.152` op 8080, 8081, 8096, 9000) | PASS | uitvoer hieronder (eindtests S1, 03/12); [listeners/media01-eind.txt](../operations/listeners/media01-eind.txt) | #112 |
| `PRX-03` | negatief | S1 | 04/12/2026 | Ocean | `ocean` op media01 (via NetBird) | eindtoestand; F14 en F15; netwerk `db` met `internal: true` in `media01/compose.yml` | `docker network inspect` van de 3 Compose-netwerken; vanuit `jellyfin` (bash `/dev/tcp`), `adminapp` en `worker` (Python `socket`) een verbinding naar het IP van PostgreSQL op 5432 | alleen de Authentik-containers bereiken PostgreSQL; `db` is internal | `db`: internal, leden `worker`, `server`, `postgresql`; `apps` (`jellyfin`, `adminapp`, `join`) en `authentik` (`server`, `worker`) zonder PostgreSQL; `jellyfin` en `adminapp` `DICHT`, `worker` `OPEN` | PASS | uitvoer hieronder (aanvullende metingen S1, 04/12) | #121 |
| `WEB-01` | positief | S2 | 27/11/2026 | Ocean (labzijde), Nicolas (Tailscale) | `T-LAB` (Proxmox-shell, labnet zonder Tailscale, geen login); `T-PT` via Tailscale (`100.118.113.78`) | Traefik draait op edge01 (stap 32), join-pagina op media01 (stap 31); publieke buitenzijde = labnet `10.20.0.0/16` (charter, beslissing 7) | `T-LAB`: `curl -sI -H "Host: join.pixelpeak.test" http://10.20.27.151/`; `T-PT`: `curl.exe -sI` naar `join.pixelpeak.test` via Split DNS en via `--resolve` op `100.126.61.51` | join-pagina zonder login, `200`, vanaf de labzijde en via Tailscale | `T-LAB` (10:06:57): `200 OK`, `text/html`, `nosniff`, `X-Frame-Options: DENY`; `T-PT` (09:56): `200` via `100.126.61.51`, ook via Split DNS; in de accesslog entrypoint `tailnet`. Observatie: header `Server: nginx/1.30.6` toont de versie | PASS | uitvoer hieronder (WEB-01, 27/11); screenshot `T-LAB`: [evidence/WEB-01-tlab.png](evidence/WEB-01-tlab.png) | #71 |
| `WEB-01` | positief | S2 | 09/12/2026 | Nicolas | `T-PT` met Tailscale aan (`100.118.113.78`), geen login; `nicolas` op edge01 (labzijde: entrypoint `lab` op `10.20.27.151`) en op media01 | herhaling na de fix van #78: `server_tokens off;` in de join-container (`380714d`); media01 via `sudo pp-deploy s2/audit-s1-en-issue-78` + `sudo docker compose up -d join` om 17:36:07 (akkoord Ocean); op 27/11 toonde de header `Server: nginx/1.30.6` | 17:34:59 (voor de deploy) en 17:38:54 (erna) op `T-PT`: `curl.exe -sI http://join.pixelpeak.test/` (Split DNS); 17:39:25 op edge01: `curl -sI -H "Host: join.pixelpeak.test" http://10.20.27.151/`; accesslog met `jq`; `docker compose ps join` en `nginx -T` op media01 | join-pagina zonder login `200` via het lab en via Tailscale, met de security headers, en `Server: nginx` **zonder** versie | voor: `200`, `Server: nginx/1.30.6`. Na: lab en tailnet `200`, `Server: nginx` zonder versie, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`; zelfde pagina (`Content-Length: 2722`, zelfde `Etag`). Log: `join@file` op `tailnet` (`100.118.113.78`) en `lab` (`10.20.27.151`), telkens `200`. media01: `join` *healthy*, `nginx -T` bevat `server_tokens off;` | PASS | [evidence/WEB-01-voor-78.png](evidence/WEB-01-voor-78.png), [evidence/WEB-01-na-78.png](evidence/WEB-01-na-78.png); uitvoer hieronder (WEB-01, 09/12) | #78 |
| `WEB-02` | segmentatie | S1 | 27/11 en 29/11/2026 | Ocean | `T-IT1` via NetBird (labpad, 27/11) en via Tailscale (`<S1_LOGIN>`, 29/11); `T-LAB` (Proxmox-shell); `ocean` op edge01 en media01 | join-pagina (nginx) draait op media01 (stap 31); F03/F04 | `docker ps` op media01; vanaf edge01 `curl` naar `10.20.27.152:8081`; vanaf laptop en T-LAB naar `10.20.27.152:8081`, laptop ook naar `100.99.233.108:8081` | de join-pagina draait op media01; alleen edge01 bereikt poort 8081 | `pixelpeak-media-join-1 10.20.27.152:8081->80/tcp`; edge01 `200`; laptop lab en Tailscale `False`, T-LAB `timeout`. Via Traefik wel bereikbaar zonder login (`WEB-01`) | PASS | uitvoer hieronder (PRX-02, PRX-03, WEB-02, 27/11 en 29/11); screenshots buiten de repo | #79 |
| `WEB-02` | segmentatie | S1 | 03/12/2026 | Ocean | `ocean` op media01 en edge01; `T-LAB`; `T-IT1` (labpad en Tailscale) | eindtoestand; F03/F04 | `sudo docker compose ps join` op media01; vanaf edge01 `curl` naar `10.20.27.152:8081`; vanaf T-LAB, het labpad en Tailscale naar 8081 | join-container draait; edge01 `200`; verder dicht | `pixelpeak-media-join-1` Up (healthy), `10.20.27.152:8081->80/tcp`; edge01 `200`; T-LAB `dicht`, labpad en Tailscale `False` | PASS | uitvoer hieronder (eindtests S1, 03/12) | #112 |
| `JEL-01` | positief | S2 | 01/12 en 02/12/2026 | Nicolas | `t-media` op `T-PT` via Tailscale (Remote Address `100.126.61.51` = edge01 op de tailnet), Chrome-incognito | application en provider `Jellyfin` (OIDC, Confidential, Strict redirect URI, stap 37); `t-media` in `pp-media-users` | privévenster → `http://jellyfin.pixelpeak.test/` → *Aanmelden met PixelPeak SSO* → login als `t-media` → film afspelen. Daarna (02/12): F12 Network tijdens de login, Traefik-log op edge01, SSO, logout in Jellyfin en in Authentik, strikte redirect URI | login via `auth.`, terug in Jellyfin, de film speelt met *Direct playing*; `authorize` gevolgd door de terugkeer met `code`; een backchannel-request van `10.20.27.152`; geen tweede wachtwoord; met een foute redirect URI weigert Authentik | 01/12 19:08: *The Brementown Musicians* speelt, *Direct afspelen*, mp4 H264/AAC, WebSocket `101`. Code flow: `authorize` → `302` naar de consent-flow, daarna `/sso/OID/redirect/authentik?code=...` → `200` (15:08:18). Backchannel: 5 requests van `10.20.27.152` via router `authentik@file` (15:08:16-15:08:18). SSO zonder wachtwoord. Logout: na Jellyfin meteen terug binnen (15:21), na Authentik opnieuw login (15:22), maar een open Jellyfin-sessie blijft (geen single logout). Strikte redirect: "Redirect URI Error" (15:52), teruggezet, SSO OK (15:54). Details hieronder. Afwijking: de code komt uit de consent-flow, niet rechtstreeks uit `authorize`. | PASS | [evidence/JEL-01-directplay.png](evidence/JEL-01-directplay.png), [evidence/JEL-01-codeflow-redirect.png](evidence/JEL-01-codeflow-redirect.png) (`code` afgedekt), [evidence/JEL-01-backchannel.png](evidence/JEL-01-backchannel.png), [evidence/JEL-01-redirect-fout.png](evidence/JEL-01-redirect-fout.png) | #105 |
| `JEL-02` | negatief | S2 | 01/12/2026 | Ocean (kruistest S1) | `t-player` op `T-IT1` (pc thuis van S1) via Tailscale (`100.93.45.83` in de Events), nieuw privévenster; controle als `s1-admin` | application en provider `Jellyfin` (OIDC, stap 37) met de expression policy `pp-allow-media-users` (*Execution logging* aan); `t-player` zit alleen in `pp-playtesters`, niet in `pp-media-users` | `http://jellyfin.pixelpeak.test/` → *Aanmelden met PixelPeak SSO* → inloggen als `t-player` met het wachtwoord; daarna als `s1-admin` Events → Logs nakijken | login bij Authentik lukt, maar Authentik weigert de toegang tot de application: geen redirect met `code` naar Jellyfin en dus geen Jellyfin-account; een `policy_execution` met `false` | Authentik toont "Permission denied / Request has been denied", geen Jellyfin-account aangemaakt. Events: `Policy execution` 18:23:52, binding *Binding from Jellyfin #0 to Policy pp-allow-media-users*, object *Jellyfin*, **Passing: false**. De weigering gebeurt dus al in Authentik, vóór de Role-controle van de SSO-plugin | PASS | [evidence/JEL-02-denied.png](evidence/JEL-02-denied.png), [evidence/JEL-02-events.png](evidence/JEL-02-events.png) (context door Authentik gemaskeerd) | #105 |
| `IAM-01` | MFA | S2 | 02/12/2026 | Nicolas | `T-PT` via Tailscale (`100.118.113.78`), telkens een nieuw incognitovenster; `t-it` (met TOTP), `t-media`, `t-map` (zonder TOTP); `s2-admin` voor de groepswijziging | route `admin` met forward auth (stap 41); provider `PixelPeak Admin` met policy `pp-allow-it-admins` en flow `pp-admin-step-up` (`last_auth_threshold` 0, zonder TOTP-toestel weigeren, stap 40) | (a) `admin.pixelpeak.test` als `t-it` (b) idem als `t-media` (c) eerst `map.` als `t-it`, dan in hetzelfde venster `admin.` (d) `t-map` tijdelijk in `pp-it-admins`, dan `admin.` als `t-map`, daarna weer uit de groep | (a) TOTP-vraag, daarna de adminapp (b) geweigerd (c) een **nieuwe** TOTP-vraag bij `admin.` (d) geweigerd, want geen TOTP-toestel | (a) 16:39: TOTP gevraagd, adminapp toont `t-it`, `pp-it-admins`, `Meta-App` `pixelpeak-admin`, geen e-mail of uid (b) 16:43: "Toestemming geweigerd" (c) 16:45: opnieuw "Verificatiecode" voor `t-it`, daarna de adminapp (d) 16:48:31: "Extra verificatie voor PixelPeak Admin ... No (allowed) MFA authenticator configured."; om 16:49 weer uit de groep | PASS | [evidence/IAM-01-adminpagina.png](evidence/IAM-01-adminpagina.png), [evidence/IAM-01-tmedia-denied.png](evidence/IAM-01-tmedia-denied.png), [evidence/IAM-01-stepup-totp.png](evidence/IAM-01-stepup-totp.png), [evidence/IAM-01-tmap-denied.png](evidence/IAM-01-tmap-denied.png) | #104 |
| `IAM-01` | MFA | S2 | 06/12/2026 | Nicolas | `T-PT`, nieuw InPrivate-venster; `t-it` (met TOTP) | regressie na fix #123 (volgorde van de middlewares op `admin`) | `admin.pixelpeak.test` → login als `t-it` met TOTP | TOTP-vraag, daarna de adminapp met de echte identiteitsheaders | ± 15:06 (volgens Nicolas, niet exact genoteerd): TOTP gevraagd; "Forward auth gaf toegang voor t-it", `X-Authentik-Username` `t-it`, `X-Authentik-Groups` `pp-it-admins`, `X-Authentik-Meta-App` `pixelpeak-admin` | PASS | [evidence/IAM-01-fix123-adminapp.png](evidence/IAM-01-fix123-adminapp.png) | #123 |
| `IAM-02` | negatief | S2 | 01/12 en 02/12/2026 | Ocean (kruistest S1, zonder login), Nicolas (na login) | zonder login: `T-IT1` (pc thuis) via NetBird, `curl.exe --resolve` naar `10.20.27.151`; na login: `t-it` op `T-PT` via Tailscale, Chrome-extensie ModHeader | middleware `strip-identity-headers` vóór `authentik-forward` (stap 41); backend 8080 alleen vanaf edge01 (F03/F04) | (1) zonder login `admin.pixelpeak.test` met `X-Authentik-Username: akadmin` en `X-Authentik-Groups: pp-it-admins`, ook met underscores (2) `Test-NetConnection 10.20.27.152 -Port 8080` (3) ingelogd als `t-it`, dan met de extensie ModHeader `X-Authentik-Username: hacker` meesturen (alleen voor `admin.`) en F5 | (1) `302` naar de login, geen admininhoud (2) `False` (3) de adminapp toont nog altijd `t-it` | (1) 01/12 17:43: beide varianten `302` naar `auth.pixelpeak.test/application/o/authorize/` (2) `False` (3) 02/12 17:00: de adminapp toont `X-Authentik-Username` `t-it` en `X-Authentik-Groups` `pp-it-admins`; de vervalste header komt niet door. Kanttekening: de ModHeader-regel stond aan (badge 1 op het icoon), maar in F12 is niet nagekeken of de browser de header echt verstuurde; dat deel (3) het strippen bewijst, is dus niet zeker (zelfde onzekerheid als `MAP-03` (a), 05/12). Met curl, waar de verstuurde header zichtbaar is, is alleen zonder login getest (deel (1), de rij van 06/12, `MAP-03` (b)); zie ook R17 | PASS | uitvoer hieronder; [evidence/IAM-02-na-login.png](evidence/IAM-02-na-login.png) | #104 |
| `IAM-02` | negatief | S2 | 06/12/2026 | Nicolas (curl via Claude Code op `T-PT`) | `T-PT` zonder login, NetBird en Tailscale aan | na fix #123: `strip-identity-headers` blijft de eerste middleware op `admin` | 14:55:42 `curl.exe -sv -H "X-Authentik-Username: t-it" -H "X-Authentik-Groups: pp-it-admins" -H "X-Authentik-Email: t-it@pixelpeak.test" --resolve admin.pixelpeak.test:80:<IP>` op `10.20.27.151` en `100.126.61.51` | `302` naar de login, geen admininhoud | curl toont de verstuurde headers (`>`); op beide IP's `302 Found` → `auth.pixelpeak.test/application/o/authorize/`, 0 bytes inhoud, met `X-Frame-Options: DENY` | PASS | uitvoer hieronder (fix #123, 06/12) | #123 |
| `IAM-03` | enrollment | S2 | 30/11/2026 | Nicolas | `T-PT` via Tailscale (`100.118.113.78`), browser zonder ingelogde sessie; controle als `s2-admin` | flow `invitation-enrollment-flow-internal` (stap 36): invitation stage zonder *continue without invitation*, user write naar `pp-pending-players`; uitnodiging `inv-kandidaat1-2026-11-30`, single use, geldig korter dan 1 uur | link openen, registreren als `t-pending` (naam `Test Pending`, nep-e-mail `t-pending@pixelpeak.test`); daarna als `s2-admin`: user, groepen, Invitations en Events nakijken | account aangemaakt, alleen in `pp-pending-players`, geen rechten; uitnodiging verdwenen; Events `invitation_used`, `model_created`, `login` | 21:05:21 `Invitation used`, 21:05:22 `Model deleted` (de uitnodiging), 21:06:27 `Model created` `t-pending`, 21:06:29 `Login`; user Active, Regular user (geen superuser), Internal; tab Groups: alleen `pp-pending-players`; uitnodiging weg uit de lijst; als `t-pending`: "Geen beschikbare toepassingen", en de admin-API geeft "You do not have permission" | PASS | [evidence/IAM-03-groep.png](evidence/IAM-03-groep.png), [evidence/IAM-03-events.png](evidence/IAM-03-events.png); overige screenshots buiten de repo | #87 |
| `IAM-04` | negatief | S2 | 30/11/2026 | Nicolas | `T-PT`, nieuw incognitovenster **zonder** ingelogde user; controle als `s2-admin` | `IAM-03` gedaan (`inv-kandidaat1` gebruikt); voor variant 4 een nieuwe uitnodiging `inv-kandidaat2-2026-11-30`, single use, geldig 2 minuten | (1) dezelfde link van `inv-kandidaat1` opnieuw (tussen 21:31 en 21:33); (2) één teken van `itoken` gewijzigd (21:33); (3) `/if/flow/invitation-enrollment-flow-internal/` zonder token (21:35); (4) link van `inv-kandidaat2` ± 3 minuten na het aanmaken geopend (na 21:35); daarna Directory → Users | elke variant geweigerd, geen nieuw account | 4/4: "Aanvraag is geweigerd. Ongeldige uitnodiging/uitnodiging niet gevonden"; Users: alleen `t-pending` is nieuw. Eerste poging van variant 1 (21:31) telt niet: het venster was ingelogd als `s2-admin`, en de melding was "Flow is niet van toepassing op de huidige gebruiker" (`require_unauthenticated`); herhaald in een apart incognitovenster. `inv-kandidaat2` bleef na het verlopen in de lijst staan (wel geweigerd); daarna verwijderd | PASS | [evidence/IAM-04-hergebruik.png](evidence/IAM-04-hergebruik.png), [evidence/IAM-04-verlopen.png](evidence/IAM-04-verlopen.png); overige screenshots buiten de repo | #87 |
| `IAM-05` | least privilege | S2 | 02/12/2026 | Nicolas (Authentik), Ocean (serverlog game01) | `T-PT`: Edge InPrivate als `t-pending` (`pp-pending-players`); Tailscale `<S2_LOGIN>` met NetBird uit; Minecraft `<MC_S2>` via NetBird | `t-pending` alleen in `pp-pending-players`; S2 door S1 "pending" gemaakt: uit `group:minecraft` (17:30, Tailscale-auditlog) en van de whitelist (17:31) | als `t-pending`: Jellyfin-SSO, `map.`, `admin.`, `auth.pixelpeak.test/if/admin/`; `Test-NetConnection 100.102.206.95 -Port 25565`; join op `10.20.27.153` | overal geweigerd; Tailscale `False`; "not white-listed" | Jellyfin (± 21:00, na afmelden): "Toestemming geweigerd - t-pending"; `map.` en `admin.` (20:55): "Permission denied - t-pending - The request has been refused."; `/if/admin/` stuurt naar `/if/user/`: "No Applications available."; Tailscale `False` (game01 geen peer meer); join 21:10: "You are not white-listed on this server!". Een eerste poging om 20:24 telt niet: die liep niet als `t-pending` (zie hieronder) | PASS | `evidence/IAM-05-jellyfin-denied.png`, `evidence/IAM-05-map-denied.png`, `evidence/IAM-05-admin-denied.png`, `evidence/IAM-05-ifadmin.png`, `evidence/IAM-05-mc-not-whitelisted.png` | #107 |
| `IAM-06` | lifecycle | S2 | 02/12/2026 | Nicolas (Authentik, Jellyfin), Ocean (Tailscale, whitelist) | `s2-admin` (Chrome), `pp-breakglass` (Jellyfin), `T-PT` (Edge InPrivate, Tailscale, NetBird) | na `IAM-05`; eerst de groepsgoedkeuring van stap 38 opnieuw (20:40-20:46) | goedkeuring: `t-pending` in `pp-playtesters` en uit `pp-pending-players` (21:15/21:17), S2 terug in `group:minecraft` en op de whitelist (21:16/21:18); controle. Offboarding: groepen weg, *Deactivate*, sessies, Jellyfin-devices (21:32), S2 uit `group:minecraft` en van de whitelist (21:30/21:31); controle. Daarna alles terug (21:50-21:55) | goedkeuring: Minecraft werkt, Jellyfin/kaart/admin nog altijd geweigerd. Offboarding: nieuwe login, kaart, admin en Minecraft geweigerd; Events met de IT-user als actor | goedgekeurd: Tailscale `True` (21:25) en join lukt; `map.`/`admin.` "Toestemming geweigerd - t-pending" (21:28). Na offboarding: geen groepen, *Active: No*, geen sessies, geen Jellyfin-device van `t-pending`; login 21:45 "Ongeldig wachtwoord" (Authentik zegt niet dat het account inactief is); game01 geen Tailscale-peer meer (21:42); join 21:49 "not white-listed". Events: `Model updated` groep 21:32:33 en user 21:32:57 met `s2-admin` als actor. Terug: `t-pending` actief en in `pp-pending-players` (21:55) | PASS | `evidence/IAM-06-goedkeuring-groepen.png`, `evidence/IAM-06-offboarding-inactive.png`, `evidence/IAM-06-offboarding-devices.png`, `evidence/IAM-06-eind-login-geweigerd.png`; serverlog en whitelist in de sectie Minecraft | #107 |
| `IAM-06` | lifecycle | S2 | 05/12/2026 | Nicolas | `s2-admin` (Chrome) in Authentik, *Events → Logs*, op `T-PT` | goedkeuring en offboarding van 02/12 (rij hierboven) | in *Events → Logs* zoeken op `pp-playtesters` (bladeren gaf een sprong in de tijd) en de events openklappen | per overgang een beheerevent met `s2-admin` als actor (p6.6) | 6 events: `Model aangemaakt` 24/11 17:11:48 en `Model bijgewerkt` 17:19:45 door `akadmin` (stap 35, via de SSH-tunnel over edge01); goedkeuring 02/12 21:15:46, 21:16:45 en 21:17:08 `Model bijgewerkt` door `s2-admin` vanaf `100.118.113.78`, elk met `POST /api/v3/core/groups/<pk>/add_user/`; offboarding 21:32:33 `Model bijgewerkt` door `s2-admin`. Bevinding: het event noemt de groep en `add_user`, niet **welke** user; dat blijkt alleen uit de screenshot van de groepen (`IAM-06-goedkeuring-groepen.png`). Drie `add_user` voor één toevoeging: oorzaak niet bekend (`add_user` is idempotent). Niet opgezocht: het event van de uitnodiging en de `remove_user` op `pp-pending-players`. Bevinding: zie de sectie *IAM-06: audit events (05/12)* onder de tabel. | PASS | `evidence/IAM-06-audit-playtesters.png`; sectie *IAM-06: audit events (05/12)* | #115 |
| `MAP-01` | positief | S2 | 02/12/2026 | Nicolas | `t-map` op `T-PT`, incognito: (A) labpad via NetBird (B) Tailscale, NetBird uit en hosts-regel uit | route `map` met forward auth (stap 41), provider `PixelPeak Map` met `pp-allow-map` (stap 40); kaart van stap 34 | `http://map.pixelpeak.test/` → login als `t-map` | de wereldkaart met de markering | A (17:00-17:03) en B (17:03): de uNmINeD-kaart *world - uNmINeD* met de markering `PP` (diamantblokken, X -240 tot -224) | PASS | [evidence/MAP-01-kaart.png](evidence/MAP-01-kaart.png) | #104 |
| `MAP-01` | positief | S2 | 06/12/2026 | Nicolas | `t-map` op `T-PT`, nieuw InPrivate-venster | regressie na fix #123 (volgorde van de middlewares op `map`) | `http://map.pixelpeak.test/` → login als `t-map` | de wereldkaart met de markering | ± 15:06 (volgens Nicolas, niet exact genoteerd): de kaart met de markering `PP` | PASS | [evidence/MAP-01-fix123-kaart.png](evidence/MAP-01-fix123-kaart.png) | #123 |
| `MAP-02` | negatief | S2 | 01/12/2026 | Ocean (kruistest S1) | `T-IT1` (pc thuis van S1) via Tailscale (`100.93.45.83` in de Events), browser in een nieuw privévenster per user; controle als `s1-admin` | route `map` met forward auth (stap 41), provider `PixelPeak Map` met policy `pp-allow-map` (`pp-map-viewers` of `pp-it-admins`, execution logging, stap 40); `t-player` in `pp-playtesters`, `t-media` in `pp-media-users`, `t-pending` in `pp-pending-players` | per user `http://map.pixelpeak.test/` openen en inloggen met het wachtwoord; daarna als `s1-admin` Events → Logs nakijken | login bij Authentik lukt, maar geen kaart: *Permission denied*; per poging een `policy_execution` met `false` | 3/3 geweigerd met "Permission denied / Request has been denied", geen kaart. Events: `t-player` `Login` 17:56:09 en `Policy execution` 17:56:10 (en 2x 17:56:50, tweede poging); `t-media` `Login` 17:57:18, `Policy execution` 17:57:20: binding *PixelPeak Map #0 to Policy pp-allow-map*, object *PixelPeak Map*, **Passing: false**; `t-pending` `Login` 18:16:00, `Policy execution` 18:16:02. Login is dus geen autorisatie (F16) | PASS | [evidence/MAP-02-denied.png](evidence/MAP-02-denied.png) (`t-media`), [evidence/MAP-02-events.png](evidence/MAP-02-events.png) (event van `t-media`, context door Authentik gemaskeerd); screenshots van `t-player` en `t-pending` buiten de repo | #104 |
| `MAP-03` | segmentatie | S1 | 27/11 en 01/12/2026 | Ocean | `ocean` op edge01; `T-LAB` (Proxmox-shell); `T-IT1` met Tailscale en NetBird (01/12: pc thuis via NetBird) | kaartcontainer `map` draait op game01 (stap 34), firewall van stap 18 (F05, F06); vanaf 01/12 ook de route `map` met forward auth (stap 41) en de provider `PixelPeak Map` (stap 40) | **backend (27/11):** vanaf edge01 `curl -sI http://10.20.27.153:8082/`, ook met een vervalste `X-Authentik-Username`; vanaf T-LAB `curl -m5 -sI http://10.20.27.153:8082/`; vanaf T-IT1 `Test-NetConnection` naar `100.102.206.95:8082` en `10.20.27.153:8082`; op game01 `ss -tln` en `docker stats`. **Via Traefik (01/12):** zonder login naar `map.pixelpeak.test` met een vervalste `X-Authentik-Groups: pp-map-viewers`, en met `X-Authentik-Username: t-map` erbij (`curl.exe --resolve` naar `10.20.27.151`); opnieuw `10.20.27.153:8082` vanaf T-IT1 en T-LAB | alleen edge01 bereikt de backend; niet via de tailnet; via Traefik geeft een vervalste header geen toegang: `302` naar de login van Authentik; container onder 256 MiB | 27/11: edge01 `200 OK` (`<title>uNmINeD`), met nep-header ook `200 OK` (statische kaart); T-LAB `timeout (exit 28)`; T-IT1 2 keer `False`; game01 luistert alleen op `10.20.27.153:8082`; `map` 3,4 MiB / 256 MiB. 01/12: beide vervalste varianten `302` naar `auth.pixelpeak.test/application/o/authorize/` met `redirect_uri` `http://map.pixelpeak.test/outpost.goauthentik.io/callback`, geen kaart; T-IT1 `TcpTestSucceeded: False`; T-LAB opnieuw `exit 28` | PASS | uitvoer hieronder (MAP-03, 27/11 en 01/12); screenshots buiten de repo | #76, #104 |
| `MAP-03` | segmentatie | S1 | 03/12/2026 | Ocean | `ocean` op edge01 en game01; `T-LAB`; `T-IT1` (labpad en Tailscale) | eindtoestand; F05/F06; route `map` met forward auth (ongewijzigd sinds 01/12) | vanaf edge01 `curl` naar `10.20.27.153:8082`; vanaf T-LAB `curl -m5 -sI`; `Test-NetConnection` via het labpad en Tailscale; `ss` en `docker stats` op game01 | alleen edge01 bereikt de backend; container onder 256 MiB | edge01 `200`; T-LAB `exit 28`; labpad en `100.102.206.95:8082` `False`; game01 luistert alleen op `10.20.27.153:8082`; `map` 10,2 MiB / 256 MiB. Het deel via Traefik (01/12) niet herhaald: `MAP-01` en `FAIL-01` (03/12) tonen dat de forward auth werkt | PASS | uitvoer hieronder (eindtests S1, 03/12) | #112 |
| `MAP-03` | segmentatie | S1 | 05/12/2026 | Nicolas (kruistest S2) | `T-PT` via Tailscale (Remote Address `100.126.61.51`); (a) Chrome-incognito (alle vensters eerst dicht) als `t-player`, extensie ModHeader; (b) `curl.exe` in PowerShell, NetBird en Tailscale aan; `s2-admin` voor Events | header-spoofing **na login** (p6.10): de vorige rijen testten vervalste headers alleen zonder login. `t-player` zit alleen in `pp-playtesters`. ModHeader: `X-Authentik-Groups` = `pp-map-viewers`, alleen voor `http://map.pixelpeak.test`; de IAM-02-regel uit | (a) 13:35 `map.pixelpeak.test` → login `t-player` met de ModHeader-regel aan; Events → *Beleidsuitvoering* van `t-player` openklappen; F12 → Network (*Preserve log*) → request `map.pixelpeak.test` (13:40:42). (b) 13:51:36 `curl.exe -sv -H "X-Authentik-Groups: pp-map-viewers" -H "X-Authentik-Username: t-map" --resolve map.pixelpeak.test:80:<IP>` op `10.20.27.151` en `100.126.61.51` | een aangemelde gebruiker zonder `pp-map-viewers` blijft geweigerd, ook met een zelf aangeleverde groepsheader; zonder sessie volgt altijd de login | (a) "Toestemming geweigerd - t-player - Verzoek is geweigerd." (13:35); event 13:35: binding `PixelPeak Map #0` → `pp-allow-map`, *Doorgeven: false*. F12: `GET http://map.pixelpeak.test/` → `302` naar `authorize`, maar de request headers tonen **geen** `X-Authentik-Groups`: dat de browser de header echt verstuurde, is dus niet bewezen (zie hieronder). (b) curl toont de verstuurde headers (`> X-Authentik-Groups: pp-map-viewers`, `> X-Authentik-Username: t-map`); antwoord op beide entrypoints `302 Found` → `auth.pixelpeak.test/application/o/authorize/`, geen kaartinhoud | PASS | `evidence/MAP-03-spoof-denied.png`, `evidence/MAP-03-spoof-event.png`, `evidence/MAP-03-spoof-curl.png`; uitvoer hieronder (stap 46) | #115 |
| `MAP-03` | segmentatie | S1 | 06/12/2026 | Nicolas (kruistest S2; curl via Claude Code op `T-PT`) | `T-PT`: (a) zonder login, `curl.exe` op `10.20.27.151` en `100.126.61.51`; (b) browser als `t-player` met ModHeader, via Tailscale (client-IP `100.118.113.78`); `s2-admin` voor Events | herhaling na fix #123 (volgorde van de middlewares op `map`). ModHeader: `set X-Authentik-Groups` = `pp-map-viewers`, alleen voor `http://map.pixelpeak.test`; de admin-regel uit | (a) 14:55:42 `curl.exe -sv -H "X-Authentik-Groups: pp-map-viewers" -H "X-Authentik-Username: t-map" --resolve map.pixelpeak.test:80:<IP>` (b) `map.pixelpeak.test` → login als `t-player`; Events → *Beleidsuitvoering* openklappen | een vervalste groepsheader geeft geen toegang, met of zonder login | (a) verstuurde headers zichtbaar (`>`); op beide IP's `302 Found` → `auth.pixelpeak.test/application/o/authorize/`, 0 bytes inhoud, `X-Frame-Options: DENY` (b) "Toestemming geweigerd - t-player - Verzoek is geweigerd."; event 15:04:50 (`100.118.113.78`): `Binding from PixelPeak Map #0 to Policy pp-allow-map`, object application `PixelPeak Map`, *Doorgeven: false* | PASS | [evidence/MAP-03-fix123-denied.png](evidence/MAP-03-fix123-denied.png), [evidence/MAP-03-fix123-event.png](evidence/MAP-03-fix123-event.png); uitvoer hieronder (fix #123, 06/12) | #123 |
| `FAIL-01` | uitval | S2 | 02/12/2026 | Nicolas | `T-PT` (Tailscale): Chrome-incognito = bestaande Jellyfin-sessie `t-media`, Edge InPrivate = nieuwe login; `s2-admin` in Authentik; `pp-breakglass` lokaal in Jellyfin; `nicolas` op media01 | deel 1 (stap 39): IdP-uitval bij Jellyfin; vooraf deactivatie van `t-media` met een bestaande en een nieuwe sessie (p6.8). Deel adminapp/kaart/outpost volgt in stap 44 | (1) `t-media` speelt een film, dan *Deactivate* in Authentik, nieuwe login in een andere browser, bestaande sessie herladen; device verwijderen; `t-media` weer activeren. (2) media01: `sudo docker compose stop server`, nieuwe SSO-login, bestaande sessie, lokale login `pp-breakglass`, `curl.exe http://auth.pixelpeak.test/`; daarna `start server` | (1) nieuwe login geweigerd; bestaande sessie werkt vermoedelijk verder tot het device weg is. (2) nieuwe SSO faalt (`502` op `auth.`), bestaande sessie werkt, `pp-breakglass` werkt | (1) 17:19 gedeactiveerd: nieuwe login "Toestemming geweigerd"; de bestaande sessie bleef werken, ook na F5 (device *Last active* 17:25). Na het verwijderen van dat device in Jellyfin (Dashboard → Apparaten) toonde ze om 17:30 het aanmeldscherm. `t-media` had 6 devices (één per SSO-login sinds 29/11). (2) 17:34 server gestopt: Jellyfin antwoordt zelf "Error processing request." op `/sso/OID/start/authentik` (de plugin haalt eerst het discovery document op en komt niet tot de redirect); `auth.` geeft `502`; de bestaande sessie speelt verder; `pp-breakglass` lokaal lukt. 17:37 herstart: 6 containers healthy, `auth.` `302`. Afwijking: geen `502` in de browser maar een fout van de plugin; fail-closed. | PASS | `evidence/FAIL-01-tmedia-gedeactiveerd.png`, `evidence/FAIL-01-jellyfin-devices.png`, `evidence/FAIL-01-idp-sso-fout.png`; R15, R16 | #106 |
| `FAIL-01` | uitval | S2 | 03/12/2026 | Nicolas | `T-PT` via Tailscale (`100.126.61.51` = edge01 op de tailnet): `curl.exe` in PowerShell; Chrome-incognito = bestaande Jellyfin-sessie `t-media`; Edge InPrivate = nieuwe logins (`t-media`, `t-it` met TOTP); `s2-admin` in Authentik; `nicolas` op media01 | deel 2 (stap 44): adminapp, kaart en outpost. Vooraf (17:31:15): `join` `200`, `auth`, `jellyfin`, `admin`, `map` `302`. Ocean verwittigd (geen tests op Authentik tijdens de uitval) | (1) **IdP-uitval:** media01 `sudo docker compose stop server worker` (17:36:02-17:36:15); `curl.exe` naar de 5 hosts; in de browser `admin.`, `map.`, een nieuwe Jellyfin-SSO en de bestaande sessie; daarna `start server worker` (17:46:11). (2) **Outpost-uitval:** Authentik → Outposts → *authentik Embedded Outpost* → *Edit* → `PixelPeak Admin` en `PixelPeak Map` uit *Selected Applications* (± 17:59); dezelfde controles, `admin.` en `map.` met F5 in een venster dat al ingelogd was; daarna beide terug (18:05) | (1) `admin.` en `map.` een foutstatus zonder inhoud; nieuwe Jellyfin-login faalt; bestaande sessie werkt; `join.` `200`. (2) `admin.` en `map.` een fout, ook met een geldige sessie; `auth.`, Jellyfin en `join.` werken. Na het herstel werken admin en map weer | (1) 17:36:31 en 17:40:43: `join` `200`, `auth` `502`, `jellyfin` `302`, `admin` `500`, `map` `500` (lege body; browser "HTTP ERROR 500"); `/sso/OID/start/authentik` `500` = "Error processing request." (zoals stap 39); de film in de bestaande sessie speelt, ook opnieuw gestart om 17:45. Herstel: 17:46:35 nog `503` (opstarten), 17:47:05 alles `302`; `server` healthy 17:47, `worker` healthy ± 17:54; `t-it` ziet de adminapp en de kaart weer. (2) 18:00:09: `admin` en `map` `404` met de Authentik-pagina "Not Found", ook voor `t-it` na F5; `auth` `302`, `join` `200`, Jellyfin-SSO `302` naar `authorize`: ± 18:03 eerst `t-it` geweigerd (`pp-allow-media-users` `False`), daarna `t-media` ingelogd. Herstel 18:05: 18:06:31 `admin` en `map` `302` naar `authorize`, outpost groen (18:07:29), kaart en adminapp weer zichtbaar. Afwijking: Jellyfin-fout op `jellyfin.` i.p.v. op `auth.`, zoals stap 39. | PASS | `evidence/FAIL-01-idp-curl.png`, `evidence/FAIL-01-idp-admin-500.png`, `evidence/FAIL-01-idp-bestaande-sessie.png`, `evidence/FAIL-01-outpost-leeg.png`, `evidence/FAIL-01-outpost-admin-notfound.png`, `evidence/FAIL-01-outpost-jellyfin.png`, `evidence/FAIL-01-outpost-terug.png`; uitvoer hieronder; R16 | #111 |
| `MC-01` | positief | S1 | 24/11/2026 | Ocean | `T-IT1` via NetBird (labpad), Minecraft Java 26.3, `<MC_S1>` op de whitelist | Minecraft 26.3 draait op game01 (stap 27), whitelist uit `MC_WHITELIST` | joinen op `10.20.27.153`; een torentje bouwen; persistentie: `sudo docker compose down && sudo docker compose up -d` (zonder `-v`) en opnieuw joinen | join lukt; het bouwwerk staat er na een nieuwe container nog (volume `mc-data`) | join lukt (`<MC_S1> joined the game`); torentje bij `-231 96 -220` staat er na `down`/`up -d` nog | PASS | uitvoer hieronder (Minecraft, 24/11 en 27/11); screenshots buiten de repo | #73 |
| `MC-01` | positief | S2 | 27/11/2026 | Nicolas | `T-PT` via Tailscale (zie `VPN-02`), `<MC_S2>` op de whitelist | idem; NetBird uit | joinen op `minecraft.pixelpeak.test` | join lukt via Tailscale | eerst geweigerd op versie (launcher niet op 26.3); met een installatie op exact 26.3: join lukt, chatbericht `<<MC_S2>> hallo` in de serverlog | PASS | uitvoer hieronder (Minecraft, 24/11 en 27/11); screenshots buiten de repo | #73 |
| `MC-01` | positief | S1 | 03/12/2026 | Ocean | `T-IT1` (pc thuis) via NetBird (labpad), Minecraft Java 26.3, `<MC_S1>` | eindtoestand, net na de herstart van game01 (18:16) | joinen op `10.20.27.153`; naar het bouwwerk bij `-231 96 -220` | join lukt; het bouwwerk overleeft een herstart van de VM | join lukt; het bouwwerk staat er nog (F3 bovenop: `-231 106 -220`) | PASS | [evidence/MC-01-markering-eindtest.png](evidence/MC-01-markering-eindtest.png) | #112 |
| `MC-02` | negatief | S1 | 24/11 en 27/11/2026 | Ocean | `T-IT1` via Tailscale, niet in `group:minecraft` (niet-toegelaten); `T-IT1` via het lab met een naam die niet op de whitelist staat; `T-LAB` (Proxmox-shell) | RCON uit (`ENABLE_RCON=false`) en 25575 dicht in nftables (F10) | via Tailscale: zie `VPN-03`; whitelist: `<MC_S1>` tijdelijk uit `MC_WHITELIST`, `sudo docker compose up -d`, joinen; RCON: `timeout 3 bash -c "</dev/tcp/10.20.27.153/25575"` en ter controle 25565 | geen toegang via Tailscale; join geweigerd door de whitelist; RCON niet bereikbaar | Tailscale: `False`; whitelist: `You are not white-listed on this server!` (daarna naam teruggezet); RCON `timeout`, 25565 `open` | PASS | uitvoer hieronder (Minecraft, 24/11 en 27/11); screenshots buiten de repo | #73 |
| `MC-02` | negatief | S1 | 03/12/2026 | Ocean | `T-IT1` met alleen Tailscale (niet in `group:minecraft`); `T-LAB` | eindtoestand; RCON uit, F10 | via Tailscale: zie `VPN-03`; RCON vanaf T-LAB met `/dev/tcp` naar `.153:25575`; whitelist: zie `IAM-05` (02/12) | geen toegang via Tailscale; RCON dicht | Tailscale `False`; 25575 `dicht`, 25565 `open`; de whitelist weigerde op 02/12 een naam buiten de lijst (`You are not white-listed on this server!`) | PASS | uitvoer hieronder (eindtests S1, 03/12) | #112 |
| `MC-02` | negatief | S1 | 04/12/2026 | Ocean | `ocean` op game01 (via NetBird) | eindtoestand; `game01/compose.yml` (p6.11) | `server.properties` in de container, `docker inspect` (geheugenlimiet) en de JVM-argumenten van het Java-proces | max. 5 spelers, online-mode, whitelist afgedwongen, RCON uit, heap ≤ 2 GB, limiet 2,5 GB | `max-players=5`, `online-mode=true`, `white-list=true`, `enforce-whitelist=true`, `enable-rcon=false`, `view-distance=6`, `simulation-distance=4`; limiet 2684354560 bytes (2,5 GiB); `-Xms1792M -Xmx1792M` | PASS | uitvoer hieronder (aanvullende metingen S1, 04/12) | #121 |
| `CI-01` | positief | S1 | 07/12/2026 | Ocean | GitHub Actions (`ubuntu-24.04`), PR #130 | workflow `ci-checks` en `scripts/ci-checks.py` op `s1/ci-checks`, vertrokken van main `5fbba58` (alle minimumtests PASS); vooraf lokaal getest: groen op main, 15 bewuste fouten op een kopie allemaal rood | PR #130 naar `main` openen; de job `pp-checks` start vanzelf | alle checks groen op de huidige configuratie, geen vals alarm; gitleaks vindt niets in de geschiedenis | groen in 20 s: `ok` voor secrets (153 bestanden), compose, nftables en traefik, `0 fout(en)`; `nft -c` `ok` voor de drie VM's; gitleaks: checksum `OK`, 232 commits gescand, `no leaks found` | PASS | [evidence/CI-01-groen.png](evidence/CI-01-groen.png) | #129 |
| `CI-01` | negatief | S1 | 07/12/2026 | Ocean | GitHub Actions, PR #131 (wegwerpbranch `s1/ci-test-rood`, nooit gemerged) | zelfde workflow; `pp-checks` verplicht in de ruleset `main-bescherming` (*Require status checks to pass*) | 4 bewuste fouten in een commit, met `--no-verify` langs de lokale hook: kaart naar `8083` (stap 47), `security-headers` na `authentik-forward` op admin (#123), kaartpoort `8082:80` zonder IP, nep-Tailscale-key in een document | de job faalt met een `FAIL` per fout, zonder de secretwaarde te tonen; de PR kan niet gemerged worden | `4 fout(en)`: `[secrets]` Tailscale-key (waarde niet getoond), `[compose]` poort zonder IP, `[traefik]` volgorde (fix #123), `[traefik]` `game01:8083` niet in `@backend_tcp`. PR: "All checks have failed", `pp-checks` *Required*, "Merging is blocked". De stappen na de eerste rode stap werden overgeslagen: daarna `if: !cancelled()` toegevoegd. PR gesloten zonder merge, branch verwijderd | PASS | [evidence/CI-01-rood.png](evidence/CI-01-rood.png), [evidence/CI-01-merge-blocked.png](evidence/CI-01-merge-blocked.png), [evidence/CI-01-ruleset.png](evidence/CI-01-ruleset.png) | #129 |
| `CI-01` | negatief (herhaling na review) | S1 | 08/12/2026 | Ocean | GitHub Actions, PR #133 (wegwerpbranch `s1/ci-test-rood2`, nooit gemerged) | `s1/ci-checks` op `12809e1`: de twee punten uit de review van #130 opgelost (`nft -c` faalt bij elk bestand, Traefik-check leest heel `dynamic/`), `if: !cancelled()` op de latere stappen | de 4 fouten van #131, plus een syntaxfout in `edge01/nftables.conf` (eerste bestand van de lus) en een router zonder security headers in een apart bestand `dynamic/ci-test.yml`; commit met `--no-verify` | alle stappen draaien; Python: een `FAIL` per fout; `nft -c`: `FAIL` voor edge01 en de stap rood; de PR kan niet gemerged worden | configuratiechecks `5 fout(en)`: `[secrets]` Tailscale-key (waarde niet getoond), `[compose]` poort zonder IP, `[traefik]` router `ci-test` zonder headers, `[traefik]` volgorde (fix #123), `[traefik]` `game01:8083` niet in `@backend_tcp`. `nft -c`: syntaxfout op `edge01/nftables.conf:28`, `FAIL` edge01, `ok` media01 en game01, stap rood. gitleaks draaide nu ook: 237 commits, `no leaks found` (de nep-Tailscale-key is geen gitleaks-formaat: die vangt onze eigen check). PR: "All checks have failed", `pp-checks` *Required*, "Merging is blocked". PR gesloten zonder merge, branch verwijderd | PASS | [evidence/CI-01-rood-2.png](evidence/CI-01-rood-2.png), [evidence/CI-01-merge-blocked-2.png](evidence/CI-01-merge-blocked-2.png) | #129 |

## Samenhang van de vijf toegangspatronen (eindtoestand)

De vijf patronen uit p3 naast elkaar, zoals ze na de eindtests van S1 (stap 45) en S2 (stap 46) werken. Per patroon: de keten, de test die toont dat de juiste persoon erdoor komt, de tests die tonen dat de anderen tegengehouden worden, en wat er gebeurt als een schakel uitvalt. Wat niet apart getest is, staat er als gevolg van de opbouw, met het risico erbij. De details staan in de testmatrix hierboven, de stromen in [`overview.md`](../architecture/overview.md#de-vijf-toegangspatronen-p3).

| Patroon | Keten (eindtoestand) | Positief | Negatief | Bij uitval |
|---|---|---|---|---|
| Uitnodigingspagina (p3.4) | lab of Tailscale → CoreDNS op edge01 → Traefik `join.pixelpeak.test` (`security-headers`) → `media01:8081`; geen login | `WEB-01`, `PRX-01` (05/12): `200` op het lab en via Tailscale, zonder login | `WEB-02` en `PRX-03`: 8081 rechtstreeks dicht, alleen edge01 komt erdoor; `IAM-04`: hergebruikte, gewijzigde, ontbrekende en verlopen uitnodiging geweigerd door de enrollment-flow in Authentik (de pagina zelf controleert niets) | Authentik uit: de pagina blijft `200` (`FAIL-01`, 03/12); registreren kan dan niet, want de flow draait in Authentik (niet apart getest). edge01 uit: geen ingang (R12) |
| Jellyfin (p3.1) | lab of Tailscale → CoreDNS → Traefik `jellyfin.pixelpeak.test` → `media01:8096` → OIDC (authorization code flow) naar Authentik, policy `pp-allow-media-users`; daarna de rol `pp-media-users` in de plugin (tweede slot, niet apart getest: Authentik weigerde in de tests al eerder) | `JEL-01`, `VPN-01`: `t-media` logt in via SSO en speelt een film af (direct play) | `JEL-02` en `VPN-04` (05/12): `t-player` geweigerd door de policy (*Doorgeven: false*); `PRX-02`: 8096 rechtstreeks dicht; `IAM-05`: pending krijgt niets | Authentik uit: een nieuwe SSO-login faalt, een bestaande sessie speelt verder (`FAIL-01`; R16, de open sessie werkt door om dezelfde reden als R15); lokaal `pp-breakglass` werkt nog |
| Adminapp (p3.3) | Tailscale of lab → CoreDNS → Traefik `admin.pixelpeak.test` → `strip-identity-headers` → `security-headers` → forward auth naar de outpost (`pp-it-admins` + step-up TOTP) → `media01:8080` | `IAM-01` (ook 06/12, na fix #123): `t-it` ziet de adminapp na de TOTP-code, met de echte identity-headers | `IAM-01`: `t-media` en `t-map` geweigerd; `IAM-02` (06/12): vervalste `X-Authentik-*`-headers zonder login geven `302` naar de login, met security headers; `PRX-03`: 8080 rechtstreeks dicht | Authentik uit: `500`, de forward auth krijgt geen antwoord. Provider uit de outpost: `404`, Authentik antwoordt nog maar geen outpost kent de provider. In beide gevallen blijft de route dicht, ook met een geldige sessie (fail closed, `FAIL-01` deel 2, 03/12; R16) |
| Wereldkaart (p3.5) | Tailscale of lab → CoreDNS → Traefik `map.pixelpeak.test` → `strip-identity-headers` → `security-headers` → forward auth (`pp-map-viewers` of `pp-it-admins`) → `game01:8082` | `MAP-01` (ook 06/12): `t-map` ziet de kaart | `MAP-02`: drie gebruikers zonder de groep geweigerd (*Passing: false*); `MAP-03`: 8082 rechtstreeks dicht, en `t-player` met een vervalste `X-Authentik-Groups: pp-map-viewers` blijft na de login geweigerd (05/12 en 06/12) | idem adminapp: fail closed (`FAIL-01`) |
| Minecraft (p3.2) | lab: `10.20.27.153:25565` rechtstreeks; extern: Tailscale, alleen `group:minecraft` → `tag:game` TCP/25565; daarna whitelist en `online-mode`; geen Traefik, geen Authentik | `MC-01` (lab), `VPN-02` (via Tailscale, `T-PT` speelt); `VPN-04` (05/12): 25565 `True` en 22 `False` in dezelfde run | `VPN-03`: een gebruiker buiten `group:minecraft` heeft geen pad; `MC-02`: whitelist afgedwongen, RCON uit en 25575 dicht; `IAM-06`: na de offboarding geen Tailscale-pad en "not white-listed" | Authentik uit: geen invloed, Minecraft gebruikt Authentik niet (niet apart getest). edge01 uit: de naam `minecraft.pixelpeak.test` lost niet meer op (CoreDNS), het IP werkt nog (R12). Tailscale-coördinatie uit: het lab werkt verder (R13, niet getest) |

**Wat de vijf gemeen hebben**

- **Netwerktoegang is geen login.** Het lab en Tailscale brengen je alleen tot Traefik (poort 80) of tot Minecraft (25565). Geen enkele backendpoort is rechtstreeks bereikbaar: nftables laat alleen edge01 toe (`PRX-02`, `PRX-03`, `WEB-02`, `MAP-03`). Een onbekende host krijgt `404` (`PRX-01`).
- **Een login is geen autorisatie.** Bij de drie webdiensten met een login beslist een Authentik-policy per groep. Wie ingelogd is zonder de juiste groep, krijgt niets (`JEL-02`, `MAP-02`, `IAM-01`), ook niet met een zelf meegestuurde header (`IAM-02`, `MAP-03`).
- **Elke webroute krijgt security headers**, sinds fix #123 ook de `302` van de forward auth (`PRX-01`, 06/12).
- **Bij uitval gaat het dicht, niet open.** Valt Authentik uit, dan weigeren de adminapp en de kaart iedereen. Alleen de publieke pagina en een al open Jellyfin-sessie blijven werken (R16; die sessie werkt door om dezelfde reden als R15).
- **Minecraft staat apart.** Het patroon hangt niet af van Traefik of Authentik. De Tailscale-groep en de whitelist zijn er de twee sloten, en S1 beheert ze apart van de Authentik-groepen (`IAM-06`).
- **Na een herstart komt alles vanzelf terug:** Compose, nftables en de binds op het Tailscale-adres (herstarttest van 03/12, `PVE-01`).

## Bewijs (geredigeerde uitvoer)

### Aanvullende metingen S1 (04/12/2026, stap 51, Ocean)

Na de rubric-check, zonder belasting. `ocean` via NetBird, één script per VM dat alleen leest. Tijden in CET (de VM's tonen UTC).

```text
edge01  21:15  tailscale Self: tags ['tag:edge'], subnetroutes geen
               load 0.14; RAM 386Mi used, 1.1Gi available; / 29% (5.3G vrij)
               traefik 0.00% 139.2MiB / 256MiB (54%); dns 0.04% 55.54MiB / 128MiB (43%)
media01 21:15  tailscale Self: tags ['tag:media'], subnetroutes geen
               load 0.38; RAM 1.9Gi used, 3.4Gi available; / 29% (17G vrij)
               worker 0.59% 325.8MiB / 1GiB; server 1.79% 769.3MiB / 1.172GiB (64%); postgresql 191.3MiB / 512MiB
               jellyfin 0.03% 434.1MiB / 2GiB; adminapp 47.35MiB / 64MiB (74%); join 9.07MiB / 64MiB
  docker network inspect (internal, leden)
  pixelpeak-media_apps       false  jellyfin adminapp join
  pixelpeak-media_authentik  false  worker server
  pixelpeak-media_db         true   worker server postgresql
  verbinding naar PostgreSQL (172.19.0.2:5432), 3 s timeout
  jellyfin   DICHT      (bash /dev/tcp)
  adminapp   DICHT      (python socket)
  worker     OPEN       (python socket)
game01  21:16  tailscale Self: tags ['tag:game'], subnetroutes geen
               load 0.00; RAM 2.1Gi used, 1.3Gi available; / 30% (7.8G vrij)
               minecraft 0.80% 1.696GiB / 2.5GiB (68%); map 10.2MiB / 256MiB
  /data/server.properties  enable-rcon=false enforce-whitelist=true max-players=5 online-mode=true
                           simulation-distance=4 view-distance=6 white-list=true
  mem_limit                2684354560 bytes (2,5 GiB)
  JVM                      -Xms1792M -Xmx1792M
```

### Eindtests S1 (03/12/2026, stap 45, Ocean; `VPN-02`, `SEC-02` en `MGT-01` ook Nicolas)

Tijden in CET; de VM's tonen UTC (een uur vroeger). Volgorde per pad, zodat NetBird en Tailscale maar één keer wisselden.

```text
T-LAB (Proxmox-shell), 18:14:52-18:19:05
qm listsnapshot 101/102/103          `-> current (3x, geen snapshots)
free -h (voor de herstart)           Mem 14Gi total, 12Gi used, 2.4Gi available; Swap 0B
qm reboot 101; 102; 103              klaar 18:15:49; na 150 s edge01, media01, game01 running
t <ip> <poort> = timeout 3 bash -c "</dev/tcp/<ip>/<poort>"
10.20.27.152: 22 8096 9000 8080 8081 5432    dicht
10.20.27.153: 8082 22 25575                  dicht
10.20.27.151: 8080 22                        dicht
10.20.27.151:80 open                         10.20.27.153:25565 open
ssh -o BatchMode=yes -o ConnectTimeout=5 ocean@10.20.27.151    Connection timed out, exit 255
curl -m5 -sI http://10.20.27.153:8082/                          exit 28

T-IT1 (pc thuis) via NetBird: ssh -t <vm> "hostname; id; uptime -s; ...", 17:22-17:23 UTC
edge01   uid=1000(ocean) ... 27(sudo) ... 1001(sshadmins)      up sinds 17:15:36
         pixelpeak-edge-dns-1 Up 6 minutes; pixelpeak-edge-traefik-1 Up 6 minutes (healthy); table inet hostfw
         coredns 10.20.27.151:53 en 100.126.61.51:53 (tcp en udp); docker-proxy (Traefik) 10.20.27.151:80 en 100.126.61.51:80
         curl -sI http://10.20.27.152:8096/health   HTTP/1.1 200 OK
         curl http://10.20.27.152:8081/   200       curl http://10.20.27.153:8082/   200
media01  idem sshadmins, up sinds 17:15:57
         adminapp, jellyfin, join, postgresql, server, worker: Up 6 minutes (healthy); table inet hostfw
         pixelpeak-media-join-1  nginx:1.30.6-alpine  10.20.27.152:8081->80/tcp
         sudo ss -tlnp | grep 5432      (niets)
game01   idem sshadmins, up sinds 17:16:09
         map, minecraft: Up 6 minutes (healthy); table inet hostfw
         ss: 10.20.27.153:8082, 0.0.0.0:25565 en [::]:25565 (docker-proxy)

Belasting: video in Jellyfin als t-media + Minecraft-sessie als <MC_S1>; docker stats --no-stream (17:28 UTC)
pixelpeak-media-jellyfin-1      1.96%   400.9MiB / 2GiB       net out 73.9MB
pixelpeak-media-server-1       34.70%   515MiB / 1.172GiB
pixelpeak-media-worker-1        0.34%   323.7MiB / 1GiB
pixelpeak-media-postgresql-1   21.96%   182MiB / 512MiB
pixelpeak-media-adminapp-1      0.03%   21.27MiB / 64MiB
pixelpeak-media-join-1          0.00%   9.07MiB / 64MiB
pixelpeak-game-minecraft-1     13.93%   1.637GiB / 2.5GiB
pixelpeak-game-map-1            0.00%   10.2MiB / 256MiB
Proxmox free -h (18:28:42)      Mem 14Gi total, 9.4Gi used, 5.2Gi available; Swap 0B
edge01 (17:42 UTC)              traefik 133.5MiB / 256MiB; dns 55.33MiB / 128MiB; df -h / 29% (5.3G vrij)
game01 (17:42 UTC)              df -h / 30% (7.8G vrij); volume pixelpeak-game_mc-data 136M (R14)

T-IT1 met alleen Tailscale (NetBird down), 18:31-18:34:05
Resolve-DnsName jellyfin / map / auth .pixelpeak.test    100.126.61.51
Resolve-DnsName minecraft.pixelpeak.test                 100.102.206.95
100.102.206.95:25565 False                  100.126.61.51:80 True
100.99.233.108: 8096 8081 9000 8080 5432 False           100.102.206.95:8082 False
poort 22 op 100.126.61.51, 100.99.233.108, 100.102.206.95: False
t-player -> http://auth.pixelpeak.test/if/admin/    doorgestuurd naar /if/user/#/library, "No Applications available"

T-OUT (gsm, 4G), 18:37   http://join.pixelpeak.test   "Safari can't open the page because the server can't be found."

T-IT1 via NetBird (labpad), 18:42:29
10.20.27.152: 8096 5432 8081 9000 False    10.20.27.153:8082 False    10.20.27.151:8080 False    10.20.27.151:80 True

Proxmox, 18:43:05
zfs used: vm-101 2.24G (van 8G), vm-102 7.12G (van 24G), vm-103 3.55G (van 12G)
pvesm status local-zfs: 20.61% gebruikt, 55833380 KiB (53,2 GiB) vrij

Nicolas, T-PT
18:29:52 (NetBird uit)  Test-NetConnection minecraft.pixelpeak.test -Port 25565   RemoteAddress 100.102.206.95, InterfaceAlias Tailscale, TcpTestSucceeded True
18:29:52                poort 22 op de 3 Tailscale-adressen                       False
18:32:54 (NetBird aan)  ssh <vm> 'hostname; id'   uid=1001(nicolas) ... 27(sudo),1001(sshadmins)   op edge01, media01, game01
```

- **Herstart:** geen enkele handmatige stap nodig. Compose (`restart`), nftables (eigen tabel `hostfw`) en de binds van CoreDNS en Traefik op het Tailscale-adres (runbook sectie 5) kwamen vanzelf terug.
- **Traefik in `ss`:** heet `docker-proxy`, niet `traefik`: de poort is gepubliceerd door Docker.
- **RAM:** vóór de herstart 12 GiB gebruikt, erna 9,4 GiB. Een herstarte VM heeft zijn RAM nog niet aangeraakt; zonder ballooning geeft een VM het nooit terug, dus het groeit weer naar ± 10,5 GiB plus de ZFS-cache (resourcebudget).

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

### MGT-01 (24/11/2026, Nicolas, `T-PT`)

Samenvatting van de uitvoer (gebruikersnaam en groepen; geen andere gegevens).

```text
$ ssh edge01 'hostname; id'    ->  edge01, uid=1001(nicolas), groepen nicolas, 27(sudo), sshadmins
$ ssh media01 'hostname; id'   ->  media01, idem
$ ssh game01 'hostname; id'    ->  game01, idem
$ ssh <vm> 'sudo true'         ->  vraagt het sudo-wachtwoord, daarna exit 0 (3/3)
$ ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password <vm>
nicolas@10.20.27.15x: Permission denied (publickey).    (3/3)
$ ssh root@10.20.27.15x                                  (met eigen sleutel)
root@10.20.27.15x: Permission denied (publickey).       (3/3)
```

### PVE-01 (20/11/2026, Ocean, Proxmox-shell)

```text
# for id in 101 102 103; do qm config $id | grep -E '^(name|cores|memory|balloon|scsi0)'; done
edge01   cores 1  memory 1536  balloon 0  scsi0 local-zfs:vm-101-disk-0,discard=on,size=8G
media01  cores 2  memory 5632  balloon 0  scsi0 local-zfs:vm-102-disk-0,discard=on,size=24G
game01   cores 2  memory 3584  balloon 0  scsi0 local-zfs:vm-103-disk-0,discard=on,size=12G
# pvesm status
local-zfs  zfspool  active  Total 70345132 KiB  Used 6963936 KiB  Available 63381196 KiB  9.90%
# df -h /
rpool/ROOT/pve-1  66G  4.6G  61G  8% /
# zfs get volsize,refreservation,used rpool/data/vm-10{1,2,3}-disk-0
vm-101-disk-0  volsize 8G   refreservation none  used 1.80G
vm-102-disk-0  volsize 24G  refreservation none  used 2.06G
vm-103-disk-0  volsize 12G  refreservation none  used 1.87G
```

### SEC-01 en SEC-02 (24/11/2026, Ocean, `T-LAB`, `T-IT1`, `T-OUT`, edge01)

```text
T-LAB (Proxmox-shell): timeout 3 bash -c "</dev/tcp/<ip>/<poort>"
T-LAB -> 10.20.27.152:8096: timeout
T-LAB -> 10.20.27.153:8082: timeout
T-LAB -> 10.20.27.152:9000: timeout
T-LAB -> 10.20.27.151:22: timeout
T-LAB -> 10.20.27.152:22: timeout
T-LAB -> 10.20.27.153:22: timeout
T-LAB -> 10.20.27.151:53: open
T-LAB$ ssh ocean@10.20.27.151
ssh: connect to host 10.20.27.151 port 22: Connection timed out          (exit 255, SEC-02)

T-IT1 (laptop, 10.21.2.100) -> .152:8096 / .153:8082 / .152:9000: False    (.152:22 en .151:53: True)
T-OUT (gsm op 4G, geen Tailscale) -> http://10.20.27.151: laadt niet

edge01$ nc -zv -w3 <ip> <poort>
10.20.27.152 8096: succeeded      10.20.27.153 8082: succeeded
10.20.27.152 22: timed out        10.20.27.153 22: timed out      10.20.27.152 5432: timed out

media01$ sudo nft list table inet hostfw | grep F04   ->  counter packets 11 bytes 620 drop
game01$  sudo nft list table inet hostfw | grep F06   ->  counter packets 5 bytes 284 drop
```

### Minecraft: MC-01, MC-02, VPN-02, VPN-03 (24/11 en 27/11/2026)

```text
24/11, Ocean, T-IT1 (NetBird, labpad), <MC_S1>:
  join op 10.20.27.153 lukt                    serverlog: <MC_S1> joined the game
  torentje bij -231 96 -220, dan op game01: sudo docker compose down && sudo docker compose up -d
  opnieuw joinen: torentje staat er nog         (nieuwe container, zelfde volume mc-data)
  <MC_S1> uit MC_WHITELIST + up -d, joinen:  You are not white-listed on this server!

24/11, Ocean, T-IT1 met Tailscale (<S1_LOGIN>, niet in group:minecraft):
  Test-NetConnection 100.102.206.95 -Port 25565   False      (VPN-03)
  Test-NetConnection 100.126.61.51 -Port 53       True
27/11:  tailscale ping game01                    error looking up IP of "game01": no such host

27/11, Ocean, T-LAB (Proxmox-shell):
  timeout 3 bash -c "</dev/tcp/10.20.27.153/25575" && echo open || echo timeout    -> timeout
  timeout 3 bash -c "</dev/tcp/10.20.27.153/25565" && echo open || echo timeout    -> open

27/11, Nicolas, T-PT op eduroam, Tailscale aan, NetBird uit (VPN-02, MC-01 remote), zoals gemeld door Nicolas:
  DNS minecraft.pixelpeak.test                              100.102.206.95
  25565 via Tailscale                                       True
  10.20.27.153:25565 (labadres, NetBird uit)                False
game01$ sudo docker compose logs minecraft | grep <MC_S2>     (tijden in UTC)
  [08:25:37] [User Authenticator #2/INFO]: UUID of player <MC_S2> is <uuid>
  [08:25:41] [Server thread/INFO]: <MC_S2>[/100.118.113.78:58297] logged in with entity id 363 at (-225.5, 95.0, -213.5)
  [08:25:41] [Server thread/INFO]: System chat: <MC_S2> joined the game
  [08:27:19] [Server thread/INFO]: <<MC_S2>> hallo
game01$ tailscale status
  100.118.113.78  nicolaslaptop  <S2_LOGIN>          windows  active; relay "ams"
```

Het bron-IP in de serverlog is het Tailscale-adres van `nicolaslaptop`: de join kwam via de tailnet, niet via het lab.
### PRX-01 deel 1 (27/11/2026, Nicolas, `T-PT` en edge01)

```text
edge01$ sudo docker compose ps traefik
pixelpeak-edge-traefik-1  traefik:v3.7.19  Up (healthy)  10.20.27.151:80->80/tcp, 100.126.61.51:80->8081/tcp
edge01$ sudo ss -tlnp | grep ':80 '
LISTEN  10.20.27.151:80   docker-proxy
LISTEN  100.126.61.51:80  docker-proxy
edge01$ dig @10.20.27.151 jellyfin.pixelpeak.test +short    -> 10.20.27.151     (CoreDNS werkt nog)
edge01$ dig @100.126.61.51 jellyfin.pixelpeak.test +short   -> 100.126.61.51

T-PT> curl.exe -sI --resolve <host>:80:<IP> http://<host>/          (09:56)
join      lab      HTTP/1.1 200 OK     X-Content-Type-Options: nosniff
join      tailnet  HTTP/1.1 200 OK     X-Content-Type-Options: nosniff
auth      lab      HTTP/1.1 302 Found  Location: /flows/-/default/authentication/?next=/
jellyfin  lab      HTTP/1.1 302 Found  Location: web/
jellyfin  tailnet  HTTP/1.1 302 Found  Location: web/
x         lab      HTTP/1.1 404 Not Found
T-PT> Test-NetConnection 10.20.27.151 -Port 8080 / 8082             False / False
T-PT> curl.exe http://join.pixelpeak.test/   (Split DNS)            200 via 100.126.61.51

edge01$ ... logs traefik | grep RouterName | jq -r '[.ClientHost,.RequestHost,.RouterName,.entryPointName,.DownstreamStatus]|@tsv'
10.21.2.100     join.pixelpeak.test      join@file       lab      200
100.118.113.78  join.pixelpeak.test      join@file       tailnet  200
10.21.2.100     auth.pixelpeak.test      authentik@file  lab      302
10.21.2.100     jellyfin.pixelpeak.test  jellyfin@file   lab      302
100.118.113.78  jellyfin.pixelpeak.test  jellyfin@file   tailnet  302

ADR 0006 (10:50): join/?api_key=NEPTOKEN-... (200) en jellyfin/Items?api_key=NEPTOKEN-... met Cookie NEPCOOKIE-... (401)
edge01$ ... logs traefik --since 60m: RouterName-regels 13, regels met NEP 0
["join.pixelpeak.test",200,[]]          <- geen veld met Path of request_
["jellyfin.pixelpeak.test",401,[]]
```

### PRX-01 deel 2 (29/11/2026, Nicolas, `T-PT` en media01)

```text
Jellyfin Dashboard -> Activiteit (pp-breakglass)
16:30  AuthenticationSucceeded / SessionStarted   IP address: 10.20.27.151     <- voor de known proxy (edge01)
<16:49 Bekende proxy's = 10.20.27.151, Opslaan; media01$ sudo docker compose restart jellyfin
16:49  T-PT> curl http://jellyfin.pixelpeak.test/health  -> Healthy
16:51  SessionStarted                             IP address: 100.118.113.78   <- na de known proxy (laptop via tailnet)

Afspeelinfo (Chrome, via Traefik): Afspeelmethode Direct afspelen, protocol http, mp4, H264 Main 628x480, AAC LC
F12 -> Network -> Socket: socket?api_k...   101   websocket     (api_key niet in beeld)

media01$ sudo docker stats --no-stream pixelpeak-media-jellyfin-1     (tijdens het afspelen)
NAME                         CPU %   MEM USAGE / LIMIT   MEM %
pixelpeak-media-jellyfin-1   2.01%   321.3MiB / 2GiB     15.69%
```

### WEB-01 (27/11/2026, Ocean `T-LAB`, Nicolas `T-PT`)

```text
T-LAB (Proxmox-shell, 10:06:57)$ curl -sI -H "Host: join.pixelpeak.test" http://10.20.27.151/
HTTP/1.1 200 OK
Content-Type: text/html
Content-Length: 2722
Referrer-Policy: strict-origin-when-cross-origin
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-Xss-Protection: 1; mode=block
Server: nginx/1.30.6

T-PT (Tailscale, 09:56)> curl.exe -sI --resolve join.pixelpeak.test:80:100.126.61.51 http://join.pixelpeak.test/
HTTP/1.1 200 OK     X-Content-Type-Options: nosniff
T-PT> curl.exe http://join.pixelpeak.test/          (Split DNS)   -> 200 via 100.126.61.51
edge01 accesslog: 100.118.113.78  join.pixelpeak.test  join@file  tailnet  200
```

### MAP-03 deel backend (27/11/2026, Ocean, edge01, `T-LAB`, `T-IT1`)

```text
edge01$ curl -sI http://10.20.27.153:8082/ | head -1                                   HTTP/1.1 200 OK
edge01$ curl -s http://10.20.27.153:8082/ | grep -io '<title>[^<]*'                    <title>uNmINeD
edge01$ curl -sI -H 'X-Authentik-Username: nep-admin' http://10.20.27.153:8082/      HTTP/1.1 200 OK (zelfde statische kaart)
T-LAB$  curl -m5 -sI http://10.20.27.153:8082/ || echo "timeout (exit $?)"           timeout (exit 28)
T-IT1>  Test-NetConnection 100.102.206.95 -Port 8082 -InformationLevel Quiet          False
T-IT1>  Test-NetConnection 10.20.27.153 -Port 8082 -InformationLevel Quiet            False
game01$ ss -tln | grep 8082                     LISTEN 10.20.27.153:8082
game01$ sudo docker stats --no-stream           pixelpeak-game-map-1   3.367MiB / 256MiB
```

### IAM-02 zonder login (01/12/2026 17:43, Ocean, `T-IT1` via NetBird)

Kruistest S1 in stap 42. Pc thuis via NetBird (bron `10.21.2.100`), PowerShell 5.1, `curl.exe --resolve admin.pixelpeak.test:80:10.20.27.151` naar edge01. edge01 op `s1/stap-41-traefik-routes-met-forward-auth` (routes identiek aan PR #101), media01 met de providers van stap 40. `client_id` en `state` uit de Location zijn weggelaten (p10).

| Variant | Headers | Resultaat |
|---|---|---|
| 1 | `X-Authentik-Username: akadmin`, `X-Authentik-Groups: pp-it-admins` | `302` naar `auth.pixelpeak.test/application/o/authorize/`, redirect_uri `admin.pixelpeak.test/outpost.goauthentik.io/callback`; geen admininhoud |
| 2 (underscores) | `X_Authentik_Username: akadmin`, `X_Authentik_Groups: pp-it-admins` | idem `302` |
| backend | `Test-NetConnection 10.20.27.152 -Port 8080` | `TcpTestSucceeded: False` |

- **Wat het bewijst:** zonder sessie stuurt de forward auth elke aanvraag naar de login, ook met vervalste headers, met streepjes of met underscores: de adminapp krijgt de aanvraag nooit. De backend is ook niet rechtstreeks bereikbaar, dus Traefik omzeilen kan niet. Na login: zie de rijen van 02/12 en 06/12 (na fix #123).

### MAP-03 deel via Traefik (01/12/2026 ± 17:43-17:50, Ocean, `T-IT1` via NetBird, `T-LAB`)

Na stap 40 (provider `PixelPeak Map`) en stap 41 (route `map` met forward auth). `client_id` en `state` uit de redirect weggelaten (p10).

```text
T-IT1> curl.exe -si --resolve map.pixelpeak.test:80:10.20.27.151 -H "X-Authentik-Groups: pp-map-viewers" http://map.pixelpeak.test/
HTTP/1.1 302 Found
Location: http://auth.pixelpeak.test/application/o/authorize/?client_id=<weg>&redirect_uri=http%3A%2F%2Fmap.pixelpeak.test%2Foutpost.goauthentik.io%2Fcallback%3FX-authentik-auth-callback%3Dtrue&response_type=code&scope=...&state=<weg>
T-IT1> idem met -H "X-Authentik-Username: t-map" -H "X-Authentik-Groups: pp-map-viewers"
HTTP/1.1 302 Found      (zelfde Location)
T-IT1> Test-NetConnection 10.20.27.153 -Port 8082        TcpTestSucceeded: False
T-LAB$ curl -m5 -sI http://10.20.27.153:8082/ ; echo "exit $?"        exit 28
```

### JEL-01 en VPN-01 (01/12 en 02/12/2026, Nicolas, `T-PT`)

**Code flow** (F12 → Network, *Keep log*; `state`, `code` en cookies weggelaten, p10):

```text
01/12 19:09  GET auth.pixelpeak.test/application/o/authorize/?response_type=code&...   -> 302
             Location: /if/flow/default-provider-authorization-explicit-consent/?...&redirect_uri=http://jellyfin.pixelpeak.test/sso/OID/redirect/authentik
02/12 15:08  GET jellyfin.pixelpeak.test/sso/OID/redirect/authentik?code=<weg>         -> 200 (Server: Kestrel = Jellyfin)
             Referer: http://auth.pixelpeak.test/   X-Response-Time-Ms: 4028
```

Het stappenplan verwacht een `302` van `authorize` met de `code`. Onze provider (stap 37) gebruikt de standaardflow `default-provider-authorization-explicit-consent`, dus `authorize` stuurt eerst naar die flow, en pas vanuit de flow gaat de browser terug naar Jellyfin met de code. Een consent-scherm verscheen niet (vermoedelijk onthoudt Authentik de eerdere toestemming van `t-media`; niet nagekeken).

**Backchannel** (Traefik-log op edge01, `grep` op `ClientHost` `10.20.27.152`): tijdens de 4028 ms van die request 5 requests van media01 naar `auth.pixelpeak.test` (`RouterName` `authentik@file`, entrypoint `lab`), 4 `GET` en 1 `POST` (14:08:17 UTC), allemaal `200`. Het pad staat bewust niet in de log (ADR 0006); dat de `POST` het inwisselen van de code is, is een aanname.

**Strikte redirect URI:** bij de voorbereiding (02/12 ± 15:25) bleek de provider **twee identieke** entries `Strict` `http://jellyfin.pixelpeak.test/sso/OID/redirect/authentik` te hebben, terwijl de docs er één noemen. Voor de test beide op `.../redirect/fout` (15:52): Authentik toont "Redirect URI Error - The request fails due to a missing, invalid, or mismatching redirection URI (redirect_uri)." Beide teruggezet en SSO opnieuw getest (15:54). Om 17:23 verwijderde Ocean het duplicaat (zie change-log); daarna SSO als `t-media` opnieuw OK. Herkomst onbekend; mogelijke verklaring uit de helptekst van Authentik: zonder expliciete URI bewaart Authentik zelf de eerste gebruikte URI (niet bewezen). Na de opruiming: [evidence/JEL-01-redirect-uri-na-opruimen.png](evidence/JEL-01-redirect-uri-na-opruimen.png).

**VPN-01** (Traefik-log op edge01, gefilterd op entrypoint `tailnet`; een eerste filter met `grep -v 10.20.27.152` gaf niets, want dat adres staat in elke Jellyfin-regel als `ServiceURL`):

```text
T-PT> Test-NetConnection 10.20.27.151 -Port 80          TcpTestSucceeded: False   (NetBird uit)
edge01$ sudo docker compose -f /opt/pixelpeak/edge01/compose.yml logs --no-log-prefix --since 1h traefik | grep '"entryPointName":"tailnet"' | tail -n 3
(3 regels, ingekort) "ClientHost":"100.118.113.78" "RequestHost":"jellyfin.pixelpeak.test" "RequestMethod":"POST" "DownstreamStatus":204
                     "RouterName":"jellyfin@file" "ServiceURL":"http://10.20.27.152:8096" "entryPointName":"tailnet"
                     StartUTC 15:05:25, 15:05:35, 15:05:45 (= 16:05 lokaal)
```

### IAM-01, IAM-02 na login, MAP-01 (02/12/2026, Nicolas, `T-PT`)

- **IAM-01, eerste poging:** de login als `t-it` kwam eerst op het Authentik-dashboard (`/if/admin/`) terecht in plaats van in de adminapp (16:38); `admin.pixelpeak.test` opnieuw openen loste dat op. Oorzaak niet uitgezocht.
- **IAM-01 (d):** `t-map` zat tussen 16:45 en 16:49 in `pp-it-admins`, dus even superuser. Na *Remove* + *Refresh*: `pp-it-admins` = `s1-admin`, `s2-admin`, `t-it`. Zie change-log.
- **IAM-02 na login:** ModHeader-regel `set X-Authentik-Username` = `hacker` alleen voor `http://admin.pixelpeak.test`, schakelaar aan, F5. De adminapp toont toch `t-it`. De verwachte verklaring: Traefik verwijdert de header (`strip-identity-headers`) en de outpost zet de echte waarde. Op de screenshot is de waarde in het ModHeader-venster afgekapt (`set X-Authentik-Usern...`). Niet bewezen: dat ModHeader de header echt meestuurde. De regel stond aan (badge 1 op het icoon), maar het request is niet in F12 nagekeken. Toont de adminapp `t-it` omdat Traefik de header verwijderde, of omdat hij nooit verstuurd werd? Dat valt uit deze test niet af te leiden (zelfde onzekerheid als `MAP-03` (a) op 05/12).
- **Events** (`s2-admin`, 17:10): `authorize_application` voor `t-it` (16:39, 16:45) en `t-map` (`PixelPeak Map`, 17:00-17:03), `policy_execution` *false* voor `t-media` (± 16:43), `model_updated` voor `t-map` in en uit `pp-it-admins`.

### IAM-05 en IAM-06, deel Authentik en Jellyfin (02/12/2026, Nicolas, `T-PT`)

Alle tests als `t-pending` in **Edge InPrivate**, met de naam `t-pending` zichtbaar op elk scherm. Chrome-incognitovensters delen hun cookies; daardoor liepen twee eerdere tests niet als `t-pending`:

- **Groepsgoedkeuring van stap 38 (16:15-16:17):** in Jellyfin bestond daarna geen gebruiker `t-pending` (de SSO-plugin maakt die bij de eerste login aan), dus de test liep met de open sessie van `t-media`. Ongeldig. Opnieuw in Edge: 20:40 `t-pending` in `pp-media-users`, 20:45 Jellyfin-SSO (Jellyfin toont de gebruiker `t-pending`), 20:46 weer uit de groep. PASS.
- **IAM-05 om 20:24:** het overzicht om 20:40 toonde bij `t-pending` nog *Last login* 01/12 18:16, dus die test liep niet als `t-pending`. Opnieuw om 20:55 (zie de rij `IAM-05`).

| Moment | Jellyfin-SSO | `map.` / `admin.` | Opmerking |
|---|---|---|---|
| pending (20:55, ± 21:00) | "Toestemming geweigerd" | "Permission denied" | Jellyfin was eerst nog ingelogd als `t-pending`: de sessie van 20:45 overleefde het verwijderen uit `pp-media-users` om 20:46 (R15). Pas na *Afmelden* in Jellyfin volgde de weigering |
| goedgekeurd (`pp-playtesters`, 21:28) | terug naar Authentik, geen toegang | "Toestemming geweigerd" | een playtester krijgt Minecraft, geen media, kaart of admin |
| gedeactiveerd (na 21:32) | - | - | login op `auth.` 21:45: "Ongeldig wachtwoord" |

Offboarding (21:32, `s2-admin`): *Groups* leeg, *Deactivate* (de lijst Directory → Users toont *Active: No*; het overzicht van de user toonde verwarrend een rood kruis met "Yes" en nog de knop *Deactivate*), *Credentials / Tokens → Sessions*: "No sessions found", Jellyfin (Dashboard → Apparaten, als `pp-breakglass`): geen device van `t-pending` meer. Het wachtwoord van `t-pending` werd om 20:44 opnieuw ingesteld (change-log; waarde niet in Git).
### IAM-05 en IAM-06, deel Minecraft (02/12/2026, Ocean op game01, Nicolas op `T-PT`)

S2 speelt de kandidaat met de eigen Tailscale-login en Minecraft-naam (`t-pending` heeft geen van beide). Beide sloten zijn apart getest: Tailscale (`group:minecraft`) en de whitelist.

| Moment | Tailscale (`T-PT`, NetBird uit) | Whitelist (labadres, NetBird aan) |
|---|---|---|
| pending (na 17:31) | `Test-NetConnection 100.102.206.95 -Port 25565` → `False`; game01 staat niet meer als peer in `tailscale status` | join → "You are not white-listed on this server!" (21:10) |
| goedgekeurd (na 21:18) | `True` (21:25), join lukt | - |
| gedeactiveerd (na 21:31) | geen peer meer (21:42) | join → "You are not white-listed on this server!" (21:49) |

```text
game01$ sudo docker compose logs -f --since 1m minecraft | grep -i -E "white|lost connection|<MC_S2>"     (tijden in UTC)
[20:10:35] [User Authenticator #1/INFO]: UUID of player <MC_S2> is <uuid>
[20:10:35] [Server thread/INFO]: Disconnecting <MC_S2> (/10.21.2.100:56153): You are not white-listed on this server!
[20:10:36] [Server thread/INFO]: <MC_S2> (/10.21.2.100:56153) lost connection: You are not white-listed on this server!
game01$ sudo docker compose exec minecraft cat /data/whitelist.json      (na elke wissel, na 30 s)
17:31  [{"name":"<MC_S1>",...}]
21:18  [{"name":"<MC_S1>",...},{"name":"<MC_S2>",...}]
21:31  [{"name":"<MC_S1>",...}]
21:51  [{"name":"<MC_S1>",...},{"name":"<MC_S2>",...}]
```

Bron `10.21.2.100` = NetBird, dus het labpad (F07): daar beslist alleen de whitelist. Via Tailscale kwam S2 niet eens tot bij de server. Screenshot van de client: [evidence/IAM-05-mc-not-whitelisted.png](evidence/IAM-05-mc-not-whitelisted.png).

**Tailscale-auditlog** (admin console → *Logs* → *Configuration logs*, opgevraagd op 04/12 in stap 51; de login van S2 vervangen door `<S2_LOGIN>`). Elke wissel van `group:minecraft` staat erin met Ocean als actor. In dezelfde wijziging is telkens ook het `tests`-blok aangepast (25565 van *deny* naar *accept* en terug), zodat de policy-test de nieuwe toestand controleert.

```text
Tijd (CET)   Actie                            Actor  group:minecraft (oud -> nieuw)   test voor <S2_LOGIN> op tag:game:25565
02/12 17:30  Update policy file for tailnet   Ocean  ["<S2_LOGIN>"] -> []            accept -> deny     (pending)
02/12 21:16  Update policy file for tailnet   Ocean  [] -> ["<S2_LOGIN>"]            deny -> accept     (goedgekeurd)
02/12 21:30  Update policy file for tailnet   Ocean  ["<S2_LOGIN>"] -> []            accept -> deny     (offboarding)
02/12 21:50  Update policy file for tailnet   Ocean  [] -> ["<S2_LOGIN>"]            deny -> accept     (teruggezet na de test)
```

**Events** (`s1-admin`, zoekterm `s2-admin`): 21:32:33 `Model updated` groep `pp-playtesters` (`t-pending` eruit) en 21:32:57 `Model updated` user `t-pending` (deactivatie), telkens met `s2-admin` als actor. Daarvoor drie keer `Failed login` van `s2-admin` (21:31:12-21:31:35) vanaf de laptop van S2, gevolgd door `Login` om 21:31:42.

### PRX-02, PRX-03, WEB-02 (27/11 en 29/11/2026, Ocean, `T-IT1`, `T-LAB`, edge01, media01)

Voortest van stap 45; tijden in CET (laptop en T-LAB) en UTC (VM's). Het Tailscale-deel op 29/11, met Traefik via Tailscale als positieve controle: op 27/11 stond Tailscale nog niet op de nieuwe laptop, dus die `False`-regels bewezen niets en tellen niet mee.

```text
T-IT1> Test-NetConnection <ip> -Port <poort> -InformationLevel Quiet   (27/11, via NetBird)
10.20.27.152:8096 False   10.20.27.152:5432 False   10.20.27.152:8081 False   10.20.27.152:9000 False
10.20.27.153:8082 False   10.20.27.151:8080 False   10.20.27.151:8082 False
10.20.27.151:80 True                                                    (controle: Traefik)

T-IT1> idem, 29/11, via Tailscale
100.126.61.51:80 True                                                  (controle: Traefik via Tailscale)
100.126.61.51:8080 False  100.126.61.51:8082 False
100.99.233.108:8096 False  100.99.233.108:8081 False  100.99.233.108:9000 False  100.99.233.108:8080 False
100.102.206.95:8082 False

T-LAB$ (14:19 CET) timeout 3 bash -c "</dev/tcp/10.20.27.<x>/<poort>"
152:8096 timeout  152:5432 timeout  152:8081 timeout  152:9000 timeout
153:8082 timeout  151:8080 timeout  151:8082 timeout  151:80 open

edge01$ (13:20 UTC) curl -s -o /dev/null -m3 -w '%{http_code}' http://10.20.27.152:<poort>/
152:8096 302   152:8081 200   152:9000 302   5432: dicht
edge01$ curl -sI http://10.20.27.152:8096/health | head -1            HTTP/1.1 200 OK

media01$ (13:25 UTC) sudo ss -tlnp | grep -E ':(5432|8081|8096|9000) '
LISTEN 10.20.27.152:8081   LISTEN 10.20.27.152:8096   LISTEN 10.20.27.152:9000      (geen 5432)
media01$ sudo docker ps --format '{{.Names}} {{.Ports}}'
pixelpeak-media-server-1     10.20.27.152:9000->9000/tcp
pixelpeak-media-join-1       10.20.27.152:8081->80/tcp
pixelpeak-media-adminapp-1   10.20.27.152:8080->8080/tcp
pixelpeak-media-jellyfin-1   10.20.27.152:8096->8096/tcp
pixelpeak-media-postgresql-1 5432/tcp
```

### FAIL-01 deel 2 (03/12/2026, Nicolas, `T-PT` en media01)

Tijden lokaal (CET); media01 toont UTC (een uur vroeger). Gemeten met `curl.exe -s -o NUL -w "%{http_code}" http://<host>.pixelpeak.test/` via Tailscale (`100.126.61.51`).

```text
                 join  auth  jellyfin  admin  map   Jellyfin /sso/OID/start/authentik
17:31:15 voor     200   302   302       302    302
17:36:31 IdP uit  200   502   302       500    500   500 "Error processing request."
17:40:43 IdP uit  200   502   302       500    500
17:46:35 opstart  200   503   302       503    503   500
17:47:05 terug    200   302   302       302    302   302 -> auth.../application/o/authorize/
18:00:09 outpost  200   302   302       404    404   302 -> auth.../application/o/authorize/
18:06:31 terug    200   302   302       302    302   (admin en map -> auth.../application/o/authorize/)

media01$ date; sudo docker compose stop server worker; date
16:36:02  Container pixelpeak-media-worker-1 Stopped  11.8s / pixelpeak-media-server-1 Stopped  11.6s  16:36:15
media01$ sudo docker compose start server worker      (16:46:11)
16:47:15  server Up (healthy), worker Up (health: starting); ± 16:54 alle 6 containers healthy
```

- **IdP-uitval:** Traefik krijgt geen antwoord van de outpost en geeft `500` (forward auth faalt), dus admin en kaart blijven dicht. Tijdens het opstarten geeft Authentik `503`: ook dicht. `join.` heeft geen forward auth en blijft `200`. De bestaande Jellyfin-sessie gebruikt het eigen Jellyfin-token en heeft Authentik niet nodig (zie stap 39, R15).
- **Outpost-uitval:** Authentik zelf draait, maar de embedded outpost kent `admin.` en `map.` niet meer en antwoordt `404` ("Not Found - Aangedreven door authentik"). Ook een venster met een geldige outpost-cookie van `t-it` kreeg na F5 geen inhoud. Jellyfin gebruikt OIDC, niet de outpost: de SSO bleef werken en Authentik bleef de policies toepassen (± 18:03 weigerde `pp-allow-media-users` eerst `t-it`, want Edge InPrivate-vensters delen één sessie; via *Niet jij?* daarna `t-media`).
- **Wat misliep:** het eerste `stop`-commando liep in de thuismap (`no configuration file provided: not found`), dus er stopte niets; opnieuw vanuit `/opt/pixelpeak/media01`. De `curl`-regel werd eerst in de SSH-sessie geplakt (bash: syntax error), niets uitgevoerd. Na het terugzetten toonde de outpost even *Not available*; na *Refresh* groen (zoals op 01/12).
- **Conclusie:** fail-closed beschermt de diensten: zonder Authentik of outpost geen admin en geen kaart, ook niet met een bestaande sessie. Maar het maakt Authentik een kritieke afhankelijkheid (R16).

### Stap 46: PRX-01, VPN-04 en MAP-03 met spoofing (05/12/2026, Nicolas, `T-PT` en edge01)

Tijden lokaal (CET); de Traefik-log toont UTC (een uur vroeger). De query van een redirect (`client_id`, `state`) is weggeknipt.

```text
T-PT> curl.exe -s -o NUL -w "%{http_code} %{redirect_url}" --resolve <host>:80:<IP> http://<host>/     (13:10:39)
10.20.27.151   join.pixelpeak.test      200
10.20.27.151   auth.pixelpeak.test      302 http://auth.pixelpeak.test/flows/-/default/authentication/
10.20.27.151   jellyfin.pixelpeak.test  302 http://jellyfin.pixelpeak.test/web/
10.20.27.151   admin.pixelpeak.test     302 http://auth.pixelpeak.test/application/o/authorize/
10.20.27.151   map.pixelpeak.test       302 http://auth.pixelpeak.test/application/o/authorize/
10.20.27.151   onbekend.pixelpeak.test  404
100.126.61.51  (zelfde zes regels, zelfde antwoorden)

edge01$ sudo docker compose logs --no-log-prefix --since 10m traefik | perl ... | grep -E '10\.21\.2\.100|100\.118\.113\.78'
2026-12-05T12:10:39Z lab     10.21.2.100    join.pixelpeak.test      join@file       200
2026-12-05T12:10:39Z lab     10.21.2.100    auth.pixelpeak.test      authentik@file  302
2026-12-05T12:10:40Z lab     10.21.2.100    jellyfin.pixelpeak.test  jellyfin@file   302
2026-12-05T12:10:40Z lab     10.21.2.100    admin.pixelpeak.test     admin@file      302
2026-12-05T12:10:40Z lab     10.21.2.100    map.pixelpeak.test       map@file        302
2026-12-05T12:10:40Z lab     10.21.2.100    onbekend.pixelpeak.test  -               404
2026-12-05T12:10:40Z tailnet 100.118.113.78 join.pixelpeak.test      join@file       200
2026-12-05T12:10:40Z tailnet 100.118.113.78 auth.pixelpeak.test      authentik@file  302
2026-12-05T12:10:40Z tailnet 100.118.113.78 jellyfin.pixelpeak.test  jellyfin@file   302
2026-12-05T12:10:41Z tailnet 100.118.113.78 admin.pixelpeak.test     admin@file      302
2026-12-05T12:10:41Z tailnet 100.118.113.78 map.pixelpeak.test       map@file        302
2026-12-05T12:10:41Z tailnet 100.118.113.78 onbekend.pixelpeak.test  -               404

VPN-04
T-PT> (13:14:04)
join via tailnet: 200
game01 tailnet poort 25565: True via Tailscale
game01 tailnet poort 22: False via Tailscale
t-player@10.20.27.153: Permission denied (publickey).
Authentik Events: 13:16:09 Inloggen t-player | 13:16:11 Beleidsuitvoering t-player, 100.118.113.78
  binding "Binding from Jellyfin #0 to Policy pp-allow-media-users", object application Jellyfin -> Doorgeven: false

MAP-03, deel b (13:51:36)
--- via 10.20.27.151
> GET / HTTP/1.1
> Host: map.pixelpeak.test
> X-Authentik-Groups: pp-map-viewers
> X-Authentik-Username: t-map
< HTTP/1.1 302 Found
< Location: http://auth.pixelpeak.test/application/o/authorize/
--- via 100.126.61.51
(zelfde verstuurde headers, zelfde antwoord: 302 Found -> .../application/o/authorize/)
```

- **PRX-01:** de accesslog bewijst dat elke host via de bedoelde router loopt, op beide entrypoints. Een onbekende host krijgt `404` zonder router: Traefik heeft geen standaardroute die alles doorlaat. De log bevat geen pad en geen headers (ADR 0006).
- **VPN-04:** elke laag weigert afzonderlijk. Op 02/12 bewees `False` op poort 22 weinig, want zonder Tailscale-pad naar game01 geeft elke poort `False` (zie `IAM-05`). Nu meet dezelfde run 25565 `True` en 22 `False`: er is een pad en de policy laat alleen 25565 door.
- **MAP-03 (a):** Authentik weigert `t-player` op basis van de sessie en de groep, niet op basis van request headers (`pp-allow-map` `false`). In F12 stond `X-Authentik-Groups` niet tussen de request headers. Of DevTools headers van een extensie niet toont of ModHeader ze niet toevoegde, hebben we niet uitgezocht (zelfde onzekerheid als `IAM-02` na login op 02/12). Daarom deel (b).
- **MAP-03 (b):** curl verstuurt de vervalste headers aantoonbaar; zonder geldige outpost-sessie volgt toch `302` naar de login. Traefik verwijdert `X-Authentik-*` met `strip-identity-headers` en de outpost zet ze pas na een geslaagde autorisatie (`IAM-02`).
- **Wat misliep:** de eerste F12-screenshot toonde het `authorize`-request (de filter vond `map.pixelpeak.test` in de `redirect_uri`) omdat F12 pas na het laden openging; opgelost met *Preserve log* en herladen. Een volgende screenshot toonde de outpost-cookie van `t-player` leesbaar: niet bewaard en niet gedeeld, en de sessies van `t-player` zijn om 13:54 ingetrokken (change-log). Bij het aanpassen van het URL-filter in ModHeader viel de waarde weg; opnieuw ingevuld voor de test.

### IAM-06: audit events (05/12/2026, Nicolas, `s2-admin` in Authentik)

Authentik *Events → Logs*, zoekterm `pp-playtesters` (het zoekveld zoekt ook in de context). Tijden lokaal.

```text
Actie             Gebruiker  Datum                Client-IP
Model bijgewerkt  s2-admin   02/12/2026 21:32:33  100.118.113.78   offboarding
Model bijgewerkt  s2-admin   02/12/2026 21:17:08  100.118.113.78   goedkeuring
Model bijgewerkt  s2-admin   02/12/2026 21:16:45  100.118.113.78   goedkeuring
Model bijgewerkt  s2-admin   02/12/2026 21:15:46  100.118.113.78   goedkeuring
Model bijgewerkt  akadmin    24/11/2026 17:19:45  ::ffff:10.20.27.151
Model aangemaakt  akadmin    24/11/2026 17:11:48  ::ffff:10.20.27.151

Detail van de drie goedkeuringsevents (pk ingekort):
"model": { "app": "authentik_core", "model_name": "group", "name": "pp-playtesters", "pk": "9b36968d..." }
"http_request": { "method": "POST", "path": "/api/v3/core/groups/9b36968d-.../add_user/", "args": {} }
```

- **Wat het bewijst:** elke wijziging aan de groep staat in de audit events, met de beheerder (`s2-admin`) en het client-IP (`100.118.113.78` = `T-PT` via Tailscale). De akadmin-events van 24/11 komen van edge01 (`10.20.27.151`), omdat de eerste setup via een SSH-tunnel over edge01 liep (stap 35).
- **Bevinding:** het event zegt dat er een user aan `pp-playtesters` werd toegevoegd, maar niet welke. Wie het was, blijkt alleen uit de screenshot van de groepen van `t-pending` (21:15/21:17, rij van 02/12). Een audit die achteraf moet zeggen *wie* rechten kreeg, heeft dus meer nodig dan dit event.
- **Niet verklaard:** drie `add_user` voor één bedoelde toevoeging. De oorzaak weten we niet (niet nagevraagd); `add_user` is idempotent, dus het resultaat is één lidmaatschap.
- **Niet opgezocht:** het event van de aangemaakte uitnodiging (rond 30/11) en de `remove_user` op `pp-pending-players` (± 21:17).
- **Wat misliep:** door de lijst bladeren leek twee pagina's na elkaar te tonen (sprong van 21:45:50 naar 21:14:43); daarom zoeken in plaats van bladeren.
### Fix #123: security headers op admin en map (06/12/2026, Nicolas, `T-PT` en edge01)

Tijden lokaal (CET); edge01 en de Traefik-log tonen UTC (een uur vroeger). De query van de redirect (`client_id`, `state`) is weggeknipt. De curl-metingen deed Claude Code op `T-PT`, de commando's op edge01 Nicolas.

```text
T-PT> curl.exe -s -o NUL -D - --resolve <host>:80:<IP> http://<host>/
VOOR (edge01 op main, 14:46:58)
admin  10.20.27.151   HTTP/1.1 302 Found | geen X-Frame-Options
admin  100.126.61.51  HTTP/1.1 302 Found | geen X-Frame-Options
map    10.20.27.151   HTTP/1.1 302 Found | geen X-Frame-Options
map    100.126.61.51  HTTP/1.1 302 Found | geen X-Frame-Options

edge01$ sudo pp-deploy s2/fix-xframe-forward-auth
Nu op: s2/fix-xframe-forward-auth @ 7b39077 fix(traefik): security-headers voor forward auth op admin en map (#123)
06/12 13:54:57   (UTC = 14:54:57 lokaal)

NA (14:55:32), admin en map op 10.20.27.151 en 100.126.61.51, telkens:
HTTP/1.1 302 Found
Location: http://auth.pixelpeak.test/application/o/authorize/?<query weggeknipt>
Referrer-Policy: strict-origin-when-cross-origin
X-Content-Type-Options: nosniff
X-Frame-Options: DENY

IAM-02 en MAP-03 zonder login (14:55:42), curl.exe -sv, op 10.20.27.151 en 100.126.61.51:
> X-Authentik-Username: t-it
> X-Authentik-Groups: pp-it-admins
> X-Authentik-Email: t-it@pixelpeak.test
< HTTP/1.1 302 Found   -> .../application/o/authorize/, X-Frame-Options: DENY, 0 bytes inhoud   (admin)
> X-Authentik-Groups: pp-map-viewers
> X-Authentik-Username: t-map
< HTTP/1.1 302 Found   -> .../application/o/authorize/, X-Frame-Options: DENY, 0 bytes inhoud   (map)

edge01$ sudo docker compose ps
pixelpeak-edge-traefik-1   traefik:v3.7.19   Up 2 days (healthy)   (niet herstart)
edge01$ sudo docker compose logs traefik --since 2026-12-06T13:50:00Z --no-log-prefix | grep -vE '"RouterName"'
2026-12-06T13:54:56Z ERR error="middleware \"security-headers@file\" does not exist" entryPointName=lab routerName=authentik@file
2026-12-06T13:54:56Z ERR error="middleware \"security-headers-jellyfin@file\" does not exist" entryPointName=lab routerName=jellyfin@file
2026-12-06T13:54:56Z ERR error="middleware \"security-headers@file\" does not exist" entryPointName=lab routerName=join@file
2026-12-06T13:54:56Z ERR error="middleware \"authentik-forward@file\" does not exist" entryPointName=lab routerName=map@file
2026-12-06T13:54:56Z ERR error="middleware \"authentik-forward@file\" does not exist" entryPointName=lab routerName=admin@file
(dezelfde 5 regels voor entryPointName=tailnet)
2026-12-06T13:54:58Z WRN maxResponseBodySize is not configured, ... middlewareName=authentik-forward@file middlewareType=ForwardAuth routerName=admin@file
2026-12-06T13:54:58Z WRN maxResponseBodySize is not configured, ... middlewareName=authentik-forward@file middlewareType=ForwardAuth routerName=map@file
edge01$ sudo docker compose logs traefik --since 2026-12-06T13:50:00Z | grep -cE ' (ERR|WRN) '
0
edge01$ sudo docker compose logs traefik --since 2026-12-06T13:50:00Z --no-log-prefix | grep -c 'ERR'
10
edge01$ ... | grep 'ERR' | head -1 | cat -v | cut -c1-60
^[[90m2026-12-06T13:54:56Z^[[0m ^[[31mERR^[[0m ^[[36merror=^
```

- **PRX-01:** ook de `302` die de outpost zelf geeft, krijgt nu de security headers: `security-headers` staat vóór `authentik-forward` en zet zijn antwoordheaders ook op een antwoord dat niet van de backend komt. De headers op de pagina na de login zijn niet apart gemeten.
- **IAM-02 en MAP-03:** de volgorde verandert niets aan het strippen: `strip-identity-headers` blijft de eerste middleware, en `security-headers` zet alleen antwoordheaders. Zonder login volgt altijd de login, met login beslist de policy (`pp-allow-map` `false` voor `t-player`).
- **`watch: true`:** werkt. Traefik pikte de wijziging op zonder herstart; de meting van 14:55:32 was ± 35 s na de deploy. Maar om 13:54:56 UTC meldde Traefik voor **alle** routers dat de middlewares niet bestonden, ook `security-headers-jellyfin`, die niet veranderde; om 13:54:58 was de config weer volledig (de WRN-regels verwijzen naar `authentik-forward@file`). Hypothese, niet bewezen: `pp-deploy` (git) schrijft de bestanden na elkaar en Traefik las `dynamic/` net toen `middlewares.yml` vervangen werd. Gevolg: bij een deploy van `dynamic/` ± 2 s zonder geldige routes. Aanvaard (geplande wijziging); in de runbook.
- **Logcontrole uit de runbook faalde:** `grep -E ' (ERR|WRN) '` gaf `0`, terwijl er 10 `ERR`- en 2 `WRN`-regels waren. Traefik kleurt het logniveau (`cat -v` toont `^[[31mERR^[[0m`), zodat er geen spatie naast `ERR` staat. Nieuw commando zonder spaties: `grep -E 'ERR|WRN'`. De `WRN` over `maxResponseBodySize` komt bij elke herlaadbeurt voor `authentik-forward`; het antwoord komt van onze eigen outpost.

### WEB-01 na fix #78: nginx-versie verborgen (09/12/2026, Nicolas, `T-PT`, edge01 en media01)

Tijden lokaal (CET); de VM's, de `Date`-header en de Traefik-log tonen UTC (een uur vroeger).

```text
T-PT> curl.exe -sI http://join.pixelpeak.test/          VOOR (16:34:59 UTC = 17:34:59), via Tailscale
HTTP/1.1 200 OK
Server: nginx/1.30.6
X-Content-Type-Options: nosniff | X-Frame-Options: DENY | Referrer-Policy: strict-origin-when-cross-origin

media01$ sudo pp-deploy s2/audit-s1-en-issue-78
Nu op: s2/audit-s1-en-issue-78 @ 380714d fix(media01): nginx-versie niet in de Server-header van de join-pagina (#78)
media01$ date && sudo docker compose up -d join
Wed Dec  9 16:36:07 UTC 2026
 ✔ Container pixelpeak-media-join-1 Started              (alleen join)
media01$ sudo docker compose exec join nginx -T 2>/dev/null | grep -n server_tokens
187:server_tokens off;
media01$ sudo docker compose ps join                    (± 2 min later)
pixelpeak-media-join-1   nginx:1.30.6-alpine   Up 2 minutes (healthy)   10.20.27.152:8081->80/tcp

T-PT> curl.exe -sI http://join.pixelpeak.test/          NA (16:38:54 UTC = 17:38:54), via Tailscale
HTTP/1.1 200 OK
Content-Length: 2722
Etag: "6b00c348-aa2"
Referrer-Policy: strict-origin-when-cross-origin
Server: nginx
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-Xss-Protection: 1; mode=block

edge01$ curl -sI -H "Host: join.pixelpeak.test" http://10.20.27.151/    NA (16:39:25 UTC = 17:39:25), entrypoint lab
HTTP/1.1 200 OK
Content-Length: 2722
Etag: "6b00c348-aa2"
Referrer-Policy: strict-origin-when-cross-origin
Server: nginx
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-Xss-Protection: 1; mode=block

edge01$ sudo docker compose logs traefik --since 10m --no-log-prefix | grep RouterName \
          | jq -r '[.ClientHost,.RequestHost,.RouterName,.entryPointName,.DownstreamStatus]|@tsv' | grep join
100.118.113.78  join.pixelpeak.test  join@file  tailnet  200      (voor-meting)
100.118.113.78  join.pixelpeak.test  join@file  tailnet  200      (na-meting)
10.20.27.151    join.pixelpeak.test  join@file  lab      200
```

- **Wat verandert:** alleen de `Server`-header. De pagina is dezelfde (zelfde `Content-Length` en `Etag`), en de security headers van Traefik staan er nog op. De dienst blijft zonder login bereikbaar via het lab en Tailscale (p6.7).
- **Wat niet verandert:** dat het nginx is, blijft zichtbaar; `server_tokens off` verbergt alleen het versienummer. Een aanvaller weet dus niet meer welke versie draait, en kan niet meteen gericht naar bekende fouten van die versie zoeken.
