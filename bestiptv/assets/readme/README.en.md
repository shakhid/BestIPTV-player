# Best IPTV

An M3U IPTV playlist player for Windows. Version 1.2.1.
It opens a playlist from a file or a direct link, shows the XMLTV programme guide (from the playlist
or from third-party sources), and archive and seeking for channels with catchup.

## Data and privacy

- **The app collects nothing**: no servers of its own, no accounts, analytics, telemetry or report
  uploads. The error log is kept only on your computer (`%APPDATA%\BestIPTV`).
- Network access: streams, logos and the guide from your playlist; playlists and XMLTV addresses
  you entered yourself; videolan.org (download and verification of the bundled VLC).
- Best IPTV contains and sells no channels: it is a player for your own playlist.

## Appearance

A custom title bar with search (Ctrl+K), a rail "Channels / Favorites / Recent", channel cards with the current
programme and progress, video with a control bar on top, "Now / Next" cards, a programme guide by day, and a
full-screen mode with a channel strip (←/→ switch channel, ↑/↓ volume; the panels hide after 3 s without mouse
movement — adjustable from 0.5 to 5 s in "Settings → Hide the panel after").
In the window, the control bar and the "● LIVE" / channel-name badges hide too: while the cursor is over the
video they are always visible; when the cursor leaves the video they disappear after the same delay, and
reappear immediately when it returns. They do not hide while the video is paused (or no channel is selected),
while a bar menu (audio, quality…) is open, while a slider is being dragged or the cursor is on the bar itself;
player keys (arrows, Space, Backspace) show the bar for that time. To keep the bar always visible in the window,
use "Settings → Don't hide the panel in the window" (in full screen the bar hides as usual). Picture-in-picture
is available. In a narrow window the "Programme" panel is removed automatically and secondary buttons (volume,
PiP, aspect ratio) are hidden from the control bar.
The window minimises and restores with a click on its taskbar icon, with system animations, shadow and screen-edge
snapping (the custom title bar stays). In full screen the bar has the same buttons as in the window: "LIVE",
volume, aspect ratio, picture-in-picture, audio, subtitles, quality (plus "Programme"); on a narrow screen volume
is hidden last.
The control bar and the channel strip are semi-transparent (20 % by default): the transparency of each is set
separately in "Settings → Panels over the video", from 0 % (opaque) to 80 %, with an instant preview. Only the
background becomes transparent — buttons and text stay crisp. For this the panels are frameless separate windows
owned by the main window (VLC draws video into its own Windows window, so ordinary widgets do not show through
it): they are always above the video, move and minimise together with the program and never take focus. The
full-screen background is black, with no Windows frame — on laptops with 125–150 % scaling no light strip is left
at the edges.
Top right is the avatar: a gradient circle with the first letter of the playlist
name; each playlist has its own constant colour.
The program runs as a single instance: starting it again (shortcut, Start menu, exe) does not open a second copy
but shows and brings the already open window to the front, including a minimised one. If the previous copy is
just closing (the window is gone but the process is still stopping the VLC stream — up to a few seconds), it
replies "closing", and the new launch waits for it and opens the window itself: the program opens on the first
try. The "single copy" lock is released as soon as the window is closed; a copy that has hung and does not
respond does not block the launch either.
The main menu (compact, 30 px rows): a header with avatar, playlist name and source; items with icons, the keyboard
shortcut as one badge on the right ("Ctrl P"); the highlighted item (mouse or arrows) is blue. "About" →
"Description (README)…" — this very text inside the program, with search (Ctrl+F, Enter — next).
The settings window is compact: two columns (left — source, appearance, panels over video; right — playback,
programme and access), with no title bar — drag it by any free spot.
The main menu (avatar at top right) and the settings window are opaque; their shadow and rounded corners are
the system ones, like Windows 11 windows and menus (on Windows 10 — a system shadow, square corners).

The fonts Inter (a Windows-hinted build) and JetBrains Mono are embedded (SIL OFL licence; the licence files are
in `bestiptv/assets/fonts`).

## Windows 11 background (Mica)

