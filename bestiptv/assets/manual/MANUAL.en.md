# Guide

In short: where things are and how to set them up. **Menu** is the round button with a letter at the top right.
**Settings** — Menu → "Settings…" (Ctrl+,).

## Getting started
- **Open a playlist** — on first start: "File" (an M3U on disk) or "Direct link" (an M3U address and, optionally, an XMLTV guide). To change it — Menu → "Change source…".
- **Several playlists** — the drop-down above the channels (playlist name), or Ctrl+P for the next one.
- **Refresh the playlist** — Menu → "Refresh playlist" (F5). Automatically — Settings → "Refresh playlist": every hour … every 2 days … every week.

## Channels and categories
- **Category** — the buttons above the list ("All", "★ Favourites", "News"…). The rest are under "More".
- **Favourites** — right-click a channel → "Add to favourites", or Ctrl+D for the current one. The star on the left opens favourites.
- **Recent** — the clock icon on the left.
- **View** — the button at the right above the list: "List" or "Tiles" (tile size is in Settings).
- **Search** — the field at the top (Ctrl+K): by channel name and by programme.

## Channel order
The **⇅** button above the list (or right-click a channel → "Order of channels and categories"). Section "Channel order (in category)":
- as in the playlist, by name A → Z and Z → A, custom order, recently watched, most watched, favourites first, with archive first, by channel number from the playlist.

**Custom order — how to move channels:**
1. Pick a category (the order can't be changed in search or in "Recent").
2. **Ctrl + click** marks a channel (it does not start playing); click again to unmark. **Shift + click** marks all channels up to that one. Marked channels are highlighted in colour with a ✓, and the line above the list says how many are selected.
3. **Alt+↑ / Alt+↓** — up / down, **Alt+Home / Alt+End** — to the top / bottom. Same via right-click → "Move selected". **Esc** clears the selection.
4. Or **drag them with the mouse** (in "List" view, when "Custom order" is chosen).
Every category keeps its own order, and it is remembered. If you move channels with the keys while another sort is chosen, the order becomes "custom" by itself.

## Category order
**⇅** → section "Category order": as in the playlist, by name A → Z and Z → A, custom order, by number of channels, recently opened.
- **"Category order and hiding…"** opens a list: drag a category with the mouse, or select it and press "Move up / down / to top / to bottom". "★ Favourites" moves the same way, to any place (by default it is first).
- **Hide a category** — untick it in that window. Its channels stay in "All" and in search.
- "As in the playlist" in that window restores the original order.

## Programme guide and archive
- **Guide** — the right panel. Click a past programme to watch it from the archive (if the playlist has an archive).
- **Days back / ahead** — Settings → "Guide and access".
- **Player buttons**: −10 · ⏮ previous channel · ⏸ pause · next channel ⏭ · +10 (channels also PgUp / PgDn).
- **Seeking**: Shift+←/→ — 10 s, Alt+←/→ — 30 s, Ctrl+←/→ — 1 min, mouse wheel on the timeline. "⏮ From start" plays the programme from its beginning, "● GO LIVE" goes back to live.
- **Pause** — Space or the ⏸ button. "Play" continues from the paused moment (on a channel with archive — even after a long time and even if the stream dropped); a short pause (under 30 s) just continues live.
- **Archive speed** — the "1×" button on the bar (archive only).

## Third-party EPG
Settings → "Guide and access" → "Third-party EPG" → "Configure…".
- **Add** — "Add link…" (XMLTV .xml / .xml.gz) or "Add file…". The tick turns a source on or off without deleting it.
- **Which guide is used**: the main one comes from the playlist; the third-party one is used for channels without a guide in the playlist and where its archive is longer (programmes further back in time); if equal, the playlist guide. With several sources — the one with the longest archive; if equal, the one higher in the list ("Up" / "Down").
- Each source shows how many channels matched and **for how many channels the guide was taken from it**; the total is at the bottom.
- **Download the guide again**: every 6 h, 12 h, day or 2 days. "Update now" — right away.
- **Wrong channel** — "Match channels…" (double-click to pick by hand) or right-click a channel → "Guide from third-party EPG…".
- The yellow "EPG" tag marks a programme from third-party EPG.
- **Main EPG** (Settings → "Guide and access", or the "Third-party EPG" window): "From playlist (url-tvg)" or "Third-party". The main guide is used first; its gaps are filled from the other.
- **Russian guide**: if a channel's built-in guide is not in Russian (e.g. TLC in German) but the third-party one is, the third-party guide is used. Turn it off with the checkbox in the same place.

## Sound and picture
- **Volume** — ↑ / ↓ (or Ctrl+↑/↓), M — mute. Each channel can keep its own (Settings → "Volume per channel").
- **Audio track** — the "Audio" button or A (remembered per channel). **Subtitles** — C.
- **Aspect ratio** — button on the bar; its own per channel (Settings).
- HLS **quality** and **network buffer** — Settings → "Playback".
- **Full screen** — F or F11, Esc to leave. "Picture in picture" — button on the bar.
- **Quality badge** at the top of the video next to LIVE and the channel name: SD / HD / FHD / 4K, from the stream's picture size.

## Appearance
Settings → "Appearance": language, theme (light / dark / as in Windows), Mica background, accent colour, tile size, list density. Settings → "Panels over video": bar and channel strip transparency. Side panels: Ctrl+[ and Ctrl+] hide / show them.

## Parental control
- Adult channels — Settings → "Guide and access" (with password).
- Lock any channel with a password — right-click → "Lock with parental password".

## If something doesn't work
- Menu → "About" → "Error log…" — playback errors and crashes.
- A stream stutters — install the built-in VLC (the app offers it) or raise the buffer.
- Uninstalling asks whether to delete saved data (settings, sign-in, favourites).
