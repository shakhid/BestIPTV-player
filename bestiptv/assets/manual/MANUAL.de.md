# Anleitung

Kurz: wo sich was befindet und wie man es einstellt. Das **Menü** ist die runde Schaltfläche mit einem Buchstaben oben rechts.
**Einstellungen** — Menü → „Einstellungen…“ (Strg+,).

## Erste Schritte
- **Playlist öffnen** — beim ersten Start: „Datei“ (eine M3U auf dem Datenträger) oder „Direkter Link“ (M3U-Adresse und optional ein XMLTV-Programm). Wechseln — Menü → „Quelle wechseln…“.
- **Mehrere Playlists** — die Auswahl über den Sendern (Name der Playlist) oder Strg+P für die nächste.
- **Playlist aktualisieren** — Menü → „Playlist aktualisieren“ (F5). Automatisch — Einstellungen → „Playlist aktualisieren“: stündlich … alle 2 Tage … wöchentlich.

## Sender und Kategorien
- **Kategorie** — die Schaltflächen über der Liste („Alle“, „★ Favoriten“, „Nachrichten“…). Weitere unter „Mehr“.
- **Favoriten** — Rechtsklick auf einen Sender → „Zu Favoriten hinzufügen“ oder Strg+D für den aktuellen. Der Stern links öffnet die Favoriten.
- **Zuletzt gesehen** — das Uhr-Symbol links.
- **Ansicht** — die Schaltfläche rechts über der Liste: „Liste“ oder „Kacheln“ (Kachelgröße in den Einstellungen).
- **Suche** — das Feld oben (Strg+K): nach Sendername und nach Sendung.

## Senderreihenfolge
Die Schaltfläche **⇅** über der Liste (oder Rechtsklick auf einen Sender → „Reihenfolge der Sender und Kategorien“). Abschnitt „Senderreihenfolge (in der Kategorie)“:
- wie in der Playlist (Playlist-Reihenfolge, auch für eine Playlist per Link), nach Name A → Z und Z → A, eigene Reihenfolge, zuletzt gesehen, am häufigsten gesehen, Favoriten zuerst, mit Archiv zuerst, nach Sendernummer aus der Playlist.

**Eigene Reihenfolge — Sender verschieben:**
1. Kategorie wählen (in der Suche und unter „Zuletzt gesehen“ ändert sich die Reihenfolge nicht).
2. **Strg + Klick** markiert einen Sender (er startet nicht); erneuter Klick hebt die Markierung auf. **Umschalt + Klick** markiert alle Sender bis zu diesem. Markierte Sender sind farbig mit ✓ hervorgehoben; über der Liste steht, wie viele markiert sind.
3. **Alt+↑ / Alt+↓** — nach oben / unten, **Alt+Pos1 / Alt+Ende** — ganz nach oben / unten. Dasselbe per Rechtsklick → „Markierte verschieben“. **Esc** hebt die Auswahl auf.
4. Oder **mit der Maus ziehen** (Ansicht „Liste“, wenn „Eigene Reihenfolge“ gewählt ist).
Jede Kategorie hat ihre eigene Reihenfolge; sie wird gespeichert. Verschiebt man Sender per Tastatur bei einer anderen Sortierung, wird die Reihenfolge automatisch „eigen“.

## Kategorienreihenfolge
**⇅** → Abschnitt „Kategorienreihenfolge“: wie in der Playlist, nach Name A → Z und Z → A, eigene Reihenfolge, nach Anzahl der Sender, zuletzt geöffnet.
- **„Reihenfolge und Ausblenden der Kategorien…“** öffnet eine Liste: Kategorie mit der Maus ziehen oder markieren und „Nach oben / Nach unten / Ganz nach oben / Ganz nach unten“ drücken. „★ Favoriten“ lässt sich genauso an jede Stelle verschieben (standardmäßig zuerst).
- **Kategorie ausblenden** — Haken in diesem Fenster entfernen. Ihre Sender bleiben in „Alle“ und in der Suche.
- „Wie in der Playlist“ in diesem Fenster stellt die ursprüngliche Reihenfolge wieder her.

