# Best IPTV

Ein Player für M3U-IPTV-Playlists für Windows. Version 1.2.1.
Er öffnet eine Playlist aus einer Datei oder über einen direkten Link, zeigt das XMLTV-Programm (aus der
Playlist oder aus externen Quellen) sowie Archiv und Spulen für Sender mit Catchup.

## Daten und Datenschutz

- **Die App sammelt nichts**: keine eigenen Server, keine Konten, Analysen, Telemetrie oder
  Berichtsübertragung. Das Fehlerprotokoll bleibt auf Ihrem Computer (`%APPDATA%\BestIPTV`).
- Netzzugriffe: Streams, Logos und Programm aus Ihrer Playlist; Playlists und XMLTV-Adressen, die Sie
  selbst eingegeben haben; videolan.org (Download und Prüfung des mitgelieferten VLC).
- Best IPTV enthält und verkauft keine Sender: Es ist ein Player für Ihre eigene Playlist.

## Aussehen

Eine eigene Titelleiste mit Suche (Strg+K), eine Leiste „Sender / Favoriten / Zuletzt“, Senderkarten mit aktueller
Sendung und Fortschritt, das Video mit einer Bedienleiste darüber, Karten „Jetzt / Danach“, ein Programmführer nach
Tagen und ein Vollbildmodus mit Senderleiste (←/→ wechseln den Sender, ↑/↓ die Lautstärke; die Leisten verschwinden
nach 3 s ohne Mausbewegung — einstellbar von 0,5 bis 5 s unter „Einstellungen → Leiste ausblenden nach“).
Im Fenster verschwinden die Bedienleiste und die Marken „● LIVE“ / Sendername ebenfalls: solange der Mauszeiger über
dem Video ist, sind sie immer sichtbar; verlässt der Zeiger das Video, verschwinden sie nach derselben Zeit und
erscheinen sofort wieder, wenn er zurückkehrt. Sie verschwinden nicht, solange das Video pausiert ist (oder kein
Sender gewählt ist), ein Menü der Leiste (Audio, Qualität …) offen ist, ein Regler gezogen wird oder der Zeiger auf
der Leiste selbst steht; Player-Tasten (Pfeile, Leertaste, Rücktaste) zeigen die Leiste für diese Zeit. Damit die
Leiste im Fenster immer sichtbar bleibt: „Einstellungen → Leiste im Fenster nicht ausblenden“ (im Vollbild
verschwindet die Leiste wie gewohnt). „Bild im Bild“ gibt es ebenfalls. In einem schmalen Fenster wird das Panel
„Programm“ automatisch entfernt, und nebensächliche Schaltflächen (Lautstärke, PiP, Seitenverhältnis) werden in der
Bedienleiste ausgeblendet.
Das Fenster lässt sich per Klick auf sein Symbol in der Windows-Taskleiste minimieren und wiederherstellen, mit
Systemanimationen, Schatten und Einrasten an den Bildschirmrändern (die eigene Titelleiste bleibt dabei). Im Vollbild
hat die Leiste dieselben Schaltflächen wie im Fenster: „LIVE“, Lautstärke, Seitenverhältnis, Bild im Bild, Audio,
Untertitel, Qualität (plus „Programm“); bei einem schmalen Bildschirm wird die Lautstärke zuletzt ausgeblendet.
Die Bedienleiste und die Senderleiste sind halbtransparent (standardmäßig 20 %): die Transparenz beider wird getrennt
unter „Einstellungen → Leisten über dem Video“ gesetzt, von 0 % (undurchsichtig) bis 80 %, mit sofortiger Vorschau.
Nur der Hintergrund wird transparent — Schaltflächen und Text bleiben scharf. Dafür sind die Leisten rahmenlose
eigene Fenster, die zum Hauptfenster gehören (VLC zeichnet das Video in ein eigenes Windows-Fenster, gewöhnliche
Widgets scheinen dort nicht durch): Sie liegen immer über dem Video, bewegen und minimieren sich zusammen mit dem
Programm und nehmen nie den Fokus. Der Vollbild-Hintergrund ist schwarz, ohne Windows-Rahmen — bei Notebooks mit
125–150 % Skalierung bleibt am Rand kein heller Streifen.
Oben rechts ist der Avatar: ein Kreis mit Farbverlauf und dem ersten Buchstaben des
Playlist-Namens; jede Playlist hat ihre eigene, gleichbleibende Farbe.
Das Programm läuft als einzelne Instanz: Ein erneuter Start (Verknüpfung, Startmenü, exe) öffnet keine zweite Kopie,
sondern zeigt das bereits geöffnete Fenster und holt es in den Vordergrund, auch ein minimiertes. Wenn die frühere
Kopie gerade schließt (das Fenster ist weg, der Prozess stoppt aber noch den VLC-Stream — bis zu einigen Sekunden),
antwortet sie „ich schließe“, und der neue Start wartet auf sie und öffnet das Fenster selbst: Das Programm öffnet
sich beim ersten Mal. Die Sperre „eine Kopie“ wird freigegeben, sobald das Fenster geschlossen ist; eine hängende,
nicht antwortende Kopie stört den Start ebenfalls nicht.
Das Hauptmenü (kompakt, Zeilen mit 30 px): eine Kopfzeile mit Avatar, Playlist-Name und Quelle; Einträge mit Symbolen,
das Tastenkürzel als eine Plakette rechts („Strg P“); der hervorgehobene Eintrag (Maus oder Pfeile) ist blau. „Über“
→ „Beschreibung (README)…“ — genau dieser Text im Programm, mit Suche (Strg+F, Eingabe — nächster Treffer).
Das Einstellungsfenster ist kompakt: zwei Spalten (links — Quelle, Aussehen, Leisten über dem Video; rechts —
Wiedergabe, Programm und Zugang), ohne Titelleiste — es lässt sich an jeder freien Stelle ziehen.
Das Hauptmenü (Avatar oben rechts) und das Einstellungsfenster sind undurchsichtig; ihr Schatten und die
abgerundeten Ecken sind die des Systems, wie bei Fenstern und Menüs von Windows 11 (unter Windows 10 — Systemschatten,
eckige Ecken).

Die Schriften Inter (eine Build mit Hinting für Windows) und JetBrains Mono sind eingebettet (Lizenz SIL OFL; die
Lizenzdateien liegen in `bestiptv/assets/fonts`).

## Windows-11-Hintergrund (Mica)

