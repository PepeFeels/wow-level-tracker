# Fas 2B — isolerad Qt-byggmiljö

**Datum:** 2026-10-31. **Branch:** `feature/v1.1.0`. **Status:** E01:s miljöspärr är löst i en ny, separat miljö. **Ingen EXE eller installerare har byggts.** E03 och D08 har inte påbörjats. `VERSION` är fortsatt `0.2.0`.

## Grundorsak

Den tidigare formuleringen att Pillow 11.3.0 **saknades** i Qt-byggprocessen var fel. `.venv-qt-build` innehåller 14/14 låsta distributioner i rätt version, `pip` och **ett extra paket, Pillow 11.3.0**. `tools/build_qt_candidate.py::validate_inputs()` avvisar uttryckligen varje extra distribution utom `pip`; därför stoppade byggförsöket före källtester och PyInstaller. Detta är avsedd säkerhetsfunktion, inte ett behov av att lägga till Pillow i `windows/requirements-qt-build.lock`.

`requirements-panel.txt` deklarerar `Pillow==11.3.0` för panelen. Den enda direkta Pillow-importen i produktkod finns i `panel/renderer.py` (`PIL.Image`, `ImageDraw`, `ImageFont`); paneltesterna `tests/test_panel_renderer.py` och `tests/test_staging_discord.py` importerar också PIL. `panel/staging_discord.py` importerar renderaren indirekt. Qt-klientens och Qt-byggarens direkta imports använder `PySide6.QtCore`, `.QtGui`, `.QtWidgets`, PyInstaller och standardbibliotek; Qt-byggarens `SOURCE_TESTS` omfattar **inte** paneltesterna. Distributionsmetadata för fullständig PySide6 och PyInstaller listar inte Pillow som transitivt basberoende. Qt-byggets resurser är Qt/QPixmap-bilder och `tzdata`, utan Pillow-import.

Den gamla Pillow-installationens `.dist-info/REQUESTED` finns, men ingen `direct_url.json`; exakt ursprungligt installationskommando är **okänt**. Det är rimligt att Pillow lades till för den breda testsviten, men detta är en slutsats utifrån imports och lås, inte bevis om vem eller vad som installerade paketet. Den gamla venven behålls oförändrad för testbruk och ska inte användas som exakt låst Qt-byggmiljö.

## Återställningspunkt och ändringar

Före miljöändring skapades `build/audit-phase2b-restore-20261031/` med kopior och SHA-256-manifest för låsfil, relevanta bygg-/proveniensfiler, E07-kod/test, panelkrav och auditdokument samt Git-status och gamla venvens paketlista (**10 poster**). Tidigare E07-återställningspunkt `build/audit-phase2a-e07-restore-20261031/` finns kvar.

Endast ignorerade lokala artefakter och **detta dokument** tillkom:

- `build/audit-phase2b/wheelhouse/`: 14 exakt godkända `.whl`-filer från `https://pypi.org/simple`.
- `build/audit-phase2b/wheelhouse-verification.json`: filnamn, version, bytes och oberoende omräknad SHA-256 för alla 14 hjul.
- `build/audit-phase2b/venv/`: ren primär Qt-byggvenv.
- `build/audit-phase2b/repro-venv/`: andra ren venv, återskapad från samma lokala wheelhouse.
- `build/audit-phase2b/source-tests.log` och isolerade syntetiska `LOCALAPPDATA`-kataloger.

**Inga versionslås, hashvärden, byggskript, produktionskällor, tester, befintliga `.venv-qt-build`, användarprofiler, serverfiler eller GuildOS-filer ändrades.** Den oversionerade designbilden lämnades orörd.

## Hjul och hashverifiering

Hjulen hämtades med `pip download --no-cache-dir --no-deps --require-hashes --only-binary=:all:` och explicit PyPI-index till separat wheelhouse. Första nätverksförsöket stoppades av körmiljöns socketbegränsning; samma hashkontrollerade kommando slutfördes efter verktygets nätverksgodkännande. Inga paket installerades från index. Därefter beräknades SHA-256 över **faktiska hjulbytes** oberoende av pip, och både filnamn och hash jämfördes mot `tools/qt_provenance.py::APPROVED_WHEELS` samt `windows/requirements-qt-build.lock`. **14/14 matchade; inga okända hjul eller hashavvikelser.** Fullständigt maskinläsbart lokalt bevis: `build/audit-phase2b/wheelhouse-verification.json`.

