# Klientleverans steg 1–4: verifiering och kvarvarande Windows-grind

## Status

Koden är implementerad på Linux. Detta är inte en verifierad Windows-release.
Den befintliga EXE:n i `build/windows-beta` är orörd och får inte användas som
bevis för ändringarna. En ny Windows-EXE, dess SHA-256, riktiga DPAPI-/GUI-resultat,
Windows-inloggning och PROD-synk återstår. Ingen Windows-värd är ansluten till
sessionen. PROD-databasen är inte läsbar för utvecklingsanvändaren och `sudo -n`
nekades av värdens policy. Ingen PROD-kod eller tjänst har ändrats.

Utgångspunkt: branch `product/wlt-loadcredential-beta-20261024-1`, HEAD `a4188df`.
Arbetskatalogen innehöll redan ändringar i receiver, klient, test och byggverktyg,
samt nya GUI-filer och `.before-autosync-fix`-kopior. De har bevarats. Ursprunglig
tracked diff finns i `build/client-step1-4-evidence/pre-existing.patch`.

## Faktiskt verifierat på Linux

Slutlig full regression: **284 körda, 268 godkända, 0 failures, 0 errors,
16 hoppade**. Samtliga hopp kräver Windows, native DPAPI/Tk/mutex eller en fryst
Windows-EXE. Projektets befintliga verifierade Lua 5.1.5 användes och Lua-flödet
kördes. Pillow 11.3.0 var redan installerat i `.venv`; inga paket installerades
på Linux. Python här är 3.14.4, inte Windows-byggens 3.12.10.
`compileall` för windows/receiver/tools/tests och `git diff --check` passerade.
Resultat och hopporsaker finns i
`build/client-step1-4-evidence/release-candidate/results.json`; full logg ligger
bredvid. Äldre misslyckade sandboxförsök ligger separat och räknas inte som godkända.

Ändrade/nya filer i detta arbete:

- `windows/receiver_settings.py`: transaktionellt, beständigt äldre profilval per receiver.
- `windows/gui_client.py`: initiering via select, profilval, autosynkåterhämtning,
  autostartreglage och enkelinstans vid GUI-start.
- `windows/gui_preferences.py`: beständigt autosynkval, bevarad filsökväg.
- `windows/browser_client.py`: deduplicering av framgångsrika synkposter i minnet.
- `windows/windows_startup.py`: per-user HKCU Run och Windows kernel-mutex.
- `tests/test_receiver_settings.py`, `test_gui_client.py`, `test_gui_preferences.py`,
  `test_sync_recovery.py`, `test_windows_startup.py`, `test_prod_verification.py`:
  regressioner för profil, omstart, filfel, nätåterhämtning, samtidighet och läsbevis.
- `tools/build_windows_beta.py`: fler obligatoriska native acceptanstester.
- `tools/preview_windows_gui.py`: nya reglage isolerade från verkliga profiler och register.
- `tools/inspect_windows_profile.py`, `run_client_regression.py`,
  `verify_windows_candidate.ps1`, `verify_prod_character.py`: reproducerbar diagnostik,
  tester, färsk build och läsande PROD-verifiering.
- Detta dokument och hänvisning i `docs/WINDOWS-BETA-VALIDATION.md`.

De redan ändrade receiverfilerna och autentiseringstesterna har inte ändrats av
detta arbete. De ingår i regressionen och i den sparade ursprungliga diffen.

## Profilfelet och korrigeringen

Tidigare gjorde uppstarten `current()` följt av `client()`. När inställningar
saknades returnerade `current()` standardreceivern utan att skriva
`receiver_settings.dpapi`; bara ett uttryckligt receiverbyte skrev inställningen.
`profile()` använde bara en receiverbunden rotprofil eller
`receivers/<sha256(receiver)>`. En äldre profil på annan plats hittades inte.
GUI:s Enrolled visar nycklarna i just den valda profilen, vilket förklarar varför
en giltig serverregistrering inte räcker för att visa Yes.

