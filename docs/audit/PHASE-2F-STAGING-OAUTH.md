# Fas 2F — verklig staging-OAuth

**Datum:** 2026-10-31
**Samlad status: BLOCKED — MANUAL VERIFICATION REQUIRED.** Verklig OAuth, registrering och synkronisering startades **inte**. Stoppregeln utlöstes innan första skrivning eftersom stagingtjänstens effektiva konfiguration och databas-isolering inte kunde kontrolleras med verifierad serveråtkomst. Inga tokens, cookies eller autentiseringsuppgifter lästes eller skrevs ut.

## Lokal förkontroll och återställningspunkt

Branch `feature/v1.1.0`, HEAD `0a14c57807db7f05189e833becd7b2ffcf80ca3a`. Den godkända lokala kandidaten `build/qt-candidates/qt-dev-20261031-182544-phase2ec/dist/PepeLevelTrackerQt.exe` omhashades och matchade uppgiven SHA-256 `50fb0a0e5daf6524ec013cf4377da7d9e1aaa515a4a2d99fd3a20f29e55e742c`. Fas 2E-C:s återställningsmanifest finns kvar. Git-status visar samma tidigare modifierade och oversionerade filer; inget käll-, server-, Discord- eller GuildOS-innehåll ändrades i Fas 2F.

En separat **lokal** återställningspunkt skapades i `build/audit-phase2f-restore-20261031-183500/` med 10 kopierade berörda käll-/rapportfiler, SHA-256-manifest, Git-status, binär diff och commit. Den skapades efter den läsande åtkomstdiagnosen men före denna rapport; ingen kod- eller servermutation hade då skett. Tidigare återställningspunkter och kandidater bevarades.

## Känd topologi och verifieringsförsök

`docs/DEVELOPMENT-CHECKPOINT-2026-10-30.md` anger den isolerade stagingtjänsten `wlt-oauth-staging.service`, privat HTTPS-origin på **port 10000** och stagingdatabas `/var/lib/wlt-oauth-staging/staging.db`. Produktionens standardmottagare i `windows/receiver_settings.py` använder **port 8443 på samma host**. Dokumentationen beskriver tidigare genomfört staging-OAuth och synkronisering, men är historisk evidens; den visar inte nuvarande tjänst-, databas-, credential- eller routestatus. Äldre `docs/QT-OAUTH-STAGING-PREP.md` beskriver dessutom en då planerad, ännu inte verifierad topologi. Dessa uppgifter får inte ersätta en aktuell kontroll.

Tailscale rapporterade den dokumenterade Linuxhosten som **online**. Det visar endast nätverksnärvaro, inte vilken tjänst eller databas som ligger bakom HTTPS-porten. Ett strikt läsande SSH-försök för `systemctl show wlt-oauth-staging.service` med `BatchMode=yes` och `StrictHostKeyChecking=yes` nekades med `Permission denied (publickey,password)`. Ett separat försök via `tailscale ssh` stoppades av hostnyckelkontrollen: ingen verifierad ED25519-nyckel fanns för hosten. Hostnyckelskyddet sänktes inte, ingen inloggningsprompt fullföljdes och inga serverkommandon kördes. Ingen HTTPS-OAuth-förfrågan gjordes; en sådan skulle inte ensam styrka databasisolering.

## Teststatus

| ID | Moment | Faktiskt resultat | Status |
| --- | --- | --- | --- |
| 2F-01 | Lokal EXE-identitet och Git-läge | Kandidatens SHA-256 matchade; tidigare arbetskopieändringar bevarades. | **PASS** |
| 2F-02 | Staginghost online i Tailscale | Dokumenterad host syntes som online; tjänst/route/DB därmed inte verifierade. | **PASS för nätverksnärvaro** |
| 2F-03 | Effektiv stagingtjänst, HTTPS-route, dedikerad användare, credentialleverans och DB-path | Vanlig SSH nekade autentisering; Tailscale SSH nekade overifierad hostnyckel. Inget `systemctl`, `stat`, SQLite- eller TLS-kommando kördes på hosten. | **BLOCKED** |
| 2F-04 | Discord OAuth, PKCE-handoff, identitet och guildmedlemskap | Ej startat efter 2F-03. Ingen Discord-användaråtgärd eller tokenhantering. | **BLOCKED — MANUAL VERIFICATION REQUIRED** |
| 2F-05 | Syntetisk registrering och read-only kontroll av stagingdatabas | Ej startat; databasens identitet kunde inte bekräftas. | **BLOCKED** |
| 2F-06 | Klientens DPAPI-lagring, manuell/automatisk synk och avregistrering/återkallelse | Ej startat; ingen testkaraktär eller profil skapades i denna fas. | **BLOCKED** |
| 2F-07 | Stagingloggar och kontroll att produktion är opåverkad | Inga loggar eller produktionsdata lästes. Inga avsiktliga requests eller skrivningar till produktion gjordes, men oberoende före-/efterkontroll är inte möjlig utan verifierad åtkomst. | **BLOCKED för oberoende verifiering** |

**FAIL:** inga utförda produkttester fallerade; åtkomst- och isoleringsgrinden är **BLOCKED**, inte ett godkänt stagingresultat. Tidigare syntetiska OAuth-/DPAPI-tester och offline stagingprov från Fas 2E-C räknas inte som verklig Fas 2F-acceptans.

## Stopporsak och nästa steg

Den aktuella mappningen mellan HTTPS-port 10000, `wlt-oauth-staging.service`, dedikerad tjänstidentitet och exakt stagingdatabas kunde inte styrkas. Eftersom samma host också har en dokumenterad produktionsmottagare på en annan port är detta en obligatorisk säkerhetsgräns. Att prova OAuth eller registrering utan den kontrollen skulle strida mot stoppregeln. Inga SSH-kontroller kringgicks och inga produktions- eller stagingdata ändrades.

För nästa försök krävs separat godkänd, autentiserad **läsåtkomst med verifierad hostnyckel** till staginghosten, eller likvärdiga aktuella operatörsbevis för effektiv unit, HTTPS-route, databasväg/ägare och isolering från produktion. Därefter behövs en uttryckligt godkänd testidentitet och användarstyrd Discord-inloggning. Inga hemligheter ska lämnas i rapport eller kommandoargument. **Avsluta här och invänta ny instruktion.**
