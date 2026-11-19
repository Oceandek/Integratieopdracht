# ADR 0004: Tailscale zonder subnetrouter, tags op nodes, Minecraft als enige gebruikersregel

- Datum: 16/11/2026
- Status: aanvaard
- Beslist door: Ocean (S1)

## Context

Tailscale geeft externe toegang tot onze labomgeving (p6.4). De opdracht vraagt drie aparte tailnet-nodes (`edge01`, `media01`, `game01`), elk met een eigen tag. Gewone tailnetgebruikers mogen DNS en Traefik op `edge01` bereiken, en alleen de Minecraft-groep mag TCP/25565 op `game01` bereiken. Subnetroutes, exit nodes en brede regels naar het groepsblok of het labnetwerk zijn verboden (p6.4). Een nieuwe tailnet staat standaard alles toe: een `grants`-regel van `*` naar `*` en een `ssh`-blok voor Tailscale SSH.

## Beslissing

1. **Geen subnetrouter en geen exit node.** Elke VM krijgt zelf Tailscale en wordt een eigen node. Niemand adverteert routes naar `10.20.0.0/16`.
2. **Tags horen bij nodes, de groep bij gebruikers.** `tag:edge`, `tag:media` en `tag:game` op de drie VM's, met alleen `autogroup:admin` als tag-eigenaar. `group:minecraft` bevat alleen gebruikers.
3. **Twee regels, de rest deny by omission:**
   - elk tailnetlid (`autogroup:member`) → `tag:edge` op poort 53 en 80 (F02); Authentik beslist daarna over de applicatierechten;
   - `group:minecraft` → `tag:game` op TCP/25565 (F08). Dat is de enige gebruikersautorisatie in Tailscale.
4. **De standaard allow-all en het `ssh`-blok zijn volledig verwijderd.** We gebruiken geen Tailscale SSH. SSH loopt alleen via het labadres, met Linux-accounts en SSH-sleutels (p6.4), en nftables laat het alleen toe vanaf de IT-bron-IP's (F11).
5. **Een `tests`-blok in de policy** met positieve en negatieve tests per gebruiker. Tailscale controleert ze bij elke Save en weigert een policy die een test breekt.

## Alternatieven en waarom niet

- **Een subnetrouter zoals in workshop Ch6:** één node die het hele labnet doorgeeft. Verboden in p6.4, en elk tailnetlid zou dan het volledige labnetwerk bereiken, ook SSH en de backends.
- **Een exit node:** stuurt al het verkeer van de gebruiker via het lab. Niet nodig voor onze diensten en ook verboden in p6.4.
- **Tailscale SSH (het standaard `ssh`-blok):** dat zou een tweede beheerpad naast het lab openen, buiten nftables en `AllowGroups sshadmins` om, en een extra gebruikersregel naast Minecraft toevoegen.
- **Regels op IP-adressen in plaats van tags:** Tailscale-IP's veranderen als een node opnieuw wordt aangemeld. Een tag blijft aan de rol gekoppeld en maakt de policy leesbaar.
- **De standaard allow-all laten staan en er regels bij zetten:** regels tellen op. Zolang `*` naar `*` bestaat, sluiten de andere regels niets af.

## Gevolgen

- Een tailnetlid bereikt niets anders dan DNS en Traefik, plus Minecraft als hij in de groep zit. Lid zijn van de tailnet geeft dus geen toegang tot alle nodes of poorten (F09, F13).
- Beheer via SSH kan alleen vanaf het labnet, vanaf de IT-bron-IP's. Van buitenaf beheren via Tailscale kan niet. Dat aanvaarden we.
- Een nieuwe playtester toevoegen = de gebruiker aan `group:minecraft` toevoegen, en bij offboarding weer verwijderen.
- Tests die het bewijzen: het `tests`-blok bij elke Save, en daarna `VPN-02` (playtester bereikt 25565), `VPN-03` (media-only gebruiker bereikt Minecraft niet) en `VPN-04` (gelaagd: proxy wel, SSH niet).
