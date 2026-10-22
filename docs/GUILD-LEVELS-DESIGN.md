# Guild Levels — godkänd designmall (v1.0)

**Projekt:** [PepeFeels/wow-level-tracker](https://github.com/PepeFeels/wow-level-tracker)  
**Status:** Godkänd visuell referens, **inte** ett uppdrag att ändra aktiv tracker eller GuildOS.  
**Beslut:** 2026-10-22  
**Räckvidd:** Dokumentation och framtida bildrendering. Ändra inte receiver, Windows-klienter, tester, deployment, befintlig datamodell eller fungerande tjänster utan separat instruktion.

## Visuellt mål

En ren, lättläst guildpanel inspirerad av **World of Warcraft Classic**. Bilden i projektkonversationen med **5 ägare och 8 karaktärer** är den godkända visuella förlagan. Bevara dess uttryck: mörk marinblå subtil sten/tyg-struktur, tunn ornamenterad guldram, guldpräglad rubrik, diskret Alliance-liknande vattenstämpel (endast om grafiska rättigheter/tillgångar tillåter), blå grupperingsrader, mörka karaktärsrader och gröna progressionstaplar. Ingen modern neon, stora glas-effekter, onödiga animationer eller överdrivna dekorationer.

**Viktigt:** Konceptbilden är en inspirations-/layoutreferens, inte en pixelperfekt specifikation. Koden får inte kräva bildgenerering eller externa konsttillgångar för att fungera.

## Layout

- Lång, dynamisk bild med **en tabell** och grupper per Discord-ägare.
- Överst stor guldrubrik `GUILD LEVELS` och mindre underrubrik `LEVEL TRACKER`.
- Kolumnhuvud: `CHARACTER`, `CLASS`, `LEVEL`, `PROGRESS TO 60`.
- Varje ägare: egen mörkblå, guldkantad banderoll med liten guldmedaljong/cirkel till vänster och ägarnamnet i guld.
- Under varje ägare ligger **en eller flera** karaktärsrader med namn, klass (gärna liten klassikon), gul leveltext (`Lv. 21`) och grön progressbar. Samma kolumnposition på alla rader.
- Sidfot: `CHARACTERS: N | OWNERS: M` till vänster; `UPDATED YYYY-MM-DD HH:MM` till höger, svensk lokal tid (`Europe/Stockholm`).
- Tillräckligt med luft runt text, konsekventa marginaler och subtila separatorer. Öka bildhöjden baserat på antal ägare/karaktärer. Säkra maximala bilddimensioner/filstorlek för Discord; paginera vid större guild.
- Dolda/långa namn ska trunkeras på ett kontrollerat sätt, utan överlapp eller bortklippt level/progress.
- Håll text stor nog för förhandsgranskning i Discord; testa på mobil.
- Designen visar **sammanlagt antal unika ägare och karaktärer**, inte antal rader inklusive ägarrubriker.

## Preliminär färgpalett (anpassas visuellt efter referensbilden)

| Roll | Hex | Kommentar |
|---|---|---|
| Yttre bakgrund | `#09111E` | Mycket mörk blå/svart |
| Inre panel | `#101A29` | Subtil textur |
| Ägarbanderoll | `#0D2949` | Blå, lågmäld lyster |
| Karaktärsrad | `#111D2B` | Kontrast mot bakgrund |
| Guld text/kanter | `#DDB45A` | Dämpat Warcraft-guld |
| Sekundära kanter | `#6F5939` | Gammal brons |
| Primär text | `#ECE9DF` | Varm off-white |
| Sekundär text | `#A7ADBB` | Ljus skiffer |
| Progress fyllning | `#50B879` | Grön |
| Progress spår | `#303B4B` | Kolgrå |

Använd helst ett klassiskt serif-typsnitt till titel/ägarnamn, en tydligt läsbar serif eller sans till tabellvärden och konsekvent vikthierarki. Distribuera inte upphovsrättsligt skyddade speltypsnitt eller konstfiler utan rättigheter.

## Godkänd simulering: 5 ägare, 8 karaktärer

*Endast demodata – ska inte skrivas över verkliga användares uppgifter.*

| Ägare | Karaktär | Klass | Level | Andel av level 60 (illustrativ) |
|---|---|---|---:|---:|
| Pepe Feels | Womba | Druid | 21 | 35 % |
| Pepe Feels | Pepe | Hunter | 12 | 20 % |
| Luna Shade | Moonpaw | Priest | 28 | 47 % |
| Grim Oak | Barkhide | Warrior | 34 | 57 % |
| Grim Oak | Thorn | Rogue | 18 | 30 % |
| Frost Ember | Chillleaf | Mage | 25 | 42 % |
| Frost Ember | Ashvale | Paladin | 9 | 15 % |
| Stonebrook | Riverpaw | Shaman | 31 | 52 % |

- Exempel-fotrad: `CHARACTERS: 8 | OWNERS: 5`.
- Bildens progressfält är **illustrativa** nivåandelar, ungefär `level / 60` för dessa exempel.
- En verklig XP-baserad progressindikator är en separat funktion och kräver faktisk XP-data. Märk inte level-andel som aktuell XP-progress.
- Levelgränsen 60 gäller designreferensen; konfigurera om faktiska projektregler skiljer sig.

## Datamodell och framtida integration

Föreslagen presentationsmodell (ej ett krav på befintligt lagringsformat):

```json
{
  "owners": [
    {
      "discord_user_id": "example-user-id",
      "display_name": "Pepe Feels",
      "characters": [
        {"name": "Womba", "class": "Druid", "level": 21},
        {"name": "Pepe", "class": "Hunter", "level": 12}
      ]
    }
  ],
  "updated_at": "2026-10-22T19:40:00+02:00"
}
```

Använd stabila Discord-ID:n för ägarskap när de finns. Namn och klasser är visningsfält. Följ **befintlig** mottagare, datakälla, identitetsmodell och behörighetsregler i `wow-level-tracker`; denna design kräver ingen ny bot, inget nytt Discord-kommando och ingen ny backend.

## Kvalitetskrav inför eventuell framtida implementation

1. Ingen ändring av befintlig tracker utan uttryckligt uppdrag.
2. Samma utseende för 1, 5, 10 och 50 ägare (med pagination vid behov).
3. Alla kolumner förblir raka, oavsett långa namn och antal karaktärer.
4. Inga hemligheter/tokens eller verkliga Discord-ID:n i referensdata.
5. Korrekt svensk tidszon och antal karaktärer/ägare.
6. Ingen liveuppdatering behövs för att godkänna denna visuella mall.
7. Vid senare implementation: isolera renderer från datainsamling; behåll existerande kontrakt och tester.

## Beslut och gränser

- **Detta är designmallen för** `PepeFeels/wow-level-tracker`.
- **Detta är INTE** en instruktion att arbeta på GuildOS Level Tracker separat.
- **Detta ska INTE** läggas i eller integreras med `PepeFeels/Wow-forever-countdown`.
- Den felplacerade försöksgrenen `feature/guildos-level-tracker` i countdown-repot är ett separat städärende och ska inte slås ihop.