By default the blurred desktop wallpaper shows under the window, tinted to the theme (dark — almost black,
light — almost white), like Windows 11 apps; panels and cards on top of it are semi-transparent. The background
"stays put": when you move the window you see the part of the wallpaper it is standing over. An inactive window
is a solid theme colour (Windows does the same). The wallpaper is re-read when the window becomes active again.
It is switched off in "Settings → Appearance → Windows 11 background (Mica)" (instantly; "Cancel" rolls back).
The real system Mica is deliberately not used: Windows requires a transparent window for it, and VLC video does
not show in such a window — so the program draws the background itself (the wallpaper is scaled down and blurred
once, in the background).
How much wallpaper shows through is set in "Settings → Appearance → Mica background transparency" (0–40 %,
10 % by default; 0 % — a solid background). The "Channels" and "Programme" panels are denser than the centre of
the window: under the text the background is calm. Grey text (captions, times, numbers) adapts to the wallpaper:
the program finds the lightest (in the light theme — the darkest) spot under the panels and makes the captions
lighter (darker) so that the contrast stays at least 4.5:1.

**High text contrast** ("Settings → Appearance"): the main text is white (black in the light theme), captions
and times have contrast of at least 7:1 and are a little bolder.

## Channel list

- When you switch category the list opens at the first channel; when the playlist is refreshed within the same
  category the scroll position is kept.
- Channel logos are loaded only for visible rows (as you scroll, when they appear), not for the whole category
  at once. The picture is decoded and scaled down to 144 px in a background thread; a small copy is kept in
  memory, so drawing the list is cheap. Downloaded logos are kept in a disk cache (the `icons` folder).
- "What's on now" for list rows: when the category changes, requests for the previous one are cancelled (only
  the visible channels of the new one stay in the queue), and answers repaint the list in one batch, not one by one.

### Tiles

The button at the right above the channel list switches the view: "List" ⇄ "Tiles" (the choice is remembered,
key `channel_view`). A tile is a large logo, the name, what is on now (for medium and large) and a programme
progress bar; the playing channel has a frame in the accent colour, ★ is a favourite. The tooltip shows the name
and the programme with its time. The size is set in "Settings → Appearance → Tile size" (small / medium / large,
visible instantly, key `tile_size`); the number of columns is as many as fit the panel width — widen the panel
on a large screen and more tiles fit in a row. It is the same list: search, categories, favourites, right click,
Enter / double click work as usual. When focus is in the tiles, the arrows move the selection around the grid
(Enter plays the channel); elsewhere in the window ← / → still flip channels. The order of favourites is changed
by dragging only in "List" view. The channel strip in full screen does not change.

## Accent colour

"Settings → Appearance → Accent colour": green (default), blue, orange, purple or "As in Windows" (the colour
from "Personalisation → Colours", re-read when the window becomes active again). The colour changes instantly,
"Cancel" restores the previous one; key `accent`. All shades (buttons, sliders, the selected channel and day,
progress, text) are derived from one colour separately for the dark and the light theme so that text stays
readable (contrast at least 4.5:1); the text on an accent button is black or white depending on brightness.
"● LIVE" and errors stay red.

## Search

