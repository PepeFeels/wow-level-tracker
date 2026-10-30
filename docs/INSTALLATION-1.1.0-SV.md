# Windows-installation och verifiering

**Status: BLOCKED — MANUAL VERIFICATION REQUIRED.** Ingen verifierad Windows-installerare för v1.1.0 finns ännu. Versionen i programkällan är fortfarande 0.2.0. Kör inte en gammal beta-zip som om den vore v1.1.0.

Den här guiden dokumenterar användarflödet och kraven för en framtida verifierad installerare. Den är inte ett påstående om att installation, staging eller spelkompatibilitet har testats.

## Avsedd användning när en verifierad installerare finns

1. Hämta installeraren och kontrollera SHA-256 mot den publicerade kontrollsumman och utgivarens signatur när sådan finns.
2. Kör som vanlig Windows-användare. Produkten ska installeras per användare utan administratörsrättigheter.
3. Starta WoW Forever och aktivera addonet `GuildLevelTracker`. Addonet sparar en lokal snapshot när WoW skriver SavedVariables, vanligen vid utloggning eller avslut.
4. Starta Level Tracker och välj rätt `GuildLevelTracker.lua` under `WTF\Account\<konto>\SavedVariables`. Har du flera WoW-konton ska du själv välja rätt fil.
5. Anslut via Discords webbläsarflöde. Granska kontot som visas. Registrera bara karaktärer du själv äger; mottagaren ska bekräfta registreringen innan synkronisering.
6. Automatisk synkronisering ska kräva ett tydligt val. Den skickar endast ändringar för registrerade karaktärer efter att SavedVariables-filen har sparats. Det är inte livesynk under spel.
7. Autostart är ett val för den aktuella Windows-användaren. Avinstallation ska ta bort endast programmets egna filer och dess verifierade autostartpost.

## Uppdatering och avinstallation

Använd endast en installerare med samma verifierade produktidentitet. Testad reparations- eller uppgraderingsfunktion måste dokumenteras för den specifika versionen; en ominstallation av samma version bevisar inte uppgradering. Avinstallation ska bevara användarprofil, WoW-filer, SavedVariables och alla andra addons. GuildOS får aldrig installeras, ändras, migreras eller avinstalleras av denna produkt.

## Acceptans före vanlig användning

Kör på separat standardkonto `WLTInstallerTest` eller en återställningsbar, isolerad Windows 10/11 x64-VM med enbart syntetiska testfiler. Använd aldrig riktiga registreringar eller riktiga spel-/GuildOS-filer i destruktiva tester.

- Bygg med den låsta Windows-toolchainen och en oberoende verifierad Inno Setup-kompilator; behåll provenance och SHA-256.
- Kör full källkodssvit och fryst Windows-app utan oförklarade fel eller obligatoriska skippar.
- Verifiera vägran för främmande mål och okänd ägarskap, länkar/junctions, samt bevarande av syntetiska främmande filer.
- Verifiera nyinstallation, GUI/DPI, Discord-staging, registrering, nivåsynk till stagingpanelen, autostart efter inloggning/omstart, reparation, riktig uppgradering och avinstallation.
- Spara loggar och markera varje ej utfört kritiskt test **BLOCKED — MANUAL VERIFICATION REQUIRED**.

Se [Windows installer verification](WINDOWS-INSTALLER-VERIFICATION.md) och [roadmapen](PRODUCT-ROADMAP.md) för förberedelser och aktuell evidens. Ingen av dessa acceptanspunkter får markeras godkänd utifrån antaganden eller enbart kompilering.
