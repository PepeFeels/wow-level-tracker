# Felsökning – Pepe's Level Tracker 1.1.0

Den här guiden gäller den privata betan. Skicka aldrig lösenord, cookies,
Discord-ID, token, DPAPI-filer eller hela SavedVariables-filer till support.

## Klienten startar inte

- Starta klienten från Start-menyn som vanlig användare; använd inte **Run as
  administrator**.
- Om Windows varnar för att installationsfilen är osignerad, stoppa och verifiera
  SHA-256 med utgivaren via en separat betrodd kanal. Kringgå inte en varning du
  inte kan bedöma.
- Om en uppdatering eller avinstallation säger att programmet körs, avsluta det
  normalt från tray-menyn och försök igen. Ändra inte Run-registret manuellt.

## Inloggning och privat mottagare

- Kontrollera att Tailscale är anslutet till den överenskomna privata gruppen.
- Välj **Sign in with Discord** och slutför inloggningen i systemets webbläsare.
- Om inloggningen återkommer som utloggad, försök igen och kontrollera mottagarens
  status med gruppens administratör. Skicka inte credential-filer.
- Registrering kan nekas om Discord-kontot inte har rätt medlemskap eller om
  karaktären redan är registrerad. Följ det visade meddelandet; skapa inte en
  andra registrering för att kringgå det.

## Addon och SavedVariables

- Välj rätt WoW Forever-installation och fil, till exempel
  `...\WTF\Account\Account1\SavedVariables\GuildLevelTracker.lua`.
- Kontrollera i spelets addonlista att `GuildLevelTracker` är aktiverat.
- Addonets faktiska laddning och kompatibilitet med aktuell WoW Forever-version
  är inte verifierad. Ett lyckat filkopieringstest bevisar inte spelkompatibilitet.
- Installera inte addonet över en okänd eller modifierad `GuildLevelTracker`
  mapp. Bevara alla andra addons och SavedVariables.

## Synkronisering

- Automatisk synk är en inställning, inte en omedelbar uppladdning. En karaktär
  måste vara registrerad och den valda filen måste ha en stabil ny snapshot.
- Kontrollera klientens status och vald fil. Stäng av autosynk i Settings om du
  inte vill skicka framtida ändringar.
- Testa inte med riktiga karaktärsdata under felsökning. Använd syntetiska data.

## Avinstallation och data

- Stäng klienten normalt före avinstallation.
- Standardavinstallation tar bort produktprogrammet men bevarar Qt-profilen,
  SavedVariables och spelmappar. Extra rensningsval är uttryckliga och frivilliga.
- Kontakta utgivaren om en ownership- eller reparse-varning visas. Ta inte bort
  markeringsfiler eller okända registerposter för att kringgå skyddet.

För support: ange versionsnummer, teststeg och sanerat felmeddelande. Ta bort
kontonamn och lokala sökvägar innan du delar diagnostik.
