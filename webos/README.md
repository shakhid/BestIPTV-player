# Best IPTV for LG webOS

An IPTV player for LG webOS TVs. It plays your own **M3U playlists** (by link, from a USB stick or
sent from a phone) and shows a **programme guide from XMLTV sources** (EPG), with archive
(catch-up) playback where the playlist supports it.

> Version 1.5.3. The app contains no playlists or channels: add your own.

[Русский](#best-iptv-для-lg-webos-русский)

---

## Install

The package is `BestIPTV-webOS-1.5.3.ipk` (app id `com.bestiptv.tv` + background service
`com.bestiptv.tv.service`). Two ways to install on an LG webOS TV.

### A. Homebrew Channel (rooted TV)

No LG account and no 50-hour renewal needed:

1. Copy `BestIPTV-webOS-1.5.3.ipk` to a USB stick (or host it on your network).
2. On the TV open **Homebrew Channel → Install from USB** (or **Install…**), select the `.ipk`.
   - Or from a computer with [webosbrew tools](https://github.com/webosbrew):
     `ares-install --device <tv> BestIPTV-webOS-1.5.3.ipk`
3. Launch **Best IPTV** from the TV launcher.

### B. Developer Mode (no root)

1. Install the **Developer Mode** app from the LG Content Store and enable Dev Mode (free LG
   developer account at developer.lge.com). Turn on **Dev Mode Session → Auto extend** so the
   session renews itself.
2. On a computer install the webOS CLI (`@webos-tools/cli`), then:
   ```
   ares-setup-device        # add your TV (host, port 9922, the passphrase from Dev Mode app)
   ares-install --device <tv> BestIPTV-webOS-1.5.3.ipk
   ```
3. Launch **Best IPTV**.

### Building the package yourself

The code in `app/` is kept readable; the package gets one minified script and minified CSS
(pictures are copied as they are):
```
cd webos/tools && npm install && node build.js     # -> webos/dist/app
cd .. && ares-package -o <out> dist/app service
```

---

## Playlists

- **Add a playlist**: Settings → Плейлист / Playlist → «Add playlist».
  - **By link**: type the M3U link with the on-screen keyboard.
  - **From a phone**: a QR code opens a small page on the TV's home network where you paste the link
    or choose a file.
  - **From a USB stick**: pick an `.m3u` / `.m3u8` file.
- A link playlist is re-read on every start, every 6 / 12 / 24 hours, every 2 days or only by hand
  (Playlists → green «Edit»).
- `catchup` / `catchup-source` attributes give archive playback; `tvg-id`, `tvg-name`, `tvg-logo`
  and `group-title` are used for the guide, logos and categories.
- The guide address written in the playlist (`url-tvg` / `x-tvg-url`) is added to the EPG sources.

## Programme guide (EPG)

- Settings → Programme guide (EPG) lists the XMLTV sources (default **epg.one** and **iptvx.one**; it999 edem / ru2 and
  epgx.net are available but off). ◀ ▶ on a source turns it on/off, OK deletes it,
  «+ Add EPG source» adds your own XMLTV link.
- Channels are matched by `tvg-id` and by name. The guide is downloaded by the background service and
  refreshed every 6 / 12 / 24 hours or every 2 days; «Load now» loads it at once.
- Days back / forward for the guide are set in the same section.
- When several sources have a channel, every source is searched: the one with the longest archive or the one
  still running now wins.

## Remote control

| Key | Action |
|-----|--------|
| **OK / Info** | Player: channel list / panel (Settings → Player) |
| **Hold OK** | Channel menu: favourites, guide, watch from the start, move, PIN lock, hide |
| **▲ / ▼** | Player: panel / mini list of channels; lists: move selection |
| **CH+ / CH−** | Player: next / previous channel; programme guide: next / previous channel, same day |
| **0** | Player: previous channel |
| **1–9** | Enter a channel number |
| **◀ ▶** | Player: rewind / forward (archive); guide: switch day; lists: move |
| **Red** | Programme guide |
| **Green** | Favourites (add / remove) |
| **Yellow** | Lists: sort; lists over the video: search; player: next audio track |
| **Blue** | Player and lists over the video: previous channel; menus: back to the playing channel, or Settings |
| **Back** | Go up one screen |

OK, ▲, «Channels» and the colour keys can be changed in Settings → Player → **Remote keys**.

## What's new in 1.5.3

- **One meaning per colour key** (see the table above); the four buttons of the player panel follow the same order.
- **Settings tidied up:** category order and its editor are one row, one timer hides all menus over the video, clock
  moved to Player, sizes to View and theme, the time shift to the EPG section. **Default audio language** works.
- **Settings → Player → Remote keys:** OK, ▲, «Channels» and the four colour keys on one page.
- **Reset touches only the settings:** playlists, your EPG sources, favourites, hidden channels, your order, the PIN
  and the watch history stay; «No» is preselected.
- **CH+ / CH− in the programme guide** go to the next / previous channel on the same day. An archive programme of a
  PIN-locked channel started from the guide asks for the PIN.
- **«Channels» in the left menu** opens the channel list at once, without the folders screen.

## Features

- Designs: Modern (default), Classic, Glass, Cinema, Midnight; accent colours, background pictures,
  panel transparency.
- Five channel views (list + guide, big tiles, small tiles, compact list with category tabs, …),
  home screen with recent channels, favourites and «On air now».
- Channel order: as in the playlist, A→Z, Z→A, manual, recently / most watched, favourites first,
  archive first, by number. Category order and hidden categories; hidden channels.
- Player: pause, rewind / forward through the archive, «From the start», «● Live», ◀ ▶ previous /
  next channel beside Pause, audio track remembered per channel, 4K / FHD / HD / SD badge,
  «stream is slow» warning, auto-reconnect.
- Search by channel name (across alphabets) and through the programme guide.
- Parental PIN for channels and categories.
- Magic Remote pointer, mouse and USB keyboard work too.
- Interface languages: Russian, English, Dutch.

## Known limits

- Favourites cover the open playlist (channels of other playlists are not listed together).
- The custom-theme editor and UDP-proxy playback are not wired yet.

---

# Best IPTV для LG webOS (Русский)

IPTV-плеер для телевизоров LG на webOS. Воспроизводит ваши **плейлисты M3U** (по ссылке, с флешки
или с телефона) и показывает **программу передач из источников XMLTV** (EPG), с архивом там, где его
поддерживает плейлист.

> Версия 1.5.3. В приложении нет плейлистов и каналов — добавьте свои.

## Установка

Пакет `BestIPTV-webOS-1.5.3.ipk` (приложение `com.bestiptv.tv` + фоновая служба
`com.bestiptv.tv.service`).

### A. Homebrew Channel (рутованный телевизор)

Без аккаунта LG и без продления каждые 50 часов:

1. Скопируйте `BestIPTV-webOS-1.5.3.ipk` на флешку (или разместите в сети).
2. На телевизоре: **Homebrew Channel → Install from USB**, выберите `.ipk`.
   - Либо с компьютера: `ares-install --device <tv> BestIPTV-webOS-1.5.3.ipk`.
3. Запустите **Best IPTV** из списка приложений.

### B. Режим разработчика (без рута)

1. Установите приложение **Developer Mode** из LG Content Store и включите режим (нужен бесплатный
   аккаунт разработчика LG). Включите **Dev Mode Session → Auto extend**, чтобы сессия продлевалась
   сама.
2. На компьютере поставьте webOS CLI и выполните `ares-setup-device`, затем
   `ares-install --device <tv> BestIPTV-webOS-1.5.3.ipk`.
3. Запустите **Best IPTV**.

### Сборка пакета

```
cd webos/tools && npm install && node build.js     # -> webos/dist/app
cd .. && ares-package -o <out> dist/app service
```

## Плейлисты

- **Добавить плейлист**: Настройки → Плейлист → «Добавить плейлист».
  - **По ссылке** — набрать ссылку M3U экранной клавиатурой.
  - **С телефона** — QR-код открывает страничку в домашней сети телевизора, туда вставляется ссылка
    или выбирается файл.
  - **С флешки** — выбрать файл `.m3u` / `.m3u8`.
- Плейлист по ссылке перечитывается при каждом запуске, раз в 6 / 12 / 24 часа, раз в 2 дня или
  только вручную (Плейлисты → зелёная «Изменить»).
- Атрибуты `catchup` / `catchup-source` дают архив; `tvg-id`, `tvg-name`, `tvg-logo` и `group-title`
  используются для программы, логотипов и категорий.
- Адрес программы из плейлиста (`url-tvg` / `x-tvg-url`) добавляется в источники EPG.

## Программа передач (EPG)

- Настройки → Программа передач (EPG): список источников XMLTV (по умолчанию **epg.one** и **iptvx.one**; it999 edem /
  ru2 и epgx.net есть, но выключены). ◀ ▶ на источнике — вкл/выкл, OK — удалить,
  «+ Добавить источник EPG» — своя ссылка XMLTV.
- Каналы сопоставляются по `tvg-id` и названию. Программу загружает фоновая служба и обновляет раз в
  6 / 12 / 24 часа или раз в 2 дня; «Загрузить сейчас» — сразу.
- Там же — сколько дней назад / вперёд показывать.
- Если канал есть в нескольких источниках, просматриваются все: берётся тот, где архив длиннее или передача
  идёт сейчас.

## Пульт

CH± — переключение каналов (в программе передач — соседний канал в тот же день), OK — список
каналов / панель, удержание OK — меню канала, ▲▼ — панель / мини-список, ◀ ▶ — перемотка по архиву,
0 — прошлый канал, цифры — номер канала. Красная — программа передач, зелёная — избранное, жёлтая —
сортировка (в списках поверх видео — поиск, в плеере — следующая аудиодорожка), синяя — прошлый канал
в плеере и списках поверх видео (в меню — вернуться к каналу или настройки), Назад — на экран выше.
OK, ▲, «Каналы» и цветные кнопки меняются в Настройки → Плеер → **Кнопки пульта**.

## Что нового в 1.5.3

- **У каждой цветной кнопки одно значение** (см. выше); четыре кнопки панели плеера идут в том же порядке.
- **Настройки упорядочены:** порядок категорий и редактор — одна строка, один таймер скрывает все меню
  поверх видео, часы — в «Плеер», размеры — в «Вид и тема», сдвиг времени — в разделе EPG. Заработал
  **язык звука по умолчанию**.
- **Настройки → Плеер → Кнопки пульта:** OK, ▲, «Каналы» и четыре цветные кнопки на одной странице.
- **Сброс меняет только настройки:** плейлисты, свои источники EPG, избранное, скрытые каналы, свой порядок,
  PIN-код и история просмотра остаются; по умолчанию выбрано «Нет».
- **CH+ / CH− в программе передач** — соседний канал в тот же день. Передача из архива канала с PIN-кодом,
  запущенная из программы, спрашивает PIN.
- **«Каналы» в левом меню** сразу открывают список каналов, без экрана папок.

## Возможности

- Оформления: Современный (по умолчанию), Классика, Стекло, Кино, Полночь; цвет акцента, фоновые
  картинки, прозрачность панелей.
- Пять видов списка каналов, главный экран с недавними каналами, избранным и «Сейчас в эфире».
- Порядок каналов: как в плейлисте, А→Я, Я→А, ручной, недавние / частые, избранные первыми, с архивом
  первыми, по номеру. Порядок и скрытие категорий, скрытые каналы.
- Плеер: пауза, перемотка по архиву, «Сначала», «● В эфир», ◀ ▶ — прошлый / следующий канал рядом с
  «Пауза», аудиодорожка запоминается для каждого канала, значок 4K / FHD / HD / SD, предупреждение
  «Поток тормозит», автопереподключение.
- Поиск по названию канала (в любой раскладке) и по программе передач.
- Родительский PIN-код для каналов и категорий.
- Работают указка Magic Remote, мышь и USB-клавиатура.
- Языки интерфейса: русский, английский, нидерландский.

## Ограничения

- Избранное — в пределах открытого плейлиста.
- Редактор своей темы и UDP-прокси пока не подключены.
