# Fas 2F-B — säker läsåtkomst till staging

**Datum:** 2026-10-31
**Samlad status efter godkänd fortsättning: BLOCKED — MANUAL VERIFICATION REQUIRED.** Användaren har oberoende verifierat serverns publika ED25519-nyckel via Ubuntu-serverns lokala konsol. SSH-anslutningen med befintlig alias autentiserades och stagingtjänsten kunde läsas delvis. Direkt åtkomst till databasens sökväg nekades med `Permission denied`; enligt stoppregeln avbröts inventeringen innan databasisolering eller produktion kunde verifieras. Inga hostnycklar accepterades, inga SSH-skydd sänktes och inga tjänster eller databaser ändrades.

## Utgångspunkt och klientdiagnostik

Fas 2F-rapporten lästes. Branch `feature/v1.1.0`, HEAD `0a14c57807db7f05189e833becd7b2ffcf80ca3a`; arbetskopians tidigare ändringar bevarades. Den lokala Qt-kandidatens SHA-256 matchade fortsatt `50fb0a0e5daf6524ec013cf4377da7d9e1aaa515a4a2d99fd3a20f29e55e742c`. Inga produktionskodändringar, nya behörigheter eller systemkonfigurationsändringar utfördes i denna fas.

Den vanliga Windows-användarens `.ssh` innehåller en befintlig konfiguration, `known_hosts` och en särskild nyckel för aliasen `wow-codex`. Endast filnamn/metadata och klientens effektiva konfiguration inspekterades manuellt; **privat nyckelmaterial lästes inte ut eller loggades**. SSH-klienten använde senare den befintliga nyckeln för autentisering. `ssh -G wow-codex` ger effektivt användaren `codex-dev`, `IdentitiesOnly yes`, mål-IP `100.126.144.118` och den befintliga `codex_dev`-nyckeln. IP-adressen motsvarar den dokumenterade `nololinux-server`-peeren i Tailscale. Konfigurationsfilen har två `Host wow-codex`-block; den effektiva inställningen, inte det andra blockets text, är grunden för denna bedömning.

Fas 2F:s misslyckade kommando angav i stället `noa@nololinux-server.tailccff07.ts.net`. `ssh -G` för det målet valde **användaren `noa`** utan den särskilda aliasnyckeln. Ett läsande `ssh -vvv`-försök med `BatchMode=yes`, `StrictHostKeyChecking=yes` och fjärrkommandot `true` visade att klienten försökte standardnyckelfiler, **inte erbjöd någon publik nyckel**, fick serverns `publickey,password`-lista och avslutade med `Permission denied`; BatchMode tillät ingen lösenordsprompt. **Exakt klientorsak till det tidigare felet:** fel SSH-användare/konfigurationsväg valdes, så den avsedda aliasidentiteten och nyckeln användes aldrig. Den filtrerade, lokala SSH-debugloggen har SHA-256 `9bf710ea9192b8663d80361418ed137787d08eb687b5e1f8a931718568d66bb7` och ligger under ignorerad `build/`. Senare i denna fas autentiserades aliasen efter oberoende hostverifiering; se nedan.

## Hostnyckel och tillitsgräns

| Källa | ED25519 SHA-256-fingerprint | Bedömning |
| --- | --- | --- |
| Befintlig lokal `known_hosts`-post för både FQDN och Tailnet-IP | `SHA256:Gl2nfwOPqKDUsSrIR85WKnKCAsp1tR0J6H+hN3mQDw4` | Lokal historisk pin, senast ändrad 2026-10-28; **ursprunglig verifiering ej dokumenterad**. |
| Nytt `ssh -vvv` med strikt hostnyckelkontroll | `SHA256:Gl2nfwOPqKDUsSrIR85WKnKCAsp1tR0J6H+hN3mQDw4` | Presenterades av servern och matchade den lokala pinnen; ingen okänd nyckel accepterades. |
| Oberoende betrodd kanal | `SHA256:Gl2nfwOPqKDUsSrIR85WKnKCAsp1tR0J6H+hN3mQDw4` | Användaren bekräftade fingerprintet från Ubuntu-serverns **lokala publika ED25519-nyckel** efter den första rapporten. Matchar exakt både lokal pin och ny SSH-anslutning. |

Tailscale-peerens `PublicKey` är en **node key**, inte en SSH-hostnyckel. Det tidigare `tailscale ssh`-försöket avbröts eftersom Tailscale inte hade en annonserad ED25519-SSH-hostnyckel för peeren. Ett `ssh-keyscan`-försök gav ingen nyckel inom tidsgränsen; även en lyckad keyscan hade varit en **obetrodd nätverksobservation**. `known_hosts` ändrades inte; filens tidsstämpel var fortsatt 2026-10-28 21:06:36. Den senare, oberoende kontrollen via serverns lokala publika nyckel uppfyller hostidentitetsgrinden.

## Åtkomst och staginginventering