Standardmäßig scheint unter dem Fenster das verschwommene Desktop-Hintergrundbild durch, passend zum Design getönt
(dunkel — fast schwarz, hell — fast weiß), wie bei Windows-11-Apps; Leisten und Karten darüber sind halbtransparent.
Der Hintergrund „bleibt stehen“: Beim Verschieben des Fensters sieht man den Teil des Hintergrundbildes, über dem es
steht. Ein inaktives Fenster hat die einfarbige Farbe des Designs (Windows macht das auch so). Das Hintergrundbild
wird neu gelesen, wenn das Fenster wieder aktiv wird. Abschalten unter „Einstellungen → Aussehen → Windows-11-
Hintergrund (Mica)“ (sofort; „Abbrechen“ macht es rückgängig). Das echte System-Mica wird absichtlich nicht benutzt:
Windows verlangt dafür ein transparentes Fenster, und in einem solchen Fenster wird das VLC-Video nicht angezeigt —
deshalb zeichnet das Programm den Hintergrund selbst (das Hintergrundbild wird einmal im Hintergrund verkleinert und
weichgezeichnet).
Wie viel Hintergrundbild durchscheint, stellt man unter „Einstellungen → Aussehen → Transparenz des Mica-
Hintergrunds“ ein (0–40 %, standardmäßig 10 %; 0 % — einfarbiger Hintergrund). Die Panels „Sender“ und „Programm“
sind dichter als die Fenstermitte: unter dem Text ist der Hintergrund ruhig. Grauer Text (Beschriftungen, Zeiten,
Nummern) passt sich dem Hintergrundbild an: Das Programm findet die hellste (im hellen Design — die dunkelste) Stelle
unter den Panels und macht die Beschriftungen so viel heller (dunkler), dass der Kontrast nicht unter 4,5:1 fällt.

**Hoher Textkontrast** („Einstellungen → Aussehen“): Der Haupttext ist weiß (im hellen Design schwarz), Beschriftungen
und Zeiten haben einen Kontrast von mindestens 7:1 und sind etwas fetter.

## Senderliste

- Beim Wechsel der Kategorie öffnet sich die Liste beim ersten Sender; beim Aktualisieren der Playlist innerhalb
  derselben Kategorie bleibt die Scrollposition erhalten.
- Senderlogos werden nur für sichtbare Zeilen geladen (beim Scrollen — sobald sie erscheinen), nicht für die ganze
  Kategorie auf einmal. Das Bild wird in einem Hintergrund-Thread dekodiert und auf 144 px verkleinert; im Speicher
  liegt eine kleine Kopie, das Zeichnen der Liste ist günstig. Heruntergeladene Logos liegen in einem
  Festplatten-Cache (Ordner `icons`).
- „Was läuft gerade“ für die Listenzeilen: Beim Wechsel der Kategorie werden die Anfragen für die frühere abgebrochen
  (in der Warteschlange bleiben nur die sichtbaren Sender der neuen), und die Antworten zeichnen die Liste in einem
  Rutsch neu, nicht einzeln.

### Kacheln

Die Schaltfläche rechts über der Senderliste wechselt die Ansicht: „Liste“ ⇄ „Kacheln“ (die Wahl wird gemerkt,
Schlüssel `channel_view`). Eine Kachel besteht aus einem großen Logo, dem Namen, dem, was gerade läuft (bei mittleren
und großen), und einem Fortschrittsbalken der Sendung; der laufende Sender hat einen Rahmen in der Akzentfarbe, ★ ist
ein Favorit. Der Tooltip zeigt den Namen und die Sendung mit Uhrzeit. Die Größe stellt man unter „Einstellungen →
Aussehen → Kachelgröße“ ein (klein / mittel / groß, sofort sichtbar, Schlüssel `tile_size`); die Zahl der Spalten
ist so groß, wie in die Breite des Panels passt — ziehen Sie das Panel auf einem großen Bildschirm breiter, und es
passen mehr Kacheln in eine Reihe. Es ist dieselbe Liste: Suche, Kategorien, Favoriten, Rechtsklick, Eingabe /
Doppelklick funktionieren wie gewohnt. Wenn der Fokus in den Kacheln ist, bewegen die Pfeile die Auswahl durch das
Raster (Eingabe startet den Sender); sonst im Fenster blättern ← / → weiter durch die Sender. Die Reihenfolge der
Favoriten wird per Ziehen nur in der Ansicht „Liste“ geändert. Die Senderleiste im Vollbild ändert sich nicht.

## Akzentfarbe

„Einstellungen → Aussehen → Akzentfarbe“: Grün (Standard), Blau, Orange, Violett oder „Wie in Windows“ (die Farbe aus
„Personalisierung → Farben“, neu gelesen, wenn das Fenster wieder aktiv wird). Die Farbe ändert sich sofort,
„Abbrechen“ stellt die vorherige wieder her; Schlüssel `accent`. Alle Töne (Schaltflächen, Regler, gewählter Sender
und Tag, Fortschritt, Text) werden aus einer Farbe getrennt für das dunkle und das helle Design abgeleitet, sodass
der Text lesbar bleibt (Kontrast mindestens 4,5:1); der Text auf einer Akzent-Schaltfläche ist je nach Helligkeit
schwarz oder weiß. „● LIVE“ und Fehler bleiben rot.

## Suche

Das Suchfeld (Strg+K) sucht Sender nach Namen und nach der aktuellen Sendung — immer unter allen Sendern der
Playlist, auch wenn eine Kategorie gewählt ist. Bis zu 8 Kategorien sind alle sichtbar; bei mehr werden die ersten 8
gezeigt, der Rest steht unter „Mehr“. Ab 3 Buchstaben erscheint unter der Senderliste ein Abschnitt **„Sendungen“** —
eine Suche nach Sendungstiteln aller Sender der Playlist für die Tage voraus („Programm voraus, Tage“) und zurück (für
Sender mit Archiv): „Wo läuft heute Fußball?“. Oben steht, was gerade läuft (das Etikett „LIVE“), dann künftige nach
Zeit, dann vergangene („ARCHIV“). Klick: läuft gerade — der Sender live; schon vorbei — der Sender aus dem Archiv ab
Beginn der Sendung; liegt noch vor uns — der Sender live, und die Sendung wird im Programmführer rechts
hervorgehoben. Groß-/Kleinschreibung und „ё/е“ spielen keine Rolle. Das Programm der Sender, das noch nicht da ist,
lädt das Programm im Hintergrund nach (4 Anfragen gleichzeitig, der Fortschritt in der Überschrift „suche im Programm
120/350…“), die Ergebnisse erscheinen nach und nach; ein geladenes Programm wird 3 Stunden lang für die Suche
benutzt. Der Treffer wird in den Namen von Sendern und Sendungen hervorgehoben.

Per Tastatur: **↓** aus dem Suchfeld — zu den Ergebnissen (↑ am Listenanfang — zurück), **Eingabe** im Feld — den
ersten gefundenen Sender (oder die Sendung) starten, **Esc** — die Suche leeren.

## Programmführer