Uppstarten använder nu `select(current())`, validerar båda valven och sparar
receiverinställningen vid behov. **Use existing credential folder** väljer en
äldre katalog på dess ursprungliga plats, kräver rätt `_endpoint`, avvisar tomma
profiler och motstridiga konton och sparar sökvägen per receiver i DPAPI-inställningen.
Valet överlever omstart och receiverbyte. Credentials kopieras eller skrivs inte
av profilvalet. Om en tidigare vald profil försvinner stoppas laddningen i stället
för att tyst skapa nya credentials.

Den faktiska Build 2-sökvägen och dagens Windows-profilinnehåll kunde inte
verifieras på Linux. Första valet av en äldre katalog utanför standardsökvägarna
måste göras manuellt. Vi söker inte godtyckligt igenom användarens dator och
väljer inte automatiskt mellan flera konton. Inga miljövariabler för LOCALAPPDATA
ändras av byggskriptet. Isolerade tester använder temporära profiler; dessa
bevisar inte vilken miljö den tidigare Windows-processen faktiskt hade.

## Synk och autostart

Autosynk är uttryckligt valbar och sparas tillsammans med den valda Lua-sökvägen.
Var femte sekund valideras en komplett läst snapshot. Ändringar upptäcks via
innehållshash, även om filens mtime är oförändrad. Samma validerade text skickas
till arbetstråden; GUI:s busy-spärr tillåter en operation åt gången.
Första giltiga snapshoten synkas även efter omstart. Ofullständiga filer skickas
inte och kan återhämta sig när WoW har skrivit färdigt.

Karaktärstoken räcker för synk; Discord-sessionen används inte och raderas inte.
En slutförd synk utlöser inte en separat Discord-beroende privacy-läsning.
Lyckade karaktärsposter cachelagras i minnet med innehålls-/credentialfingeravtryck
så att delvis misslyckade försök inte skickar samma lyckade uppdateringar igen.
Cache återställs vid klientstart; en identisk snapshot kan därför sändas en gång
efter omstart. Ingen credential skrivs av synkningen.

Högst tre automatiska försök görs per ändrat filinnehåll, med tidigast 10 respektive
30 sekunder mellan försöken, avrundat av femsekunderspollningen. Därefter krävs
nytt filinnehåll eller manuell **Sync enrolled**. HTTP-fel visas som antal fel och
råd att kontrollera receiver/anslutning. Inställnings-/filfel visas separat.
Lägre nivå avvisas av befintlig servertransaktion med `level_regression`;
regressionen testar även samtidiga uppdateringar. Den installerade receiverkoden
under `/opt/wlt-level-tracker` innehåller också den spärren; aktiv tjänsts kod och
riktigt PROD-resultat har inte verifierats via databasen.

Autostart använder en enda HKCU Run-post `WoWForeverLevelTracker`, utan admin,
lösenord eller token. Upprepad aktivering ersätter samma post; avaktivering tar
bort den. EXE måste finnas under
`%LOCALAPPDATA%\Programs\WoWForeverLevelTracker` och matcha sin `SHA256SUMS.txt`.
Build-katalogens EXE accepteras inte för autostart. En flyttad installation
identifieras som inaktiv; aktivering från den nya installerade EXE:n ersätter den
gamla posten. En föråldrad post tas bort med avaktivering. En lokal Windows-mutex
skyddar mot flera GUI-processer i samma Windows-inloggningssession. Den skyddar
inte en separat CLI-process eller samma användare i flera RDP-sessioner.

Autostart sker **vid Windows-inloggning**, inte före inloggning. Native registry-
aktivering och riktig ut-/inloggning återstår; Linux-testet använder syntetiskt
register. Native mutextester finns för samma process och separata processer.

## Reproducerbar Windows-körning

Överför först de uppdaterade källfilerna till
`%USERPROFILE%\wow-level-tracker-beta-build-4`. Använd inte en gammal checkout
utan dessa ändringar. Stäng alla tracker-GUI:n före native enkelinstanstester.
Kör i PowerShell som den vanliga Windows-användaren:

