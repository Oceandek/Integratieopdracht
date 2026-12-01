# ADR 0008: OIDC voor Jellyfin, forward auth voor adminapp en kaart

- Datum: 01/12/2026
- Status: aanvaard
- Beslist door: Nicolas (S2)

## Context

Authentik op media01 beslist voor drie webdiensten wie erin mag (p6.6):

- **Jellyfin** (stap 37) heeft eigen gebruikersaccounts en rollen, en een SSO-plugin die als OpenID Connect-client werkt.
- **De adminapp** is een kleine, ongevaarlijke pagina zonder eigen login. De opdracht zegt: geen eigen OIDC-implementatie, wel Authentik forward auth, gebonden aan de IT-beheerdersgroep, met TOTP als step-up MFA (p6.9).
- **De wereldkaart** op game01 is een statische kaart in een lichte webcontainer, ook zonder login. Alleen `pp-map-viewers` en, "indien zo gemotiveerd", `pp-it-admins` mogen erin (p6.10).

## Beslissing

1. **Jellyfin gebruikt OIDC.** Jellyfin moet zelf weten wie de gebruiker is, om een Jellyfin-account aan te maken en de rol te bepalen (claim `groups`). Dat kan alleen als Jellyfin zelf een token van Authentik krijgt en controleert. Forward auth zou Jellyfin alleen beschermen, maar Jellyfin zou de gebruiker niet kennen.
2. **De adminapp en de kaart gebruiken forward auth** (Proxy Provider, *Forward auth (single application)*, via de embedded outpost). De apps hoeven niets van Authentik te weten: Traefik vraagt bij elke request aan de outpost of die mag, en stuurt hem pas dan door. Eén provider per app, zodat elke app een eigen binding heeft.
3. **Step-up voor de adminapp via een authorization flow** (`pp-admin-step-up`): de provider van de adminapp heeft die flow als *authorization flow*. Die flow draait wanneer een ingelogde user toegang vraagt tot de adminapp, en vraagt een TOTP-code met `last_auth_threshold: seconds=0`: een code van eerder (bv. bij de login) telt niet. Zonder TOTP-toestel: geweigerd (`not_configured_action: deny`).
4. **`pp-it-admins` mag de kaart zien** (policy `pp-allow-map`). IT beheert de kaartdienst: na een generatie controleren of de kaart klopt, en bij een storing nagaan of de route en de groepscontrole werken. Dat moet kunnen zonder dat een beheerder zichzelf in `pp-map-viewers` zet. De kaart is een momentopname van de labowereld zonder gevoelige gegevens, dus die extra groep vergroot het risico nauwelijks.

## Alternatieven en waarom niet

- **OIDC in de adminapp of de kaart:** p6.9 verbiedt het voor de adminapp ("heeft zelf geen OIDC-implementatie"), en voor een statische kaart is het onnodig werk. Elke app zou ook een eigen client secret moeten bewaren.
- **Forward auth voor Jellyfin:** Jellyfin zou de gebruiker niet kennen (geen account, geen rol), en de Jellyfin-apps (tv, gsm) kunnen niet door een loginpagina van Authentik.
- **TOTP in de gewone authentication flow voor iedereen:** dan moet elke playtester en elke Jellyfin-gebruiker TOTP instellen, ook als die nooit in de adminapp komt. De step-up legt de extra controle alleen op de gevoelige app.
- **Alleen TOTP bij de login van `pp-it-admins`** (zo is het nu al voor `s1-admin` en `s2-admin`, zie change-log 29/11): een gestolen sessiecookie van Authentik geeft dan toegang tot de adminapp zonder nieuwe code. Met de step-up moet er bij de autorisatie voor de adminapp opnieuw een code komen. Let op: na de step-up zet de outpost een eigen cookie voor `admin.pixelpeak.test`; wie **die** cookie steelt, komt binnen zolang hij geldig is. Daarom staat de token validity van de admin-provider op `hours=1` (zie Gevolgen).
- **Groepsbinding in plaats van een expression policy:** werkt ook, maar de policy met *Execution logging* zet elke weigering als `policy_execution` in de Events (p6.8), zoals bij Jellyfin.
- **IT tijdelijk in `pp-map-viewers` zetten als het nodig is:** kan vergeten worden (blijft dan lid), en elke tijdelijke wijziging moet in de change-log. De vaste regel in de policy is duidelijker.

## Gevolgen

- De adminapp en de kaart zijn alleen veilig als ze uitsluitend via Traefik bereikbaar zijn: wie de backend rechtstreeks bereikt, omzeilt forward auth. Daarvoor zorgen de firewall (F05 voor de kaart op game01) en de routes van stap 41. Een zelf meegestuurde identity-header mag de controle niet omzeilen (`IAM-02`).
- Valt Authentik of de outpost uit, dan krijgt Traefik geen "ja" en moet de route dicht blijven (fail closed, `FAIL-01`).
- **Token validity van de admin-provider: `hours=1`** (de standaard is `hours=24`; de kaart-provider houdt `hours=24`). Na de step-up zet de outpost een eigen cookie voor `admin.pixelpeak.test`. Zolang die geldig is, vraagt de adminapp geen nieuwe code, ook niet aan wie de cookie gestolen heeft. Met `hours=1` is dat venster hooguit 1 uur in plaats van 24 uur; een beheerder tikt dan ongeveer elk uur een nieuwe code. Restrisico: een gestolen outpost-cookie werkt tot 1 uur (over HTTP zonder TLS kan iemand op het labnet die cookie afluisteren, ADR 0007, R10). Opgemerkt door S1 bij de review van #100. Hoe vaak de step-up in de praktijk terugkomt, meten we in `IAM-01` (adminapp vereist IT-groep en TOTP).
- De step-up-flow staat als blueprint in Git (`pp-admin-step-up.yaml`) en de worker past hem toe: een wijziging in de UI wordt teruggezet, dus wijzigen alleen via Git.
