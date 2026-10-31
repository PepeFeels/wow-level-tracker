# Fas 2C — fryst Windows Qt-kandidat

**Datum:** 2026-10-31
**Beslut:** **NOT READY**. En ny fryst kandidat byggdes och passerade byggarens obligatoriska käll-, arkiv-, UI-, tidszon-, kommandotest- och proveniensgrindar. Ett ytterligare negativt **staginggränstest misslyckades**: den frysta klienten visar PyInstallers `Unhandled exception in script` när produktionsmottagaren anges i stagingläge. Enligt uppdragets stoppregel avbröts fortsatt EXE- och stagingtestning. Ingen installerare byggdes, inga serverinställningar ändrades och inget publicerades.

## Förberedelse och återställningspunkt

Före bygget lästes `PHASE-2B-QT-ENVIRONMENT.md`, tidigare auditrapporter, testinventeringen och de tre tidigare återställningsmanifesten (207, 4 respektive 10 poster). Aktuell Git-status och commit kontrollerades. En **separat** återställningspunkt skapades i `build/audit-phase2c-restore-20261031/` med 223 hashinventerade filer, Git-status, binär Git-diff och commit. Den oversionerade designbilden, befintliga kandidater, användarprofiler och tidigare ändringar lämnades orörda.

Repositoryts `HEAD` vid bygget: `0a14c57807db7f05189e833becd7b2ffcf80ca3a`. Arbetskopian var **inte ren**. Den hade tio tidigare modifierade spårade filer och oversionerade Qt-test-/proveniensfiler samt två källbackupfiler. Enbart commit-SHA beskriver därför **inte** byggkällan. Kandidatens `work/provenance.json` innehåller SHA-256 för alla **129** exakt använda käll-/resursfiler: 36 under `windows/`, 21 under `tools/`, 56 under `tests/`, 3 under `addon/`, 1 under `installer/` och 12 under `design/`. De två bevarade `*.backup-before-*`-filerna finns i denna källhashlista men ingår **inte** i EXE-payloadens tillåtna resurser. Den fullständiga fil-för-fil-listan och hashvärdena finns i proveniensen; ingen fil togs bort eller flyttades för bygget.

## Byggmiljö och kommando

Endast fas 2B:s verifierade `build/audit-phase2b/venv/Scripts/python.exe` användes för Qt-bygget. Förkontroll gav **CPython 3.12.10, Windows AMD64/64 bit**, 14/14 låsta distributionsversioner och 14/14 faktiska hjulhashar matchande `windows/requirements-qt-build.lock` samt `tools/qt_provenance.py::APPROVED_WHEELS`. Den installerade paketmängden var de **14 låsta distributionerna plus `pip`**, utan Pillow eller andra extra paket. `pip check` och byggarens oförändrade `validate_inputs('3.12.10')` passerade. Paketnamn, exakta versioner, hjulfilnamn och SHA-256 finns i [fas 2B-rapporten](PHASE-2B-QT-ENVIRONMENT.md) och den lokala `build/audit-phase2b/wheelhouse-verification.json`.

Byggaren använder `windows/qt_client.py` som entrypoint, `--collect-all tzdata` samt en exakt allowlist av Qt-grafik och våra två addonfiler. Utdata isoleras per ny kandidat; inget äldre bygge skrevs över. Det exakta anropet var:

```powershell
$env:LOCALAPPDATA = '<repository>\build\audit-phase2c\LocalAppData'
$env:PYTHONPATH = $null
$env:PYTHONNOUSERSITE = '1'
& .\build\audit-phase2b\venv\Scripts\python.exe -B tools\build_qt_candidate.py --expected-python 3.12.10 --tag qt-dev-20261031-161513-phase2c
```

Kandidaten finns i `build/qt-candidates/qt-dev-20261031-161513-phase2c/dist/PepeLevelTrackerQt.exe` och är **61 803 240 byte**. `product_version.py` och EXE:ns `--version` anger `0.2.0`. PyInstaller avslutade utan byggfel. Dess varningsfil listar främst plattformsberoende/valfria POSIX-moduler som `pwd`, `grp` och `fcntl`; inga saknade Qt-kärnmoduler eller byggfel identifierades i den genomgångna varningsdelen. `work/pyinstaller.log` pekar på varningsfilen, men dessa varningar är inte i sig native funktionsbevis.

## SHA-256 och proveniens

