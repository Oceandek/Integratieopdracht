# ADR 0007: Geen TLS in de minimumopstelling

- Datum: 27/11/2026
- Status: aanvaard
- Beslist door: Nicolas (S2)

## Context

Traefik op `edge01` publiceert de webdiensten op HTTP poort 80, op het labadres (`10.20.27.151`) en op het Tailscale-adres (`100.126.61.51`), stap 32. TLS (HTTPS) staat in de opdracht bij de **uitbreidingen**: "TLS met een goed gedocumenteerde interne CA of veilige ACME-opstelling" (p13). Uitbreidingen pas als alle minimumtests slagen (p13). Het domein `pixelpeak.test` is een intern testdomein: er bestaat geen publieke DNS voor, dus een publiek certificaat (Let's Encrypt) kan niet.

Over HTTP gaan wel gevoelige gegevens: het wachtwoord bij een Authentik-login, de sessiecookie van Authentik, en straks de OIDC-codes en tokens tussen Jellyfin en Authentik (stap 37).

## Beslissing

1. **Geen TLS in de minimumopstelling.** Traefik luistert alleen op HTTP poort 80, zowel op `lab` als op `tailnet`.
2. **Wat wel versleuteld is:**
   - Het verkeer van een tailnetgebruiker naar edge01 loopt door de WireGuard-tunnel van Tailscale (end-to-end versleuteld, ook via een DERP-relay, zie stap 29).
   - Onze laptops komen in het lab via NetBird, ook een versleutelde tunnel, tot aan het labnet.
3. **Wat niet versleuteld is:**
   - Verkeer van een labclient (`10.20.0.0/16`) naar `10.20.27.151:80`.
   - Het verkeer van edge01 naar de backends op media01 (`10.20.27.152`), ook voor verzoeken die via Tailscale binnenkwamen: Traefik praat met de backends over gewoon HTTP op het labnet.
4. TLS komt pas als uitbreiding (p13), na de minimumtests, met een eigen interne CA. Dan wordt dit ADR vervangen.

## Alternatieven en waarom niet (nu)

- **Eigen interne CA (bv. `step-ca` of een zelf gemaakte root) met certificaten in Traefik:** werkt met `pixelpeak.test`, maar elk testtoestel moet de root vertrouwen en de CA moet veilig beheerd en gedocumenteerd worden. Dat is precies de uitbreiding van p13; eerst de basis.
- **Let's Encrypt (ACME):** kan niet: `.test` is geen publiek domein, en we publiceren niets op het internet (p14).
- **HTTPS-certificaten van Tailscale (`*.ts.net`):** werken alleen voor de MagicDNS-namen, niet voor `pixelpeak.test`, en niet voor labclients zonder Tailscale.
- **Zelfondertekende certificaten zonder CA:** elke browser toont een waarschuwing en gebruikers leren die weg te klikken. Dat is slechter dan eerlijk HTTP met een gedocumenteerd risico.

## Gevolgen

- Iemand die het labnet kan afluisteren, kan wachtwoorden, cookies en tokens van labclients lezen, en het verkeer tussen edge01 en media01 (risico R10).
- Daarom: alleen testidentiteiten en het labowachtwoord, geen echte persoonsgegevens of wachtwoorden die ook elders gebruikt worden.
- De accesslog bewaart geen pad en geen headers (ADR 0006), zodat tokens tenminste niet in onze logs staan.
- Cookies krijgen geen `Secure`-vlag (die werkt alleen over HTTPS). Bij de uitbreiding met TLS moet dat mee aangepast worden.
