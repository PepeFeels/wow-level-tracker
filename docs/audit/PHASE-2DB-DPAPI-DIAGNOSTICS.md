# Fas 2D-B — DPAPI-diagnostik

**Datum:** 2026-10-31
**Resultat:** **PASS för de fyra DPAPI-fallen och hela Qt-källgrinden i normalt Windows-konto.** Ingen produktionskod, beroendelåsfil, EXE, installerare eller serverkonfiguration ändrades.

## Utgångspunkt och skydd av tidigare arbete

Lästa underlag: `docs/audit/PHASE-2D-SECURITY-CORRECTION.md`, `build/audit-phase2d-restore-20261031-180424/SHA256-manifest.json` och den felande loggen `build/audit-phase2d-source-tests.log`. Manifestet innehåller SHA-256 för sju berörda filer före Fas 2D:s kodändring; de tidigare återställningspunkterna finns kvar. Aktuell arbetskopia och branch `feature/v1.1.0` bevarades. Fas 2D:s ändrade `windows/qt_client.py` och `tests/test_qt_client.py` är byteidentiska med sina hashvärden vid Fas 2D:s slut.

## De fyra exakta felen

| Test | Stackens avgörande väg i Fas 2D | Resultat då |
| --- | --- | --- |
| `test_receiver_settings.ReceiverTests.test_native_dpapi_profile_restart_and_receiver_switch` | `tests/test_receiver_settings.py:113` → `credential_vault.save_vault():69` → `_crypt():56` | `CryptProtectData` misslyckades, `FileNotFoundError: [WinError 2]`. |
| `test_oauth_workflow.WorkflowTests.test_actual_windows_dpapi_login_enroll_sync` | `tests/test_oauth_workflow.py:435` → `login():83` → `browser_client.Client.login():184` → `persist():120` → `credential_vault.save_vault()` | DPAPI-felet fångades och blev `WorkflowError: Cannot save encrypted profile`; ingen verklig Discord-anslutning användes. |
| `test_windows_dpapi_client_integration.ReceiverDPAPITests.test_settings_and_json_cache_roundtrip_isolated` | `tests/test_windows_dpapi_client_integration.py:93` → `ReceiverSettings.select():75` → `save_vault():69` → `_crypt():56` | `FileNotFoundError: [WinError 2]`. |
| `test_windows_dpapi_client_integration.WindowsDPAPIClientIntegration.test_claim_persists_encrypted_token_and_reloads_for_next_update` | `tests/test_windows_dpapi_client_integration.py:41` → `level_client_candidate.process():134` → `save_tokens():72–74` → `save_vault():69` → `_crypt():56` | `FileNotFoundError: [WinError 2]`, avsiktligt omslaget till `SystemExit` utan att osäkert spara token. |

Testerna använder `TemporaryDirectory`, syntetiska uppgifter och i OAuth-fallet en lokal testserver på loopback med falsk Discord-provider. De skriver inte till verkliga produktprofiler. `credential_vault._crypt()` använder `ctypes.WinDLL('crypt32', use_last_error=True)`, explicita `DATA_BLOB`-/funktionssignaturer och `ctypes.get_last_error()` när `CryptProtectData` returnerar falskt. I `save_vault()` sker krypteringen **före** `path.parent.mkdir()` och temporärfilen; WinError 2 kom alltså inte från en saknad målfil eller `LOCALAPPDATA`-sökväg.

## Fastställd process- och profilskillnad

| Kontroll | Fas 2D:s felande sandboxprocess | Vanlig interaktiv process vid omkörning |
| --- | --- | --- |
| Python | samma rena fas 2B-venv, CPython **3.12.10** | samma rena fas 2B-venv, CPython **3.12.10** |
| Effektiv Windows-identitet | `DESKTOP-UVMCJKC\CodexSandboxOffline` | `DESKTOP-UVMCJKC\noa` |
| `USERPROFILE` | `C:\Users\noa` | `C:\Users\noa` |
| Profilnyckel för effektivt SID | saknades i `HKLM\...\ProfileList` | pekade på `C:\Users\noa` |
| Hive för effektivt SID i `HKEY_USERS` | inte inläst | inläst |
| `LOCALAPPDATA` under tester | isolerad katalog under `build/audit-phase2d-test-localappdata` | isolerad katalog under `build/audit-phase2db-localappdata` |

Sandboxprocessens effektiva konto skilde sig alltså från kontot i dess profilvariabler och hade ingen inläst egen användarprofil. Samma fyra tester passerade utan källändring i en process vars token, profilväg och inlästa hive hörde ihop. **Bedömning: miljörelaterat DPAPI-fel i den begränsade testprocessen, inte ett påvisat produktfel i normal interaktiv Windows-session.** Den precisa interna Windows-operation som gav WinError 2 är inte instrumenterad; slutsatsen bygger på den observerade identitets-/profilskillnaden, felets placering före filskrivning och A/B-omkörningen med samma kod och interpreter. DPAPI-beteende för andra kontotyper eller avsaknad av användarprofil är inte verifierat.

## Omkörning och status

| ID | Körning | Status |
| --- | --- | --- |
| 2DB-01 | De fyra fullt kvalificerade testfallen ovan via `build/audit-phase2b/venv/Scripts/python.exe -B` i vanlig Windows-profil, syntetisk `LOCALAPPDATA` | **PASS:** 4 körda, 4 godkända, 0 fail/error/skip. |
| 2DB-02 | `build_qt_candidate.run_tests(SOURCE_TESTS, Path('build/audit-phase2db-source-tests.log'))` i samma profil och venv | **PASS:** 131 körda, 131 godkända, 0 fail/error/skip. Loggens SHA-256: `f11f7359d562d7aaa0d67afc6c236a23304f16c201cc3c2ac0d33162c96b546f`. |
| 2DB-03 | `git diff --check` | **PASS:** exitkod 0; endast tidigare LF/CRLF-varning för Qt-låsfilen. |
| 2DB-04 | Ny fryst EXE och negativt stagingtest i den | **BLOCKED — MANUAL VERIFICATION REQUIRED:** förbjudet i denna diagnosfas; Fas 2C-kandidaten innehåller gammal kod. |

Den ursprungliga felande loggens SHA-256 är `3e2b528589c451d1167a5613e281c70e85ad52b14f22dfb5fe5d422f478f5d4d`. `windows/credential_vault.py` har SHA-256 `f8056bb4ef0bb83f53d57b1de48f7d8cd92338dc5b45d5c5e6bae57d4e3c1bd5`. Inga hemliga testvärden kopierades till denna rapport.

## Kvarvarande gräns och rekommendation

**PASS:** Fas 2D:s källgrind är verifierad i en vanlig interaktiv Windows-profil. **FAIL:** inga kvarvarande i denna diagnostikkörning. **BLOCKED:** fryst verifiering av stagingavslaget, verklig staging-OAuth och installeracceptans återstår. Källtester ger inte bevis för PyInstallers felrutehantering.

Nästa fas bör, endast efter nytt godkännande, bygga en **ny** Qt-kandidat med oförändrat lås och köra negativt stagingtest i en isolerad Windows-profil. Den tidigare frysta EXE:n får inte återanvändas som bevis för Fas 2D-koden. Ingen källändring behövs på grund av dessa fyra DPAPI-fel. Invänta godkännande innan nästa fas.