Ein Klick auf eine Sendung im Programmführer rechts: eine vergangene — sofort aus dem Archiv ansehen, die laufende —
live (wie bisher), und zugleich öffnet sich unten eine **Karte**: Tag und Uhrzeit, Dauer, Beschreibung; „Von Anfang
an“ bei der laufenden (mit Archiv), „Beginnt in 2 Std. 10 Min.“ bei einer künftigen, „Kein Archiv“ bei einer
vergangenen ohne Archiv. Ein Klick auf die Karte selbst — diese Sendung ansehen (eine vergangene — aus dem Archiv).
Wenn der Anbieter statt eines Programms Platzhalter schickt („EPG not found“, „No EPG“, „N/A“ …), werden sie nicht
angezeigt — beim Sender steht „Kein Programm“.

## Externes EPG

Das Hauptprogramm kommt aus der Playlist (`url-tvg` / `x-tvg-url` oder der bei der Quelle angegebene
Link). Ein externes EPG (XMLTV) ergänzt es: für Sender ohne Programm in der Playlist (kein EPG, leer,
nur Platzhalter wie „EPG not found“ / „N/A“, ein Fehler oder ein veraltetes Programm) und für Sender,
bei denen das externe EPG ein längeres Archiv hat. Bei Gleichstand bleibt das Programm der Playlist;
Lücken des einen werden aus dem anderen gefüllt.

- **Einstellungen → Wiedergabe, Programm und Zugriff → Externes EPG → „Einrichten…“**: Links
  (`.xml` / `.xml.gz`) und XMLTV-Dateien der Reihe nach; das Häkchen schaltet eine Quelle ein oder
  aus, ohne sie zu löschen. Für jede: Sender in der Datei, Treffer mit Ihren Sendern oder ein Fehler.
  „Jetzt aktualisieren“; Quellen werden alle 12 h neu geladen (Einstellung „Aktualisieren“; Cache —
  Ordner `epg`).
- Sender werden über den Namen zugeordnet (ohne Groß-/Kleinschreibung, Leerzeichen, Satzzeichen und
  Zusätze HD/FHD/4K/+2). **„Sender zuordnen…“** — Tabelle „Sender → Sender im externen EPG“
  (standardmäßig nur Sender ohne Programm in der Playlist); Doppelklick für die manuelle Wahl.
- Kommt das Programm aus dem externen EPG, steht daneben ein gelbes „EPG“. Das Archiv funktioniert
  wie gewohnt (wenn der Sender ein Archiv hat).
- Die Datei wird im Hintergrund gelesen; das Ergebnis wird gespeichert (`epg/ext_snapshot.json.gz`),
  beim nächsten Start ist das Programm nach einer Sekunde da.

## Programmsymbol

Ein Symbol — weiß, ein Bildschirm aus roten und dunkelblauen Klammern, ein „Play“ und eine rote LIVE-Plakette
(Fenster, Taskleiste, exe, Verknüpfungen, Installer). Die Quelldateien liegen in `packaging/icon_source` (ICO
16–256 px mit gesondert gezeichneten kleinen Größen, PNG 256/512, SVG); `python packaging/make_icons.py` kopiert sie
nach `bestiptv/assets` und erzeugt die Installer-Bilder. Nach der Installation aktualisiert der Explorer die
Symbole der Verknüpfungen sofort (ohne Neustart).

## Playlist-Quelle

Beim ersten Start (und über „Einstellungen → Wechseln“ oder „Quelle wechseln…“ im Menü) öffnet
sich ein Auswahlfenster:

- **Datei** — eine M3U/M3U8/TXT-Playlist auf dem Computer.
- **Direkter Link** — die Adresse der Playlist (http/https) und optional ein Link zu einem XMLTV-Programmführer
  (`.xml` oder `.xml.gz`). Eine Schaltfläche „Aus Zwischenablage einfügen“; ein Link aus der Zwischenablage wird
  automatisch eingesetzt. Herunterladen mit 25 s Zeitlimit; Fehler in verständlichen Worten (404, kein Netz, keine
  Playlist, leer …).

Darunter — **zuletzt**: alle geöffneten Playlists (Rechtsklick — umbenennen, EPG-Link angeben, aus der
Liste entfernen; Entf — entfernen). Gespeicherte M3U-Playlists erscheinen in der Playlist-Liste des Hauptfensters,
dazwischen kann man wechseln (Strg+P). Die letzte Quelle öffnet sich beim nächsten Start automatisch; wenn die Datei
verschwunden ist oder der Link nicht antwortet, zeigt das Fenster einen Fehler und die Schaltfläche „Quelle
wechseln…“.

Was der M3U-Parser versteht: `#EXTINF` mit `tvg-id`, `tvg-name`, `tvg-logo`, `group-title`, `#EXTGRP`, `url-tvg` /
`x-tvg-url` im Kopf (mehrere Links durch Kommas getrennt), `catchup`, `catchup-source`, `catchup-days`, `tvg-rec`,
Archiv-Standardwerte im Kopf `#EXTM3U`, eine komprimierte Playlist (`.gz`), die Kodierungen UTF-8 / Windows-1251.
Links mit `file://`, `smb://`, `\\Server\…` werden übersprungen.

**Archiv und Zurückspulen für M3U** (Zeitleiste, ±10/±30 s, Zurückspulen aus dem Live-Bild) — bei Sendern mit
catchup: `shift` (`?utc=…&lutc=…`), `flussonic` / `fs` / `flussonic-hls` / `flussonic-ts`, `xc` (Xtream Codes),
`append` und `default` mit einer `catchup-source`-Vorlage (`{utc}`, `${start}`, `{lutc}`, `${end}`, `{duration}`,
`{duration:60}`, `{offset}`, `{Y}{m}{d}{H}{M}{S}`, `${(b)yyyy-MM-dd}` usw.). Die Archivtiefe ist `catchup-days`
(standardmäßig 7 Tage); weiter zurück geht das Spulen nicht.

**Aktualisierung**: Eine Playlist per Link wird auf der Festplatte gespeichert (`%APPDATA%\BestIPTV\playlists`) und im
Intervall „Playlist aktualisieren“ neu heruntergeladen (alle 1/3/6/12 Stunden, täglich — Standard, alle 3 Tage,
wöchentlich), per F5 oder über die Schaltfläche „Playlist aktualisieren“ in den Einstellungen. Beim Start wird die
gespeicherte Kopie geöffnet, wenn sie jünger als dieses Intervall ist, sonst wird die Playlist heruntergeladen. Ohne
Netz wird die gespeicherte Kopie mit einer Warnung geöffnet. Der XMLTV-Programmführer wird in
`%APPDATA%\BestIPTV\epg` zwischengespeichert (mindestens alle 12 Stunden aktualisiert). Sender mit EPG werden nach
`tvg-id` zugeordnet, sonst nach Namen.

