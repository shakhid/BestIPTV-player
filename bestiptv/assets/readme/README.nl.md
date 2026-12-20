# Best IPTV

Een speler voor M3U IPTV-afspeellijsten voor Windows. Versie 1.2.0.
Hij opent een afspeellijst uit een bestand of via een directe link, toont de XMLTV-gids (uit de
afspeellijst of uit externe bronnen) en archief en spoelen voor zenders met catchup.

## Gegevens en privacy

- **De app verzamelt niets**: geen eigen servers, geen accounts, analyse, telemetrie of het
  verzenden van rapporten. Het foutenlogboek blijft op uw computer (`%APPDATA%\BestIPTV`).
- Netwerktoegang: streams, logo's en de gids uit uw afspeellijst; afspeellijsten en XMLTV-adressen
  die u zelf hebt ingevoerd; videolan.org (downloaden en controleren van de meegeleverde VLC).
- Best IPTV bevat en verkoopt geen zenders: het is een speler voor uw eigen afspeellijst.

## Uiterlijk

Een eigen titelbalk met zoeken (Ctrl+K), een balk „Zenders / Favorieten / Recent”, zenderkaarten met het huidige
programma en de voortgang, de video met een bedieningsbalk erboven, kaarten „Nu / Straks”, een programmagids per dag
en een volledigschermmodus met een zenderstrook (←/→ wisselen van zender, ↑/↓ het volume; de balken verdwijnen na 3 s
zonder muisbeweging — instelbaar van 0,5 tot 5 s bij „Instellingen → Balk verbergen na”).
In het venster verdwijnen de bedieningsbalk en de labels „● LIVE” / zendernaam ook: zolang de muisaanwijzer boven de
video staat, zijn ze altijd zichtbaar; verlaat de aanwijzer de video, dan verdwijnen ze na dezelfde tijd en komen
meteen terug als hij terugkeert. Ze verdwijnen niet zolang de video gepauzeerd is (of er geen zender is gekozen), een
menu van de balk (audio, kwaliteit…) open is, een schuifregelaar wordt versleept of de aanwijzer op de balk zelf
staat; spelertoetsen (pijlen, spatie, Backspace) tonen de balk gedurende die tijd. Om de balk in het venster altijd
zichtbaar te houden: „Instellingen → Balk in het venster niet verbergen” (in volledig scherm verdwijnt de balk zoals
gewoonlijk). „Beeld-in-beeld” is er ook. In een smal venster verdwijnt het paneel „Programma” automatisch en worden
bijkomstige knoppen (volume, PiP, beeldverhouding) op de bedieningsbalk verborgen.
Het venster wordt geminimaliseerd en hersteld met een klik op het pictogram in de Windows-taakbalk, met
systeemanimaties, schaduw en vastklikken aan de schermranden (de eigen titelbalk blijft). In volledig scherm heeft de
balk dezelfde knoppen als in het venster: „LIVE”, volume, beeldverhouding, beeld-in-beeld, audio, ondertitels,
kwaliteit (plus „Programma”); bij een smal scherm wordt het volume als laatste verborgen.
De bedieningsbalk en de zenderstrook zijn halfdoorzichtig (standaard 20 %): de transparantie van elk wordt apart
ingesteld bij „Instellingen → Balken over de video”, van 0 % (ondoorzichtig) tot 80 %, met directe voorvertoning.
Alleen de achtergrond wordt doorzichtig — knoppen en tekst blijven scherp. Daarvoor zijn de balken randloze aparte
vensters die bij het hoofdvenster horen (VLC tekent de video in een eigen Windows-venster, gewone widgets schijnen
daar niet doorheen): ze liggen altijd boven de video, bewegen en minimaliseren samen met het programma en nemen nooit
de focus. De achtergrond in volledig scherm is zwart, zonder Windows-rand — op laptops met 125–150 % schaling blijft
er geen lichte streep aan de randen.
Rechtsboven staat de avatar: een cirkel met kleurverloop en de eerste letter van de naam van
de afspeellijst; elke afspeellijst heeft zijn eigen vaste kleur.
Het programma draait als één exemplaar: opnieuw starten (snelkoppeling, Startmenu, exe) opent geen tweede kopie, maar
toont het al geopende venster en haalt het naar voren, ook een geminimaliseerd venster. Als de vorige kopie net
afsluit (het venster is weg, maar het proces stopt nog de VLC-stream — tot enkele seconden), antwoordt ze „ik sluit
af”, en de nieuwe start wacht erop en opent het venster zelf: het programma opent de eerste keer. De vergrendeling
„één kopie” wordt vrijgegeven zodra het venster gesloten is; een vastgelopen kopie die niet reageert, hindert de
start ook niet.
Het hoofdmenu (compact, regels van 30 px): een kop met avatar, naam van de afspeellijst en bron; items met pictogrammen, de
sneltoets als één label rechts („Ctrl P”); het gemarkeerde item (muis of pijlen) is blauw. „Info” → „Beschrijving
(README)…” — precies deze tekst in het programma, met zoeken (Ctrl+F, Enter — volgende).
Het instellingenvenster is compact: twee kolommen (links — bron, uiterlijk, balken over de video; rechts —
afspelen, programma en toegang), zonder titelbalk — het is op elke vrije plek te slepen.
Het hoofdmenu (avatar rechtsboven) en het instellingenvenster zijn ondoorzichtig; hun schaduw en afgeronde hoeken
zijn die van het systeem, zoals bij vensters en menu’s van Windows 11 (in Windows 10 — een systeemschaduw, rechte
hoeken).

De lettertypen Inter (een build met hinting voor Windows) en JetBrains Mono zijn ingebouwd (licentie SIL OFL; de
licentiebestanden staan in `bestiptv/assets/fonts`).

## Windows 11-achtergrond (Mica)

