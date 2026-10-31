# Fas 2E-C — ny fryst Qt-kandidat

**Datum:** 2026-10-31
**Beslut för denna fas: PASS som lokal utvecklingskandidat med verifierad proveniens.** Byggarens ordinarie käll-, PyInstaller-, resurs-, frysta kommandotest- och proveniensgrindar passerade. Separata offlinekontroller av stagingargument, profilgräns och tidszon passerade. **Installerare, verklig staging-OAuth, kodsignering och release är BLOCKED/utanför denna fas.** Ingen produktionsdriftsättning eller publicering gjordes.

## Återställningspunkt och källversion

Före arbetet kontrollerades branch `feature/v1.1.0`, HEAD `0a14c57807db7f05189e833becd7b2ffcf80ca3a`, Git-status, Fas 2E-B-rapporten och den tidigare återställningspunkten. Arbetskopian var redan ändrad: tio tidigare modifierade spårade filer samt oversionerade Qt-test-/proveniensfiler och designbilden. Inget av detta skrevs över. En **ny** återställningspunkt skapades i `build/audit-phase2ec-restore-20261031-182516/` med **234** kopierade och SHA-256-inventerade filer, Git-status, binär diff och commit. Bygget använde aktuell arbetskopia, inte enbart HEAD; `work/provenance.json` binder exakt **129** käll- och resursfiler med SHA-256.

Fas 2D-koden i `windows/qt_client.py` hade före och efter bygget SHA-256 `1f279c2acdb55dec51913d284209fef0f9572e632212bff2f1bd185141aa2a92`. Den innehåller tidig stagingvalidering via `QtBackend._staging_origin()` och kontrollerad felruta. `tests/test_qt_client.py` hade SHA-256 `a84ff9ee6b9f125de8f9f1d833e0d6908adec19caa69adcb0f0ccce0fb1ca1c4`. Den gamla blockerade Fas 2E-kandidatens EXE och felande testlogg är byteidentiska med tidigare hashvärden (`fd3835c12cd89957e97ce87570fa089024a4519b729d7027c56bf91df3f52050` respektive `c3d6486f6d592ebae23e55b98298390a9dc2600bb173ea98db042ed40306154b`).

## Byggmiljö

Bygget kördes i interaktiv Windows-session **3** under `DESKTOP-UVMCJKC\noa`, med `QT_QPA_PLATFORM` **inte satt** och utan befintlig trackerprocess. Endast Fas 2B:s verifierade `build/audit-phase2b/venv/Scripts/python.exe` användes: CPython **3.12.10**, PyInstaller **6.22.3**, PySide6 **6.12.0**, exakt **14** låsta distributioner samt `pip`. `pip check` passerade; `validate_inputs('3.12.10')` passerade; samtliga **14 lokala distributionshjul** omhashades och matchade `windows/requirements-qt-build.lock` och `tools/qt_provenance.py::APPROVED_WHEELS`. Inga paket installerades eller uppdaterades i denna fas. `PYTHONPATH` rensades, `PYTHONNOUSERSITE=1` sattes och byggarens tester använde en separat syntetisk `LOCALAPPDATA` under `build/audit-phase2ec-localappdata`.

```powershell
& build/audit-phase2b/venv/Scripts/python.exe -B tools/build_qt_candidate.py --expected-python 3.12.10 --tag qt-dev-20261031-182544-phase2ec
```

Kandidaten skapades utan att skriva över något äldre bygge i `build/qt-candidates/qt-dev-20261031-182544-phase2ec/dist/PepeLevelTrackerQt.exe` (**61 803 866 byte**). `windows/product_version.py` och fryst `--version` anger fortsatt **0.2.0**. Detta är ett låst och spårbart lokalt bygge; byteidentisk reproducerbarhet mellan separata PyInstaller-körningar har **inte** testats.

## SHA-256 och proveniens

| Artefakt i nya kandidatens `dist/` eller `work/` | SHA-256 |
| --- | --- |
| `dist/PepeLevelTrackerQt.exe` | `50fb0a0e5daf6524ec013cf4377da7d9e1aaa515a4a2d99fd3a20f29e55e742c` |
| `dist/SHA256SUMS.txt` | `0f605d5a988df943d14533a37ec5e56d54c39344aaebb48aee058035816355c3` |
| `work/provenance.json` | `de5c0216c27edfef1dedf8a9724d865dc2da3b4df060635b6015c29350c6a068` |
| `work/native-source-tests.log` | `9fe7e18124d85f3a46bfe364814fae5f1cf474eedaeb48cd917b590063c46125` |
| `work/frozen-acceptance.log` | `9906f67c4afd2f85182826a095c90884fd198e59db51b80a13a1e5a0ab35154f` |
| `work/pyinstaller.log` | `146e02713bb8545652473052a86f5fd2772f72372a54306b5a914e315e68e6f3` |
| `work/frozen-ui.png` | `90a5026cd06458394095cd070849e8a7f2fbf035dfd0f8be91820c5ca0ff490a` |
| `work/PepeLevelTrackerQt.spec` | `934969e4a3007c8b3a5592efd0baa02f66c9fd23241cd9693b706161f7791bcf` |
| `work/product-version.txt` | `2988220c166c66a468c110d3bde60e3ad8acd1067d2826cf00d4d103f948cadd` |