## Design und Sprache

- **Design** („Einstellungen → Design“): *Wie im System* (Standard), *Hell*, *Dunkel*. Ändert sich sofort, ohne
  Neustart und ohne das Video anzuhalten. Im Modus „Wie im System“ wechselt das Programm selbst, wenn Windows das
  helle/dunkle Design umstellt. Die Bedienleiste und die Symbole über dem Video sind immer dunkel.
- **Sprache** („Einstellungen → Sprache“): *Wie im System* (Standard; wenn die Windows-Sprache nicht in der Liste
  ist — Englisch), Русский, English, Français, Deutsch, Nederlands, Español, Українська. Ändert sich sofort, ohne
  Neustart: Das Fenster wird in der neuen Sprache neu aufgebaut, der Sender spielt an derselben Stelle weiter (im
  Archiv — ab derselben Sekunde), die gewählte Kategorie bleibt erhalten. Die Standardschaltflächen von Qt
  (Ja/Nein, Abbrechen) sind in derselben Sprache. Namen von Sendern, Gruppen und Sendungen kommen vom Server und
  werden nicht übersetzt. Die Übersetzungen liegen in `bestiptv/translations.py` und
  `bestiptv/translations_es_uk.py`. Die Beschreibung (README) öffnet sich in der Sprache der Oberfläche. „Wie im
  System“ ist die Windows-Anzeigesprache („Einstellungen → Zeit und Sprache → Sprache und Region →
  Windows-Anzeigesprache“), danach die „Bevorzugten Sprachen“ der Reihe nach; Datumsformat und Tastaturlayout werden
  nicht berücksichtigt. Welche Sprache gefunden wurde, sieht man direkt in der Liste: „Wie im System (Deutsch)“, der
  Tooltip des Eintrags nennt alle Systemsprachen.

## Audiospuren

Die Schaltfläche **„Audio 1/2“** in der Bedienleiste des Players (und der Eintrag „Audiospur“ im Rechtsklickmenü des
Videos) wählt die Tonspur des Senders; die Taste **A** — die nächste Spur. Hat ein Sender nur eine Spur, ist die
Schaltfläche inaktiv. Die Wahl wird für jeden Sender gemerkt und beim nächsten Öffnen von selbst gesetzt (Schlüssel
`audio_tracks` in den Einstellungen).

## Untertitel

Die Schaltfläche **„CC“** in der Bedienleiste (erscheint, wenn der Stream Untertitel hat) und der Eintrag „Untertitel“
im Rechtsklickmenü des Videos — eine Untertitelspur wählen oder „Aus“; die Taste **C** — die nächste Spur.
Eingeschaltete Untertitel heben die Schaltfläche hervor. Die Wahl wird für jeden Sender gemerkt (Schlüssel
`subtitle_tracks`). Mit VLC zeichnet VLC die Untertitel; ohne VLC (Qt Multimedia) zeichnet das Programm sie selbst —
weißer Text mit Umrandung am unteren Bildrand.

## Videoqualität (HLS)

Ist der Stream HLS mit mehreren Qualitätsstufen (eine Master-Playlist `.m3u8` mit `#EXT-X-STREAM-INF`), erscheint in
der Leiste eine Schaltfläche **„Auto“ / „1080p“ / „720p“…** (und der Eintrag „Videoqualität“ im Rechtsklickmenü).
*Auto* — der Player passt sich selbst der Netzgeschwindigkeit an; *1080p / 720p / 480p* — die beste Variante, die
nicht höher als die gewählte ist (sind alle höher — die niedrigste). Die Wahl gilt für alle Sender
(„Einstellungen → Videoqualität (HLS)“, Schlüssel `video_quality`); eine Änderung wirkt sofort — der Stream wird an
derselben Stelle neu geöffnet. Die Varianten erfährt man aus der Master-Playlist, die das Programm selbst
herunterlädt (bis 512 KB, Zeitlimit 6 s); bei gewöhnlichen TS-Streams gibt es keine zusätzlichen Verbindungen — der
Anbieter zählt das nicht als zweites Ansehen.

## Live-Pause und Archivgeschwindigkeit

- **Pause des Live-Bildes** bei einem Sender mit Archiv: Nach „Fortsetzen“ läuft die Wiedergabe von der Stelle, an der
  pausiert wurde (über das Archiv), nicht vom aktuellen Moment; die Zeitleiste bleibt auf dem Moment der Pause. Eine
  kurze Pause (unter 30 s) setzt einfach das Live-Bild fort. „LIVE“ — zurück zum Live-Bild.
- **„⏮ Von vorn“** in der Leiste (Sender mit Archiv): Die laufende Sendung startet aus dem Archiv von Anfang an;
  „● LIVE“ führt zurück zur Live-Sendung.
- **Pause mit VLC.** Viele Live-Streams kann VLC nicht anhalten (Stream ohne Spulen) — dann pausiert das Programm
  selbst: Der Ton wird sofort stumm, auf dem Bildschirm bleibt das letzte Bild, der Stream wird gestoppt.
  „Fortsetzen“: bei einem Sender mit Archiv — ab dem Moment der Pause (wie oben), ohne Archiv — das Live-Bild; im
  Archiv — ab derselben Sekunde. Hat VLC die Pause angenommen, der Stream spielt aber weiter, wird nach 0,7 s dieselbe
  Pause eingeschaltet.
- **Archivgeschwindigkeit**: die Schaltfläche „1×“ in der Leiste (nur im Archiv sichtbar) und der Eintrag
  „Geschwindigkeit“ im Videomenü — 1×, 1,25×, 1,5×, 2×. Die Geschwindigkeit bleibt beim Spulen erhalten, im Live-Bild
  ist sie immer 1×.

## Stream-Informationen

Die Taste **I** oder „Stream-Informationen“ im Rechtsklickmenü des Videos: Auflösung, Bildrate, Video- und
Audio-Codec, aktuelle Bitrate, HLS-Variante, Puffer, verlorene Bilder, Server, Player. Wird einmal pro Sekunde
aktualisiert; die Schaltfläche „Kopieren“ kopiert alles als Text.

## Schwere Streams (4K)

- Wenn ein Stream länger als 5 s nicht startet (Verbindungsaufbau oder Pufferung), erscheint in der Videomitte
  „Langsame Verbindung zum Sender-Server… Bitte warten oder einen anderen Sender wählen“ — man sieht, dass das
  Programm nicht hängt, sondern auf den Server wartet. Läuft, gestoppt, Fehler oder anderer Sender — der Hinweis
  verschwindet.