Standaard schijnt onder het venster de vervaagde bureaubladachtergrond door, getint naar het thema (donker — bijna
zwart, licht — bijna wit), zoals bij Windows 11-apps; balken en kaarten erboven zijn halfdoorzichtig. De achtergrond
„blijft staan”: bij het verplaatsen van het venster ziet u het deel van de achtergrond waar het boven staat. Een
inactief venster heeft de effen kleur van het thema (Windows doet hetzelfde). De achtergrond wordt opnieuw gelezen
wanneer het venster weer actief wordt. Uitschakelen bij „Instellingen → Uiterlijk → Windows 11-achtergrond (Mica)”
(direct; „Annuleren” maakt het ongedaan). Het echte systeem-Mica wordt bewust niet gebruikt: Windows vereist daarvoor
een doorzichtig venster, en in zo’n venster wordt de VLC-video niet getoond — daarom tekent het programma de
achtergrond zelf (de achtergrond wordt één keer op de achtergrond verkleind en vervaagd).
Hoeveel achtergrond doorschijnt, stelt u in bij „Instellingen → Uiterlijk → Transparantie van de Mica-achtergrond”
(0–40 %, standaard 10 %; 0 % — effen achtergrond). De panelen „Zenders” en „Programma” zijn dichter dan het midden van
het venster: onder de tekst is de achtergrond rustig. Grijze tekst (bijschriften, tijden, nummers) past zich aan de
achtergrond aan: het programma zoekt de lichtste (in het lichte thema — de donkerste) plek onder de panelen en maakt de
bijschriften zoveel lichter (donkerder) dat het contrast niet onder 4,5:1 komt.

**Hoog tekstcontrast** („Instellingen → Uiterlijk”): de hoofdtekst is wit (in het lichte thema zwart), bijschriften en
tijden hebben een contrast van minstens 7:1 en zijn iets vetter.

## Zenderlijst

- Bij het wisselen van categorie opent de lijst bij de eerste zender; bij het vernieuwen van de afspeellijst binnen
  dezelfde categorie blijft de schuifpositie behouden.
- Zenderlogo’s worden alleen voor zichtbare regels geladen (bij het scrollen — zodra ze verschijnen), niet voor de hele
  categorie tegelijk. De afbeelding wordt in een achtergrondthread gedecodeerd en tot 144 px verkleind; in het geheugen
  staat een kleine kopie, het tekenen van de lijst is goedkoop. Gedownloade logo’s staan in een schijfcache (map
  `icons`).
- „Wat nu loopt” voor de lijstregels: bij het wisselen van categorie worden de verzoeken voor de vorige geannuleerd (in
  de wachtrij blijven alleen de zichtbare zenders van de nieuwe), en de antwoorden tekenen de lijst in één keer
  opnieuw, niet één voor één.

### Tegels

De knop rechts boven de zenderlijst wisselt de weergave: „Lijst” ⇄ „Tegels” (de keuze wordt onthouden, sleutel
`channel_view`). Een tegel is een groot logo, de naam, wat nu loopt (bij middelgrote en grote) en een
voortgangsbalk van het programma; de spelende zender heeft een kader in de accentkleur, ★ is een favoriet. De tooltip
toont de naam en het programma met tijd. De grootte stelt u in bij „Instellingen → Uiterlijk → Tegelgrootte” (klein /
middel / groot, direct zichtbaar, sleutel `tile_size`); er zijn zoveel kolommen als in de breedte van het paneel
passen — maak het paneel op een groot scherm breder, en er passen meer tegels in een rij. Het is dezelfde lijst:
zoeken, categorieën, favorieten, rechtsklik, Enter / dubbelklik werken zoals gewoonlijk. Staat de focus in de tegels,
dan verplaatsen de pijlen de selectie door het raster (Enter start de zender); elders in het venster bladeren
← / → nog steeds door de zenders. De volgorde van de favorieten wijzigt u door te slepen, alleen in de weergave
„Lijst”. De zenderstrook in volledig scherm verandert niet.

## Accentkleur

„Instellingen → Uiterlijk → Accentkleur”: groen (standaard), blauw, oranje, paars of „Zoals in Windows” (de kleur uit
„Persoonlijke instellingen → Kleuren”, opnieuw gelezen wanneer het venster weer actief wordt). De kleur verandert
direct, „Annuleren” herstelt de vorige; sleutel `accent`. Alle tinten (knoppen, schuifregelaars, gekozen zender en
dag, voortgang, tekst) worden afgeleid van één kleur, apart voor het donkere en het lichte thema, zodat de tekst
leesbaar blijft (contrast minstens 4,5:1); de tekst op een accentknop is zwart of wit naargelang de helderheid.
„● LIVE” en fouten blijven rood.

## Zoeken

Het zoekveld (Ctrl+K) zoekt zenders op naam en op het huidige programma — altijd onder alle zenders van de
afspeellijst, ook als een categorie is gekozen. Tot 8 categorieën zijn allemaal zichtbaar; bij meer worden de eerste
8 getoond en de rest staat onder „Meer”. Vanaf 3 letters verschijnt onder de zenderlijst een sectie
**„Programma’s”** — zoeken op programmatitels van alle zenders van de afspeellijst voor de dagen vooruit
(„Programma vooruit, dagen”) en terug (voor zenders met archief): „Waar is vandaag voetbal?”. Bovenaan staat wat nu
loopt (het label „LIVE”), dan toekomstige op tijd, dan verleden („ARCHIEF”). Klik: loopt nu — de zender live;
al voorbij — de zender uit het archief vanaf het begin van het programma; nog te komen — de zender live, en het
programma wordt rechts in de gids gemarkeerd. Hoofdletters en „ё/е” maken niet uit. Het programma van zenders dat er
nog niet is, laadt het programma op de achtergrond (4 verzoeken tegelijk, de voortgang in de kop „zoeken in het
programma 120/350…”), de resultaten verschijnen naarmate ze laden; een geladen programma wordt 3 uur voor het zoeken
gebruikt. De treffer wordt gemarkeerd in de namen van zenders en programma’s.

Met het toetsenbord: **↓** vanuit het zoekveld — naar de resultaten (↑ aan het begin van de lijst — terug), **Enter**
in het veld — de eerste gevonden zender (of programma) starten, **Esc** — het zoeken wissen.

## Programmagids