## Programmführer und Archiv
- **Programm** — der rechte Bereich. Klick auf eine vergangene Sendung — aus dem Archiv ansehen (wenn die Playlist ein Archiv hat).
- **Tage zurück / voraus** — Einstellungen → „Programm und Zugang“.
- **Player-Tasten**: −10 · ⏮ vorheriger Sender · ⏸ Pause · nächster Sender ⏭ · +10 (Sender auch mit Bild↑ / Bild↓).
- **Spulen**: Umschalt+←/→ — 10 s, Alt+←/→ — 30 s, Strg+←/→ — 1 min, Mausrad auf der Zeitleiste. „⏮ Von vorn“ startet die Sendung von Anfang an, „● LIVE“ zurück zum Live-Bild.
- **Pause** — Leertaste oder ⏸. „Wiedergabe“ setzt an der Pausenstelle fort (bei Sendern mit Archiv — auch nach langer Zeit und auch, wenn der Stream abgebrochen ist); eine kurze Pause (unter 30 s) setzt einfach live fort.
- **Archivgeschwindigkeit** — die Schaltfläche „1×“ in der Leiste (nur im Archiv).

## Fremd-EPG
Einstellungen → „Programm und Zugang“ → „Fremd-EPG“ → „Einrichten…“.
- **Hinzufügen** — „Link hinzufügen…“ (XMLTV .xml / .xml.gz) oder „Datei hinzufügen…“. Der Haken schaltet eine Quelle ein oder aus, ohne sie zu löschen.
- **Welches Programm genommen wird**: das Hauptprogramm kommt aus der Playlist; das Fremd-EPG gilt für Sender ohne Programm in der Playlist und dort, wo sein Archiv länger ist (Sendungen weiter zurück); bei Gleichstand das der Playlist. Bei mehreren Quellen — die mit dem längsten Archiv; bei Gleichstand die weiter oben („Nach oben“ / „Nach unten“).
- Jede Quelle zeigt, wie viele Sender zugeordnet sind und **für wie viele Sender das Programm aus ihr stammt**; unten steht die Summe.
- **Programm erneut laden**: alle 6 h, 12 h, täglich oder alle 2 Tage. „Jetzt aktualisieren“ — sofort.
- **Falscher Sender** — „Sender zuordnen…“ (Doppelklick — von Hand wählen) oder Rechtsklick auf einen Sender → „Programm aus Fremd-EPG…“.
- Das gelbe Etikett „EPG“ kennzeichnet eine Sendung aus dem Fremd-EPG.
- **Haupt-EPG** (Einstellungen → „Programm und Zugang“ oder Fenster „Fremd-EPG“): „Aus der Playlist (url-tvg)“ oder „Extern“. Der Haupt-Programmführer gilt zuerst, Lücken füllt der andere.
- **Russischer Programmführer**: Ist der integrierte Programmführer eines Senders nicht auf Russisch (z. B. TLC auf Deutsch), der externe aber schon, wird der externe genommen. Abschaltbar per Häkchen an derselben Stelle.

## Ton und Bild
- **Lautstärke** — ↑ / ↓ (oder Strg+↑/↓), M — stumm. Jeder Sender kann seine eigene behalten (Einstellungen → „Lautstärke pro Sender“).
- **Tonspur** — Schaltfläche „Audio“ oder A (pro Sender gespeichert). **Untertitel** — C.
- **Seitenverhältnis** — Schaltfläche in der Leiste; pro Sender eigenes (Einstellungen).
- HLS-**Qualität** und **Netzwerkpuffer** — Einstellungen → „Wiedergabe“.
- **Vollbild** — F oder F11, Esc zum Verlassen. „Bild im Bild“ — Schaltfläche in der Leiste.
- **Qualitätsabzeichen** oben im Video neben LIVE und dem Sendernamen: SD / HD / FHD / 4K, nach der Bildgröße des Streams.

## Darstellung
Einstellungen → „Darstellung“: Sprache, Farbschema (hell / dunkel / wie Windows), Mica-Hintergrund, Akzentfarbe, Kachelgröße, Listendichte. Einstellungen → „Leisten über dem Video“: Transparenz der Leiste und der Senderleiste. Seitenbereiche: Strg+[ und Strg+] blenden sie aus / ein.

## Jugendschutz
- Erwachsenenkanäle — Einstellungen → „Programm und Zugang“ (mit Passwort).
- Beliebigen Sender sperren — Rechtsklick → „Mit Jugendschutz-Passwort sperren“.

## Wenn etwas nicht funktioniert
- Menü → „Über“ → „Fehlerprotokoll…“ — Wiedergabefehler und Abstürze.
- Ein Stream ruckelt — integriertes VLC installieren (das Programm bietet es an) oder den Puffer erhöhen.
- Beim Deinstallieren wird gefragt, ob gespeicherte Daten gelöscht werden sollen (Einstellungen, Anmeldung, Favoriten).
