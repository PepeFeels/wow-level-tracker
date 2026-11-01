# Installera Pepe's Level Tracker 1.1.0 (privat beta)

Den här versionen är avsedd för en begränsad grupp personer som ägaren känner.
Klienten använder den befintliga privata Tailscale-mottagaren. Den ska inte
distribueras till en offentlig publik.

## Innan du börjar

- Använd endast installationsfilen från den betrodda privata distributionskanalen.
- Jämför filens SHA-256 med värdet som delats separat av utgivaren. Hashen visar
  att filen inte ändrats; den bevisar inte vem som byggt den.
- Installationsfilen i denna kandidat är inte Authenticode-signerad. Om Windows
  visar en säkerhetsvarning du inte kan verifiera, avbryt och kontakta utgivaren.
- Du behöver en normal Windows 11 x64-användare och Tailscale-åtkomst till den
  privata mottagaren. Kör inte installationen som administratör.
- Skapa eller använd bara en WoW Forever-profil som du själv ansvarar för.

## Installation

1. Stäng spelklienten och kör `PepeLevelTrackerQt-1.1.0-Setup.exe` som vanlig
   användare. Installationen sker i din användarprofil och ska inte begära
   administratörsbehörighet.
2. Låt standardvalet för autostart vara markerat om du vill att klienten ska
   starta i bakgrunden när du loggar in. Du kan ändra valet senare i Settings.
   En uppdatering/reparation ska behålla ditt tidigare val.
3. Avsluta installationsguiden. Klienten öppnar första-starten.
4. Välj WoW Forever-installationen genom **Find WoW installations** eller
   **Browse**. Kontrollera sökvägen innan du fortsätter.
5. Välj SavedVariables-filen för rätt spelkonto, exempelvis
   `...\WTF\Account\Account1\SavedVariables\GuildLevelTracker.lua`.
6. Välj uttryckligen **Install addon**. Klienten lägger endast tilläggets
   `GuildLevelTracker.toc` och `Tracker.lua` i
   `Interface\AddOns\GuildLevelTracker`. Den ska bevara andra addons och
   SavedVariables.
7. Addonet är en beta och dess kompatibilitet med den aktuella WoW Forever-
   klienten är inte verifierad. Installera det bara om du accepterar detta och
   kan återställa en egen säkerhetskopia. Kontrollera addonlistan med en
   testkaraktär; använd inte riktiga SavedVariables som testfixtur. Se
   [användarguiden](USER-GUIDE-1.1.0-SV.md).

## Första synkroniseringen

Logga in med **Sign in with Discord**. Registrera sedan endast en karaktär du
äger och följ bekräftelsen. En ny profil har automatisk synkronisering påslagen
som standard; den skickar inte något förrän en karaktär är registrerad och en
stabil ändring i vald SavedVariables-fil upptäcks. Synkronisering sker inte
kontinuerligt medan du spelar.

Den privata mottagaren kräver Tailscale och sina vanliga autentiserings- och
behörighetskontroller. Lägg aldrig token, lösenord eller API-nyckel i en fil,
supportfråga eller logg.

## Uppdatering och avinstallation

Kör en verifierad Qt 1.1.0-installationsfil som samma användare. Tk 0.2.0 är en
separat produktinstallation. Autostartens befintliga ON/OFF-val ska bevaras.

Standardavinstallation tar bort programfiler och Qt-autostart men bevarar
Qt-profilen, SavedVariables och spelmappar. Avinstallationsdialogens extra
rensningsval är frivilliga; välj dem endast om du förstår vilka ägda data som
tas bort. Andra addons, GuildOS och SavedVariables hanteras aldrig av produkten.