Eén klik op een programma in de gids rechts: een voorbij programma — meteen uit het archief bekijken, het lopende —
live (zoals eerder), en tegelijk opent onderaan een **kaart**: dag en tijd, duur, beschrijving; „Vanaf het begin” bij
het lopende (met archief), „Begint over 2 u 10 min” bij een toekomstig, „Geen archief” bij een voorbij programma
zonder archief. Een klik op de kaart zelf — dit programma bekijken (een voorbij programma — uit het archief). Als de
aanbieder in plaats van een programma plaatshouders stuurt („EPG not found”, „No EPG”, „N/A”…), worden ze niet
getoond — bij de zender staat „Geen programma”.

## Externe EPG

De hoofdgids komt uit de afspeellijst (`url-tvg` / `x-tvg-url` of de link die bij de bron is
ingesteld). Een externe EPG (XMLTV) vult die aan: voor zenders zonder gids in de afspeellijst (geen EPG,
leeg, alleen plaatshouders zoals "EPG not found" / "N/A", een fout of een verouderde gids) en voor
zenders waarbij de externe EPG een langer archief heeft. Bij gelijkspel blijft de gids van de
afspeellijst; gaten in de ene worden met de andere gevuld.

- **Instellingen → Afspelen, gids en toegang → Externe EPG → "Instellen…"**: links (`.xml` / `.xml.gz`)
  en XMLTV-bestanden op volgorde; het vinkje zet een bron aan of uit zonder hem te verwijderen. Per
  bron: zenders in het bestand, overeenkomsten met de uwe of een fout. "Nu bijwerken"; bronnen worden
  elke 12 uur opnieuw gedownload (instelling "Bijwerken"; cache — map `epg`).
- Zenders worden op naam gekoppeld (zonder hoofdletters, spaties, leestekens en HD/FHD/4K/+2).
  **"Zenders koppelen…"** — tabel "zender → zender in externe EPG" (standaard alleen zenders zonder
  gids in de afspeellijst); dubbelklik om handmatig te kiezen.
- Komt de gids uit de externe EPG, dan staat er een geel "EPG"-label bij. Het archief werkt zoals
  gewoonlijk (als de zender een archief heeft).
- Het bestand wordt op de achtergrond gelezen; het resultaat wordt bewaard (`epg/ext_snapshot.json.gz`),
  bij de volgende start staat de gids er binnen een seconde.

## Programmapictogram

Eén pictogram — wit, een scherm van rode en donkerblauwe haakjes, een „play” en een rood LIVE-label (vensters,
taakbalk, exe, snelkoppelingen, installatieprogramma). De bronbestanden staan in `packaging/icon_source` (ICO
16–256 px met apart getekende kleine formaten, PNG 256/512, SVG); `python packaging/make_icons.py` kopieert ze naar
`bestiptv/assets` en maakt de afbeeldingen van het installatieprogramma. Na de installatie ververst Verkenner de
pictogrammen van de snelkoppelingen meteen (zonder herstart).

## Bron van de afspeellijst

Bij de eerste start (en via „Instellingen → Wijzigen” of „Bron wijzigen…” in het menu) opent een
keuzevenster:

- **Bestand** — een M3U/M3U8/TXT-afspeellijst op de computer.
- **Directe link** — het adres van de afspeellijst (http/https) en, naar wens, een link naar een XMLTV-programmagids
  (`.xml` of `.xml.gz`). Een knop „Plakken van klembord”; een link van het klembord wordt automatisch ingevuld.
  Downloaden met een time-out van 25 s; fouten in duidelijke woorden (404, geen netwerk, geen afspeellijst, leeg…).

Hieronder — **recent**: alle geopende afspeellijsten (rechtsklik — hernoemen, EPG-link opgeven, uit de
lijst verwijderen; Delete — verwijderen). Opgeslagen M3U-afspeellijsten staan in de afspeellijstenlijst van het
hoofdvenster en u kunt ertussen wisselen (Ctrl+P). De laatste bron opent bij de volgende start automatisch; als het
bestand verdwenen is of de link niet reageert, toont het venster een fout en de knop „Bron wijzigen…”.

Wat de M3U-verwerking begrijpt: `#EXTINF` met `tvg-id`, `tvg-name`, `tvg-logo`, `group-title`, `#EXTGRP`, `url-tvg` /
`x-tvg-url` in de kop (meerdere links gescheiden door komma’s), `catchup`, `catchup-source`, `catchup-days`,
`tvg-rec`, standaardwaarden voor het archief in de kop `#EXTM3U`, een gecomprimeerde afspeellijst (`.gz`), de
coderingen UTF-8 / Windows-1251. Links met `file://`, `smb://`, `\\server\…` worden overgeslagen.

**Archief en terugspoelen voor M3U** (tijdlijn, ±10/±30 s, terugspoelen uit live) — bij zenders met catchup: `shift`
(`?utc=…&lutc=…`), `flussonic` / `fs` / `flussonic-hls` / `flussonic-ts`, `xc` (Xtream Codes), `append` en `default`
met een `catchup-source`-sjabloon (`{utc}`, `${start}`, `{lutc}`, `${end}`, `{duration}`, `{duration:60}`,
`{offset}`, `{Y}{m}{d}{H}{M}{S}`, `${(b)yyyy-MM-dd}`, enz.). De archiefdiepte is `catchup-days` (standaard 7 dagen);
verder terug gaat het spoelen niet.

**Vernieuwen**: een afspeellijst via een link wordt op schijf bewaard (`%APPDATA%\BestIPTV\playlists`) en opnieuw
gedownload volgens het interval „Afspeellijst vernieuwen” (elk 1/3/6/12 uur, dagelijks — standaard, om de 3 dagen,
wekelijks), met F5 of de knop „Afspeellijst vernieuwen” in de instellingen. Bij de start wordt de opgeslagen kopie
geopend als ze jonger is dan dit interval, anders wordt de afspeellijst gedownload. Zonder netwerk wordt de opgeslagen
kopie met een waarschuwing geopend. De XMLTV-gids wordt in `%APPDATA%\BestIPTV\epg` gecachet (minstens elke 12 uur
vernieuwd). Zenders met EPG worden gekoppeld op `tvg-id`, anders op naam.