Byggaren skapade `SHA256SUMS.txt` och `provenance.json` **först efter** alla obligatoriska tester. Den fristående EXE-hashen matchar båda. `tools/qt_provenance.py::validate_candidate()` kördes dessutom oberoende och accepterade kandidaten mot **nuvarande** källträd och tillåtna resurser: schema 1, `client_type=Qt`, version 0.2.0, 14 låsta byggdistributioner plus `pip`, 129 källhashar, godkända testloggar och korrekt EXE-hash. Proveniensen är lokal byggbevisning, **inte** kodsignering eller releasegodkännande.

## Testresultat

| ID | Verifiering | Resultat |
| --- | --- | --- |
| 2EC-01 | Källhash, 14 hjulhashar, 14 versionspinnar, `pip check`, `validate_inputs()` | **PASS:** exakt låst miljö och Fas 2D-kod. |
| 2EC-02 | Byggarens `SOURCE_TESTS`, inklusive Qt, installer-safety, OAuth och syntetisk native DPAPI | **PASS:** **131 körda, 131 godkända, 0 FAIL, 0 ERROR, 0 SKIP**. |
| 2EC-03 | PyInstaller och byggarens resursgrind | **PASS:** fryst Windows-PE byggdes; arkivet innehåller **1 764** medlemmar, inklusive `platforms/qwindows.dll`, `tzdata/zoneinfo/Europe/Stockholm` och `addon/GuildLevelTracker/Tracker.lua`. Ingen GuildOS-, `.dpapi`-, `.token`-, `.sqlite`- eller `.db`-träff i arkivmedlemslistan. |
| 2EC-04 | Byggarens frysta `--version`, `--check-ui`, `--check-timezone`, `--onboard`, avbruten `--uninstall-options` i interaktiv session | **PASS:** **5 körda, 5 godkända, 0 FAIL, 0 ERROR, 0 SKIP**. De två GUI-fallen hittade native fönster; avbruten avinstallation gav icke-noll exitkod och ingen profil i testkatalogen. |
| 2EC-05 | Extra fryst `--timezone` och `--check-timezone` med tom `PYTHONTZPATH` | **PASS:** exitkod 0/0; ingen produkt- eller stagingprofil skapades. |
| 2EC-06 | Oberoende `validate_candidate()` och SHA256SUMS-omhashning | **PASS:** Qt-typ, produktversion, källor, miljö, loggar och EXE överensstämmer. |
| 2EC-07 | Negativt fryst staging med produktionsmottagaren, befintlig respektive saknad syntetisk profil | **PASS:** produktdialog öppnades, ingen `Unhandled exception in script`-ruta, `WM_CLOSE` gav exitkod **2**, befintliga syntetiska filer var byteidentiska och ingen profil skapades i det tomma fallet. |
| 2EC-08 | Felaktig URL och saknad stagingmottagare | **PASS:** båda gav kontrollerad dialog och exitkod **2** utan profiländring. |
| 2EC-09 | Giltig `https://staging.example.invalid` offline | **PASS:** native klientfönster öppnades, en separat `WoWForeverLevelTracker-Staging`-profil skapades och ordinarie produktprofil förblev oskapad; normal Qt-avslutning gav exitkod 0. Ingen inloggning eller synkronisering utfördes. |
| 2EC-10 | Visuell kontroll av `frozen-ui.png` | **PASS som designförhandsvisning:** Qt-resurserna renderas. Bilden visar uttryckligen exempeldata och bevisar inte verklig Discord- eller kontofunktion. |
| 2EC-11 | `git diff --check` och bevarande av gammal kandidat | **PASS:** exitkod 0; befintlig LF/CRLF-varning för Qt-låsfilen. Gamla EXE- och testlogghashar oförändrade. |

De fem separata stagingfallen kördes med ett ignorerat lokalt testskript `build/audit-phase2ec/staging_probe.py` (SHA-256 `b7d951d3c7c118634098d4e21de4810c461d333b4dae2a3996f736b966ec40e6`), isolerad `LOCALAPPDATA` och blockerande HTTP(S)-proxy `127.0.0.1:9`. Loggen `build/audit-phase2ec/staging-probe.log` har SHA-256 `25323844b8d1354caf0b50a9348d134b101cda2d57b5bacd2d4e40f0818fe557`. Skriptet avslutade endast egna processer. Ingen produktionsmottagare kontaktades; det negativa fallet avvisades innan backend/profilstart. Testet läste fönstertitel och exitkod, medan källtesterna kontrollerar att den fasta feltexten inte innehåller syntetiska inloggningsuppgifter; den frysta dialogens inre text granskades inte separat med tillgänglighets-API.

## Kvarvarande BLOCKED och beslut

- **BLOCKED — MANUAL VERIFICATION REQUIRED:** riktig staging-OAuth, konto, registrering och synkronisering med särskilt testkonto och verifierad stagingmottagare. Den lokala giltiga stagingkontrollen var **offline** och bevisar endast argument- och profilgränsen.
- **BLOCKED:** installeraracceptans, uppgradering, avinstallation, SmartScreen och kodsignering. Ingen installerare byggdes eller kördes.
- **UNVERIFIED:** byteidentisk ombyggnad och visuell granskning av den frysta felrutans inre text. Källtesten och native titel-/exitkodtestet ger stöd för sanerat fel, men ersätter inte en sådan granskning.

**Samlad status: PASS för Fas 2E-C:s lokala frysta Qt-kandidat och dess byggproveniens; inte releaseklar.** Nästa fas kräver separat godkännande. Inga server-, Discord-, GuildOS- eller produktionsändringar gjordes.