The search field (Ctrl+K) searches channels by name and by current programme — always among all channels of the
playlist, even if a category is selected. Up to 8 categories are all visible; with more, the first 8 are shown
and the rest are under "More". From 3 letters on, a **"Programmes"** section appears under the channel list —
a search by programme titles of all channels of the playlist for the days ahead ("Programme days ahead") and
back (for channels with an archive): "Where is football today?". At the top is what is on now (the "LIVE"
label), then future ones by time, then past ones ("ARCHIVE"). Click: on now — the channel live; already over —
the channel from the archive from the start of the programme; still ahead — the channel live, and the programme
is highlighted in the guide on the right. Case and "ё/е" do not matter. The guide of channels that is not loaded
yet is loaded by the program in the background (4 requests at a time, progress in the heading "searching the
guide 120/350…"), results appear as they load; a loaded guide is used for search for 3 hours. The match is
highlighted in channel and programme names.

From the keyboard: **↓** from the search field — to the results (↑ at the start of the list — back), **Enter**
in the field — play the first found channel (or programme), **Esc** — clear the search.

## Programme guide

One click on a programme in the guide on the right: a past one — watch from the archive at once, the current
one — live (as before), and at the same time a **card** opens at the bottom: day and time, duration,
description; "From the start" for the current one (with an archive), "Starts in 2 h 10 min" for a future one,
"No archive" for a past one without an archive. A click on the card itself — watch this programme (a past one —
from the archive). If instead of a guide the provider sends placeholders ("EPG not found", "No EPG", "N/A"…),
they are not shown — the channel says "No programme".

## Third-party EPG

The main guide comes from the playlist (`url-tvg` / `x-tvg-url` or the link set on the source).
A third-party EPG (XMLTV) complements it: for channels with no guide in the playlist (no EPG, empty,
only placeholders such as "EPG not found" / "N/A", an error or an outdated guide) and for channels
where the third-party EPG has a longer archive (programmes further back). If equal, the playlist
guide stays; gaps in one guide are filled from the other.

- **Settings → Playback, guide and access → Third-party EPG → "Configure…"**: links (`.xml` /
  `.xml.gz`) and XMLTV files in order; the checkbox turns a source on or off without removing it.
  Each shows its state: channels in the file, how many matched yours, or an error. "Update now";
  sources are downloaded again every 12 h (the "Update" setting; cache — the `epg` folder).
- Channels are matched by name, ignoring case, spaces, punctuation and HD/FHD/4K/+2 suffixes.
  **"Match channels…"** — a "channel → third-party EPG channel" table (by default only channels
  without a guide in the playlist); double-click to choose manually or "Don't use third-party EPG".
- Where the guide comes from the third-party EPG, a yellow "EPG" tag is shown. Archive works by
  programme time as usual (if the channel has an archive).
- The file is parsed in the background; the result is saved (`epg/ext_snapshot.json.gz`), so on the
  next start the guide appears within a second.

## Program icon

One icon — white, a screen made of red and dark-blue brackets, a "play" and a red LIVE badge (windows, taskbar,
exe, shortcuts, installer). The source files are in `packaging/icon_source` (ICO 16–256 px with small sizes drawn
separately, PNG 256/512, SVG); `python packaging/make_icons.py` copies them to `bestiptv/assets` and makes the
installer images. After installation Explorer refreshes shortcut icons at once (no reboot).

## Playlist source

On the first start (and via "Settings → Change" or "Change source…" in the menu) a choice
window opens:

- **File** — an M3U/M3U8/TXT playlist on the computer.
- **Direct link** — the playlist address (http/https) and, optionally, a link to an XMLTV guide (`.xml` or
  `.xml.gz`). A "Paste from clipboard" button; a link from the clipboard is filled in automatically.
  Download with a 25 s timeout; errors in plain words (404, no network, not a playlist, empty…).

Below — **recent**: all playlists that were opened (right click — rename, set the EPG link,
remove from the list; Delete — remove). Saved M3U playlists are visible in the playlist list of the main window
and you can switch between them (Ctrl+P). The last source opens automatically at the next start; if the file has
disappeared or the link does not respond, the window shows an error and a "Change source…" button.

What the M3U parser understands: `#EXTINF` with `tvg-id`, `tvg-name`, `tvg-logo`, `group-title`, `#EXTGRP`,
`url-tvg` / `x-tvg-url` in the header (several links separated by commas), `catchup`, `catchup-source`,
`catchup-days`, `tvg-rec`, archive defaults in the `#EXTM3U` header, a compressed playlist (`.gz`), encodings
UTF-8 / Windows-1251. `file://`, `smb://`, `\\server\…` links are skipped.

**Archive and rewind for M3U** (timeline, ±10/±30 s, rewinding live) — for channels with catchup: `shift`
(`?utc=…&lutc=…`), `flussonic` / `fs` / `flussonic-hls` / `flussonic-ts`, `xc` (Xtream Codes), `append` and
`default` with a `catchup-source` template (`{utc}`, `${start}`, `{lutc}`, `${end}`, `{duration}`,
`{duration:60}`, `{offset}`, `{Y}{m}{d}{H}{M}{S}`, `${(b)yyyy-MM-dd}`, etc.). The archive depth is
`catchup-days` (7 days by default); rewinding does not go further back.

**Refresh**: a playlist by link is stored on disk (`%APPDATA%\BestIPTV\playlists`) and downloaded again at the
"Refresh playlist" interval (every 1/3/6/12 hours, daily — the default, every 3 days, weekly), by F5 or the
"Refresh playlist" button in settings. At start the saved copy is opened if it is younger than this interval,
otherwise the playlist is downloaded. With no network the saved copy is opened with a warning. The XMLTV guide
is cached in `%APPDATA%\BestIPTV\epg` (refreshed at least every 12 hours). Channels with EPG are matched by
`tvg-id`, otherwise by name.

## Theme and language

- **Theme** ("Settings → Theme"): *As in the system* (default), *Light*, *Dark*. Changes instantly, with no
  restart and without stopping the video. In "As in the system" mode the program switches by itself when Windows
  changes the light/dark theme. The control bar and the icons over the video are always dark.
- **Language** ("Settings → Language"): *As in the system* (default; if the Windows language is not in the list —
  English), Russian, English, Français, Deutsch, Nederlands, Español, Українська. Changes instantly, with no restart: the window is
  rebuilt in the new language, the channel keeps playing from the same place (in the archive — from the same
  second), the selected category is kept. Standard Qt buttons (Yes/No, Cancel) are in the same language.
  Names of channels, groups and programmes come from the server and are not translated. **This README is also shown in the interface language** ("About → Description (README)…"). Translations are in
  `bestiptv/translations.py` and `bestiptv/translations_es_uk.py`, READMEs in `bestiptv/assets/readme`. "As in the system" means the Windows display language ("Settings → Time & language
  → Language & region → Windows display language"), then "Preferred languages" in order; the date format and
  keyboard layout are not considered. Which language was found is visible right in the list: "As in the system
  (English)", the item's tooltip lists all system languages.

## Audio tracks

The **"Audio 1/2"** button on the player control bar (and the "Audio track" item in the right-click menu on the
video) chooses the channel's sound track; the **A** key — the next track. If a channel has one track, the button
is inactive. The choice is remembered for each channel and applied by itself the next time it is opened (key
`audio_tracks` in settings).

## Subtitles

The **"CC"** button on the control bar (appears when the stream has subtitles) and the "Subtitles" item in the
right-click menu on the video — choose a subtitle track or "Off"; the **C** key — the next track. Enabled
subtitles highlight the button. The choice is remembered for each channel (key `subtitle_tracks`). With VLC,
VLC draws the subtitles; without VLC (Qt Multimedia) the program draws them itself — white text with an outline
at the bottom of the frame.

## Video quality (HLS)

If the stream is HLS with several quality variants (a master `.m3u8` playlist with `#EXT-X-STREAM-INF`), a
button **"Auto" / "1080p" / "720p"…** appears on the bar (and the "Video quality" item in the right-click menu).
*Auto* — the player adapts to the network speed by itself; *1080p / 720p / 480p* — the best variant not higher
than the chosen one (if all are higher — the lowest). The choice is shared by all channels ("Settings → Video
quality (HLS)", key `video_quality`); a change applies at once — the stream is reopened at the same place. The
variants are learned from the master playlist, which the program downloads itself (up to 512 KB, 6 s timeout);
for ordinary TS streams there are no extra connections — the provider will not count it as a second viewing.

## Live pause and archive speed

- **Pausing live TV** on a channel with an archive: after "Resume" playback continues from the place where you
  paused (through the archive), not from the present moment; the timeline stays at the moment of the pause. A
  short pause (under 30 s) just resumes the live stream. "LIVE" returns to live TV.
- **"⏮ From start"** on the bar (channels with an archive): the programme on screen starts again from its beginning
  via the archive; "● GO LIVE" returns to live TV.
- **Pause with VLC.** VLC cannot pause many live streams (a stream with no seeking) — then the program pauses by
  itself: the sound is muted at once, the last frame stays on screen, and the stream is stopped. "Resume": on a
  channel with an archive — from the moment of the pause (as above), without an archive — live; in the archive —
  from the same second. If VLC accepted the pause but the stream keeps playing, the same pause is applied after
  0.7 s.
- **Archive speed**: the "1×" button on the bar (visible only in the archive) and the "Speed" item in the video
  menu — 1×, 1.25×, 1.5×, 2×. The speed is kept while seeking; in live it is always 1×.

## Stream information

The **I** key or "Stream information" in the right-click menu on the video: resolution, frame rate, video and
audio codec, current bitrate, HLS variant, buffer, dropped frames, server, player. Updated once a second; the
"Copy" button copies everything as text.

## Heavy streams (4K)

- If a stream does not start for more than 5 s (connecting or buffering), "Slow connection to the channel
  server… Wait or choose another channel" appears in the centre of the video — it is clear that the program has
  not hung but is waiting for the server. Playing, stopped, an error or another channel — the hint disappears.

- Switching channels does not wait for the previous stream to stop in the program's main thread: the previous VLC
  player is stopped in the background (its sound is muted at once, its video window is hidden), and the new
  channel starts as soon as the stop is finished. While it is going on, the program does not touch libVLC at all:
  when stopping, the VLC video window sends messages to the program's window and waits for a reply — if the main
  thread were itself waiting inside libVLC at that time, the program would hang. If the previous stream has not
  stopped in 1.5 s, the new one starts in a separate libVLC instance. When flipping quickly, only the last chosen
  channel starts. On exit the program waits for the stop for no longer than 3 s.
- Without VLC (Qt Multimedia) video up to Full HD is shown as before: every frame at once. Larger frames (4K) are
  converted to a picture on arrival, but no more often than the budget allows: the conversion takes no more than
  half of the main thread's time, and in between frames are skipped (the last skipped one is shown later from the
  frame held by QVideoSink itself — the program does not hold frames back), and 4K is scaled down to the window
  size at once. The conversion happens only in the main thread.
- Video without VLC stopped (the stream "buffers" for more than 3 s after playing) — details are written to the
  log: how many frames arrived and were shown, the frame type and format, the player state.
- "Stream information" (the I key) → the "Network and display" section: the delay to the stream server (TCP
  connect time, like a "ping"), download speed, headroom of speed over the stream bitrate (HLS: by the last
  segments; below ×1 — the internet is slower than the stream, up to ×1.5 — barely enough), how many times and
  for how long the video stopped, how many frames per second are really shown — and a conclusion: what is
  lagging — the internet, the server or the computer. For HLS the network is checked as soon as the window opens,
  for a continuous stream — by the "Check network" button (a second connection to the server: with providers that
  limit connections, viewing may be interrupted for a moment).
- Hang watchdog: if the window does not respond for more than 8 s, "Program not responding for N s" is written to
  the error log with the stack of all threads — you can see exactly where the program stopped.

## Buffer and reconnect

- **Network buffer** ("Settings → Network buffer"): 0.5 s, 1 s (default), 1.5 s, 3 s, 5 s, 10 s. A bigger buffer
  means fewer stutters on a slow internet, but the channel starts more slowly; 0.5 s — only for a fast and
  stable connection. A previously saved default of 1.5 s is changed to 1 s on update. Works with VLC
  (`:network-caching`); the new size applies at once, from the same place.
- **Auto-reconnect**: if the stream breaks (an error, the server closed the broadcast, the frame is frozen for
  more than 15 s or the connection hangs for more than 30 s), the program makes 3 attempts with pauses of 2, 4
  and 8 s ("Connection to the stream lost — reconnecting (1/3)…"). In the archive playback continues from the
  same second. After 3 failures — a message in the status bar; choosing a channel, pause or "Stop" cancels the
  attempts. If after recovery the stream plays stably for 20 s, the attempt counter is reset.

## Volume and aspect ratio per channel

- **Volume normalisation** ("Settings → Playback", on by default): quiet and loud channels sound about the same
  — the VLC "volume normaliser" filter (`normvol`). Works only with VLC; after switching, the stream is reopened
  at the same place.
- **Volume per channel**: the volume set on a channel is remembered for it and restored the next time it is
  played. A channel without its own volume keeps the current one.
- **Aspect ratio per channel**: the chosen 16:9, 4:3, "Crop" or "Stretch" is remembered for the channel and
  applied by itself; "Original" — nothing to remember. Switch the toggle off and the aspect ratio is shared by
  all channels again.
- **"Crop"** is a new aspect option: the video fills the whole window, edges beyond it are cut off (handy for
  4:3 with black bars baked into 16:9). "Crop" and "Stretch" adapt to the window size.
- Stored in `settings.json` (key `chan_prefs`, at most 2000 channels — older ones are pushed out).

## Picture-in-picture

The window can be dragged by the video to any place on the screen (with edge snapping, like ordinary Windows
windows); a double click still expands the video. The place and size are remembered — next time the window opens
in the same spot (if that screen is connected).

## Audio output device

Sound goes to the default output device in Windows. If you change it (speakers ↔ headphones, Bluetooth, HDMI),
the program moves the sound to the new device at once, with no restart — "Sound switched to: …" appears in the
status bar. With VLC the switch happens on the fly; if VLC does not know the new device, the stream is reopened
at the same place (in the archive — from the same second).

## Category and playlist refresh

- "Return to the last selected category on start" — at start the group (or "Favorites") chosen last time opens;
  if switched off — "All channels".
- "Refresh playlist": every hour / 3 hours / 6 hours / 12 hours, daily (default), every three days, weekly.
  Playlist by link: at start the saved copy is
  taken if it is newer than the interval. While the program is open, the playlist is refreshed in the background
  at the chosen interval (computer sleep is taken into account). The current channel is not interrupted, the
  category and search are kept. F5 — refresh manually.

## Side panels

"Channels" and "Programme" change width with the mouse — drag the divider (the cursor becomes ↔, the line is
highlighted).

| | minimum | maximum | default |
|---|---|---|---|
| Channels | 240 px | 480 px | 300 px |
| Programme | 260 px | 520 px | 340 px |
| Player (centre) | 480 px | — | all the remaining space |

- A double click on the divider — the neighbouring panel's default width.
- Drag a panel narrower than the minimum and it collapses. To bring it back: drag from the edge, Ctrl+[
  (channels), Ctrl+] (programme), the menu items "Show channels / programme" or the "Channels" button on the rail.
- In full screen the panels are hidden; after exit they return at their previous width.
- Widths and collapsed state are kept between launches; if they do not fit the window — the defaults. The main
  menu item "Reset panel layout" returns everything as it was.
- Sizes are in logical pixels; at 100–200 % scaling the proportions are the same.

## List density

"Settings → Appearance → Programme list density": **Compact**, **Normal** (default), **Spacious** and a "Row
spacing" slider 0–24 px (a preset simply sets the slider).

| preset | spacing | row (logical px) | at 125 % scaling |
|---|---|---|---|
| Compact | 2 px | 26 | ≈ 32 px |
| Normal | 8 px | 32 | ≈ 40 px |
| Spacious | 24 px | 48 | ≈ 60 px |

A separate "Channel list density" slider. Changes are visible at once, "Cancel" rolls them back. Values are
stored in `%APPDATA%\BestIPTV\settings.json` — keys `epg_spacing` and `channel_spacing`.

## Installation (Windows)

1. Python 3.10+ — https://www.python.org/downloads/ (tick "Add to PATH").
2. **VLC 64-bit** — https://www.videolan.org/ (optional: if VLC is not installed, the program downloads a
   built-in VLC by itself, see "Built-in VLC").
3. Run: double-click `run.bat` (it installs the dependencies itself) or manually:

```
pip install -r requirements.txt
python -m bestiptv
```

## Built-in VLC

The order in which a player is chosen: 1) VLC installed in Windows (as before — if there is one, it is used);
2) the program's built-in VLC; 3) Qt Multimedia. If VLC is not installed in Windows and the built-in one has not
been downloaded yet, 15 s after start the program **offers** to download it (a notification "Download built-in
VLC?" — "Download" / "Not now"; after "Not now" — again in 30 days; "Player: VLC" — it is downloaded at once,
without asking). It is downloaded from the official videolan.org server (≈40 MB), in the background, into
`%LOCALAPPDATA%\BestIPTV\vlc\<version>`. Once a week a new VLC 3 version is checked (at the same address VLC
itself updates from) and, if there is one, downloaded; the new version is enabled at the next start of the
program, the old folder is deleted. Download verification: the SHA-256 of the archive from the official server
(over HTTPS only) and the VideoLAN signature on libvlc.dll and libvlccore.dll; if the checksum could not be
obtained — the VideoLAN signature on each library. A failure — the program keeps working (with Qt Multimedia)
and tries again an hour later. Only what is needed for playback is unpacked (no VLC interface, skins,
translations, SDK).
After unpacking, the VLC module cache (`plugins.dat`) is built with the official `vlc-cache-gen.exe` from the
same archive (the VideoLAN signature is checked, the file is deleted after use): the cache from the archive does
not fit — the unpacked files have a different modification time, and without the cache libVLC opened all ~250
modules at every start (each is also checked by antivirus) — the program started seconds slower. A VLC
downloaded by earlier versions (without the cache) is downloaded once again. A slow start (more than 5 s or
libVLC longer than 2 s) is written to the log: "Program start took … s — libVLC loaded for … s".
While VLC is downloading, a notification "Downloading built-in VLC" is shown in the lower right corner of the
window (above the programme, not above the video) — the version, how much of how many MB is downloaded, percent.
When done — "VLC is ready" with "Restart" buttons (the program closes and opens again at once on the same
channel and archive position) and "Later". An error — "Could not download VLC" with the reason and a "Retry"
button. The cross hides the notification (the download continues). In full screen and picture-in-picture the
notification is not shown — it appears after you return to the normal window. If VLC is already there and there
are no updates, there are no notifications.