## Thema en taal

- **Thema** („Instellingen → Thema”): *Zoals het systeem* (standaard), *Licht*, *Donker*. Verandert direct, zonder
  herstart en zonder de video te stoppen. In de modus „Zoals het systeem” schakelt het programma zelf wanneer Windows
  het lichte/donkere thema wijzigt. De bedieningsbalk en de pictogrammen over de video zijn altijd donker.
- **Taal** („Instellingen → Taal”): *Zoals het systeem* (standaard; als de Windows-taal niet in de lijst staat —
  Engels), Русский, English, Français, Deutsch, Nederlands, Español, Українська. Verandert direct, zonder herstart: het
  venster wordt in de nieuwe taal opnieuw opgebouwd, de zender speelt op dezelfde plek verder (in het archief — vanaf
  dezelfde seconde), de gekozen categorie blijft behouden. De standaardknoppen van Qt (Ja/Nee, Annuleren) zijn in
  dezelfde taal. Namen van zenders, groepen en programma’s komen van de server en worden niet vertaald. De
  vertalingen staan in `bestiptv/translations.py` en `bestiptv/translations_es_uk.py`. De beschrijving (README) opent
  in de taal van de interface. „Zoals het systeem” is de weergavetaal van Windows („Instellingen → Tijd en taal →
  Taal en regio → Windows-weergavetaal”), daarna de „Voorkeurstalen” op volgorde; datumnotatie en toetsenbordindeling
  tellen niet mee. Welke taal gevonden is, ziet u direct in de lijst: „Zoals het systeem (Nederlands)”, de tooltip
  van het item noemt alle systeemtalen.

## Audiosporen

De knop **„Audio 1/2”** op de bedieningsbalk van de speler (en het item „Audiospoor” in het rechtsklikmenu op de
video) kiest het geluidsspoor van de zender; de toets **A** — het volgende spoor. Heeft een zender één spoor, dan is
de knop inactief. De keuze wordt per zender onthouden en de volgende keer vanzelf ingesteld (sleutel `audio_tracks` in
de instellingen).

## Ondertitels

De knop **„CC”** op de bedieningsbalk (verschijnt als de stream ondertitels heeft) en het item „Ondertitels” in het
rechtsklikmenu op de video — een ondertitelspoor kiezen of „Uit”; de toets **C** — het volgende spoor. Ingeschakelde
ondertitels markeren de knop. De keuze wordt per zender onthouden (sleutel `subtitle_tracks`). Met VLC tekent VLC de
ondertitels; zonder VLC (Qt Multimedia) tekent het programma ze zelf — witte tekst met omlijning onderaan het beeld.

## Videokwaliteit (HLS)

Is de stream HLS met meerdere kwaliteitsvarianten (een hoofdafspeellijst `.m3u8` met `#EXT-X-STREAM-INF`), dan
verschijnt op de balk een knop **„Auto” / „1080p” / „720p”…** (en het item „Videokwaliteit” in het rechtsklikmenu).
*Auto* — de speler past zich zelf aan de netwerksnelheid aan; *1080p / 720p / 480p* — de beste variant die niet hoger
is dan de gekozen (zijn alle hoger — de laagste). De keuze geldt voor alle zenders („Instellingen → Videokwaliteit
(HLS)”, sleutel `video_quality`); een wijziging werkt direct — de stream wordt op dezelfde plek opnieuw geopend. De
varianten komen uit de hoofdafspeellijst die het programma zelf downloadt (tot 512 KB, time-out 6 s); bij gewone
TS-streams zijn er geen extra verbindingen — de aanbieder telt dat niet als een tweede kijksessie.

## Livepauze en archiefsnelheid

- **Pauze van live-uitzending** bij een zender met archief: na „Hervatten” gaat het afspelen verder vanaf de plek waar
  gepauzeerd werd (via het archief), niet vanaf het huidige moment; de tijdlijn blijft op het moment van de pauze. Een
  korte pauze (korter dan 30 s) zet gewoon de live-uitzending voort. „LIVE” — terug naar live.
- **„⏮ Vanaf begin”** in de balk (zenders met archief): het programma op het scherm start opnieuw vanaf het begin
  uit het archief; „● LIVE” gaat terug naar live.
- **Pauze met VLC.** Veel live-uitzendingen kan VLC niet pauzeren (stream zonder spoelen) — dan pauzeert het programma
  zelf: het geluid gaat meteen uit, op het scherm blijft het laatste beeld staan en de stream wordt gestopt.
  „Hervatten”: bij een zender met archief — vanaf het moment van de pauze (zoals hierboven), zonder archief — live;
  in het archief — vanaf dezelfde seconde. Als VLC de pauze heeft aangenomen maar de stream blijft spelen, wordt na
  0,7 s dezelfde pauze ingeschakeld.
- **Archiefsnelheid**: de knop „1×” op de balk (alleen in het archief zichtbaar) en het item „Snelheid” in het
  videomenu — 1×, 1,25×, 1,5×, 2×. De snelheid blijft bij het spoelen behouden, in live is hij altijd 1×.

## Streaminformatie

De toets **I** of „Streaminformatie” in het rechtsklikmenu op de video: resolutie, beeldsnelheid, video- en
audiocodec, huidige bitrate, HLS-variant, buffer, verloren beelden, server, speler. Wordt eenmaal per seconde
bijgewerkt; de knop „Kopiëren” kopieert alles als tekst.

## Zware streams (4K)

- Als een stream langer dan 5 s niet start (verbinden of bufferen), verschijnt midden in de video „Trage verbinding met
  de zenderserver… Wacht even of kies een andere zender” — het is duidelijk dat het programma niet vastzit maar op de
  server wacht. Speelt, gestopt, fout of andere zender — de hint verdwijnt.

