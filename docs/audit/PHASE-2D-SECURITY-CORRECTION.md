# Fas 2D — stagingvalidering i Qt-klienten

**Datum:** 2026-10-31
**Samlad status: FAIL (stoppregel).** Den isolerade källkorrigeringen och 24 riktade Qt-tester passerade. Byggarens bredare källgrind fick fyra DPAPI-fel under denna körning. Ingen ny EXE eller installerare byggdes. Fryst acceptans är **BLOCKED — MANUAL VERIFICATION REQUIRED** till en senare, särskilt godkänd fas.

## Grundorsak

`windows/qt_backend.py::QtBackend._staging_origin()` kastar avsiktligt `browser_client.WorkflowError` när staging pekar på `receiver_settings.DEFAULT_RECEIVER`. `WorkflowError` ärver direkt från `Exception`, medan `windows/qt_client.py::main()` tidigare fångade bara `OSError`, `ValueError` och `RuntimeError` kring backendens konstruktion. Valideringen skedde dessutom först efter `QApplication` och `SingleInstance`. I den frysta kandidaten från Fas 2C nådde undantaget PyInstallers generiska ruta `Unhandled exception in script`. Direkta källtester av backendens spärr passerade redan då, men prövade inte Qt-startens felväg.

`tools/build_qt_candidate.py` använder `windows/qt_client.py` som PyInstaller-entry och godkänner inte en kandidat innan dess käll- och frysta kommandotester passerar. `tools/qt_provenance.py` binder källhashar och testloggar. Inget av dessa verktyg ändrades i Fas 2D. Ingen generell undantagsfångst infördes.

## Återställningspunkt och berörda filer

Före kodändring kontrollerades Git-status och Fas 2C:s återställningspunkt `build/audit-phase2c-restore-20261031/SHA256-manifest.json`. En separat punkt skapades i `build/audit-phase2d-restore-20261031-180424/` med sju kopierade berörda filer, SHA-256-manifest, Git-status, binär diff och commit-SHA. Tidigare återställningspunkter och befintliga arbetskopieändringar bevarades. HEAD var `0a14c57807db7f05189e833becd7b2ffcf80ca3a` på `feature/v1.1.0`.

| Fil | SHA-256 före | SHA-256 efter |
| --- | --- | --- |
| `windows/qt_client.py` | `c97475effce8fb3b860781e2ed3b01b81385925fabfab13ecf61555cd40b5ff0` | `1f279c2acdb55dec51913d284209fef0f9572e632212bff2f1bd185141aa2a92` |
| `tests/test_qt_client.py` | `36079564bcf47b82c0133f79e7fff20271233509b6d939f697177784ee292b22` | `a84ff9ee6b9f125de8f9f1d833e0d6908adec19caa69adcb0f0ccce0fb1ca1c4` |

Kontrollhashar för lästa men oförändrade filer finns i återställningsmanifestet: `windows/qt_backend.py`, `windows/browser_client.py`, `tools/build_qt_candidate.py`, `tools/qt_provenance.py` och Fas 2C-rapporten. `windows/requirements-qt-build.lock`, produktversionen, installeraren, serverfiler och GuildOS ändrades inte.

## Minimal korrigering

`windows/qt_client.py::main()` validerar nu ett explicit `--staging-receiver` med den befintliga `QtBackend._staging_origin()` **före** normal `QApplication`, instanslås och backend/profilkonstruktion. Spärren i backend finns kvar och körs på nytt vid verklig backendkonstruktion. Felaktiga, saknade eller ofullständiga stagingargument ger ett fast, begripligt `QMessageBox`-meddelande och exitkod **2**. Felmeddelandet innehåller inte användarens URL, token eller autentiseringsuppgifter. Felrutan skapar endast en Qt-applikation för meddelandet; `ClientWindow`, OAuth, autosync och normal klientstart anropas inte. Vanlig produktionsstart och diagnostikkommandonens dispatch ändrades inte.

