# Phase 2 och 2A: korrigeringar av fem FAIL

**Datum:** 2026-10-31. **Branch:** `feature/v1.1.0`. **Aktuellt utfall efter fas 2A:** 1 av 5 korrigerad på källnivå (**E07**), 4 kvarvarande. De fem ursprungliga punkterna är D08, E01, E03, E07 och F05 i [NEXT-STEPS-ANALYSIS.md](NEXT-STEPS-ANALYSIS.md).

## Varför den första fas 2 stoppade

Uppdraget tillåter endast små korrigeringar och säger att arbetet ska **stanna** om ett problem kräver större ombyggnad. Det förbjuder dessutom arbete i Qt-byggmiljön, ny fryst EXE, installerare och ändring av serverkonfiguration i denna fas. Fyra av de fem FAIL kan därför inte redovisas som lösta utan att bryta en uttrycklig gräns:

| ID | Ursprungligt problem | Vad en verifierad korrigering kräver | Status i fas 2 |
| --- | --- | --- | --- |
| D08 | `tools/build_windows_installer.py::validate_candidate()` avvisar Qt-proveniens avsiktligt. | En separat, granskad Qt-proveniensadapter i installerbyggaren och senare positiv verifiering med en **aktuell native Qt-kandidat**. Ett enradigt tillägg av `'Qt'` skulle sänka säkerheten. | **Inte korrigerad.** Installerarkopplingen och dess acceptance har inte påbörjats. |
| E01 | Exakt 14-paketslås avvisar extra Pillow 11.3.0 i `.venv-qt-build`. | En ny eller återskapad hashverifierad Qt-byggmiljö utan extradistributionen. Att tillåta Pillow i byggaren/låset utan behov vore en sänkt säkerhetsspärr. | **Inte korrigerad.** Qt-byggmiljön har inte ändrats. |
| E03 | Den historiska EXE:ns proveniens matchar inte aktuella `windows/qt_client.py`, `tests/test_qt_client.py` eller två nya backupfiler i hashade källrötter. | Granskad källsnapshot, säker hantering av backupfiler och **ny fryst EXE med ny proveniens**. Den äldre kandidatens korrekta avvisning ska bevaras. | **Inte korrigerad.** Ingen källa eller proveniens har ändrats för att kringgå kontrollen. |
| E07 | Auditkravet nämner `--timezone`; `windows/qt_client.py::main()` stödde endast `--check-timezone`. | Ett litet alias och källtest; fryst verifiering kräver senare kandidat. | **Korrigerad på källnivå i fas 2A** efter separat godkännande. Befintligt kommando behölls. |
| F05 | Pilotens systemd-mall saknar `LoadCredential=` för de två namn som `receiver/oauth_receiver.py::systemd_credential()` kräver. | Ändring av versionsstyrd serverkonfigurationsmall och dokumentation; faktisk stagingverifiering senare. | **Inte korrigerad.** Uppdraget förbjuder ändring av serverkonfiguration; ingen mall eller server ändrades. |

D08 och E03 är **avsiktliga skydd som fungerar**; deras auditstatus kan inte tryggt ändras till PASS genom att ta bort kontrollerna. E01 är ett miljöfel, inte ett påvisat fel i de 14 deklarerade SHA-256-värdena. E07 kan vara ett kravglapp snarare än ett produktfel. F05 är ett fel i en versionsstyrd pilotmall; effektiv stagingkonfiguration är fortfarande okänd.

## Återställningspunkt

Före eventuell kodändring skapades `build/audit-phase2-restore-20261031/` i den ignorerade byggkatalogen. Den innehåller kopior av befintliga `windows/`, `tools/`, `tests/`, `installer/`, `deploy/pilot/` och `docs/audit/`, inklusive tidigare ändringar och oversionerade käll-/backupfiler, samt `git-status-before.txt`, `tracked-diff-before.patch` och `SHA256-manifest.json`. **207 filer** inventerades i manifestet. Befintlig `.venv-qt-build/` och den oversionerade designbilden lämnades orörda; de omfattas inte av denna källkodsåterställningspunkt. Ingen återställning utfördes.

Före fas 2A:s kodändring skapades dessutom en **separat** återställningspunkt: `build/audit-phase2a-e07-restore-20261031/`. Den innehåller originalen till `windows/qt_client.py`, `tests/test_qt_client.py` och detta dokument samt Git-status och SHA-256-manifest (**4 poster**). Den ligger i ignorerad `build/`, utan kopia av designbild eller byggvenv. Ingen återställning har behövts.

## Ursprunglig fas 2: kod, regressionstester och sidoeffekter

I den första, stoppade fas 2 ändrades ingen produktionskod, testkod, låsfil, installerfil eller serverkonfiguration. Endast detta auditdokument skapades; den ignorerade återställningspunkten skapades separat. Därför fanns då **inga regressionstester eller testresultat för en korrigering**. Fas 2A:s resultat står nedan.

| Mått | Resultat i denna fas | Föregående fulla audit som jämförelse |
| --- | ---: | ---: |
| Korrigerade FAIL | **0** | Ej tillämpligt |
| Kvarvarande FAIL | **5** | 5 |
| Godkända automatiska testfall | **0 körda** | 403 av 416 |
| Misslyckade automatiska testfall | **0 körda** | 0 av 416 |
| Överhoppade automatiska testfall | **0 körda** | 13 av 416 |
| Nya BLOCKED | **0 upptäckta** | 26 auditpunkter var redan BLOCKED |

Skrivskyddade kontroller i denna fas bekräftade den befintliga arbetskopians status och återställningspunkt. `git diff --check` gav exitkod 0 med Git-varning om framtida LF/CRLF-konvertering i `windows/requirements-qt-build.lock`. Det är **inte** ett genomfört regressionstest för en korrigering.

