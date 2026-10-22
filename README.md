# WoW Forever Level Tracker

**Se dina WoW Forever-karaktärer och följ guildens levling direkt i Discord.**

WoW Forever Level Tracker är ett verktyg för vår guild som samlar karaktärer, klasser och nivåer i en gemensam översikt. Varje spelare kan ha flera karaktärer knutna till sitt Discord-konto. Målet är att det ska vara enkelt att komma igång och att levelinformationen ska uppdateras utan att spelarna behöver skriva in sina nivåer manuellt.

> **README för den färdiga versionen.** Den här sidan beskriver det **planerade användarflödet när projektet är lanseringsklart**. Den betyder inte att installeraren, Discord-kopplingen eller automatisk uppdatering redan finns tillgänglig. Före release ska alla instruktioner testas mot den faktiska utgåvan och eventuella platshållare nedan ersättas.

## Innehåll

1. [Så fungerar det](#så-fungerar-det)
2. [Vad behöver jag?](#vad-behöver-jag)
3. [Installation – steg för steg](#installation--steg-för-steg)
4. [Koppla dina karaktärer till Discord](#koppla-dina-karaktärer-till-discord)
5. [Så uppdateras din level](#så-uppdateras-din-level)
6. [Vanliga problem](#vanliga-problem)
7. [Vanliga frågor](#vanliga-frågor)
8. [Säkerhet och integritet](#säkerhet-och-integritet)
9. [För utvecklare](#för-utvecklare)

## Så fungerar det

Level Tracker är tänkt att visa en gemensam **Guild Levels-panel** i Discord:

- Dina karaktärer visas under ditt Discord-namn.
- Varje karaktär visas med **namn, klass och level**.
- Flera karaktärer kan tillhöra samma spelare.
- En progressbar ger en snabb översikt över levelresan mot 60.
- Guilden kan se hur många karaktärer och spelare som deltar.
- Panelen visar när informationen senast uppdaterades.

Designen är inspirerad av **World of Warcraft Classic**: mörkblå paneler, diskreta gulddetaljer och en lättläst tabell.

| Spelare | Karaktär | Klass | Level |
|---|---|---|---:|
| User1 | Character1 | Druid | 21 |
| User1 | Character2 | Hunter | 12 |
| User2 | Character3 | Priest | 28 |
| User3 | Character4 | Warrior | 34 |
| User3 | Character5 | Rogue | 18 |

*Tabellen är exempeldata och visar inga verkliga medlemmars aktuella nivåer.*

**Designreferens:** [Guild Levels – godkänd designmall](docs/GUILD-LEVELS-DESIGN.md)

## Vad behöver jag?

För den planerade Windows-versionen:

- En Windows-dator där du spelar World of Warcraft / WoW Forever.
- En fungerande installation av den spelversion som stöds av den aktuella Level Tracker-utgåvan.
- Ett Discord-konto och medlemskap i guildens Discord-server.
- En internetanslutning för att rapportera uppdateringar.
- Level Tracker-klienten från projektets officiella GitHub-release.

**Vid release:** Den exakta listan över stödda Windows-versioner, installationer och eventuella krav på WoW-addon ska bekräftas här.

## Installation – steg för steg

### 1. Ladda ner Level Tracker

Öppna den officiella sidan:

**[WoW Forever Level Tracker – Releases](https://github.com/PepeFeels/wow-level-tracker/releases)**

Välj den senaste **stabila** versionen och ladda ner Windows-paketet som anges i releaseinformationen.

> Ladda inte ner en slumpmässig ZIP-fil från någon annan webbplats eller ett privat Discord-meddelande. Använd den officiella releasen.

### 2. Installera programmet

Öppna den nedladdade filen och följ installationsanvisningarna för just den versionen.

**Innan publicering behöver vi ange exakt filnamn, installationssteg och hur Windows säkerhetsvarningar ska hanteras.** Dessa detaljer ska komma från den verkliga byggda och testade Windows-versionen – inte från ett antagande om att det finns en `.exe` eller installerare.

### 3. Kontrollera din WoW-installation

Level Tracker måste hitta rätt WoW-installation och karaktärsdata.

När klienten är klar ska den antingen hitta installationen automatiskt eller erbjuda ett tydligt sätt att välja rätt mapp. Om flera WoW-installationer eller konton finns ska användaren välja rätt i stället för att programmet gissar.

WoW:s SavedVariables finns normalt under spelets `WTF/Account/.../SavedVariables`. Vilken katalog som gäller kan bero på spelversion och installation. **Flytta eller ändra inte SavedVariables-filer manuellt** om det inte uttryckligen står i den färdiga installationsguiden.

### 4. Koppla Discord-kontot

Följ kopplingsflödet som meddelas i guildens Discord-server när den färdiga versionen släpps.

Kopplingen ska se till att **rätt spelare äger rätt karaktärer**. Följ instruktionerna i klienten eller guildens officiella kanal och håll eventuella engångskoder och tokens privata.

**Före lansering:** Skriv här det exakta, verifierade Discord-kommandot eller länken och vad spelaren faktiskt ska trycka på. Inget kommando är fastställt i denna README.

### 5. Kontrollera att det fungerar

1. Starta WoW och logga in på en karaktär.
2. Utför den uppdateringsåtgärd som anges i den färdiga klientens instruktioner (om det behövs).
3. Kontrollera att rätt **karaktär, klass och level** syns under ditt namn i guildens Level Tracker-kanal.
4. Om karaktären saknas, följ felsökningen nedan.

## Koppla dina karaktärer till Discord

Målet är att du ska kunna samla en eller flera karaktärer under samma användare.

Exempel:

```text
User1
  Character1 · Druid  · Level 21
  Character2 · Hunter · Level 12
```

En karaktär får bara kopplas till rätt ägare. Kopplingen får inte göras enbart genom att skriva någon annans namn. Vid byte av konto, ominstallation eller förlorad koppling ska det finnas ett säkert återställningsflöde.

## Så uppdateras din level

När integrationen är färdig ska klienten läsa den levelinformation som spelet eller det godkända tillägget sparar lokalt och rapportera den via projektets mottagare. Discord-panelen uppdateras därefter med de nya nivåerna.

Hur snabbt en uppdatering syns beror på hur spelet sparar data, hur klienten körs och hur ofta servern uppdaterar panelen. **Något exakt liveintervall utlovas inte här**; detta dokumenteras först efter verifierade tester.

Progressfältet i designmallen anger ungefär **level / 60**, inte procent av aktuell XP mot nästa level.

## Vanliga problem

<details>
<summary>Min karaktär syns inte i Discord</summary>

Kontrollera att du har kopplat rätt Discord-konto och karaktär. Starta WoW och kontrollera att den aktuella klientversionen stöder din installation. Se även efter felmeddelanden i klienten. Kontakta en guildadministratör om problemet kvarstår.
</details>

<details>
<summary>Programmet hittar inte World of Warcraft</summary>

Kontrollera var spelet är installerat och att rätt spelversion är vald. Om du har flera WoW-installationer eller konton ska du använda den färdiga klientens funktion för manuellt val, när den finns.
</details>

<details>
<summary>Min level är gammal</summary>

Kontrollera att klienten körs och att den senaste spelinformationen har sparats enligt instruktionerna för din version. Ge sedan servern tid att behandla uppdateringen. Hur ofta detta sker anges i den slutliga releaseguiden.
</details>

<details>
<summary>Jag har flera karaktärer</summary>

De ska kunna visas under samma Discord-användare, förutsatt att varje karaktär är korrekt registrerad och kopplad. Upprepa det officiella kopplingsflödet för ytterligare karaktärer om det krävs.
</details>

<details>
<summary>Jag har bytt dator eller installerat om Windows</summary>

Följ den verifierade återanslutningsprocessen för den slutliga versionen. Dela inte gamla tokens, kopplingskoder eller privata konfigurationsfiler med någon annan.
</details>

## Vanliga frågor

**Behöver jag hålla Discord öppet?**  
Det slutliga svaret beror på hur kopplingen och bakgrundsuppdateringen implementeras. Discord-kontot behövs för ägarskap och för att se guildpanelen.

**Behöver jag uppdatera min level manuellt?**  
Målet är automatisk rapportering från klienten. Exakt utlösning och intervall fastställs i releaseinformationen.

**Kan jag ha flera karaktärer?**  
Ja, designen och den planerade användarmodellen stödjer flera karaktärer per spelare.

**Fungerar detta på Linux eller macOS?**  
Den planerade spelarklienten är för Windows. Stöd för andra system är inte bekräftat.

**Kan alla se mina karaktärer?**  
Karaktärer som visas i den gemensamma Discord-panelen kan ses av personer med åtkomst till den kanalen. Eventuella integritetsinställningar ska dokumenteras vid lansering.

## Säkerhet och integritet

- Ladda bara ner från projektets officiella GitHub-release.
- Dela aldrig privata tokens, engångskoder eller lösenord i Discord.
- Publicera inte `server.env`, `client_tokens.json`, SavedVariables eller privata loggfiler.
- Skicka aldrig verkliga karaktärs- eller kontouppgifter till testmiljöer utan uttrycklig information och godkännande.
- Rapportera buggar utan att bifoga hemliga uppgifter.

Level Tracker är ett communityprojekt och är inte en officiell produkt från Blizzard Entertainment eller WoW Forever.

## För utvecklare

Repositoryt innehåller utvecklings- och testmoduler. De ska **inte** användas som en publik installerare:

- `windows/install_selection.py` – säker validering av WoW-installationsväg.
- `windows/check_installation.py` – skrivskyddad kontroll av vilken SavedVariables-fil som skulle väljas.
- `windows/level_client_candidate.py` – Windows-kandidat för tokenmigrering, inte produktionssatt.
- `receiver/isolated_receiver.py` – isolerad HTTP-testmottagare.
- `tests/` – tester med syntetiska uppgifter.
- `docs/DEPLOYMENT-SAFETY.md` – skyddsregler för deployment.

**Utveckling och test är inte produktion.** Ändra inte den körande Ubuntu-mottagaren, Discord-boten, databasen eller Windows-installationer utan en separat, godkänd och testad driftsättning.

### Att färdigställa innan README kan betraktas som publiceringsklar

- [ ] Publicera en testad stabil Windows-release.
- [ ] Bekräfta exakta systemkrav och filnamn.
- [ ] Beskriv det verkliga installationsflödet med verifierade steg.
- [ ] Dokumentera det exakta och säkra Discord-kopplingsflödet.
- [ ] Fastställ hur och när karaktärsdata läses och rapporteras.
- [ ] Dokumentera uppdateringsintervall och eventuell avinstallationsprocess.
- [ ] Testa instruktionerna på en ren Windows-installation.
- [ ] Ta bort detta förhandsmeddelande när ovanstående är uppfyllt.

---

**Projekt:** [PepeFeels/wow-level-tracker](https://github.com/PepeFeels/wow-level-tracker)  
**Designspecifikation:** [docs/GUILD-LEVELS-DESIGN.md](docs/GUILD-LEVELS-DESIGN.md)