- Het wisselen van zender wacht in de hoofdthread van het programma niet tot de vorige stream gestopt is: de vorige
  VLC-speler wordt op de achtergrond gestopt (het geluid gaat meteen uit, het videovenster wordt verborgen), en de
  nieuwe zender start zodra het stoppen klaar is. Terwijl dat bezig is, raakt het programma libVLC helemaal niet aan:
  bij het stoppen stuurt het VLC-videovenster berichten naar het programmavenster en wacht op antwoord — als de
  hoofdthread op dat moment zelf binnen libVLC zou wachten, zou het programma vastlopen. Is de vorige stream na 1,5 s
  niet gestopt, dan start de nieuwe in een afzonderlijke libVLC-instantie. Bij snel bladeren start alleen de laatst
  gekozen zender. Bij het afsluiten wacht het programma hooguit 3 s op het stoppen.
- Zonder VLC (Qt Multimedia) wordt video tot Full HD getoond zoals eerder: elk beeld meteen. Grotere beelden (4K)
  worden bij aankomst meteen in een afbeelding omgezet, maar niet vaker dan het budget toelaat: de omzetting neemt
  hooguit de helft van de tijd van de hoofdthread, tussendoor worden beelden overgeslagen (het laatst overgeslagene
  wordt later getoond via het beeld dat QVideoSink zelf bewaart — het programma houdt zelf geen beelden vast), en 4K
  wordt meteen verkleind naar de venstergrootte. De omzetting gebeurt alleen in de hoofdthread.
- De video zonder VLC staat stil (de stream „buffert” langer dan 3 s na het afspelen) — details worden in het logboek
  geschreven: hoeveel beelden zijn aangekomen en getoond, type en formaat van het beeld, toestand van de speler.
- „Streaminformatie” (toets I) → sectie „Netwerk en weergave”: de vertraging tot de streamserver (TCP-verbindingstijd,
  als een „ping”), de downloadsnelheid, de snelheidsmarge ten opzichte van de bitrate van de stream (HLS: volgens de
  laatste segmenten; onder ×1 — het internet is trager dan de stream, tot ×1,5 — net genoeg), hoe vaak en hoe lang de
  video stilstond, hoeveel beelden per seconde er echt getoond worden — en een conclusie: wat niet bijhoudt — het
  internet, de server of de computer. Bij HLS wordt het netwerk meteen bij het openen van het venster gecontroleerd,
  bij een doorlopende stream — met de knop „Netwerk controleren” (een tweede verbinding met de server: bij aanbieders
  met een beperking op verbindingen kan het kijken even onderbroken worden).
- Vastloopbewaker: reageert het venster langer dan 8 s niet, dan wordt in het foutenlogboek „Programma reageert al N s
  niet” genoteerd met de stack van alle threads — te zien is waar het programma precies is blijven hangen.

## Buffer en opnieuw verbinden

- **Netwerkbuffer** („Instellingen → Netwerkbuffer”): 0,5 s, 1 s (standaard), 1,5 s, 3 s, 5 s, 10 s. Een grotere buffer
  betekent minder haperingen bij traag internet, maar de zender start trager; 0,5 s — alleen voor een snelle en
  stabiele verbinding. Een eerder opgeslagen standaardwaarde van 1,5 s wordt bij de update 1 s. Werkt met VLC
  (`:network-caching`); de nieuwe grootte geldt direct, op dezelfde plek.
- **Automatisch opnieuw verbinden**: breekt de stream af (een fout, de server sloot de uitzending, het beeld staat
  langer dan 15 s stil of de verbinding hangt langer dan 30 s), dan doet het programma 3 pogingen met pauzes van 2, 4
  en 8 s („Verbinding met de stream verbroken — opnieuw verbinden (1/3)…”). In het archief gaat het afspelen vanaf
  dezelfde seconde verder. Na 3 mislukkingen — een bericht in de statusbalk; een zender kiezen, pauze of „Stop”
  annuleert de pogingen. Speelt de stream na herstel 20 s stabiel, dan wordt de pogingenteller teruggezet.

## Volume en beeldverhouding per zender

- **Volume-egalisatie** („Instellingen → Afspelen”, standaard aan): stille en luide zenders klinken ongeveer gelijk —
  het VLC-filter „volumenormalisator” (`normvol`). Werkt alleen met VLC; na het omschakelen wordt de stream op dezelfde
  plek opnieuw geopend.
- **Volume per zender**: het volume dat op een zender is ingesteld, wordt voor die zender onthouden en de volgende
  keer hersteld. Een zender zonder eigen volume houdt het huidige.
- **Beeldverhouding per zender**: het gekozen 16:9, 4:3, „Bijsnijden” of „Uitrekken” wordt voor de zender onthouden en
  vanzelf ingeschakeld; „Orig.” — niets te onthouden. Zet de schakelaar uit, en de beeldverhouding is weer gelijk voor
  alle zenders.
- **„Bijsnijden”** is een nieuwe optie voor de beeldverhouding: de video vult het hele venster, randen daarbuiten
  worden afgesneden (handig voor 4:3 met zwarte balken die in 16:9 zijn ingebakken). „Bijsnijden” en „Uitrekken”
  passen zich aan de venstergrootte aan.
- Opgeslagen in `settings.json` (sleutel `chan_prefs`, hooguit 2000 zenders — oudere worden verdrongen).

## Beeld-in-beeld

Het venster kan met de muis aan de video naar elke plek op het scherm worden gesleept (met vastklikken aan de randen,
zoals gewone Windows-vensters); een dubbelklik vergroot de video nog steeds. Plek en grootte worden onthouden — de
volgende keer opent het venster op dezelfde plek (als dat scherm aangesloten is).

## Audio-uitvoerapparaat

Het geluid gaat naar het standaard uitvoerapparaat in Windows. Als u dat wijzigt (luidsprekers ↔ koptelefoon,
Bluetooth, HDMI), zet het programma het geluid meteen op het nieuwe apparaat, zonder herstart — in de statusbalk
verschijnt „Geluid omgeschakeld naar: …”. Met VLC gebeurt het omschakelen on the fly; kent VLC het nieuwe apparaat
niet, dan wordt de stream op dezelfde plek opnieuw geopend (in het archief — vanaf dezelfde seconde).

## Categorie en vernieuwen van de afspeellijst