| Distribution | Version | Verifierat Windows x64-/universellt hjul | SHA-256 |
| --- | --- | --- | --- |
| PyInstaller | 6.22.3 | `pyinstaller-6.22.3-py3-none-win_amd64.whl` | `500bd58c7bf7e584a8435adccbd763a0b918d5c12b08d74ff50fd79b2915458b` |
| PySide6 | 6.12.0 | `pyside6-6.12.0-cp310-abi3-win_amd64.whl` | `31a8d2893f2f28ab483b1534dde0438f27af6e234593de30425cb4729052d8f8` |
| PySide6_Addons | 6.12.0 | `pyside6_addons-6.12.0-cp310-abi3-win_amd64.whl` | `98d8d62010da6605344cee83e5c96fb846170a1f2d924523f10f5d92078b02b0` |
| PySide6_Essentials | 6.12.0 | `pyside6_essentials-6.12.0-cp310-abi3-win_amd64.whl` | `c9a95102aa23c1f86516a30d5a9be37552d324eee7e567eb7508973f1218cb42` |
| PySide6_Pdf | 6.12.0.140 | `pyside6_pdf-6.12.0.140-cp310-abi3-win_amd64.whl` | `4971ba1a0ca15e7c29cfd808e9600aeb46b2305dad01456eb09fa3197166268e` |
| PySide6_WebEngine | 6.12.0.140 | `pyside6_webengine-6.12.0.140-cp310-abi3-win_amd64.whl` | `f9b61b1d457a591ee590a6b80515f25a3e61e2576a2a0a70566380f9d9de4ab0` |
| shiboken6 | 6.12.0 | `shiboken6-6.12.0-cp310-abi3-win_amd64.whl` | `a1906cb8116869178c64b6bab52623bbc8b4ceed7b30bfc3c9aa0f6e67f6438e` |
| altgraph | 0.17.5 | `altgraph-0.17.5-py2.py3-none-any.whl` | `f3a22400bce1b0c701683820ac4f3b159cd301acab067c51c653e06961600597` |
| packaging | 26.3 | `packaging-26.3-py3-none-any.whl` | `d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c` |
| pefile | 2024.8.26 | `pefile-2024.8.26-py3-none-any.whl` | `76f8b485dcd3b1bb8166f1128d395fa3d87af26360c2358fb75b80019b957c6f` |
| pyinstaller-hooks-contrib | 2026.9 | `pyinstaller_hooks_contrib-2026.9-py3-none-any.whl` | `fb3e67dd64122561724c48ad0366ac9e8c16e638b63bf7d85de03bf3fdbf06c3` |
| pywin32-ctypes | 0.2.3 | `pywin32_ctypes-0.2.3-py3-none-any.whl` | `8a1513379d709975552d202d942d9837758905c8d01eb82b8bcc30918929e7b8` |
| setuptools | 84.2.1 | `setuptools-84.2.1-py3-none-any.whl` | `ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2` |
| tzdata | 2025.2 | `tzdata-2025.2-py2.py3-none-any.whl` | `1a403fada01ff9221ca8044d701868fa132215d84beb92242d9acd2147f667a8` |

## Ren installation och miljökontroller

Basinterpreter: `C:\Users\noa\AppData\Local\Programs\Python\Python312\python.exe`, **CPython 3.12.10, AMD64, 64 bit**. Båda nya venver skapades med `python -B -m venv` och installerades endast från den lokala wheelhouse med:

```powershell
& <ren-venv>\Scripts\python.exe -B -m pip install --no-index --find-links build\audit-phase2b\wheelhouse --require-hashes --only-binary=:all: -r windows\requirements-qt-build.lock
```