`tests/test_qt_client.py` fick negativa fall för produktionsmottagare, versaliserad host, saknad mottagare, fel argumentform, extra argument, HTTP, URL-sökväg och syntetiska inloggningsuppgifter i URL. Testet kontrollerar exitkod 2, sanitiserat felmeddelande, utebliven backend/window/instans och bevarande av en syntetisk befintlig profil. Ett ytterligare fall kontrollerar att ingen profil skapas när den saknas. Positivt fall kontrollerar att en giltig stagingorigin skickas till en separat stagingprofil. Befintliga tester för normal start, bakgrundsstart, onboarding och tidszon kördes också.

## Testresultat och stopp

| ID | Metod | Resultat |
| --- | --- | --- |
| 2D-01 | `build/audit-phase2b/venv/Scripts/python.exe -B -m unittest discover -s tests -p test_qt_client.py -v` med `QT_QPA_PLATFORM=offscreen` och syntetisk `LOCALAPPDATA` | **PASS:** 24 körda, 24 godkända, 0 fel, 0 skips. Testerna använder mockar för modal dialog och nätverksberoende delar. |
| 2D-02 | `build_qt_candidate.run_tests(SOURCE_TESTS, build/audit-phase2d-source-tests.log)` med den rena fas 2B-venven och separat `LOCALAPPDATA` | **FAIL:** 131 körda, 4 errors, 0 rapporterade skips. Felen finns i DPAPI-kryptering: `test_receiver_settings` (1), `test_oauth_workflow` (1), `test_windows_dpapi_client_integration` (2). Loggens SHA-256: `3e2b528589c451d1167a5613e281c70e85ad52b14f22dfb5fe5d422f478f5d4d`. |
| 2D-03 | Källkörning som fristående process med verklig modal felruta | **UNVERIFIED:** den riktade sviten anropade verklig `main()` men mockade `QApplication` och `QMessageBox` för säker, obemannad körning. |
| 2D-04 | Fryst körning, avvisning utan PyInstaller-undantagsruta, jämförelse mot källkörning | **BLOCKED — MANUAL VERIFICATION REQUIRED:** ny EXE var uttryckligen förbjuden i Fas 2D; Fas 2C-kandidaten innehåller gammal kod. |
| 2D-05 | `git diff --check` | **PASS:** exitkod 0; befintlig LF/CRLF-varning för Qt-låsfilen. |

De fyra DPAPI-felen var `WinError 2` från `windows/credential_vault.py::_crypt()` eller ett avsiktligt omslaget fel när krypterad profil inte kunde sparas. Samma DPAPI-tester passerade i Fas 2C:s interaktiva Windows-körning, men **orsaken till skillnaden i denna testsession är inte fastställd**. Inga riktiga hemligheter användes eller redovisades. En begränsad eller annorlunda process-/profilkontext är möjlig, men får inte räknas som bevisad förklaring eller som skäl att hoppa över DPAPI-grinden. På grund av stoppregeln kördes inga fler tester efter att loggen inspekterats, och ingen ytterligare kodändring gjordes.

## Kvarvarande risker och nästa beslut

- **FAIL:** den obligatoriska breda källgrinden är inte grön i denna körning. Fastställ DPAPI-processens Windows-token och användarprofil i en separat godkänd diagnos, eller kör om grinden i en verifierad interaktiv standardanvändarsession. Inga testundantag ska införas.
- **BLOCKED:** den korrigerade koden finns inte i en fryst kandidat. Ett senare godkänt bygge måste verifiera exitkod 2, begriplig dialog, avsaknad av `Unhandled exception in script`, ingen profiländring och ingen produktionskontakt för alla negativa stagingfall.
- **UNVERIFIED:** verklig staging-OAuth, registrering och synkronisering kräver separat kontrollerad stagingmiljö och användaråtgärd. Inget sådant test utfördes här.

**Beslut:** Stanna i Fas 2D. Korrigeringen är källtestad men inte fullständigt accepterad eftersom DPAPI-grinden föll och fryst testning var förbjuden. Invänta nytt godkännande innan mer diagnos, nytt bygge eller Fas 2E.
