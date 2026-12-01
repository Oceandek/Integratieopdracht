# Enrollment en lifecycle van accounts

Hoe een nieuwe playtester een account krijgt, en wat dat account dan mag (p6.6). Versie 1 (stap 36, 30/11/2026): alleen de registratie met een uitnodiging. Goedkeuring, deactivatie en offboarding volgen in stap 38, 39 en 43.

Geen uitnodigingslinks, tokens of wachtwoorden in dit document of in Git (p10).

## Overzicht

```text
IT maakt een uitnodiging (persoonlijk, single use, max. 1 uur)
  -> kandidaat opent de link (zonder ingelogd te zijn)
  -> invitation stage: geldige uitnodiging? anders "Ongeldige uitnodiging/uitnodiging niet gevonden"
  -> prompt credentials: username, wachtwoord, wachtwoord herhalen
  -> prompt details: naam, e-mail
  -> user write: nieuw account, Internal, groep pp-pending-players
  -> user login: meteen ingelogd, maar geen enkele applicatie zichtbaar
  -> IT keurt goed door een groep toe te voegen (stap 38/43)
```

## De flow

| Instelling | Waarde |
|---|---|
| Flow (slug) | `invitation-enrollment-flow-internal` |
| Titel | PixelPeak playtest-registratie |
| Designation | enrollment |
| Authentication | `require_unauthenticated`: wie al ingelogd is, krijgt "Flow is niet van toepassing op de huidige gebruiker" |
| Bron | voorbeeldblueprint `example/flows-invitation-enrollment.yaml` van Authentik 2026.8.5, daarna aangepast in de UI |
| Export in Git | `media01/authentik/blueprints/pp-enrollment.yaml` |

**De flow alleen via Git wijzigen.** De map `media01/authentik/blueprints` is in de server en de worker gemount; de worker past `pp-enrollment.yaml` toe (op 01/12/2026 om 16:26:40 na `pp-deploy main`, *Successful*). Alle objecten staan erin met `state: present`, dus de worker zet ze terug naar wat in het bestand staat wanneer hij het opnieuw toepast. Een wijziging die alleen in de UI gebeurt, kan dus verdwijnen. Een aanpassing gebeurt in het bestand, via een PR, en daarna `sudo pp-deploy main` op media01 (configuratie als code; opmerking van S1 bij de review van #98).

## Stages in volgorde

| Order | Stage | Type | Wat |
|---|---|---|---|
| 5 | `invitation-enrollment-invitation-internal` | Invitation | controleert de uitnodiging (token in de link) |
| 10 | `invitation-enrollment-prompt-credentials` | Prompt | username, password, password_repeat |
| 15 | `invitation-enrollment-prompt-details` | Prompt | name, email |
| 20 | `invitation-enrollment-user-write-internal` | User Write | maakt het account |
| 100 | `invitation-enrollment-user-login` | User Login | logt de nieuwe user meteen in |

Het stappenplan verwacht één prompt stage (4 stages). Het voorbeeld van 2026.8.5 verdeelt de vijf velden over twee prompt stages; dat hebben we zo gelaten, het resultaat is hetzelfde.

## De instellingen die het verschil maken

| Instelling | Waarde | Waarom |
|---|---|---|
| Invitation stage: *Continue flow without invitation* | **uit** | zonder geldige uitnodiging stopt de flow; iemand die de URL van de flow kent, kan zich niet zelf registreren (`IAM-04`) |
| Uitnodiging: *Single use* | **aan** | na gebruik verwijdert Authentik de uitnodiging; dezelfde link werkt geen tweede keer (`IAM-04`) |
| Uitnodiging: *Expires* | **max. 1 uur** | een gelekte link is maar kort bruikbaar. De standaard in het formulier is ongeveer 2 dagen: altijd aanpassen |
| User Write: *Group* | `pp-pending-players` | stond **leeg** in het voorbeeld: een nieuw account kwam dan in geen enkele groep. p6.6 vraagt dat het in `pp-pending-players` komt |
| User Write: *Create users as inactive* | uit | de kandidaat kan meteen inloggen, maar heeft nog geen rechten (dat regelen de groepen, niet de status) |
| User Write: *User type* / pad | Internal / `users/internal` | zoals de andere testusers |
| Prompts | alleen username, wachtwoord (2x), naam, e-mail | dataminimalisatie: geen extra velden |

Welke groep wat mag, staat in `docs/access/identity-access-matrix.md`. `pp-pending-players` heeft geen superuser en geen binding op Jellyfin, de wereldkaart of de adminapp.

## Een uitnodiging maken (IT)

1. Als `s1-admin` of `s2-admin`: Directory → Invitations → Create.
2. Name `inv-<kandidaat>-<datum>`, bijvoorbeeld `inv-kandidaat1-2026-11-30`.
3. **Expires**: vandaag, binnen 1 uur.
4. **Flow**: `invitation-enrollment-flow-internal` kiezen in de keuzelijst (niet de knop voor een nieuwe flow).
5. **Single use** aan, Custom attributes leeg (`{}`).
6. De link persoonlijk aan de kandidaat geven: nooit in Git, een publiek kanaal of een screenshot (p6.7, p10).

Een verlopen uitnodiging blijft in de lijst staan (ze wordt wel geweigerd): na de vervaltijd verwijderen.

## Getest

| Test | Resultaat |
|---|---|
| `IAM-03` | registratie als `t-pending` met een geldige uitnodiging: account `Internal`, actief, geen superuser, alleen in `pp-pending-players`; uitnodiging daarna weg; Events `invitation_used`, `model_created`, `login`; geen enkele applicatie zichtbaar |
| `IAM-04` | dezelfde link opnieuw, een gewijzigd token, de flow zonder token en een verlopen uitnodiging: telkens "Ongeldige uitnodiging/uitnodiging niet gevonden", geen nieuw account |

Details in `docs/testing/acceptance-tests.md`.

## Volgt nog

- Goedkeuring: een groep toevoegen (bv. `pp-playtesters` of `pp-media-users`) en `model_updated` in de Events (stap 38, mijlpaal week 9).
- Deactivatie en offboarding met een nieuwe en een bestaande sessie (stap 39 en 43, `IAM-06`).