| Kontroll | Primär ren venv | Andra rena venv |
| --- | --- | --- |
| `build_qt_candidate.validate_inputs('3.12.10')` | PASS: 14 låsta + `pip`, 0 extra/saknade/fel version | PASS: 14 låsta + `pip`, 0 extra/saknade/fel version |
| `pip check` | PASS: inga saknade eller trasiga transitiva krav | PASS: inga saknade eller trasiga transitiva krav |
| Qt/PyInstaller-import | PASS: `QtCore`, `QtGui`, `QtWidgets`, PyInstaller 6.22.3 | PASS genom `validate_inputs()` för PySide6/PyInstaller; full modulimport behövde inte upprepas |
| Pillow-isolering | `importlib.util.find_spec('PIL') == None` | Exakt paketmängd via `validate_inputs()` utesluter Pillow |
| Tidszon | `ZoneInfo('Europe/Stockholm')` importerad; E07-kommando verifierat med tom `PYTHONTZPATH` | Paketen och transitiva krav verifierade |

Detta verifierar **upprepbar installation och versions-/hashstyrd paketmängd**, inte byteidentiska venver eller en färdig fryst EXE. `pip` är det enda tillåtna verktygspaketet utanför de 14; dess version ingår inte i Qt-produktlåset. Test-/panelberoendet Pillow lades inte in i någon av de rena venverna. Den ursprungliga `.venv-qt-build` har fortfarande exakt samma **16** distributioner som i återställningspunktens `old-qt-env-packages.json` och används inte som byggmiljö.

## Regression och E07

Byggarens oförändrade `SOURCE_TESTS` kördes direkt via `build_qt_candidate.run_tests()` med primär ren venv, isolerad `LOCALAPPDATA` och vanlig interaktiv Windows-profil för DPAPI. Detta kör **inte** `main()` eller PyInstaller. Resultat: **130 testfall, 130 godkända, 0 misslyckade, 0 fel, 0 överhoppade** (`build/audit-phase2b/source-tests.log`). Testdiscovery för dessa 130 fall importerade inte PIL. Testmängden omfattar Qt-klient, Qt-proveniens, installer-safety, startup, OAuth och DPAPI; paneltesterna ligger fortsatt separat.

E07 kontrollerades dessutom med primär ren venv och separat syntetisk `LOCALAPPDATA`: `windows\qt_client.py --timezone` och `--check-timezone` gav **exitkod 0**, med tom `PYTHONTZPATH` och utan att skapa en `WoWForeverLevelTracker`-profil. Ingen fryst EXE kördes.

## Kvarvarande problem och nästa steg

- **E01:s tidigare byggstopp är undanröjt i den nya rena miljön**, men ett faktiskt native Qt-bygge ingår inte i fas 2B. Framtida bygggrind måste fortfarande köras utan undantag; denna rapport ger inte EXE-acceptans.
- E03 kvarstår: historisk kandidats källhashar matchar inte aktuell arbetskopia. D08 kvarstår: installerbyggaren avvisar Qt. F05 och verklig staging är orörda.
- Fulla projektets paneltester behöver Pillow i en **separat testmiljö**; den breda gamla testvenven har det redan, men är inte godkänd för Qt-bygget. Ett reproducerbart nytt panellås med hjulhash kan hanteras separat om panelmiljön ska återskapas.
- Hjulens deklarerade hashvärden är verifierade mot nedladdade bytes och explicit PyPI-index, men detta är inte en kodsignatur eller en färdig release-tillitskedja. Inga hemligheter eller användardata kopierades till wheelhouse eller testloggar.

**Rekommenderat nästa steg:** Stanna här. Använd den rena venvens sökväg först efter separat godkännande för E03/native Qt-kandidat. Gör inga ändringar i installerare, server eller GuildOS som följd av denna miljöverifiering.

## Git och slutkontroll

`git diff --check` gav exitkod 0 (med befintlig LF/CRLF-varning för Qt-låsfilen). `git status --short` visar samma tio sedan tidigare modifierade spårade filer och samma tidigare oversionerade venven, designbilden, backup- och testfilerna; det nya auditdokumentet ligger under oversionerade `docs/audit/`. `git diff --stat` för spårade filer är fortsatt **10 filer, 446 tillagda och 50 borttagna rader** från tidigare arbete inklusive E07. De sju E01/E07-relaterade käll-, test- och låsfilerna i fasens återställningspunkt är byteidentiska med aktuell arbetskopia. Alla nya venver och hjul ligger i ignorerad `build/`.
