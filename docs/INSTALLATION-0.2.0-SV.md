# Installationsguide: Version 2 / 0.2.0

**Under utveckling — ännu inte produktion.** Windows-installation, reparation,
avinstallation och omstart måste först verifieras i en isolerad testmiljö.
Denna guide beskriver avsett handhavande, inte ett godkänt installationsresultat.

## Installera och starta

1. Använd endast en kandidat med tillhörande kontrollerad SHA-256 och byggbevis.
   Testa först i ett separat standardkonto, `WLTInstallerTest`, i en disponibel VM.
2. Starta `WoWForeverLevelTracker-0.2.0-Setup.exe` som vanlig användare.
   Installationen använder `%LOCALAPPDATA%\Programs\WoWForeverLevelTracker`.
   Python behövs inte för den installerade appen.
3. Starta via Start-menyn. Installationsguidens val av WoW-mapp sparar endast
   ditt val. Det installerar inte ett addon i spelet. Avbryt valet om du bara
   testar klienten utan en spelinstallation.
4. SavedVariables-fältet är tomt första gången. Välj själv
   `GuildLevelTracker.lua` med Browse. Ett generiskt exempel är
   `C:\Games\World of Warcraft\_forever_\WTF\Account\ExampleAccount\SavedVariables\GuildLevelTracker.lua`.
   Din verkliga mappstruktur kan vara annorlunda. Välj inte addonets `Tracker.lua`.

## Anslut och synkronisera

Använd en av operatören godkänd testmottagare. `Edit private receiver` visar
adressinställningarna; ändring av mottagare byter till en separat profil.
Använd aldrig produktionsinloggning under installationstester.

Logga in med Discord och registrera den valda exempelkaraktären, exempelvis
`Character1` på `ExampleRealm`. Upprepa vid behov för `Character2`.
Klienten sparar uppgifter krypterat med Windows DPAPI för det aktuella
Windows-kontot. Kopiera inte profil eller inloggningsuppgifter mellan konton.

`Sync enrolled` skickar registrerade karaktärer. Slå på automatisk synkronisering
för att kontrollera filändringar var femte sekund. Spelet skriver vanligtvis
SavedVariables vid utloggning eller avslut; funktionen är inte realtidssynk under
spel. Efter tre misslyckade försök väntar klienten fem minuter och försöker igen.
Ett nytt giltigt filinnehåll startar en ny försöksomgång. En utgången
Discord-session stoppar inte synk med en fortfarande giltig karaktärstoken.

## Autostart, fel och avinstallation

Autostart aktiveras uttryckligen i klienten efter installation. Den använder
inloggningen för samma Windows-konto och öppnar ett vanligt fönster; stängt
fönster avslutar klienten. Tray/minimerad bakgrundsstart ingår inte i 0.2.0.
Automatisk synk måste också aktiveras och dess inställning sparas separat.

Vid saknad/ogiltig fil: välj filen igen och låt spelet skriva färdigt den.
Vid anslutningsfel: kontrollera mottagare och nätverk; försök manuellt eller
invänta nästa automatiska försök. Dela inte token eller profil i felrapporter.

Stäng appen inför reparation eller avinstallation. Samma installationsfil kan
användas för avsedd ominstallationsreparation, men måste verifieras på Windows.
Använd appens egen post i Windows Installerade appar för avinstallation.
Profil, SavedVariables och spelmappar ska bevaras. GuildOS är en separat
tredjepartsprodukt och hanteras aldrig av denna installerare.

Den detaljerade [testmatrisen](WINDOWS-INSTALLER-VERIFICATION.md) avgör om en
kandidat får godkännas. En lyckad kompilering räcker inte.
