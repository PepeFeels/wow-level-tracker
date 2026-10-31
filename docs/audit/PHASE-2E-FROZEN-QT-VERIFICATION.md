# Fas 2E — fryst Qt-verifiering

**Datum:** 2026-10-31
**Status: FAIL / NOT READY.** En ny, separat Qt-EXE byggdes från Fas 2D:s korrigerade källkod. Källgrinden passerade, men två obligatoriska frysta fönstertester misslyckades. Byggaren stoppade därför **före** proveniens och `SHA256SUMS.txt`. Enligt uppdragets stoppregel utfördes inget separat stagingtest, ingen ny testomgång och ingen installerarbyggning. Kandidaten är en **icke accepterad utvecklingsartefakt** och får inte användas för installerare, stagingacceptans eller release.

## Git, kod och återställningspunkt

Branch `feature/v1.1.0`, HEAD `0a14c57807db7f05189e833becd7b2ffcf80ca3a`. Arbetskopian var redan ändrad före Fas 2E. Dess tio tidigare modifierade spårade filer, oversionerade Qt-filer och den oversionerade designbilden lämnades orörda. `git diff --check` passerade före arbetet; Git gav endast tidigare LF/CRLF-varning för Qt-låsfilen.

Fas 2C:s och 2D:s återställningsmanifest kontrollerades. En ny separat återställningspunkt skapades **före bygget** i `build/audit-phase2e-restore-20261031-181511/`: 232 kopierade filer med SHA-256-manifest, Git-status, binär diff och commit. Inga tidigare återställningspunkter skrevs över.

Fas 2D:s `windows/qt_client.py` med `reject_staging()` och tidig `QtBackend._staging_origin()`-validering hade SHA-256 `1f279c2acdb55dec51913d284209fef0f9572e632212bff2f1bd185141aa2a92`. Tillhörande `tests/test_qt_client.py` hade `a84ff9ee6b9f125de8f9f1d833e0d6908adec19caa69adcb0f0ccce0fb1ca1c4`. Byggaren pekar på `windows/qt_client.py`; källhashar beräknades före testerna och byggaren kontrollerade att källorna inte ändrades under källgrinden. Eftersom proveniens aldrig skrevs är detta **inte** en godkänd slutlig EXE-källbindning.

## Byggmiljö och byggkommando

Endast den rena Fas 2B-miljön `build/audit-phase2b/venv/Scripts/python.exe` användes. Förkontrollen i vanlig Windows-profil gav CPython **3.12.10**, PyInstaller **6.22.3**, PySide6 **6.12.0**, **14/14** låsta distributioner och **14/14** lokala hjul med SHA-256 som matchade `windows/requirements-qt-build.lock` och `tools/qt_provenance.py::APPROVED_WHEELS`. `pip check` och `build_qt_candidate.validate_inputs('3.12.10')` passerade. Käll-/resursinventeringen omfattade 129 filer. `LOCALAPPDATA` sattes till en isolerad katalog under `build/audit-phase2e-localappdata`; `PYTHONPATH` rensades och `PYTHONNOUSERSITE=1` sattes.

Faktiskt byggkommando:

```powershell
& build/audit-phase2b/venv/Scripts/python.exe -B tools/build_qt_candidate.py --expected-python 3.12.10 --tag qt-dev-20261031-181558-phase2e
```

**Viktig miljöavvikelse:** Startprocessen satte `QT_QPA_PLATFORM=offscreen`. Byggarens frysta acceptanstester är avsedda att hitta synliga **native Win32-fönster** via `EnumWindows`, `IsWindowVisible` och EXE-processens sökväg (`tests/test_frozen_qt_commands.py:43–99`). Offscreen-plattformen kan därför göra dem osynliga för testet trots att `--check-ui` och skärmbildstagning fungerar. Detta är den starkaste förklaringen till de två fönsterfelen, men har **inte** bekräftats genom omkörning på grund av stoppregeln. Det är inte tillåtet att tolka felen som PASS.

## Kandidat, hash och proveniens

EXE:n ligger kvar i `build/qt-candidates/qt-dev-20261031-181558-phase2e/dist/PepeLevelTrackerQt.exe` och är **61 802 580 byte**. PyInstaller-loggen slutar med `Build complete`; byggarens fortsatta testgrind misslyckades. Följande SHA-256 beräknades läsande efter stoppet:

| Artefakt | SHA-256 |
| --- | --- |
| `dist/PepeLevelTrackerQt.exe` | `fd3835c12cd89957e97ce87570fa089024a4519b729d7027c56bf91df3f52050` |
| `work/native-source-tests.log` | `5d90baecc3e1bb0d4e0caf13a223ee343c4531a084398c02d8033e0095b21c5a` |
| `work/frozen-acceptance.log` | `c3d6486f6d592ebae23e55b98298390a9dc2600bb173ea98db042ed40306154b` |
| `work/pyinstaller.log` | `2d05cba2fe61acdb6f6ec3739675ca2b740922c6140e72d65f2dd71cdc3dce72` |
| `work/frozen-ui.png` | `d3f63249ad760af7a0ce3689cf31bfe9c98552bb18c7ac790ea188f20b73c009` |

**Proveniensstatus: FAIL / saknas.** Varken `work/provenance.json` eller `dist/SHA256SUMS.txt` skapades, precis som byggarens säkerhetsdesign kräver när frystesterna fallerar. EXE:ns fristående SHA-256 är en identifierare för den blockerade filen, inte en attestering eller signatur.

## Tester och stoppunkt

| ID | Test | Status |
| --- | --- | --- |
| 2E-01 | Lås, hjulhashar, `pip check`, `validate_inputs()`, Fas 2D-källhash | **PASS:** 14/14 paket och hjul; exakt CPython 3.12.10. |
| 2E-02 | Byggarens `SOURCE_TESTS` i vanlig Windows-profil | **PASS:** 131 körda, 131 godkända, 0 fel, 0 skips; inkluderar syntetiska DPAPI-tester. |
| 2E-03 | PyInstaller och offline `--check-ui`, `--check-timezone`, `--capture-ui` | **PASS för byggstegen:** PE-fil och skärmbild skapades; dessa steg accepterar inte kandidaten ensamma. |
| 2E-04 | Frysta `--version`, `--check-ui`, `--check-timezone` i `frozen-acceptance.log` | **PASS:** 3 av 5 obligatoriska fall. |
| 2E-05 | Fryst `--onboard` visar native Qt-fönster | **FAIL:** förväntat Win32-fönster hittades inte före testets tidsgräns. |
| 2E-06 | Fryst `--uninstall-options` visar native dialog och avbryts | **FAIL:** förväntat Win32-fönster hittades inte före testets tidsgräns. Testets egen processrensning kördes; ingen avinstallation utfördes. |
| 2E-07 | Produktionsmottagare i staging: kontrollerat avslag, exitkod 2, oförändrad profil, ingen fallback | **BLOCKED — MANUAL VERIFICATION REQUIRED:** utfördes inte efter 2E-05/06:s stopp. |
| 2E-08 | Giltig stagingkonfiguration och separat stagingprofil | **BLOCKED — MANUAL VERIFICATION REQUIRED:** utfördes inte efter stoppet. |
| 2E-09 | Proveniensvalidering och vidare full regression | **BLOCKED:** byggaren skapade inte proveniens; ingen ytterligare regression kördes efter testfelet. |

Frystestloggen rapporterar **5 körda, 3 PASS, 2 FAIL, 0 skips**. Båda felen är `AssertionError: ... did not show its expected native Qt window` efter cirka 45 sekunder per test. Loggen visar inte ett oklassificerat PyInstaller-undantag, men frånvaron av en sådan loggrad är **inte** bevis för att Fas 2D:s stagingfel är löst i fryst körning.

## Kvarvarande risk och nästa beslut

Verifiera i en separat godkänd omkörning med ett faktiskt interaktivt Windows-skrivbord och utan `QT_QPA_PLATFORM=offscreen`. Kör byggaren med **ny unik tagg**; skriv inte över denna blockerade kandidat eller kringgå dess tester. Först efter en helt grön fryst grind och skapad proveniens får de negativa och positiva stagingtesten köras. De ska använda syntetisk, separat `LOCALAPPDATA`, verifiera exitkod 2 och profilbevarande samt kontrollera att ingen produktionskontakt eller PyInstaller-undantagsruta uppstår. Ingen installerare eller release får följa av detta bygge.

**Beslut: NOT READY.** Stanna i Fas 2E och invänta nytt godkännande innan ombyggnad eller fortsatt staging-/EXE-testning.
