# Immersive Classic 0.2.0 — testguide

**Under utveckling. Det finns ännu inget verifierat installationspaket från
detta arbete.** Använd bara ett separat standardkonto i den isolerade Windows-VM:n.
Autentisering och synk får testas mot en godkänd stagingmottagare, inte produktion.
Använd generiska exempel som Character1, Character2 och ExampleRealm.

## Installation och första start

När ett nativebyggt paket finns: kontrollera dess SHA-256 och tillhörande
byggbevis innan du kör Setup som vanlig användare. Installationsplatsen är
`%LOCALAPPDATA%\Programs\WoWForeverLevelTracker`. Python behövs inte för slutappen.
Autostart är förvald vid en ny installation; den kan avmarkeras. En befintlig
startpost för en annan installation ska lämnas kvar.

Öppna appen via Start-menyn. Välj operatörens godkända **stagingadress** via
`Edit private receiver` innan du klickar SIGN IN. Den historiska standardadressen
får inte användas för dessa tester. Inställningarna hör till den nya appens
`%LOCALAPPDATA%\WoWForeverLevelTracker`; gamla profiler kopieras inte automatiskt.

I Setup:

1. Logga in med ett godkänt Discord-testkonto. Verify and continue kontrollerar
   att en användbar session finns. Inga Discord-lösenord ska anges i appen.
2. Välj WoW-testmappen, installera det inkluderade addonet vid behov och välj
   SavedVariables med Find eller Browse. Fältet börjar tomt. Vid flera konton
   måste du själv välja fil. Ett generiskt exempel är
   `C:\Games\World of Warcraft\_forever_\WTF\Account\ExampleAccount\SavedVariables\GuildLevelTracker.lua`.
   Spelet kan behöva /reload, utloggning eller avslut för att skapa/spara filen.
3. Välj karaktär i guidens lista och bekräfta namn, realm och nivå innan
   registrering. Vänta på mottagarens svar innan du slutför guiden.

Save & continue later sparar steget. Back låter dig gå tillbaka. En utgången
session kräver ny SIGN IN. Karaktärsregistrering sker aldrig automatiskt bara
för att ett namn hittas i en fil. Högst fem aktiva registreringar tillåts enligt
det befintliga serverkontraktet.

## Synk och bakgrundsläge

Automatisk synk är på för en ny profil. Klienten inväntar stabilt filinnehåll och
skickar endast ändrade registrerade poster. Sync now fungerar även om automatisk
synk är avstängd. Last successful sync visar Never tills en faktisk lyckad
sändning har registrerats; ett fel räknas inte som framgång.

Vid Windows-inloggning startar den installerade appen dold i tray om autostart
är aktiverad. Manuell start visar fönstret. X döljer till tray när tray fungerar;
annars avslutar X appen så att ingen osynlig process blir kvar. Öppna med
dubbelklick eller Open, avsluta med Exit. Grönt betyder aktiv, gult väntan,
blått synk, rött åtgärdbart fel och neutralt avstängd automatik.

View details öppnar Settings → Diagnostics. Händelseloggen innehåller fasta
räknare/tidsstämplar, inte token eller råa serversvar. Lämna aldrig ut
Credential Manager-innehåll, DPAPI-filer eller riktiga SavedVariables i en felrapport.

## Addon och återställning

Settings → General kan installera eller uppdatera de inkluderade verifierade
addonfilerna. Okända eller ändrade filer stoppas för granskning. Andra addons,
SavedVariables och GuildOS hanteras inte. Installationen säger bara att filerna
är installerade; att spelet verkligen laddat rätt version måste verifieras separat.

Vid låsta filer avbryts operationen och tidigare egna filer återställs när det är
möjligt. Behåll backupen vars sökväg rapporteras vid fel. Om en extern ändring
hindrar säker återställning bevaras den och felet redovisas; tvinga inte över den.

## Avregistrering och avinstallation

Avregistrering kräver separat karaktärsbekräftelse och serverns svar. Saknad lokal
fil avregistrerar ingenting. Den ursprungliga ägarreservationen bevaras;
återregistrering av den inaktiva reservationen stöds ännu inte. En äldre mottagare
utan det nya staging-API:t avvisar åtgärden och lokal nyckel bevaras.

Avsluta appen med Exit före reparation/avinstallation. Använd appens egen post i
Windows Installerade appar. Två separata cleanup-val är **avmarkerade**:

- ta bort appens verifierade lokala inställningar, kontouppgifter och loggar;
- ta bort verifierade oförändrade GuildLevelTracker-filer.

Lämna dem avmarkerade för att bevara data inför återinstallation. Tyst
avinstallation bevarar båda. SavedVariables, okända filer, andra addons och
serverregistreringar ska alltid finnas kvar. Gamla externa profiler bevaras.
Windows-installation, repair, återinstallation, uppgradering och rollback måste
fortfarande verifieras innan denna kandidat kan godkännas.

## Kända begränsningar

Signerad appuppdatering, separata uppdateringskanaler och en autentiserad feed är
inte implementerade; en SHA-256 ensam bevisar inte utgivare. Cinzel ingår inte
som distribuerad font och används endast om installerad; annars används fallback.
Native tray/DPI/inloggning, riktig Forever-kompatibilitet och interaktiv staging-
Discord är fortfarande manuella acceptanskrav. Se
[hela krav- och testmatrisen](ISSUE-15-IMMERSIVE-CLASSIC.md).