```powershell
Set-Location "$env:USERPROFILE\wow-level-tracker-beta-build-4"
git status --short
git branch --show-current
Test-Path "$env:USERPROFILE\wlt-build-venv-312\Scripts\python.exe"
& "$env:USERPROFILE\wlt-build-venv-312\Scripts\python.exe" tools\inspect_windows_profile.py
& .\tools\verify_windows_candidate.ps1 -Source $PWD.Path -Python "$env:USERPROFILE\wlt-build-venv-312\Scripts\python.exe" -ExpectedPython '3.12.10'
if (-not $?) { throw 'Verifiering misslyckades; installera inte kandidaten' }
```

Skriptet skapar en unik `wlt-verified-candidate-<tid>-<id>` i USERPROFILE och
kopierar källkod utan tidigare builds, credentials eller venv. En separat testvenv
installerar endast deklarerade `requirements-panel.txt` (Pillow 11.3.0).
Den låsta byggvenven ändras inte. Internet/offline paketkälla krävs för Pillow;
scriptet stoppar vid installationsfel. PowerShell-skriptet kunde inte köras på
Linux eftersom PowerShell saknas här.

Full regression får en detaljerad `regression-evidence/results.json` inklusive
hopporsaker. Utan en verifierad Windows-Lua-runtime hoppas Lua-testerna över;
ange i så fall `-Lua 'C:\verifierad\lua.exe'`. Hoppade tester räknas aldrig som
godkända. Fullsvitens frysta EXE-test hoppas över före build och körs sedan av
byggaren. Byggaren kräver noll hopp och noll fel i sin relevanta native källsvit,
inklusive GUI-layout, preview, DPAPI, profil, synk och enkelinstans. Sedan krävs
EXE:s `--check-runtime`, `--check-ui` och frysta syntetiska acceptanstest.
Testrotation/revokering i den frysta sviten sker endast i en temporär lokal
testreceiver med syntetiska token, aldrig på PROD.

Granska:

- `regression-evidence/regression.log` och `results.json`.
- `build/windows-beta-work/native-source-tests.log`, `pyinstaller.log`,
  `frozen-acceptance.log` och `provenance.json`.
- `build/windows-beta/SHA256SUMS.txt` och faktisk `Get-FileHash`.

Inga tidigare EXE-, logg- eller proveniensfiler skrivs över. Installation sker
manuellt först när allt ovan är godkänt. Kopiera den av skriptet utskrivna
kandidatens rotkatalog till variabeln genom prompten nedan:

```powershell
$candidate = Read-Host 'Full sökväg till den godkända wlt-verified-candidate-katalogen'
$exe = Join-Path $candidate 'build\windows-beta\WoWForeverLevelTracker.exe'
$proof = Join-Path $candidate 'build\windows-beta-work\provenance.json'
$p = Get-Content -LiteralPath $proof -Raw | ConvertFrom-Json
$sha = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
if ($sha -ne $p.exe_sha256 -or $p.source_tests.failures -ne 0 -or $p.source_tests.errors -ne 0 -or $p.source_tests.skipped -ne 0 -or $p.frozen_tests.failures -ne 0 -or $p.frozen_tests.errors -ne 0 -or $p.frozen_tests.skipped -ne 0) { throw 'Byggbevis underkänt' }
$installed = Join-Path $env:LOCALAPPDATA ('Programs\WoWForeverLevelTracker\' + $sha.Substring(0,12))
if (Test-Path -LiteralPath $installed) { throw 'Installationskatalogen finns redan; bevara den' }
New-Item -ItemType Directory -Path $installed | Out-Null
Copy-Item -LiteralPath $exe -Destination $installed
Copy-Item -LiteralPath (Join-Path $candidate 'build\windows-beta\SHA256SUMS.txt') -Destination $installed
Copy-Item -LiteralPath $proof -Destination $installed
& (Join-Path $installed 'WoWForeverLevelTracker.exe')
```