- „Bij het starten terugkeren naar de laatst gekozen categorie” — bij het starten opent de groep (of „Favorieten”) die
  de vorige keer gekozen was; als uitgeschakeld — „Alle zenders”.
- „Afspeellijst vernieuwen”: elk uur / 3 uur / 6 uur / 12 uur, dagelijks (standaard), om de drie dagen, wekelijks.
  Afspeellijst via link: bij het starten
  wordt de opgeslagen kopie genomen als ze nieuwer is dan het interval. Zolang het programma open is, wordt de
  afspeellijst op de achtergrond vernieuwd volgens het gekozen interval (slaapstand van de computer wordt
  meegerekend). De huidige zender wordt daarbij niet onderbroken, categorie en zoekopdracht blijven behouden. F5 —
  handmatig vernieuwen.

## Zijpanelen

„Zenders” en „Programma” veranderen van breedte met de muis — sleep de scheidingslijn (de aanwijzer wordt ↔, de lijn
wordt gemarkeerd).

| | minimum | maximum | standaard |
|---|---|---|---|
| Zenders | 240 px | 480 px | 300 px |
| Programma | 260 px | 520 px | 340 px |
| Speler (midden) | 480 px | — | alle overige ruimte |

- Een dubbelklik op de scheidingslijn — de standaardbreedte van het naastgelegen paneel.
- Sleep een paneel smaller dan het minimum en het klapt in. Terughalen: vanaf de rand slepen, Ctrl+[ (zenders),
  Ctrl+] (programma), de menu-items „Zenders / programma tonen” of de knop „Zenders” op de balk.
- In volledig scherm zijn de panelen verborgen; na het verlaten keren ze terug met hun vorige breedte.
- Breedtes en ingeklapte toestand blijven tussen starts behouden; passen ze niet in het venster — standaardwaarden. Het
  item van het hoofdmenu „Paneelindeling herstellen” brengt alles terug zoals het was.
- De afmetingen zijn in logische pixels; bij 100–200 % schaling zijn de verhoudingen gelijk.

## Dichtheid van lijsten

„Instellingen → Uiterlijk → Dichtheid van de programmalijst”: **Compact**, **Normaal** (standaard), **Ruim** en een
schuifregelaar „Regelafstand” 0–24 px (een voorinstelling zet gewoon de schuifregelaar).

| voorinstelling | afstand | regel (logische px) | bij 125 % schaling |
|---|---|---|---|
| Compact | 2 px | 26 | ≈ 32 px |
| Normaal | 8 px | 32 | ≈ 40 px |
| Ruim | 24 px | 48 | ≈ 60 px |

Een aparte schuifregelaar „Dichtheid van de zenderlijst”. Wijzigingen zijn direct zichtbaar, „Annuleren” maakt ze
ongedaan. De waarden worden bewaard in `%APPDATA%\BestIPTV\settings.json` — sleutels `epg_spacing` en
`channel_spacing`.

## Installatie (Windows)

1. Python 3.10+ — https://www.python.org/downloads/ (vink „Add to PATH” aan).
2. **VLC 64-bits** — https://www.videolan.org/ (optioneel: is VLC niet geïnstalleerd, dan downloadt het programma zelf
   een ingebouwde VLC, zie „Ingebouwde VLC”).
3. Starten: dubbelklik op `run.bat` (installeert zelf de afhankelijkheden) of handmatig:

```
pip install -r requirements.txt
python -m bestiptv
```

## Ingebouwde VLC

De volgorde bij de keuze van de speler: 1) de in Windows geïnstalleerde VLC (zoals eerder — is er een, dan wordt die
gebruikt); 2) de ingebouwde VLC van het programma; 3) Qt Multimedia. Is VLC in Windows niet geïnstalleerd en de
ingebouwde nog niet gedownload, dan **stelt** het programma 15 s na het starten **voor** die te downloaden (een melding
„Ingebouwde VLC downloaden?” — „Downloaden” / „Niet nu”; na „Niet nu” — opnieuw over 30 dagen; „Speler: VLC” — wordt
meteen gedownload, zonder te vragen). Hij wordt gedownload van de officiële server videolan.org (≈40 MB), op de
achtergrond, naar `%LOCALAPPDATA%\BestIPTV\vlc\<versie>`. Eens per week wordt gezocht naar een nieuwe VLC 3-versie (op
hetzelfde adres waarvan VLC zichzelf bijwerkt) en, als er een is, gedownload; de nieuwe versie wordt bij de volgende
start van het programma ingeschakeld, de oude map wordt verwijderd. Controle van de download: de SHA-256 van het
archief van de officiële server (alleen via HTTPS) en de VideoLAN-handtekening op libvlc.dll en libvlccore.dll; kon de
controlesom niet worden opgehaald — de VideoLAN-handtekening op elke bibliotheek. Een mislukking — het programma werkt
verder (met Qt Multimedia) en probeert het een uur later opnieuw. Alleen wat voor het afspelen nodig is, wordt
uitgepakt (zonder VLC-interface, skins, vertalingen, SDK).
Na het uitpakken wordt de modulecache van VLC (`plugins.dat`) opgebouwd met de officiële `vlc-cache-gen.exe` uit
hetzelfde archief (de VideoLAN-handtekening wordt gecontroleerd, het bestand wordt na gebruik verwijderd): de cache uit
het archief past niet — de uitgepakte bestanden hebben een andere wijzigingstijd, en zonder cache opende libVLC bij
elke start alle ~250 modules (elk wordt bovendien door de antivirus gecontroleerd) — het programma startte seconden
trager. Een VLC die door eerdere versies is gedownload (zonder cache), wordt eenmaal opnieuw gedownload. Een trage
start (meer dan 5 s of libVLC langer dan 2 s) wordt in het logboek geschreven: „Opstarten duurde … s — libVLC laadde
… s”.
Terwijl VLC wordt gedownload, is rechtsonder in het venster (boven het programma, niet boven de video) de melding
„Ingebouwde VLC wordt gedownload” te zien — de versie, hoeveel van hoeveel MB is gedownload, procenten. Als het klaar
is — „VLC is klaar” met de knoppen „Opnieuw starten” (het programma sluit af en opent meteen weer op dezelfde zender en
dezelfde archiefpositie) en „Later”. Een fout — „VLC kon niet worden gedownload” met de reden en een knop
„Opnieuw proberen”. Het kruisje verbergt de melding (de download gaat door). In volledig scherm en bij
beeld-in-beeld wordt de melding niet getoond — ze verschijnt na terugkeer naar het gewone venster. Is VLC er al en
zijn er geen updates, dan zijn er geen meldingen.

