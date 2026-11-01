# Pepe's Level Tracker 1.1.0 – användarguide

**Status:** Privat beta för en begränsad, känd mottagargrupp. Den aktuella
installationsfilen är osignerad och inte en offentlig release. Följ bara
[installationsguiden](INSTALLATION-1.1.0-SV.md) när utgivaren har delat fil och
kontrollsumma via den betrodda privata kanalen.

## Första starten

Efter installation öppnas klientens första-start. En ny profil har
automatisk synkronisering påslagen som standard. Synk kräver ändå att du loggar
in, uttryckligen registrerar en karaktär och väljer dess SavedVariables-fil.
Du kan stänga av autosynk i Settings. Repair/uppgradering ska behålla det
tidigare ON/OFF-valet.

## Discord-inloggning

1. Välj **Sign in with Discord**. Klienten öppnar Discord i systemets webbläsare.
2. Granska vilket konto klienten visar efter återkomst.
3. Logga ut via **Log out** när du vill rensa den lokala webbsessionen. Karaktärstoken är separata och påverkas enligt klientens uttryckliga funktion.

Inloggning är inte samma sak som karaktärsregistrering. Registrera bara karaktärer du äger och följ mottagarens bekräftelse. Ange aldrig lösenord eller token i klienten, supportärenden eller loggar.

## WoW Forever och addonet

1. Välj **Find WoW installations** eller bläddra till installationen. Om flera mappar hittas ska du välja rätt installation själv; klienten får inte gissa.
2. Välj SavedVariables-filen `GuildLevelTracker.lua` som hör till rätt WoW-konto.
   Exempel: `...\WTF\Account\Account1\SavedVariables\GuildLevelTracker.lua`.
   Karaktären kan exempelvis heta `Character1`; använd dina egna namn i klienten.
3. Välj uttryckligen **Install addon** efter att installationsvägen verifierats.
   Klienten lägger tilläggets två produktfiler i
   `<WoW Forever>\Interface\AddOns\GuildLevelTracker`.
4. Aktivera `GuildLevelTracker` i spelets addonlista och starta spelet. Addonet sparar en lokal snapshot i SavedVariables; det synkroniserar inte själv med Discord.
5. Registrera den valda karaktären i klienten. Automatisk synkronisering kan
   skicka ändringar först när SavedVariables har uppdaterats och karaktären har
   en registrerad token. Addonet kontaktar inte Discord och laddning i den
   faktiska WoW Forever-klienten är ännu inte verifierad.

Addonhanteringen ska bara ändra de verifierade GuildLevelTracker-filerna. Den ska bevara okända eller modifierade filer och alla andra addons. SavedVariables kopieras eller raderas aldrig av installation, uppdatering eller avinstallation.

## Synkronisering

Manuell synkronisering finns i Overview. Automatisk synkronisering väntar på en stabil ändring av den valda SavedVariables-filen och skickar endast registrerade karaktärer. Den är inte livesynk medan du spelar. Om filen inte har sparats, karaktären inte är registrerad eller ett fel inträffar ska klienten visa status i stället för att ange att synk lyckades.

## Uppgradering och avinstallation

Installera bara en verifierad Qt-version med samma Qt-produktidentitet. Tk/0.2.0
är en separat installation. Äldre lokala preferenser kan återanvändas utan att
gamla filer ändras; autentiseringsuppgifter importeras inte automatiskt. Du kan
behöva logga in igen. Standardavinstallation bevarar Qt-profilen och
SavedVariables. Extra avinstallationsval är frivilliga.

## Felsökning

- **Kontot visas som utloggat:** logga in igen; öppna eller skicka inte tokenfiler.
- **SavedVariables saknas:** välj filen som WoW faktiskt skriver för rätt konto. Starta och avsluta spelet så addonet får spara data.
- **Installation eller addon visas som Unknown:** välj katalogen manuellt och låt klienten verifiera den. Ändra inte mappar för att kringgå varningen.
- **Synk misslyckas:** kontrollera mottagarstatus och nätverk i klienten. Testa inte registrering mot produktion.
- **Avinstallation stannar:** stäng klienten normalt och försök igen. Ändra inte ägarskapsmarkörer eller ta bort okända filer för att kringgå kontrollen.
- **Inloggning eller synk når inte mottagaren:** kontrollera att Tailscale är
  anslutet till den privata målgruppen och att Discord-inloggningen är aktiv.
  Ändra inte mottagarinställningar eller försök nå servern via publik internet.

## Säkerhets- och statusinformation

Beta-installationsfilen är osignerad. Kontrollera SHA-256 via en separat betrodd
kanal; en hash bekräftar integritet men inte utgivaridentitet. Rapportera
versionsnummer och sanerat felmeddelande, aldrig lösenord, cookies, Discord-ID,
token eller hela profilfiler.
