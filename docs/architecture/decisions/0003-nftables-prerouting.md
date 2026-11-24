# ADR 0003: Host-firewall met nftables in een eigen tabel, backends gefilterd op prerouting

- Datum: 24/11/2026
- Status: aanvaard
- Beslist door: Ocean (S1)

## Context

Elke VM heeft een host-firewall nodig (p6.3). SSH mag alleen vanaf de IT-toestellen (F11), en de backends op media01 (8080, 8081, 8096, 9000) en game01 (8082) mogen alleen bereikbaar zijn vanaf edge01 (F03-F06). RCON (25575) blijft altijd dicht (F10).

Die backends draaien in Docker met `ports:`. Docker stuurt zo'n poort met DNAT door naar de container. Het pakket gaat dan via de **forward**-chain en komt nooit in de **input**-chain van de host. Een gewone input-firewall houdt een gepubliceerde Docker-poort dus niet tegen. Docker en Tailscale zetten ook allebei hun eigen regels in nftables (`ip filter`, `ip nat`, ...).

## Beslissing

1. **Eén eigen tabel `inet hostfw` per VM**, in `<vm>/nftables.conf` in Git. Het bestand begint met `table inet hostfw` + `delete table inet hostfw`. Zo vervangt het alleen onze eigen tabel, en nooit `flush ruleset`.
2. **Backends filteren in een `prerouting`-chain met priority `-150`**, dus vóór Docker's DNAT (`-100`). Daar zien we nog de oorspronkelijke poort, en een `drop` in nftables is definitief: een andere tabel kan het pakket daarna niet meer doorlaten.
3. **Input-chain met `policy drop`**: alleen loopback, bestaande verbindingen, ICMP, SSH vanaf `10.21.2.100` (stap 17), Tailscale UDP 41641, en op edge01 DNS (53) voor CoreDNS. CoreDNS draait met `network_mode: host` en gaat dus wel door input.
4. **systemd-override** voor `nftables.service`: de standaard `ExecStop` van Debian doet `nft flush ruleset` en zou ook de regels van Docker en Tailscale wissen. Wij verwijderen bij stop alleen `inet hostfw`.
5. **Vangnet bij het activeren**: `systemd-run --on-active=180` verwijdert onze tabel na 3 minuten, tenzij we die timer stoppen nadat een nieuwe SSH-sessie gelukt is. Zo kan een fout ons niet buitensluiten.

## Alternatieven en waarom niet

- **Regels in de `DOCKER-USER`-chain (iptables):** dat is de manier die Docker zelf aanraadt, maar dan staat de firewall verdeeld over iptables en nftables. Na DNAT is de oorspronkelijke poort ook al vertaald, en de regels hangen af van Docker zelf. Met één nftables-bestand per VM staat alles op één plaats, in Git.
- **`flush ruleset` en alles zelf schrijven:** dan verdwijnen de regels van Docker en Tailscale, en containers en de tailnet werken niet meer tot je die diensten herstart.
- **Alleen een input-firewall:** houdt de gepubliceerde Docker-poorten niet tegen, dus Jellyfin zou rechtstreeks op 8096 bereikbaar zijn (F04).
- **Poorten alleen aan `127.0.0.1` binden:** kan niet, want Traefik draait op een andere VM (edge01) en moet de backends via het lab bereiken.
- **Snapshot of Proxmox-console als vangnet** (stappenplan): werkt ook, maar de timer is sneller en vraagt geen extra opslag (p4.1).

## Gevolgen

- Een nieuwe backendpoort = de poort in `backend_tcp` van die VM zetten, committen, op de VM installeren en `sudo systemctl reload nftables`.
- Verandert ons bron-IP via NetBird, dan moet `IT_ADMINS` op de 3 VM's mee aangepast worden, anders sluiten we onszelf buiten SSH (vangnet gebruiken).
- Het bron-IP wordt gedeeld met andere NetBird-gebruikers (risico R07): de firewall laat hen tot poort 22, en sshd (alleen sleutels, `sshadmins`) houdt hen tegen.
- Tests die het bewijzen: `SEC-01` en `SEC-02` (stap 19), daarna `PRX-02`, `PRX-03`, `WEB-02`, `MAP-03` en `MC-02`.