**From the installer.** On the components page — "Built-in VLC (≈40 MB) — for 4K channels", **unchecked** by
default; above the list — a tip to tick it if you watch 4K (with VLC, 4K and heavy streams play smoothly). If VLC
is already installed in Windows (the same HKLM key the program checks), the item is greyed out: "not needed (VLC
… is in Windows)". After copying the files the installer runs `BestIPTV.exe --install-vlc "<program folder>\vlc"`:
the program itself downloads and verifies VLC (as for an update) and shows a small window with progress and a
"Cancel" button. VLC is put in the program folder (only an administrator writes there; available to all users).
If it did not work, the installation finishes anyway, and the last page says: "VLC was not downloaded — the
program will download it itself at start". When the program is uninstalled, the `vlc` folder is deleted only if
Best IPTV created it (the marker file `bestiptv-vlc.txt`).

**Player** ("Settings → Playback"): "Auto: VLC if available" (default — VLC from Windows, then the built-in one,
otherwise the built-in Qt player), "VLC" (VLC only; if there is none — it is downloaded) or "Built-in player
(Qt)" (without VLC: it is not downloaded or updated). Under the name — what the video goes through now. A change
takes effect after a restart: a notification with a "Restart" button appears. Key `player_backend`.

The state and the "Download" / "Check" button — "Settings → Playback → Built-in VLC"; which VLC is used (version
and "built-in" / "VLC from Windows") — in "About" and in "Stream information". If a `vlc` folder with VLC lies
next to BestIPTV.exe, it is also treated as built-in (the newer of the two is taken).