- Das Umschalten der Sender wartet im Hauptthread des Programms nicht auf das Anhalten des früheren Streams: Der
  frühere VLC-Player wird im Hintergrund gestoppt (sein Ton wird sofort stumm, sein Videofenster verborgen), und der
  neue Sender startet, sobald das Anhalten abgeschlossen ist. Solange es läuft, greift das Programm überhaupt nicht
  auf libVLC zu: Beim Anhalten schickt das VLC-Videofenster Nachrichten an das Programmfenster und wartet auf Antwort
  — würde der Hauptthread zu diesem Zeitpunkt selbst in libVLC warten, würde das Programm hängen. Hat der frühere
  Stream nach 1,5 s nicht angehalten, startet der neue in einer separaten libVLC-Instanz. Beim schnellen Blättern
  startet nur der zuletzt gewählte Sender. Beim Beenden wartet das Programm höchstens 3 s auf das Anhalten.
- Ohne VLC (Qt Multimedia) wird Video bis Full HD wie bisher gezeigt: jedes Bild sofort. Größere Bilder (4K) werden
  beim Eintreffen sofort in ein Bild umgewandelt, aber nicht öfter, als das Budget erlaubt: Die Umwandlung nimmt
  höchstens die Hälfte der Zeit des Hauptthreads, dazwischen werden Bilder übersprungen (das zuletzt übersprungene
  wird später über das Bild gezeigt, das QVideoSink selbst hält — das Programm hält keine Bilder zurück), und 4K wird
  sofort auf die Fenstergröße verkleinert. Die Umwandlung geschieht nur im Hauptthread.
- Das Video ohne VLC ist stehen geblieben (der Stream „puffert“ länger als 3 s nach der Wiedergabe) — Einzelheiten
  werden ins Protokoll geschrieben: wie viele Bilder eingetroffen sind und gezeigt wurden, Typ und Format des Bildes,
  Zustand des Players.
- „Stream-Informationen“ (Taste I) → Abschnitt „Netz und Anzeige“: die Verzögerung zum Stream-Server
  (TCP-Verbindungszeit, wie ein „Ping“), die Download-Geschwindigkeit, der Geschwindigkeitsspielraum gegenüber der
  Bitrate des Streams (HLS: nach den letzten Segmenten; unter ×1 — das Internet ist langsamer als der Stream, bis
  ×1,5 — knapp), wie oft und wie lange das Video angehalten hat, wie viele Bilder pro Sekunde tatsächlich gezeigt
  werden — und ein Fazit: was nicht hinterherkommt — Internet, Server oder Computer. Bei HLS wird das Netz sofort beim
  Öffnen des Fensters geprüft, bei einem kontinuierlichen Stream — über die Schaltfläche „Netz prüfen“ (eine zweite
  Verbindung zum Server: bei Anbietern mit Verbindungsbegrenzung kann das Ansehen kurz unterbrochen werden).
- Hänger-Wächter: Antwortet das Fenster länger als 8 s nicht, wird im Fehlerprotokoll „Programm antwortet seit N s
  nicht“ mit dem Stack aller Threads festgehalten — man sieht, wo genau das Programm stehen geblieben ist.

## Puffer und erneutes Verbinden

- **Netzpuffer** („Einstellungen → Netzpuffer“): 0,5 s, 1 s (Standard), 1,5 s, 3 s, 5 s, 10 s. Ein größerer Puffer
  bedeutet weniger Ruckeln bei langsamem Internet, aber der Sender startet langsamer; 0,5 s — nur für eine schnelle
  und stabile Verbindung. Ein früher gespeicherter Standardwert von 1,5 s wird beim Update auf 1 s gesetzt. Wirkt mit
  VLC (`:network-caching`); die neue Größe gilt sofort, an derselben Stelle.
- **Automatisches Neuverbinden**: Reißt der Stream ab (Fehler, der Server hat die Sendung geschlossen, das Bild steht
  länger als 15 s oder die Verbindung hängt länger als 30 s), macht das Programm 3 Versuche mit Pausen von 2, 4 und
  8 s („Verbindung zum Stream verloren — erneutes Verbinden (1/3)…“). Im Archiv geht die Wiedergabe ab derselben
  Sekunde weiter. Nach 3 Fehlschlägen — eine Meldung in der Statusleiste; Senderwahl, Pause oder „Stopp“ brechen die
  Versuche ab. Spielt der Stream nach der Wiederherstellung 20 s stabil, wird der Versuchszähler zurückgesetzt.

## Lautstärke und Seitenverhältnis pro Sender

- **Lautstärkeangleichung** („Einstellungen → Wiedergabe“, standardmäßig an): leise und laute Sender klingen etwa
  gleich — der VLC-Filter „Lautstärke-Normalisierer“ (`normvol`). Funktioniert nur mit VLC; nach dem Umschalten wird
  der Stream an derselben Stelle neu geöffnet.
- **Lautstärke pro Sender**: Die an einem Sender eingestellte Lautstärke wird für ihn gemerkt und beim nächsten
  Einschalten wiederhergestellt. Ein Sender ohne eigene Lautstärke behält die aktuelle.
- **Seitenverhältnis pro Sender**: Das gewählte 16:9, 4:3, „Zuschneiden“ oder „Strecken“ wird für den Sender gemerkt
  und von selbst eingeschaltet; „Orig.“ — nichts zu merken. Schalten Sie den Schalter aus, und das Seitenverhältnis
  gilt wieder für alle Sender.
- **„Zuschneiden“** ist eine neue Option für das Seitenverhältnis: Das Video füllt das ganze Fenster, Ränder darüber
  hinaus werden abgeschnitten (praktisch für 4:3 mit schwarzen Balken, die in 16:9 eingebrannt sind). „Zuschneiden“
  und „Strecken“ passen sich der Fenstergröße an.
- Gespeichert in `settings.json` (Schlüssel `chan_prefs`, höchstens 2000 Sender — ältere werden verdrängt).

## Bild im Bild

Das Fenster lässt sich mit der Maus am Video an eine beliebige Stelle des Bildschirms ziehen (mit Einrasten an den
Rändern, wie gewöhnliche Windows-Fenster); ein Doppelklick vergrößert das Video weiterhin. Ort und Größe werden
gemerkt — beim nächsten Mal öffnet sich das Fenster an derselben Stelle (wenn dieser Bildschirm angeschlossen ist).

## Audioausgabegerät

Der Ton geht an das Standard-Ausgabegerät in Windows. Wird es gewechselt (Lautsprecher ↔ Kopfhörer, Bluetooth,
HDMI), schaltet das Programm den Ton sofort ohne Neustart auf das neue Gerät um — in der Statusleiste erscheint „Ton
umgeschaltet auf: …“. Mit VLC erfolgt das Umschalten im laufenden Betrieb; kennt VLC das neue Gerät nicht, wird der
Stream an derselben Stelle neu geöffnet (im Archiv — ab derselben Sekunde).