Efter användarens oberoende fingeravtrycksbekräftelse anslöts **endast** med den befintliga aliasen `wow-codex`, `BatchMode=yes`, `StrictHostKeyChecking=yes` och `UpdateHostKeys=no`. SSH-loggen visade att serverns presenterade fingerprint var `SHA256:Gl2nfwOPqKDUsSrIR85WKnKCAsp1tR0J6H+hN3mQDw4`, att den befintliga `codex_dev`-nyckeln erbjöds och att autentisering med publik nyckel lyckades. Fjärrkommandot `id -un` svarade `codex-dev`. Ingen hostnyckel lades till eller uppdaterades.

`systemctl show wlt-oauth-staging.service` gav `LoadState=loaded`, `ActiveState=active`, `SubState=running`, `User=Group=wlt-oauth-staging`, `WorkingDirectory=/opt/wlt-oauth-staging` och `StateDirectory=wlt-oauth-staging`. Effektiv `ExecStart` angav `/opt/wlt-oauth-staging/.venv/bin/python -B -m receiver.oauth_receiver --db /var/lib/wlt-oauth-staging/staging.db --port 18869`. `EnvironmentFiles` pekade på `/etc/wlt-oauth-staging/receiver.env`. `DropInPaths` var tomt. `LoadCredential` visades som `[unprintable]`; dess **referenser kunde inte bekräftas** från detta fält och inga credentialfiler öppnades.

Ett försök att läsa databasens filmetadata med `stat` gav `Permission denied` för `/var/lib/wlt-oauth-staging/staging.db`. Kommandots citering blev dessutom fel på fjärrsidan, så dess övriga utdata används **inte** som ägar-/rättighetsbevis. Ett separat `realpath --canonicalize-existing /var/lib/wlt-oauth-staging/staging.db` gav också `Permission denied`. En filtrerad läsning av unitfilens credential-referensrader kördes inte korrekt på grund av fjärrskalets citering; inga sådana rader redovisas som verifierade. Behörighetsbristen kan ligga i katalogtraversering eller i filen; den exakta ACL-gränsen fastställdes inte. Efter det oberoende `realpath`-avslaget stoppades alla vidare fjärrkontroller enligt uppdragets stoppregel. `sudo` prövades inte.

| ID | Kontroll | Resultat |
| --- | --- | --- |
| 2FB-01 | Befintlig SSH-konfiguration, autentiseringsmetoder och tidigare fel | **PASS för diagnos:** fel användare/nyckelväg i Fas 2F identifierad; ingen ny behörighet skapad. |
| 2FB-02 | Serverns presenterade fingerprint mot lokal `known_hosts` | **PASS för lokal kontinuitet:** samma ED25519-fingerprint; ingen nyckel accepterad. |
| 2FB-03 | Oberoende, betrodd verifiering av hostnyckel | **PASS:** användaren bekräftade samma fingerprint från serverns lokala publika ED25519-nyckel. |
| 2FB-04 | Autentisering med befintlig `codex-dev`-identitet | **PASS:** aliasen autentiserades utan lösenord eller ändrade inställningar; `id -un` gav `codex-dev`. |
| 2FB-05 | Stagingtjänstens effektiva status, identitet och startargument | **PASS, begränsat:** systemd anger aktiv tjänst, dedikerad `wlt-oauth-staging`-användare, port 18869 och deklarerad stagingdatabasväg. |
| 2FB-06 | Credential-referenser och databasens faktiska filmetadata | **BLOCKED:** `LoadCredential=[unprintable]`; databasvägen gav `Permission denied` vid både `stat` och `realpath`. Ingen hemlighet lästes. |
| 2FB-07 | Separation från produktion | **BLOCKED:** deklarerade stagingvärden skiljer sig från dokumenterad produktion, men faktisk databas/route och produktionsunit jämfördes inte efter behörighetsstoppet. |
| 2FB-08 | OAuth, registrering, tokenhantering eller databasskrivning | **BLOCKED/inte utfört:** uttryckligen utanför denna fas. |

**FAIL för begärd direkt databasläsbehörighet:** `codex-dev` kan inte ens bekräfta den kanoniska databasvägen. Det tidigare försöket som `noa` nekades autentisering på grund av fel klientidentitet; aliasen lyckades senare. Inga säkerhetskontroller kringgicks. **Stagingisoleringen är ännu inte verifierad.**

## Säker väg vidare

Oberoende hostidentitet och SSH-autentisering är nu klara. För att slutföra inventeringen behövs **befintlig, uttryckligt godkänd läsåtkomst** till stagingdatabasens sökväg och effektiva credential-referenser, eller aktuella operatörsbevis från en redan behörig identitet. Inga nya ACL:er, sudo-undantag eller tjänstbehörigheter skapades eller föreslås som ett automatiskt steg. En ny behörighetsändring kräver separat beslut. Fortsätt inte med OAuth förrän faktisk stagingdatabas och produktionsseparation kan verifieras.

**Beslut: BLOCKED vid databasens läsbehörighet.** Ingen OAuth, installerare, serverändring, GuildOS-ändring eller publicering gjordes. Invänta ny instruktion innan ytterligare fjärrkontroll.