## Ursprunglig fas 2: Git-status och diff

`git status --short` visar fortsatt samma **10 tidigare modifierade spårade filer**: `tests/test_qt_client.py`, `tests/test_windows_installer.py`, `tools/build_qt_candidate.py`, `tools/build_windows_installer.py`, `windows/addon_manager.py`, `windows/profile_data.py`, `windows/qt_backend.py`, `windows/qt_client.py`, `windows/requirements-qt-build.lock` och `windows/uninstall_options.py`. Oversionerade poster omfattar `.venv-qt-build/`, designbilden, `docs/audit/`, fyra test-/proveniensfiler och två backupfiler. Inget av dessa befintliga objekt raderades eller flyttades.

`git diff --stat` för de **tidigare** spårade ändringarna: **10 filer, 444 tillagda och 50 borttagna rader**. Det nyskapade auditdokumentet är oversionerat och ingår därför inte i den statistiken. Återställningspunkten ligger i ignorerad `build/` och syns inte i Git-status.

## Fas 2A — isolerad E07-korrigering

**Ursprungligt problem:** Revisionens `--timezone` gav exitkod 2 eftersom `windows/qt_client.py::main()` bara accepterade `--check-timezone`. Den existerande tidszonkontrollen kontrollerar `Europe/Stockholm` som UTC+1 i januari och UTC+2 i juli och kör före normal Qt-start. E07:s källbeteende kunde rättas oberoende av E01, E03, D08 och F05; native/fryst acceptans är en separat senare grind.

**Ändrade filer och korrigering:**

- `windows/qt_client.py`: en villkorsrad accepterar nu både `['--check-timezone']` och `['--timezone']` i samma befintliga gren. Ingen ny tidszonlogik, profilhantering, nätverksfunktion eller proveniensregel tillkom.
- `tests/test_qt_client.py`: det befintliga `test_timezone_command_exits_before_gui_or_profile` kör nu båda argumenten som separata subtester. För båda kontrolleras exitkod 0 vid korrekt tidszon, exitkod 2 vid saknad tidszon och att `QApplication`/`QtBackend` aldrig startar.
- `docs/audit/PHASE-2-CORRECTIONS.md`: denna redovisning.

**Exakt testkörning efter ändringen:**

| Kommando/kontroll | Resultat |
| --- | --- |
| `.\.venv-qt-build\Scripts\python.exe -B -m unittest discover -s tests -p test_qt_client.py -v` | **23 godkända, 0 misslyckade, 0 överhoppade**; `LOCALAPPDATA` satt till `build/audit-phase2a-e07-tests/LocalAppData`. |
| `.\.venv-qt-build\Scripts\python.exe -B -m unittest discover -s tests -p test_qt_provenance.py -v` | **10 godkända, 0 misslyckade, 0 överhoppade**; samma isolerade `LOCALAPPDATA`. |
| Direkt källkörning `windows\qt_client.py --timezone` och `--check-timezone` med `PYTHONTZPATH` tom och separat syntetisk `LOCALAPPDATA` | **Båda exitkod 0; ingen `WoWForeverLevelTracker`-profil skapad.** Detta var inte en fryst EXE. |
| `git diff --check` | **Exitkod 0**; samma befintliga LF/CRLF-varning för låsfilen. |

**Sidoeffekter och kvarvarande risk:** Befintligt `--check-timezone` ger fortsatt samma resultat; okända argument och övrig Qt-start ändrades inte. Inga EXE:er, installerare, byggmiljöer, serverfiler, användarprofiler eller GuildOS-filer ändrades. Den frysta `--timezone`-varianten är **BLOCKED — MANUAL VERIFICATION REQUIRED** tills en ny aktuell kandidat finns efter separata E01/E03-steg. `tools/qt_provenance.py::COMMANDS` behåller sin befintliga femkommandogrind med `--check-timezone`; aliaset lägger inte till ett nytt obligatoriskt provenienskommando. Den gamla kandidaten kan inte användas som bevis för den nya källraden.

**Aktuellt resultat:** 1 av 5 audit-FAIL korrigerad på källnivå (E07), 4 kvarvarande (D08, E01, E03, F05). I fas 2A kördes **33 automatiska testfall: 33 godkända, 0 misslyckade, 0 överhoppade**, plus två lyckade direkta källkommandon. Den tidigare fullsvitens **403 PASS, 0 FAIL, 13 SKIP** är en historisk jämförelse, inte ett omkört fas 2A-resultat. Inga nya BLOCKED upptäcktes; den frysta aliasacceptansen förblir overifierad.

**Git efter fas 2A:** Samma 10 spårade filer är modifierade som före fasen, men endast två fick nya ändringar i fas 2A: `windows/qt_client.py` (1 rad ersatt) och `tests/test_qt_client.py` (befintligt test utökat). Jämfört med Git HEAD visar `git diff --stat` **10 filer, 446 tillagda och 50 borttagna rader**; det inkluderar äldre ocommittade ändringar och exkluderar oversionerad `docs/audit/`. Återställningspunkt och testprofil ligger i ignorerad `build/`. Designbilden är orörd.

## Rekommenderat nästa steg

Stanna efter E07 enligt uppdraget. Separata framtida instruktioner krävs för (1) ren Qt-byggmiljö och ny kandidat för E01/E03, (2) säker Qt-installerintegration D08 och (3) om **versionsstyrda** pilotens systemd-mall får ändras för F05 utan att röra en körande server. Full testsvit och native acceptans får redovisas först när de faktiskt körts. Ingen EXE, installerare eller stagingacceptans har påbörjats här.