## Kategorie und Playlist-Aktualisierung

- „Beim Start zur zuletzt gewählten Kategorie zurückkehren“ — beim Start öffnet sich die Gruppe (oder „Favoriten“), die
  beim letzten Mal gewählt war; wenn ausgeschaltet — „Alle Sender“.
- „Playlist aktualisieren“: stündlich / alle 3 Stunden / alle 6 Stunden / alle 12 Stunden, täglich (Standard), alle
  drei Tage, wöchentlich. Playlist per Link: Beim Start wird die gespeicherte Kopie genommen, wenn sie neuer als das Intervall ist. Solange das Programm geöffnet
  ist, wird die Playlist im Hintergrund im gewählten Intervall aktualisiert (der Ruhezustand des Computers wird
  berücksichtigt). Der aktuelle Sender wird dabei nicht unterbrochen, Kategorie und Suche bleiben erhalten. F5 —
  manuell aktualisieren.

## Seitenleisten

„Sender“ und „Programm“ ändern ihre Breite mit der Maus — ziehen Sie den Trenner (der Zeiger wird zu ↔, die Linie
wird hervorgehoben).

| | Minimum | Maximum | Standard |
|---|---|---|---|
| Sender | 240 px | 480 px | 300 px |
| Programm | 260 px | 520 px | 340 px |
| Player (Mitte) | 480 px | — | der ganze Rest |

- Ein Doppelklick auf den Trenner — die Standardbreite des Nachbarpanels.
- Zieht man ein Panel schmaler als das Minimum, klappt es zusammen. Zurückholen: vom Rand ziehen, Strg+[ (Sender),
  Strg+] (Programm), die Menüeinträge „Sender / Programm anzeigen“ oder die Schaltfläche „Sender“ in der Leiste.
- Im Vollbild sind die Panels ausgeblendet; nach dem Verlassen kehren sie in ihrer früheren Breite zurück.
- Breiten und Zusammengeklapptes bleiben zwischen den Starts erhalten; passen sie nicht ins Fenster — Standardwerte.
  Der Hauptmenü-Eintrag „Panel-Anordnung zurücksetzen“ stellt alles wie vorher her.
- Die Größen sind in logischen Pixeln; bei 100–200 % Skalierung sind die Proportionen dieselben.

## Listendichte

„Einstellungen → Aussehen → Dichte der Programmliste“: **Kompakt**, **Normal** (Standard), **Großzügig** und ein
Regler „Zeilenabstand“ 0–24 px (eine Voreinstellung setzt einfach den Regler).

| Voreinstellung | Abstand | Zeile (logische px) | bei 125 % Skalierung |
|---|---|---|---|
| Kompakt | 2 px | 26 | ≈ 32 px |
| Normal | 8 px | 32 | ≈ 40 px |
| Großzügig | 24 px | 48 | ≈ 60 px |

Ein eigener Regler „Dichte der Senderliste“. Änderungen sind sofort sichtbar, „Abbrechen“ macht sie rückgängig. Die
Werte werden in `%APPDATA%\BestIPTV\settings.json` gespeichert — Schlüssel `epg_spacing` und `channel_spacing`.

## Installation (Windows)

1. Python 3.10+ — https://www.python.org/downloads/ (Häkchen „Add to PATH“).
2. **VLC 64-Bit** — https://www.videolan.org/ (optional: Ist VLC nicht installiert, lädt das Programm selbst ein
   integriertes VLC herunter, siehe „Integriertes VLC“).
3. Start: Doppelklick auf `run.bat` (installiert die Abhängigkeiten selbst) oder manuell:

```
pip install -r requirements.txt
python -m bestiptv
```

## Integriertes VLC

Die Reihenfolge bei der Wahl des Players: 1) das in Windows installierte VLC (wie bisher — ist eines da, wird es
genommen); 2) das integrierte VLC des Programms; 3) Qt Multimedia. Ist VLC in Windows nicht installiert und das
integrierte noch nicht heruntergeladen, **schlägt** das Programm 15 s nach dem Start **vor**, es herunterzuladen (eine
Benachrichtigung „Integriertes VLC herunterladen?“ — „Herunterladen“ / „Jetzt nicht“; nach „Jetzt nicht“ — wieder in
30 Tagen; „Player: VLC“ — wird sofort ohne Nachfrage heruntergeladen). Es wird vom offiziellen Server videolan.org
heruntergeladen (≈40 MB), im Hintergrund, nach `%LOCALAPPDATA%\BestIPTV\vlc\<Version>`. Einmal pro Woche wird nach
einer neuen VLC-3-Version gesucht (unter derselben Adresse, von der sich VLC selbst aktualisiert) und, falls es eine
gibt, heruntergeladen; die neue Version wird beim nächsten Start des Programms aktiviert, der alte Ordner wird
gelöscht. Prüfung des Downloads: SHA-256 des Archivs vom offiziellen Server (nur über HTTPS) und die
VideoLAN-Signatur von libvlc.dll und libvlccore.dll; konnte die Prüfsumme nicht bezogen werden — die
VideoLAN-Signatur jeder Bibliothek. Ein Fehlschlag — das Programm arbeitet weiter (mit Qt Multimedia) und versucht es
eine Stunde später erneut. Entpackt wird nur, was für die Wiedergabe nötig ist (ohne VLC-Oberfläche, Skins,
Übersetzungen, SDK).
Nach dem Entpacken wird der VLC-Modulcache (`plugins.dat`) mit dem offiziellen `vlc-cache-gen.exe` aus demselben
Archiv aufgebaut (die VideoLAN-Signatur wird geprüft, die Datei danach gelöscht): Der Cache aus dem Archiv passt nicht
— die entpackten Dateien haben eine andere Änderungszeit, und ohne Cache öffnete libVLC bei jedem Start alle ~250
Module (jedes wird zusätzlich vom Virenscanner geprüft) — das Programm startete um Sekunden langsamer. Ein von
früheren Versionen heruntergeladenes VLC (ohne Cache) wird einmal neu heruntergeladen. Ein langsamer Start (mehr als
5 s oder libVLC länger als 2 s) wird ins Protokoll geschrieben: „Programmstart dauerte … s — libVLC wurde … s
geladen“.
Während VLC heruntergeladen wird, ist unten rechts im Fenster (über dem Programm, nicht über dem Video) die
Benachrichtigung „Integriertes VLC wird geladen“ zu sehen — die Version, wie viel von wie vielen MB geladen ist,
Prozent. Wenn fertig — „VLC ist bereit“ mit den Schaltflächen „Neu starten“ (das Programm schließt sich und öffnet
sich sofort wieder auf demselben Sender und an derselben Archivstelle) und „Später“. Ein Fehler — „VLC konnte nicht
geladen werden“ mit Grund und der Schaltfläche „Wiederholen“. Das Kreuz blendet die Benachrichtigung aus (der
Download läuft weiter). Im Vollbild und bei „Bild im Bild“ wird die Benachrichtigung nicht gezeigt — sie erscheint,
wenn man zum normalen Fenster zurückkehrt. Ist VLC schon da und gibt es keine Updates, gibt es keine
Benachrichtigungen.

