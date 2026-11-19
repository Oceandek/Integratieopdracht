# PixelPeak Studios - Integratieopdracht Enterprise Networks (groep 6)

Een kleine enterprise-omgeving voor een fictieve game- en mediastudio. Ze draait op een Proxmox-machine met drie Debian-VM's:

| VM | Lab-IP | Rol |
|---|---|---|
| `edge01` | `10.20.27.151` | DNS, Traefik (trust boundary voor web), Tailscale |
| `media01` | `10.20.27.152` | Authentik + PostgreSQL, Jellyfin, adminapp, uitnodigingspagina, Tailscale |
| `game01` | `10.20.27.153` | Minecraft Java, wereldkaart, Tailscale |

Groepsblok: `10.20.27.150` - `10.20.27.159`, labnetwerk `10.20.0.0/16`.

## Team

| Student | Rol | Bijdrage |
|---|---|---|
| Ocean Dekeyser (S1, `Oceandek`) | netwerk en infrastructuur (Proxmox, VM's, IP-plan, nftables), VPN (Tailscale-beheerder), DNS, Minecraft, wereldkaart | [bijdrage](docs/process/bijdrage-ocean.md) |
| Nicolas Hongerloot (S2, `nicolashongerloot`) | platform en identity: Traefik, Authentik (uitnodigingen, groepen, OIDC, forward auth, TOTP), Jellyfin, adminapp, uitnodigingspagina; Tailscale-reservebeheerder (Admin) | [bijdrage](docs/process/bijdrage-nicolas.md) |

## Waar vind je wat?

| Wat | Waar |
|---|---|
| De opdracht | [`opdracht/`](opdracht/ch11-enterprise-integratieopdracht-student.md) |
| Taken, fouten en beslissingen | GitHub Issues en het projectbord |
| Architectuur, resourcebudget, beslissingen (ADR) | [`docs/architecture/`](docs/architecture/) |
| IP-plan, zones en toegangsregelmatrix | [`docs/network/`](docs/network/) |
| Tailscale-policy, reverse proxy, identity-matrix, lifecycle | [`docs/access/`](docs/access/) |
| Installatie-runbook, listeners, incidentrapport | [`docs/operations/`](docs/operations/) |
| Acceptatietests en risicoregister | [`docs/testing/`](docs/testing/) |
| Procesdossier en bijdrage per student | [`docs/process/`](docs/process/) |
| Proxmox-inventaris | [`proxmox/`](proxmox/) |
| Compose en config per VM | [`edge01/`](edge01/), [`media01/`](media01/), [`game01/`](game01/) |
| Scripts (baseline, Docker) | [`scripts/`](scripts/) |

## Werkafspraken

- Elke wijziging gaat via een branch en een pull request. De andere student reviewt.
- Kleine, betekenisvolle commits. Per mijlpaal een tag `week-NN`.
- Taken, fouten, risico's en beslissingen staan in GitHub Issues en op het projectbord.
- **Nooit in Git:** wachtwoorden, `.env`, Tailscale auth keys of loginlinks, Authentik-uitnodigingslinks, OIDC client secrets, cookies of tokens, TOTP-seeds en -QR's, mediabestanden en Minecraft-werelden. Elke VM heeft een lokale `.env` naast `compose.yml`; in Git staat alleen `.env.example`.

## Slotvraag (§15)

> Waarom hebben de publieke uitnodigingspagina, Jellyfin, de groepsgebonden wereldkaart en Minecraft verschillende beveiligingslagen nodig, en hoe voorkomen jullie dat registratie, VPN-toegang, een reverse proxy of een geslaagde login onbedoeld te veel vertrouwen geeft?

_Antwoord volgt in week 11._