**Vanuit het installatieprogramma.** Op de componentenpagina — „Ingebouwde VLC (≈40 MB) — voor 4K-zenders”,
standaard **niet aangevinkt**; boven de lijst — een tip om het aan te vinken als u 4K kijkt (met VLC lopen 4K en zware
streams soepel). Is VLC al in Windows geïnstalleerd (dezelfde HKLM-sleutel die het programma controleert), dan is het
item grijs: „niet nodig (Windows heeft VLC …)”. Na het kopiëren van de bestanden start het installatieprogramma
`BestIPTV.exe --install-vlc "<programmamap>\vlc"`: het programma downloadt en controleert VLC zelf (zoals bij een
update) en toont een klein venster met voortgang en een knop „Annuleren”. VLC komt in de programmamap (daar schrijft
alleen de beheerder; beschikbaar voor alle gebruikers). Lukt het niet, dan wordt de installatie toch voltooid en op de
laatste pagina staat: „VLC is niet gedownload — het programma downloadt het zelf bij het starten”. Bij het
verwijderen van het programma wordt de map `vlc` alleen verwijderd als Best IPTV die heeft gemaakt (het
markeringsbestand `bestiptv-vlc.txt`).

**Speler** („Instellingen → Afspelen”): „Auto: VLC indien beschikbaar” (standaard — VLC uit Windows, dan de
ingebouwde, anders de ingebouwde Qt-speler), „VLC” (alleen VLC; is er geen — dan wordt hij gedownload) of „Ingebouwde
speler (Qt)” (zonder VLC: hij wordt niet gedownload of bijgewerkt). Onder de naam — waarlangs de video nu loopt. Een
wijziging werkt na een herstart: er verschijnt een melding met een knop „Opnieuw starten”. Sleutel `player_backend`.

De toestand en de knop „Downloaden” / „Controleren” — „Instellingen → Afspelen → Ingebouwde VLC”; welke VLC gebruikt
wordt (versie en „ingebouwd” / „VLC uit Windows”) — bij „Info” en in „Streaminformatie”. Staat er een map `vlc` met
VLC naast BestIPTV.exe, dan geldt die ook als ingebouwd (de nieuwste van de twee wordt genomen).

## Functies

| Functie | Hoe het werkt |
|---|---|
| M3U/M3U8-afspeellijsten | bestand of directe link, XMLTV-gids (`.xml`/`.xml.gz`), archief via `catchup`, automatisch vernieuwen, recente bronnen |
| Archief | ✔ de programmakaart „Uit het archief bekijken” of dubbelklik (`?utc=…&lutc=…`), de knop „Live” |
| Archief spoelen | ✔ tijdlijn (klik/slepen/wiel), knoppen ±10/±30 s, toetsen, terugspoelen uit live |
| Audiosporen | ✔ keuze, per zender onthouden |
| Ondertitels | spoor kiezen, per zender onthouden |
| HLS-kwaliteit | auto / 1080p / 720p / 480p |
| Zoeken in het programma van alle zenders | met sprong naar live of archief |
| Livepauze | met hervatten via het archief, **archiefsnelheid** tot 2× |
| Streaminformatie | ✔ |
| Foutenlogboek | bij „Info”: crashes, abnormale beëindigingen, afspeelfouten |
| Netwerkbuffer | 0,5–10 s en **automatisch opnieuw verbinden** (3 pogingen, in het archief — vanaf dezelfde seconde) |
| Thema’s | zoals het systeem / licht / donker — direct, zonder herstart |
| Talen | Russisch, Engels, Frans, Duits, Nederlands, Spaans, Oekraïens — direct, zonder herstart |
| Het geluid volgt het Windows-uitvoerapparaat (luidsprekers ↔ koptelefoon) zonder herstart | ✔ |
| Favorieten, ouderlijk wachtwoord, 18+ | ✔ (lokaal); de volgorde van de favorieten — door slepen met de muis |
| Beeldverhouding (knop op de spelerbalk), volume, volledig scherm, beeld-in-beeld | ✔ |
| Laatste zender bij het starten | ✔ |

### Spoelen (archief en terugspoelen van live)

Werkt bij afspeellijsten met archief (⏪ in de naam).

- De **tijdlijn** onder de video omvat het huidige programma uit de gids: een klik — naar dat punt springen, slepen —
  met een tijd-tooltip, het **muiswiel** — ±30 s per klik (met Shift — ±5 min). Bij het overschrijden van de
  programmagrens schakelt de tijdlijn naar het volgende.
- **Knoppen** −10s · ⏮ vorige zender · ⏸ · volgende zender ⏭ · +10s (−10/+10 ingedrukt houden voor doorlopend spoelen).
- **Toetsen**: Shift+←/→ — 10 s, Alt+←/→ — 30 s, Ctrl+←/→ — 1 min, Alt+Shift+←/→ — 5 min (← / → zonder
  modificatietoets — zenders).
- Vanuit **live** kunt u terugspoelen — de speler gaat naar het archief; vooruitspoelen tot „nu” brengt terug naar
  live.

Hoe het in elkaar zit (`bestiptv/timeline.py`): het archief opent als `href?utc=<begin>&lutc=<nu>`, de positie =
`utc` + de door de speler gespeelde tijd. Bij het spoelen:
1. het doel ligt minder dan 30 s van „nu” → live;
2. de stream is spoelbaar en het doel ligt binnen het al beschikbare stuk (MP4 of HLS met `#EXT-X-ENDLIST`) →
   zoeken binnen de stream;
3. anders (gewone „live” HLS/TS) → de stream wordt opnieuw geopend met een nieuwe `utc`, `lutc` = de huidige tijd.