## Features

| Feature | How it works |
|---|---|
| M3U/M3U8 playlists | file or direct link, XMLTV guide (`.xml`/`.xml.gz`), `catchup` archive, auto-refresh, recent sources |
| Archive | ✔ the programme card "Watch from the archive" or a double click (`?utc=…&lutc=…`), the "Live" button |
| Archive rewind | ✔ timeline (click/drag/wheel), ±10/±30 s buttons, keys, rewinding back from live TV |
| Audio tracks | ✔ choice, remembered per channel |
| Subtitles | choose a track, remembered per channel |
| HLS quality | auto / 1080p / 720p / 480p |
| Search in the guide of all channels | with a jump to live or the archive |
| Live pause | with resuming through the archive, **archive speed** up to 2× |
| Stream information | ✔ |
| Error log | in "About": crashes, abnormal terminations, playback errors |
| Network buffer | 0.5–10 s and **auto-reconnect** (3 attempts, in the archive — from the same second) |
| Themes | as in the system / light / dark — instantly, no restart |
| Languages | Russian, English, French, German, Dutch, Spanish, Ukrainian — instantly, no restart; README in the interface language |
| Sound follows the Windows output device (speakers ↔ headphones) with no restart | ✔ |
| Favorites, parental password, 18+ | ✔ (local); the order of favourites — by dragging with the mouse |
| Aspect ratio (button on the player bar), volume, full screen, picture-in-picture | ✔ |
| Last channel at start | ✔ |