**Aus dem Installer.** Auf der Komponentenseite — „Integriertes VLC (≈40 MB) — für 4K-Sender“, standardmäßig **nicht
angehakt**; über der Liste — ein Hinweis, es anzuhaken, wenn man 4K schaut (mit VLC laufen 4K und schwere Streams
flüssig). Ist VLC schon in Windows installiert (derselbe HKLM-Schlüssel, den das Programm prüft), ist der Eintrag
ausgegraut: „nicht nötig (in Windows ist VLC … vorhanden)“. Nach dem Kopieren der Dateien startet der Installer
`BestIPTV.exe --install-vlc "<Programmordner>\vlc"`: Das Programm lädt VLC selbst herunter und prüft es (wie bei
einem Update) und zeigt ein kleines Fenster mit Fortschritt und der Schaltfläche „Abbrechen“. VLC wird in den
Programmordner gelegt (dort schreibt nur der Administrator; für alle Benutzer verfügbar). Hat es nicht geklappt,
wird die Installation trotzdem abgeschlossen, und auf der letzten Seite steht: „VLC wurde nicht geladen — das
Programm lädt es beim Start selbst“. Beim Deinstallieren des Programms wird der Ordner `vlc` nur gelöscht, wenn ihn
Best IPTV angelegt hat (die Markierungsdatei `bestiptv-vlc.txt`).

**Player** („Einstellungen → Wiedergabe“): „Auto: VLC, falls vorhanden“ (Standard — VLC aus Windows, dann das
integrierte, sonst der integrierte Qt-Player), „VLC“ (nur VLC; ist keines da — wird es heruntergeladen) oder
„Integrierter Player (Qt)“ (ohne VLC: es wird weder heruntergeladen noch aktualisiert). Unter dem Namen — worüber das
Video jetzt läuft. Eine Änderung wirkt nach einem Neustart: Es erscheint eine Benachrichtigung mit der Schaltfläche
„Neu starten“. Schlüssel `player_backend`.

Der Zustand und die Schaltfläche „Herunterladen“ / „Prüfen“ — „Einstellungen → Wiedergabe → Integriertes VLC“; welches
VLC benutzt wird (Version und „integriert“ / „VLC aus Windows“) — unter „Über“ und in den „Stream-Informationen“.
Liegt ein Ordner `vlc` mit VLC neben BestIPTV.exe, gilt er ebenfalls als integriert (das neuere von beiden wird
genommen).

## Funktionen

| Funktion | Wie es funktioniert |
|---|---|
| M3U/M3U8-Playlists | Datei oder direkter Link, XMLTV-Programmführer (`.xml`/`.xml.gz`), Archiv per `catchup`, automatische Aktualisierung, zuletzt verwendete Quellen |
| Archiv | ✔ die Sendungskarte „Aus dem Archiv ansehen“ oder Doppelklick (`?utc=…&lutc=…`), die Schaltfläche „Live“ |
| Archiv-Spulen | ✔ Zeitleiste (Klick/Ziehen/Mausrad), Schaltflächen ±10/±30 s, Tasten, Zurückspulen aus dem Live-Bild |
| Audiospuren | ✔ Wahl, pro Sender gemerkt |
| Untertitel | Spurwahl, pro Sender gemerkt |
| HLS-Qualität | Auto / 1080p / 720p / 480p |
| Suche im Programm aller Sender | mit Sprung ins Live-Bild oder Archiv |
| Live-Pause | mit Fortsetzung über das Archiv, **Archivgeschwindigkeit** bis 2× |
| Stream-Informationen | ✔ |
| Fehlerprotokoll | unter „Über“: Abstürze, abnormale Beendigungen, Wiedergabefehler |
| Netzpuffer | 0,5–10 s und **automatisches Neuverbinden** (3 Versuche, im Archiv — ab derselben Sekunde) |
| Designs | wie im System / hell / dunkel — sofort, ohne Neustart |
| Sprachen | Russisch, Englisch, Französisch, Deutsch, Niederländisch, Spanisch, Ukrainisch — sofort, ohne Neustart |
| Der Ton folgt dem Windows-Ausgabegerät (Lautsprecher ↔ Kopfhörer) ohne Neustart | ✔ |
| Favoriten, Kindersicherungs-Passwort, 18+ | ✔ (lokal); die Reihenfolge der Favoriten — per Ziehen mit der Maus |
| Seitenverhältnis (Schaltfläche in der Player-Leiste), Lautstärke, Vollbild, Bild im Bild | ✔ |
| Letzter Sender beim Start | ✔ |

### Spulen (Archiv und Zurückspulen des Live-Bildes)

Funktioniert bei Playlists mit Archiv (⏪ im Namen).

- Die **Zeitleiste** unter dem Video umfasst die aktuelle Sendung aus dem Programmführer: ein Klick — Sprung an die
  Stelle, Ziehen — mit Zeit-Tooltip, das **Mausrad** — ±30 s pro Raste (mit Umschalt — ±5 Min.). Beim Überschreiten
  der Sendungsgrenze wechselt die Zeitleiste zur nächsten.
- **Schaltflächen** −10s · ⏮ vorheriger Sender · ⏸ · nächster Sender ⏭ · +10s (−10/+10 gedrückt halten für kontinuierliches Spulen).
- **Tasten**: Umschalt+←/→ — 10 s, Alt+←/→ — 30 s, Strg+←/→ — 1 Min., Alt+Umschalt+←/→ — 5 Min. (← / → ohne
  Zusatztaste — Sender).
- Aus dem **Live-Bild** kann man zurückspulen — der Player wechselt ins Archiv; Vorspulen bis „jetzt“ bringt zurück
  ins Live-Bild.

Wie es aufgebaut ist (`bestiptv/timeline.py`): Das Archiv öffnet sich als `href?utc=<Beginn>&lutc=<jetzt>`, die
Position = `utc` + die vom Player gespielte Zeit. Beim Spulen:
1. das Ziel ist weniger als 30 s von „jetzt“ entfernt → Live-Bild;
2. der Stream ist spulbar und das Ziel liegt im bereits verfügbaren Stück (MP4 oder HLS mit `#EXT-X-ENDLIST`) →
   Suchen innerhalb des Streams;
