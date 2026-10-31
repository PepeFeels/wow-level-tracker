# Fas 2E-B — diagnos av frysta Qt-fönstertester

**Datum:** 2026-10-31
**Diagnos: PASS.** De två tidigare felande fönstertesterna och därefter hela femtestersgrinden passerade mot **exakt samma EXE** i interaktiv Windows-session med normal Qt-plattform. **Kandidatens formella byggproveniens: BLOCKED**, eftersom Fas 2E-byggaren stoppade innan den skrev proveniens. Ingen EXE eller installerare byggdes om; ingen stagingverifiering utfördes.

## Miljö och kandidatidentitet

Fas 2E-rapporten och `tests/test_frozen_qt_commands.py` lästes. Före testning kontrollerades:

| Kontroll | Resultat |
| --- | --- |
| Effektivt Windows-konto | `DESKTOP-UVMCJKC\noa` |
| Session | **3**, `Console`; en `explorer.exe` i samma session |
| Profil | `USERPROFILE=C:\Users\noa` |
| `QT_QPA_PLATFORM` | **inte satt** i den interaktiva testprocessen; sattes uttryckligen till tomt för båda omkörningarna |
| Befintliga trackerprocesser före test | Inga `PepeLevelTrackerQt` eller `WoWForeverLevelTracker` hittades; inga främmande processer avslutades |
| EXE | `build/qt-candidates/qt-dev-20261031-181558-phase2e/dist/PepeLevelTrackerQt.exe`, **61 802 580 byte** |
| SHA-256 före och efter tester | `fd3835c12cd89957e97ce87570fa089024a4519b729d7027c56bf91df3f52050` — matchar Fas 2E |

Testerna kördes med den befintliga rena `build/audit-phase2b/venv/Scripts/python.exe` i vanlig Windows-profil. `WLT_TEST_QT_EXE` pekade på den hashverifierade kandidaten. Testklassen skapade en separat temporär `LOCALAPPDATA` för varje fall. Den vanliga användarens produktprofil användes inte. Inga systeminställningar ändrades.

## Riktade tester och full grind

| ID | Test | Faktiskt resultat | Status |
| --- | --- | --- | --- |
| 2EB-01 | `test_onboard_opens_without_profile_write` | Win32-testet hittade ett synligt native fönster med förväntad produktitel; ingen produkt-/stagingprofil skapades i testkatalogen. | **PASS** |
| 2EB-02 | `test_uninstall_cancel` | Win32-testet hittade den riktiga avinstallationsdialogen, skickade `WM_CLOSE`, fick exitkod **1** och fann ingen produkt-/stagingprofil i testkatalogen. Ingen avinstallation godkändes. | **PASS** |
| 2EB-03 | Hela `FrozenQtCommands` mot samma EXE | **5 körda, 5 PASS, 0 FAIL, 0 ERROR, 0 SKIP**: `--version`, `--check-ui`, `--check-timezone`, `--onboard`, `--uninstall-options`. | **PASS** |
| 2EB-04 | Formell proveniens enligt byggaren | `work/provenance.json` och `dist/SHA256SUMS.txt` saknas fortfarande; den ursprungliga `work/frozen-acceptance.log` innehåller 2 FAIL. | **BLOCKED** |
| 2EB-05 | Staging med produktionsmottagare, installerare eller release | Utanför denna fas och inte utfört. | **BLOCKED — MANUAL VERIFICATION REQUIRED** |

De två riktade fallen dokumenterades separat i `build/audit-phase2eb-targeted.log` (SHA-256 `3d194dd32dd99da60777e2d2ec754fbd7744609ca182c6df950f7049b69d5003`). Hela grinden dokumenterades i `build/audit-phase2eb-full-frozen.log` (SHA-256 `0c8245db9147a6a5096408df5294983e59f0c749ebf962d0c21cadabce0d9e53`). Båda loggarna är nya diagnostikartefakter; **ingen** av dem skrevs över i Fas 2E-kandidatens `work/`.

## Grundorsak och proveniensgräns

Fas 2E:s startprocess hade `QT_QPA_PLATFORM=offscreen`. De två fallen i `tests/test_frozen_qt_commands.py:43–99` letar efter **synliga native Win32-fönster** med `EnumWindows`, `IsWindowVisible` och EXE:ns processväg. Ett Qt-fönster på offscreen-plattformen uppfyller inte det native synlighetsvillkoret. Fas 2E:s `--check-ui` och skärmbildstest kunde ändå passera, eftersom de inte är bevis för ett synligt Win32-fönster. A/B-jämförelsen höll EXE, testkod, användare och session konstanta medan `QT_QPA_PLATFORM` togs bort; båda felen försvann. **Bedömning: offscreen-miljön orsakade de två fönstertestfelen.** Inget produktionskodfel har påvisats av just dessa två tester.

`tools/build_qt_candidate.py` skriver proveniens **först efter** den egna frysta femtestersgrinden, kontroll av oförändrade källhashar och EXE-hashning. `tools/qt_provenance.py::validate_candidate()` kräver bland annat en riktig `provenance.json` med Qt-typ, produktversion, EXE-hash, låsta distributioner, källhashar, **0 misslyckade/överhoppade** tester och matchande hashade testloggar. Den befintliga kandidatens ursprungliga logg uppfyller inte detta krav. Att skriva eller ersätta proveniens manuellt utifrån den fristående omkörningen skulle kringgå byggarens grind och gjordes **inte**. Kandidaten är fortsatt **inte formellt accepterad** för installerare eller release.

## Beslut och nästa steg

- **PASS:** miljödiagnos, hashkontroll, riktade fönstertester (2/2) och full fryst kommandogrind (5/5) för samma EXE.
- **FAIL:** inga i Fas 2E-B:s omkörningar. Fas 2E:s historiska två FAIL finns kvar i originalkandidatens logg och har inte skrivits om.
- **BLOCKED:** formell byggproveniens, stagingavslag i fryst klient, installeraracceptans och release.

Efter separat godkännande kan en **ny** kandidat byggas med den oförändrade låsta Qt-miljön i ett interaktivt Windows-skrivbord **utan** `QT_QPA_PLATFORM=offscreen`. Byggarens egna tester måste då passera och skapa proveniens innan stagingtestning övervägs. Ingen ny EXE, installerare, stagingkontakt, serverändring, GuildOS-ändring eller publicering gjordes i denna diagnosfas. Invänta godkännande.