Snelle toetsaanslagen worden samengevoegd tot één verzoek (0,45 s). Heeft de server de archiefstream gesloten
(`lutc` bereikt), dan gaat het afspelen op dezelfde plek verder, niet vanaf het begin en niet live.

### Toetsen
**← / →** — vorige / volgende zender (in het venster en in volledig scherm) · **Backspace** — terug naar de zender die
vóór de huidige werd bekeken (nogmaals — terug) · **↑ / ↓** — volume ±5 % — waar de focus in het venster ook is
(lijst, gids, knoppen); alleen bij het typen in het zoekveld verplaatsen ←/→ de cursor, terwijl ↓ / ↑ wisselen tussen
het zoekveld en de resultaten · Spatie — pauze / hervatten (ook waar de focus ook is; bij het typen in het zoekveld —
een gewone spatie) · F / F11 — volledig scherm · Esc — verlaten · PgUp/PgDn — zender · M — geluid uit · Ctrl+↑/↓ —
volume · A — audiospoor · C — ondertitels · I — streaminformatie · Ctrl+F / Ctrl+K — zoeken · Ctrl+D — aan favorieten
toevoegen · F5 — vernieuwen.
Spoelen: Shift+←/→ — 10 s, Alt+←/→ — 30 s, Ctrl+←/→ — 1 min, Alt+Shift+←/→ — 5 min, het muiswiel op de tijdlijn.
Rechtsklik op een zender — favorieten, ouderlijk wachtwoord, link kopiëren.

## Beveiliging

- Links uit een afspeellijst worden alleen geopend met de schema’s http(s), rtmp(s), rtsp, rtp, udp, mms; `file://`,
  `smb://`, `\\server\map` en tekenreeksen die met `-` beginnen worden geweigerd (bescherming tegen het lezen van
  lokale bestanden, het lekken van een NTLM-hash en het injecteren van spelerparameters). Pictogrammen — alleen
  http(s).
- Tekst van de server (namen, programmabeschrijvingen, fouten) wordt geëscaped — HTML/links daarin werken niet.
- Ouderlijk wachtwoord: PBKDF2-SHA256 (300 000 iteraties, willekeurige salt), na 3 fouten — een pauze van 30 s die
  verdubbelt. Dit is bescherming tegen kinderen, niet tegen de beheerder van de computer: het wachtwoord wordt lokaal
  bewaard.
- libvlc.dll wordt alleen via het volledige pad geladen: uit de VLC-map die in HKLM staat, of uit de map van de
  ingebouwde VLC (niet uit PATH en niet uit de huidige map). De ingebouwde VLC is alleen een gecontroleerde
  (controlesom / VideoLAN-handtekening, zie „Ingebouwde VLC”).
- Het verwijderprogramma verwijdert alleen zijn eigen bestanden. Het foutenlogboek is beperkt tot 1 MB.

## De .exe en het installatieprogramma bouwen

Een kant-en-klaar installatieprogramma: `BestIPTV-Setup-<versie>.exe` (Windows 10 1903+ / 11, 64-bits). Het
installatieprogramma is ~31 MB, het geïnstalleerde programma ~99 MB: `BestIPTV.spec` laat onnodige onderdelen van Qt
weg (QML/Quick, software-OpenGL, SVG, overbodige platforms, stijlen, beeldformaten en Qt-vertalingen voor andere
talen). UPX wordt niet gebruikt — daarmee gecomprimeerde Qt-bibliotheken gaan vaak kapot en schrikken antivirus af.

Vensterecode: `modern.py` (opbouw van het venster, zenders, menu’s, thema) en delen in `ui_*.py` — `ui_widgets`
(gemeenschappelijke widgets, het hoofdmenu, de titelbalk), `ui_delegates` (tekenen van regels), `ui_bar` (de balk
over de video), `ui_program` (de gids en de programmakaart), `ui_search` (zoeken), `ui_fullscreen` (volledig scherm,
PiP, spelertoetsen).
Zelf opnieuw bouwen (onder Windows):

```
pip install -r requirements.txt pyinstaller
cd packaging
pyinstaller --noconfirm BestIPTV.spec           # -> packaging\dist\BestIPTV\BestIPTV.exe
"C:\Program Files (x86)\NSIS\makensis.exe" installer.nsi   # -> BestIPTV-Setup-<versie>.exe
```

## Foutenlogboek

„Info” toont hoeveel vermeldingen er in het logboek staan en hoeveel daarvan crashes zijn; de knop
**„Foutenlogboek…”** opent een lijst: tijd, soort vermelding, titel en daaronder — details (de aanroepstack). Een
filter „Alle / Crashes en abnormale beëindigingen / Fouten / Afspelen”, knoppen „Vermelding kopiëren” (met de versies
van programma en Windows — handig om te sturen), „Map openen”, „Logboek wissen”.

Wat wordt vastgelegd (`%APPDATA%\BestIPTV\error.log`, tot 1 MB, het oudere deel — `error.log.1`):
- **crash van het programma** — een uitval binnen Qt / VLC / Python: de stack van alle threads op het moment van de
  crash;
- **abnormale beëindiging** — het programma sloot niet vanzelf af (liep vast en werd in Taakbeheer beëindigd, de
  computer werd uitgezet); zichtbaar bij de volgende start;
- **fouten** — onverwerkte uitzonderingen, ook in achtergrondthreads en -taken, kritieke Qt-berichten;
- **afspelen** — de stream opende niet, opnieuw verbinden mislukte (zender, modus, server); dezelfde zenderfout —
  hooguit eens per minuut.
Verwachte situaties (geen netwerk, de server antwoordde niet) komen niet in het logboek — het programmavenster meldt
ze.

## Automatische tests

`tests/test_*.py`, starten: `python tests/test_<naam>.py`. Vensters worden getest met een
testafspeellijst (`tests/fake_source.py`) zonder netwerk. `test_features.py` test audiosporen,
`test_playback.py` — ondertitels, HLS-kwaliteit, buffer, opnieuw verbinden en taalwissel (voor
sommige tests is ffmpeg nodig).