Oberoende omhashning av EXE:n matchade `provenance.json` och `dist/SHA256SUMS.txt`. `tools/qt_provenance.py::validate_candidate()` accepterade kandidaten mot **nuvarande** arbetskopia och dess tillåtna assets. Proveniensen anger `client_type=Qt`, schema 1, produktversion 0.2.0, PyInstaller 6.22.3, PySide6 6.12.0, 130 godkända källtester, 5 godkända frystester, 0 skips/fel och SHA-256 för källor, loggar, lås och EXE. Detta är ett lokalt proveniensformat, **inte** kodsignering eller releasegodkännande.

| Artefakt i kandidatens `dist/` eller `work/` | SHA-256 |
| --- | --- |
| `dist/PepeLevelTrackerQt.exe` | `788e0b60dce78b3450d888f9a3727eb14ea8f9af41013b08ef5ccc9170766fbb` |
| `dist/SHA256SUMS.txt` | `4566c0b9b3e5747754dda1639484ae672cc393f23750615b9f25c1a0511cd76b` |
| `work/provenance.json` | `9d7f22ea6c64a44abd3c13a41267c0646a429a21b960a34ed27ef5c666655b6a` |
| `work/native-source-tests.log` | `3d369f02bc20a1d6663352f6257d92564337ebccd0b4a0005d05e765e18bab41` |
| `work/frozen-acceptance.log` | `2983f9d4e4833ced55b7334c43a84c2bc4b49e3a7e04fc4bb68a7171572c9912` |
| `work/pyinstaller.log` | `19f80d9fa20b86b5545f8c443181ad5a894f513ccd524d73d4477cff86bc9a4d` |
| `work/frozen-ui.png` | `90a5026cd06458394095cd070849e8a7f2fbf035dfd0f8be91820c5ca0ff490a` |
| `work/PepeLevelTrackerQt.spec` | `2ff121d59afabe6c16f0396050fe6d5daf858877b77910779a925132bb034087` |
| `work/product-version.txt` | `2988220c166c66a468c110d3bde60e3ad8acd1067d2826cf00d4d103f948cadd` |

PyInstaller-arkivet hade **1 764** medlemmar vid oberoende läsning. Kontroller bekräftade `platforms/qwindows.dll`, `tzdata/zoneinfo/Europe/Stockholm` och `addon/GuildLevelTracker/Tracker.lua`. Inga `.dpapi`, `.token`, `.sqlite`, `.db`, GuildOS-namn eller PIL-moduler hittades i arkivets medlemslista. Den visuellt granskade `frozen-ui.png` visar en komplett **designförhandsvisning med exempeldata**; den är inte bevis på verklig Discord-inloggning eller faktisk kontovisning.

## Testresultat

Granskningspunkter C2C-01–13: **9 PASS, 1 FAIL, 2 BLOCKED och 1 UNVERIFIED**. Testfall inom byggarens separata sviter: 130/130 källtester och 5/5 frysta acceptanstester godkändes; detta upphäver inte C2C-10.