### Rewind (archive and rewinding live TV)

Works on playlists with an archive (⏪ in the name).

- The **timeline** under the video covers the current programme from the guide: a click — jump to that point,
  dragging — with a time tooltip, the **mouse wheel** — ±30 s per notch (with Shift — ±5 min). When crossing the
  programme boundary the timeline switches to the next one.
- **Buttons** −10s · ⏮ previous channel · ⏸ · next channel ⏭ · +10s (hold −10/+10 for continuous rewind).
- **Keys**: Shift+←/→ — 10 s, Alt+←/→ — 30 s, Ctrl+←/→ — 1 min, Alt+Shift+←/→ — 5 min (← / → without modifiers
  — channels).
- From **live TV** you can rewind back — the player moves into the archive; rewinding forward to "now" returns
  to live.

How it works (`bestiptv/timeline.py`): the archive opens as `href?utc=<start>&lutc=<now>`, the position = `utc`
+ the time played by the player. When rewinding:
1. the target is closer than 30 s to "now" → live TV;
2. the stream is seekable and the target is inside the already available part (MP4 or HLS with
   `#EXT-X-ENDLIST`) → seek inside the stream;
3. otherwise (an ordinary "live" HLS/TS) → the stream is reopened with a new `utc`, `lutc` = the current time.

