# GUI V2 — genomförande och verifiering

Arbetet gjordes i befintlig gren `product/wlt-loadcredential-beta-20261024-1`.
Den externa `GUI_DESIGN_V2.md` lästes i sin helhet och bildreferensen granskades.
Markdown-specifikationen har styrt implementationen.

## Filer som ändrats i detta arbete

- `windows/gui_client.py` — ny panelstruktur, responsiv layout, inbäddad receiver-editor,
  filvalidering, tomtillstånd, åtgärder, återkallningsbekräftelse och villkor för automatisk synk.
- `windows/gui_art.py` — skalbart befintligt emblem och konsekventa egenritade åtgärdsikoner.
- `windows/gui_table.py` — ny visuell cellrendering ovanpå den befintliga ttk-tabellen.
- `tests/test_gui_client.py` — uppdaterade GUI-/beteendetester.
- `tests/test_preview_windows_gui.py` — uppdaterad isolering och Windows-layoutmatris.
- `tools/preview_windows_gui.py` — inbäddad editor, referensstorlek och skärmbildsläge.
- `tools/preview_windows_gui_data.json` — uppdaterade namn för editor/tillstånd; fortsatt enbart syntetiska data.
- `tools/capture_windows_gui.py` — ny Windows GDI-export av previewfönstret som BMP.
- `tools/PREVIEW_WINDOWS_GUI.md` — start-, test- och skärmbildsinstruktioner samt begränsningar.
- `tools/GUI_DESIGN_V2_REVIEW.md` — denna rapport.

Det fanns redan ändrade och ospårade filer vid start, även flera av filerna ovan.
Befintligt arbete har byggts vidare på; andra redan ändrade filer har inte redigerats.
Ingen commit, push, deployment, EXE eller ramverksändring har gjorts.
Serverkod, API, databas, autentisering och tokenlagring har inte ändrats i detta arbete.

## Krav som implementerats

- Ljus bakgrund, vita paneler, separat statistikpanel, Segoe UI, större rubrik,
  konsekventa färger och ikoner. Inbyggd Windows-titelrad behålls.
- `Connection` med diskret `Edit private receiver`. URL, etikett och Copy är dolda
  vid start. `Hide private receiver` återställer kompakt läge. Discord ligger kvar.
- Receiver redigeras i samma panel. Copy använder visat redigeringsvärde.
  `Save receiver` anropar befintlig validering och separering av receiverprofiler.
  Fel visas i editorn. Expandering ändrar ingen sparad adress.
- Etablerad standardreceiver är oförändrad:
  `https://nololinux-server.tailccff07.ts.net:8443`.
- SavedVariables-fältets verkliga värde är tomt vid ren profil. En separat visuell
  placeholder och permanent hjälptext visas. Tidigare explicit valt filnamn
  återställs; ingen automatisk demonstrationssökväg eller upptäckt används.
- Native filväljare med Lua-filter; säker befintlig parser körs innan filvalet sparas.
  Saknad/ogiltig fil ger fel och tomtillstånd. Filberoende Enroll/Sync är inaktiva
  utan läsbara karaktärer. Inloggning kräver inte vald fil.
- Sex tabellkolumner med exakt rubrikordning. Klassikon och klassnamn i samma
  cell, fetare namn/nivå, grön/grå registreringsmarkör och synlighetsreglage.
  Tabellen behåller single-select och tangentbordsnavigation.
- Serverns synlighet är fortsatt auktoritativ. `Shown` visas visuellt som `Visible`;
  `Hidden` är avstängt och `Unavailable` är okänt, aldrig fabricerat Hidden.
  Tabellreglaget och åtgärdsknappen använder samma befintliga serverkontroll.
- Sex åtgärdsknappar i föreskriven ordning, med radbrytning efter uppmätt bredd.
  Revoke är röd och kräver uttrycklig bekräftelse.
- Endast tabellområdet tar normal ledig höjd. Vid liten yta/hög DPI kan övre
  innehållet rullas; åtgärder, checkbox och status ligger utanför rullområdet.
  Tabellkolumner behåller läsbara minimibredder med horisontell rullning vid behov.
- Automatisk synk läser ingen filmetadata utan vald fil, parsade rader, giltig lokal
  session och registrerad karaktär. Filinnehållet valideras före ändringskontroll.
- Normalläge visar inga syntetiska karaktärer. Preview kör samma layout och
  renderer med minnesdata och blockerade nätverks-, profil- och credentialgränser.
- Medlemsantal saknar befintlig datakälla och visas som streck. Karaktärsantal
  kommer från det verkliga lokala parserresultatet.

## Kvarvarande visuella skillnader och overifierade krav

Ingen faktisk Windows-rendering har kunnat utföras: Linuxvärden saknar både
Tkinter och Windows-skrivbord. Därför finns ännu inga jämförelseskärmbilder och
ingen manuell screenshot-diff. Det visuella acceptanskriteriet är inte verifierat.

Native tester är uppdaterade för 1100×720, 1403×925, 900×650 och 800×600 vid
100/125/150 procent Tk-skala, inklusive kollapsad/expanderad editor och långa
statusmeddelanden. De är överhoppade här. Verklig Windows-DPI, fokusordning,
skärmläsare och GDI-skärmbildsexport måste också verifieras på Windows.

`clam` ger kantigare paneler, fält och knappar än Fluent. WoW-emblemet,
porträtten och de faktiska klassbilderna från referensen saknas som tillåtna
projektassets; befintligt geometriskt emblem och klassikoner används. Native
fönsterikon, fontutjämning och exakta proportioner är inte pixelmatchade.
Innehållet kan behöva rullas på små fönster vid hög DPI. Storleksargumentet anger
Tk:s klientyta; Windows titelrad och kant tillkommer i skärmbilden.

En säker förbättring är att tillföra licensierade bildresurser och granska ett
kompatibelt ttk-tema med rundade widgetelement. Detta kräver ingen ändring av
säkerhetsarkitektur eller byte av GUI-ramverk.

## Testresultat

- GUI: 21 tester, 20 godkända och 1 native Windows-test överhoppat.
- Preview: 6 tester, 5 godkända och 1 native Windows-matristest överhoppat.
- GUI-preferenser: 5 godkända.
- Receiver-inställningar: 4 godkända.
- SavedVariables/parser: 12 godkända.
- Windows-beta/säkerhetsgränser: 12 tester, 9 godkända och 3 Windows-test överhoppade.
- Credential vault: 4 tester, 3 godkända och 1 DPAPI-test överhoppat.
- DPAPI-klientintegration: 4 Windows-test överhoppade.
- OAuth-workflow: 33 tester, 32 godkända och 1 Windows/DPAPI-test överhoppat.

Totalt: **101 tester, 90 godkända, 11 plattformsberoende överhoppade**.
OAuth-testernas första sandboxkörning blockerades av socketrestriktionen;
omkörningen med beviljat tillstånd för lokala loopback-testservrar passerade.
Ingen produktionsport eller riktig OAuth-leverantör användes.

Python-kompilering och `git diff --check` passerade. Ingen EXE byggdes.
Startkommandon och BMP-export finns i `PREVIEW_WINDOWS_GUI.md`.