| ID | Metod och vad som faktiskt verifierades | Resultat |
| --- | --- | --- |
| C2C-01 | Lås/hjulhashar, `pip check`, `validate_inputs()`, käll- och assethashar före bygge | **PASS**: 14/14 hjul, exakt paketmängd, 129 käll-/resursfiler. |
| C2C-02 | Byggarens `SOURCE_TESTS`, `work/native-source-tests.log` | **PASS**: 130 körda, 130 godkända, 0 fel, 0 skips. Syntetisk data och isolerad `LOCALAPPDATA`; Windows DPAPI under interaktiv användaridentitet. |
| C2C-03 | PyInstaller, EXE/arkiv/resurs-/tzdata-grindar och oberoende proveniensvalidering | **PASS**: native EXE framställd; 1 764 arkivmedlemmar, SHA matchar. |
| C2C-04 | Byggarens frysta `--version`, `--check-ui`, `--check-timezone`, `--onboard`, avbruten `--uninstall-options` | **PASS**: 5 körda, 5 godkända, 0 fel/skips. `--uninstall-options` utförde ingen avinstallation. |
| C2C-05 | Fryst `--version`, `--timezone`, `--check-timezone`, `--check-ui`, okänt argument i separat syntetisk profil | **PASS**: exitkoder 0/0/0/0/2, version 0.2.0, ingen produkt- eller stagingprofil skapad av diagnostikkommandona. |
| C2C-06 | Native normal GUI, synlig fönstertitel och återstart | **PASS**: titel `Pepe's Level Tracker 0.2.0`; kontrollerad Qt-eventloop avslutades med exitkod 0 och ny instans startade. Manuell traymeny `Exit` testades inte. |
| C2C-07 | Native single-instance med två processer och mutexfrigöring efter normal avslutning | **PASS**: andra processen avvisades; ny process kunde starta efter första avslutningen. Testet använde bara egna processer. |
| C2C-08 | Fryst `--background` med syntetisk profil | **PASS**: processen var aktiv efter fem sekunder och blockerade en andra instans. Den egna bakgrundsprocessen stängdes av testet med `taskkill /PID /T /F`; detta verifierar inte normal traymeny-avslutning. |
| C2C-09 | Fryst `--staging-receiver https://staging.example.invalid`, offline med proxy `127.0.0.1:9` | **PASS**: synligt GUI med stagingprofil; ordinarie produktprofil skapades inte. Ingen OAuth- eller serverkontakt utfördes. |
| C2C-10 | Fryst stagingläge med `DEFAULT_RECEIVER` som otillåten destination; förväntad kontrollerad avvisning | **FAIL**: två försök kunde inte hitta den förväntade produktdialogen. Vid andra försöket identifierades i stället ett fönster `Unhandled exception in script`. Testet stoppades och stängde endast sina egna processer. Ingen produktionsinloggning gjordes; blockerande lokal proxy användes. |
| C2C-11 | Riktig staging Discord OAuth, konto, registrering, sync, fel och återförsök | **BLOCKED — MANUAL VERIFICATION REQUIRED**: separat verifierad staginghost, testapp/guild/testkonto och uttrycklig användaråtgärd saknas i denna fas. Syntetiska källtester får inte räknas som live-resultat. |
| C2C-12 | Användarstyrt tray-avslut, längre bakgrundskörning och Defender/SmartScreen | **UNVERIFIED**: livscykelprovet kontrollerade kort uppstart och använde kontrollerad eventloop-exit respektive egen processrensning. |
| C2C-13 | Full projektregression efter den extra negativa säkerhetskontrollens FAIL | **BLOCKED av stoppregeln**: kördes inte efter C2C-10. Historiskt resultat 403 PASS/13 SKIP är inte ett nytt fas 2C-resultat. |

Testartefakterna `build/audit-phase2c/lifecycle_probe.py` och `staging_probe.py` ligger i ignorerad `build/`, inte i produktens källkod eller EXE. De satte en syntetisk `LOCALAPPDATA` och blockerande HTTP(S)-proxy och avslutade endast processer de själva startade. Det andra stagingprovet var en **diagnostisk upprepning av samma fel**, inte ett godkänt test. Ingen testprocess skickade registreringar eller synkronisering till produktion eller staging.

## Stoppskäl och rekommenderad separat korrigering

`windows/qt_backend.py::_staging_origin()` avvisar produktionsmottagaren genom att kasta `workflow.WorkflowError('Production receiver is forbidden in staging mode')`. `windows/browser_client.py:23` definierar `WorkflowError` direkt under `Exception`. `windows/qt_client.py::main()` fångar vid backendskapande bara `OSError`, `ValueError` och `RuntimeError` (omkring rad 478). Därför lämnar detta avsiktliga säkerhetsavslag Qt-koden som ett **ohanterat undantag** i den frysta EXE:n. Själva jämförelsen mot produktionshosten finns och ingen nätverksåtgärd verifierades, men en säker, kontrollerad felväg kunde inte bekräftas. PyInstallers generiska undantagsfönster är dessutom olämpligt som användarfel; exakt innehåll i dess detaljtext fångades inte och eventuell informationsläcka är **UNVERIFIED**.

**Föreslagen separat kodändring, inte utförd:** Fånga `WorkflowError` uttryckligen vid Qt-backendens start och visa ett säkert, kontrollerat fel med annan exitkod än 0; bevara spärren i `_staging_origin()`. Lägg till negativt källtest och fryst test som verifierar avvisning före profil-/nätverksåtgärd utan PyInstaller-undantagsfönster. Bygg därefter en **ny** kandidat och upprepa proveniens- och säkerhetsgrindarna. Ändra inte den gamla EXE:n eller dess proveniens. En ett-rads catch kan vara minimal, men måste granskas så att andra fel inte exponeras rått.

**Rekommendation: NOT READY.** Den nybyggda kandidaten är en lokalt verifierad utvecklingsartefakt men får inte användas för staging-OAuth, installerarintegration eller release innan C2C-10 är korrigerat och omtestat. Ingen kodkorrigering utfördes efter felet. `git diff --check` gav exitkod 0 med befintlig LF/CRLF-varning för Qt-låsfilen; arbetskopians tidigare ändringar och den oversionerade designbilden är bevarade. Invänta separat godkännande för korrigeringen innan ytterligare native- eller stagingtestning.