Quick presses are merged into one request (0.45 s). If the server closed the archive stream (reached `lutc`),
playback continues from the same place, not from the start and not live.

### Keys
**← / →** — previous / next channel (in the window and in full screen) · **Backspace** — go back to the channel
watched before the current one (again — back) · **↑ / ↓** — volume ±5 % — wherever the focus is in the window
(list, guide, buttons); only when typing in search do ←/→ move the cursor, while ↓ / ↑ move between the search
field and the results · Space — pause / resume (also wherever the focus is; when typing in search — an ordinary
space) · F / F11 — full screen · Esc — leave it · PgUp/PgDn — channel · M — mute · Ctrl+↑/↓ — volume ·
A — audio track · C — subtitles · I — stream information · Ctrl+F / Ctrl+K — search · Ctrl+D — add to favourites ·
F5 — refresh.
Rewind: Shift+←/→ — 10 s, Alt+←/→ — 30 s, Ctrl+←/→ — 1 min, Alt+Shift+←/→ — 5 min, the mouse wheel on the
timeline.
Right click on a channel — favourites, parental password, copy the link.

## Security

- Links from a playlist are opened only with the schemes http(s), rtmp(s), rtsp, rtp, udp, mms; `file://`,
  `smb://`, `\\server\folder` and strings starting with `-` are rejected (protection against reading local files,
  leaking an NTLM hash and player-option injection). Icons — http(s) only.