3. sonst (gewöhnliches „Live“-HLS/TS) → der Stream wird mit neuem `utc` neu geöffnet, `lutc` = aktuelle Zeit.

Schnelle Tastendrücke werden zu einer Anfrage zusammengefasst (0,45 s). Hat der Server den Archiv-Stream geschlossen
(`lutc` erreicht), geht die Wiedergabe an derselben Stelle weiter, nicht vom Anfang und nicht im Live-Bild.

### Tasten
**← / →** — vorheriger / nächster Sender (im Fenster und im Vollbild) · **Rücktaste** — zurück zum Sender, der vor dem
aktuellen angesehen wurde (nochmals — wieder zurück) · **↑ / ↓** — Lautstärke ±5 % — wo auch immer der Fokus im
Fenster ist (Liste, Programmführer, Schaltflächen); nur beim Tippen in der Suche bewegen ←/→ den Cursor, während
↓ / ↑ zwischen Suchfeld und Treffern wechseln · Leertaste — Pause / Fortsetzen (ebenfalls, wo auch immer der Fokus
ist; beim Tippen in der Suche — ein gewöhnliches Leerzeichen) · F / F11 — Vollbild · Esc — verlassen · Bild auf/ab —
Sender · M — Ton aus · Strg+↑/↓ — Lautstärke · A — Audiospur · C — Untertitel · I — Stream-Informationen ·
Strg+F / Strg+K — Suche · Strg+D — zu den Favoriten · F5 — aktualisieren.
Spulen: Umschalt+←/→ — 10 s, Alt+←/→ — 30 s, Strg+←/→ — 1 Min., Alt+Umschalt+←/→ — 5 Min., das Mausrad auf der
Zeitleiste.
Rechtsklick auf einen Sender — Favoriten, Kindersicherungs-Passwort, Link kopieren.

## Sicherheit

- Links aus einer Playlist werden nur mit den Schemata http(s), rtmp(s), rtsp, rtp, udp, mms geöffnet; `file://`,
  `smb://`, `\\Server\Ordner` und Zeichenfolgen, die mit `-` beginnen, werden abgelehnt (Schutz vor dem Lesen lokaler
  Dateien, dem Abfluss eines NTLM-Hashs und dem Einschleusen von Player-Optionen). Symbole — nur http(s).
- Text vom Server (Namen, Sendungsbeschreibungen, Fehler) wird maskiert — HTML/Links darin funktionieren nicht.
- Kindersicherungs-Passwort: PBKDF2-SHA256 (300 000 Iterationen, zufälliges Salz), nach 3 Fehlern — eine Pause von
  30 s, die sich verdoppelt. Das ist ein Schutz vor Kindern, nicht vor dem Administrator des Computers: Das Passwort
  wird lokal gespeichert.
- libvlc.dll wird nur über den vollständigen Pfad geladen: aus dem in HKLM angegebenen VLC-Ordner oder aus dem Ordner
  des integrierten VLC (nicht aus PATH und nicht aus dem aktuellen Ordner). Das integrierte VLC ist nur ein geprüftes
  (Prüfsumme / VideoLAN-Signatur, siehe „Integriertes VLC“).
- Der Deinstaller entfernt nur seine eigenen Dateien. Das Fehlerprotokoll ist auf 1 MB begrenzt.

## Bauen der .exe und des Installers

Ein fertiger Installer: `BestIPTV-Setup-<Version>.exe` (Windows 10 1903+ / 11, 64-Bit). Der Installer ist ~31 MB groß,
das installierte Programm ~99 MB: `BestIPTV.spec` lässt unnötige Teile von Qt weg (QML/Quick, Software-OpenGL, SVG,
überzählige Plattformen, Stile, Bildformate und Qt-Übersetzungen für andere Sprachen). UPX wird nicht benutzt — damit
komprimierte Qt-Bibliotheken gehen oft kaputt und erschrecken Virenscanner.

Fenstercode: `modern.py` (Aufbau des Fensters, Sender, Menüs, Design) und Teile in `ui_*.py` — `ui_widgets`
(gemeinsame Widgets, Hauptmenü, Titelleiste), `ui_delegates` (Zeichnen der Zeilen), `ui_bar` (die Leiste über dem
Video), `ui_program` (Programmführer und Sendungskarte), `ui_search` (Suche), `ui_fullscreen` (Vollbild, PiP,
Player-Tasten).
Selbst neu bauen (unter Windows):

```
pip install -r requirements.txt pyinstaller
cd packaging
pyinstaller --noconfirm BestIPTV.spec           # -> packaging\dist\BestIPTV\BestIPTV.exe
"C:\Program Files (x86)\NSIS\makensis.exe" installer.nsi   # -> BestIPTV-Setup-<Version>.exe
```

## Fehlerprotokoll

„Über“ zeigt, wie viele Einträge im Protokoll sind und wie viele davon Abstürze; die Schaltfläche
**„Fehlerprotokoll…“** öffnet eine Liste: Zeit, Art des Eintrags, Titel und darunter — Einzelheiten (der Aufrufstapel).
Ein Filter „Alle / Abstürze und abnormale Beendigungen / Fehler / Wiedergabe“, Schaltflächen „Eintrag kopieren“ (mit
den Versionen von Programm und Windows — praktisch zum Senden), „Ordner öffnen“, „Protokoll leeren“.

Was aufgezeichnet wird (`%APPDATA%\BestIPTV\error.log`, bis 1 MB, der ältere Teil — `error.log.1`):
- **Absturz des Programms** — ein Abbruch innerhalb von Qt / VLC / Python: der Stack aller Threads im Moment des
  Absturzes;
- **abnormale Beendigung** — das Programm hat sich nicht von selbst geschlossen (hing und wurde im Task-Manager
  beendet, der Computer wurde ausgeschaltet); sichtbar beim nächsten Start;
- **Fehler** — unbehandelte Ausnahmen, auch in Hintergrund-Threads und -Aufgaben, kritische Qt-Meldungen;
- **Wiedergabe** — der Stream hat sich nicht geöffnet, das Neuverbinden ist fehlgeschlagen (Sender, Modus, Server);
  derselbe Senderfehler — höchstens einmal pro Minute.
Erwartete Situationen (kein Netz, der Server hat nicht geantwortet) kommen nicht ins Protokoll — darüber informiert
das Programmfenster.

## Automatische Tests

`tests/test_*.py`, Start: `python tests/test_<name>.py`. Die Fenster werden mit einer Test-Playlist
(`tests/fake_source.py`) ohne Netz geprüft. `test_features.py` prüft Audiospuren, `test_playback.py` —
Untertitel, HLS-Qualität, Puffer, Neuverbindung und Sprachwechsel (einige Prüfungen brauchen ffmpeg).