## Sluttest A–G mot PROD, manuellt

Serveradministratören skapar en ny baseline före testet, från uppdaterat repo:

```bash
cd /home/codex-dev/wow-level-tracker
sudo python3 tools/verify_prod_character.py --before /tmp/wlt-druid-before-step1-4.json
```

Detta använder SQLite `mode=ro`, gör en konsekvent lässnapshot och sparar bara
identitetsmetadata, nivå, antal aktiva token och fingeravtryck. Baseline vägrar
skriva över en befintlig fil. Kontrollera att ägarna är `200284991521947649`,
`unregistered_at` är null och aktiva token finns. Scriptet normaliserar bara
Druids `level`, `class_name` och `updated_at` i tabellfingeravtrycket; alla övriga
tabelländringar flaggas. Samtidig legitim trafik kan därför behöva granskas.

A. Starta installerad ny EXE. Receiver ska vara
`https://nololinux-server.tailccff07.ts.net:8443`.

B. Välj rätt GuildLevelTracker.lua. Om Druid saknas som Enrolled: Yes, använd
**Use existing credential folder** och välj Build 2-katalogen med befintlig token.
Receiverbindning och kontosamstämmighet måste godkännas. Återregistrera, rotera
eller återkalla inte. Diagnostik för en känd äldre katalog kan göras läsande med
`tools\inspect_windows_profile.py --legacy 'C:\exakt\äldre-profil'` under samma
Windows-konto. Scriptet visar inga tokenvärden och väljer inte profilen.

C. Använd en separat kopia av den riktiga Lua-filen och aktivera autosynk.
Testa en avsiktlig nivåändring som motsvarar en verkligt uppnådd nivå och inte
understiger PROD-nivån. Hitta inte på en högre nivå: servern tillåter inte senare
sänkning. Om Druid redan är 60 eller ingen legitim högre snapshot finns måste
nivåhöjningstestet vänta; syntetiska tester täcker detta under tiden. Enbart
formatändring skickar inte om redan kvitterade identiska karaktärsposter.
Notera nivån och invänta automatisk Sync complete utan att klicka Sync.

D. Serveradministratören kör:

```bash
sudo python3 tools/verify_prod_character.py --compare /tmp/wlt-druid-before-step1-4.json
```

Kontrollera explicit att utskriven ny nivå är testets förväntade nivå. Ett lyckat
compare säger att övriga tabellfält och tokenstatus är oförändrade, men kräver
inte i sig att nivån steg. Baseline/compare har endast testats syntetiskt här.

E. Stäng och starta samma installerade EXE. Kontrollera receiver, Enrolled: Yes,
vald fil och autosynkval. Första snapshoten kan sändas en gång igen. Upprepa D.
Återställ bara den lokala testkopian/sökvägen efter testet; försök inte sänka
PROD-nivån för att återställa testdata.

F. Aktivera **Start at Windows sign-in** från den installerade EXE:n. Kontrollera:

```powershell
(Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run').WoWForeverLevelTracker
```

Posten ska ange exakt den nya installerade EXE:n och inga credentials. Klicka
aktivering igen: endast en post. Stäng klienten, logga ut och logga in i Windows.
Verifiera en GUI-process och rätt receiver/profil/autosynk. Vid riktigt omstartstest:
spara arbete, starta om Windows manuellt, logga in med samma konto och gör samma
kontroll. Kör den installerade EXE:n en gång till: ingen andra GUI-process ska
starta. Avaktivera och kontrollera att posten försvinner; återaktivera om önskat.
GUI:n måste köras manuellt för dessa interaktiva tester.

G. Upprepa D efter klientomstart och Windows-inloggning. Bekräfta att ingen ny
registrering eller tokenrotation behövdes, att tidigare token fungerar och att
fingeravtrycken inte ändrats. Dokumentera faktisk tid, EXE-SHA och resultat för
varje manuellt steg. Definition of done är inte uppfylld förrän detta och de
riktiga Windows-resultaten finns.