- Text from the server (names, programme descriptions, errors) is escaped — HTML/links in it do not work.
- Parental password: PBKDF2-SHA256 (300,000 iterations, random salt), after 3 mistakes — a 30 s pause that
  doubles. This protects against children, not against the computer's administrator: the password is stored locally.
- libvlc.dll is loaded only by full path: from the VLC folder given in HKLM, or from the built-in VLC folder (not
  from PATH and not from the current folder). The built-in VLC is only a verified one (checksum / VideoLAN
  signature, see "Built-in VLC").
- The uninstaller removes only its own files. The error log is limited to 1 MB.

## Building the .exe and the installer

A ready installer: `BestIPTV-Setup-<version>.exe` (Windows 10 1903+ / 11, 64-bit). The installer is ~31 MB, the
installed program ~99 MB: `BestIPTV.spec` leaves out unneeded Qt parts (QML/Quick, software OpenGL, SVG, extra
platforms, styles, image formats and Qt translations for other languages). UPX is not used — Qt libraries
compressed by it often break and scare antivirus programs.

Window code: `modern.py` (building the window, channels, menus, theme) and parts in `ui_*.py` — `ui_widgets`
(common widgets, the main menu, the title bar), `ui_delegates` (drawing rows), `ui_bar` (the bar over the
video), `ui_program` (the guide and the programme card), `ui_search` (search), `ui_fullscreen` (full screen, PiP,
player keys).
To rebuild yourself (on Windows):

```
pip install -r requirements.txt pyinstaller
cd packaging
pyinstaller --noconfirm BestIPTV.spec           # -> packaging\dist\BestIPTV\BestIPTV.exe
"C:\Program Files (x86)\NSIS\makensis.exe" installer.nsi   # -> BestIPTV-Setup-<version>.exe
```

## Error log

"About" shows how many entries are in the log and how many of them are crashes; the **"Error log…"** button opens
a list: time, kind of entry, title, and below — details (the call stack). A filter "All / Crashes and abnormal
terminations / Errors / Playback", buttons "Copy entry" (with the program and Windows versions — handy to send),
"Open folder", "Clear log".

What is recorded (`%APPDATA%\BestIPTV\error.log`, up to 1 MB, the older part — `error.log.1`):
- **program crash** — a crash inside Qt / VLC / Python: the stack of all threads at the moment of the crash;
- **abnormal termination** — the program closed not by itself (hung and was ended in Task Manager, the computer
  turned off); seen at the next start;
- **errors** — unhandled exceptions, including in background threads and tasks, critical Qt messages;
- **playback** — the stream did not open, reconnecting failed (channel, mode, server); the same channel error —
  no more than once a minute.
Expected situations (no network, the server did not reply) are not logged — the program window reports them.

## Automated tests

`tests/test_*.py`, run: `python tests/test_<name>.py`. Windows are checked with a test playlist
(`tests/fake_source.py`) without network access. `test_features.py` checks audio tracks,
`test_playback.py` — subtitles, HLS quality, buffer, reconnecting and language switching (some checks
need ffmpeg).
