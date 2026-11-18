# ADR 0006: Traefik-accesslog zonder request-pad en zonder headers

- Datum: 17/11/2026
- Status: aanvaard
- Beslist door: Nicolas (S2)

## Context

Traefik op `edge01` is het enige normale toegangspunt voor de webdiensten (p6.5). De opdracht vraagt dat accesslogging aanstaat, zodat een foutieve route of backend methodisch onderzocht kan worden, maar zonder gevoelige Jellyfin-URL's of tokens onnodig te bewaren (p6.5). Jellyfin zet soms een `api_key` of token in de query van een URL (bijvoorbeeld bij streams en afbeeldingen). Het request-pad in de accesslog bevat die query. Requestheaders kunnen cookies en `Authorization` bevatten, en na forward auth ook de `X-Authentik-*`-headers met identity-informatie.

## Beslissing

1. **Accesslog aan, in JSON** (naar stdout, zie issue #28), zodat de velden later te filteren zijn.
2. **Het veld `RequestPath` wordt niet bewaard** (`drop`). Daarmee verdwijnen ook de query en de tokens erin.
3. **Alle requestheaders worden niet bewaard** (`headers.defaultMode: drop`): geen cookies, geen `Authorization`, geen identity-headers.
4. **De overige velden blijven** (`defaultMode: keep`). Voor troubleshooting volstaan: router, service, status, host, methode, duur en bron-IP. Daarmee zie je welke route geraakt werd, welke backend antwoordde, en of de fout bij Traefik, Authentik of de backend ligt.
5. **Pad tijdelijk tonen bij een onderzoek:** zet `RequestPath` tijdelijk op `keep`, noteer dat (wie, wanneer, waarom) in het procesdossier of de change-log, en zet het na het onderzoek terug op `drop`. Bewaar geen logregels met tokens in Git, screenshots of het dossier (p10).

## Alternatieven en waarom niet

- **Volledige accesslog met pad en headers:** het handigst voor troubleshooting, maar dan staan tokens, cookies en identity-informatie in de logs. Verworpen (p6.5, p10).
- **Geen accesslog:** dan kan een foutieve route niet via de logs onderzocht worden. Verworpen (p6.5).
- **Pad bewaren en alleen de query wegfilteren:** Traefik heeft geen apart veld voor de query in de accesslog; dat vraagt een extra logverwerker. Te zwaar voor deze opdracht.

## Gevolgen

- In de accesslog zie je niet welke pagina iemand opende, alleen welke host en route. Voor de meeste fouten (404 door een verkeerde host, 502 door een onbereikbare backend, 401/302 door forward auth) volstaat dat.
- Bij een fout die alleen op één pad optreedt, moet het pad tijdelijk aan; dat is een bewuste, genoteerde wijziging.
- Controle na het starten van Traefik (stap 32): een request met een nep-token in de query (`?api_key=<nepwaarde>`) mag niet in de accesslog verschijnen.
