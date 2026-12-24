<div align="center">

<img src="bestiptv/assets/icon.png" width="96" alt="Best IPTV">

# Best IPTV player

**A modern IPTV player for Windows and LG webOS TVs: your own M3U playlists (file or link), TV guide (XMLTV), archive, sorting, themes.**

<a href="https://github.com/shakhid/BestIPTV-player/releases/latest"><img src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20Download%20for%20Windows-2ea44f?style=for-the-badge&logo=windows&logoColor=white" alt="Download for Windows" height="44"></a>
&nbsp;
<a href="https://github.com/shakhid/BestIPTV-player/releases/latest"><img src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20Download%20for%20LG%20webOS-a50034?style=for-the-badge&logo=lg&logoColor=white" alt="Download for LG webOS" height="44"></a>

Windows 10 1903+ / 11 · 64-bit · LG webOS TV (rooted, Homebrew Channel) · [All releases](https://github.com/shakhid/BestIPTV-player/releases)

**English** · [Русский ↓](#ru)

</div>

## English

### Screenshots

<p align="center">
  <img src="docs/screenshots/en-main.png" width="100%" alt="Main window: channels, player, TV guide">
</p>
<p align="center">
  <img src="docs/screenshots/en-settings.png" width="60%" alt="Settings">
</p>

*Channel names, programmes and logos are blurred on the screenshots.*

### Download

1. Press the green **Download** button above (or open **[Releases → latest](https://github.com/shakhid/BestIPTV-player/releases/latest)**).
2. **Windows:** download **`BestIPTV-Setup-<version>.exe`** and run it. Optional in the installer: *Built-in VLC (≈40 MB)* for 4K channels and *Recommended third-party EPG*.
   **The EPG box is unticked by default.** If your playlist has no TV guide of its own (no `url-tvg`), tick it during setup or add a source later in **Settings → Third-party EPG** (ready-made links are in the [TV guide](#tv-guide-epg) section below).
3. **LG webOS TV:** download **`BestIPTV-webOS-<version>.ipk`** from the same release (see [LG webOS TV](#lg-webos-tv) below).

The program contains **no playlists and no channels**: you add your own.

### Updates

The Windows version checks GitHub at start-up. When a newer release is out it asks **"Update?"**; press **Update** and it downloads the new installer, closes and updates itself. **Later** skips that version. The check can be turned off in Settings → Playback → *Program updates*. The webOS app has no update check: install the new `.ipk` by hand.

### Features (Windows)

- **Playlists:** M3U / M3U8 from a file or a link, several playlists saved, auto-refresh (1 h … weekly, or 2 days for the guide). `tvg-id`, `tvg-name`, `tvg-logo`, `tvg-chno`, `group-title`, `catchup` / `catchup-source` / `catchup-days` / `tvg-rec` are understood.
- **Player:** VLC (installed in Windows or a built-in copy downloaded and checked from videolan.org) or the built-in Qt player. Audio tracks and subtitles (remembered per channel), HLS quality, network buffer, volume levelling, volume and aspect ratio per channel, picture-in-picture, full screen with a channel strip.
- **Quality badge:** SD / HD / FHD / 4K next to the channel name, updated after every channel switch.
- **Archive and live TV:** archive playback with a timeline, «⏮ From start» of the current programme, rewind/forward ±10 s, prev/next channel in the player bar, pause of live TV, «● Live» back to the broadcast, 2× archive speed, the place in the archive is remembered.
- **TV guide:** programme by day (days back / ahead), progress of the current programme, search through the guides of all channels (Ctrl+K), «EPG» badge on programmes from a third-party guide.
- **Sorting** (button ⇅ above the channel list):
  - **Channels:** as in the playlist, by name A → Z / Z → A, **your own order** (Ctrl/Shift + click to pick several, then Alt+↑ / Alt+↓ or drag with the mouse), recently watched first, most watched first, favourites first, channels with archive first, by channel number from the playlist.
  - **Categories:** as in the playlist, A → Z / Z → A, your own order, by number of channels, recently opened first; **hide** categories (their channels stay in «All» and in search); «★ Favourites» can be moved too.
- **Interface:** list or tiles (3 sizes), dark / light / system theme, 5 accent colours, Windows 11 Mica background, high-contrast text, line spacing and density, favourites, recently watched, parental password for 18+ channels.
- **Reliable:** auto-reconnect, pause is kept when a stream drops, stream diagnostics and network test, error log, one instance only.
- **7 languages**, switched at once: Русский, English, Français, Deutsch, Nederlands, Español, Українська (also the built-in README and manual).

### TV guide (EPG)

- **Two kinds of guide.** The guide **from the playlist** (the `url-tvg` / `x-tvg-url` link written in the playlist) and **third-party XMLTV sources** you add in Settings → Third-party EPG (Windows) or Settings → Programme guide (EPG) (webOS). Channels are matched by `tvg-id` and by name.
- **Main EPG** (Windows). You choose which guide is the main one: *From playlist* (default) or *Third-party*. The main guide is shown first.
- **Gaps are filled.** Where the main guide has no programme (nothing on now, holes in the past or the future), the other guide fills the gap. Such programmes carry a yellow **EPG** badge.
- **All sources are searched.** If several third-party sources have the channel, the one with the longest archive (programmes further back in the past) or the one still running now is taken.
- **Russian guide rule** (Windows). With the interface in Russian: if a channel's guide is not in Russian (for example TLC in German) but a third-party one is, the third-party guide is used (checked by the share of Cyrillic letters in the titles). It can be turned off (*Russian guide*).
- **Archive.** Past programmes with ↺ can be played from the archive when the playlist gives `catchup`; the guide keeps as many days back as you set (0–14) and as the source has.
- **Refresh.** Third-party guides are downloaded again every 6 h / 12 h / 1 day / 2 days; sources can be turned on/off one by one.

Ready-made third-party sources (copy any of them):

| # | Link | By default |
|---|------|------------|
| 1 | `http://epg.one/epg2.xml.gz` | on |
| 2 | `https://iptvx.one/EPG` | on |
| 3 | `http://epg.it999.ru/edem.xml.gz` | off |
| 4 | `http://epg.it999.ru/ru2.xml.gz` | off |
| 5 | `https://epgx.net/epg.xml.gz` | off |

### LG webOS TV

A separate **Best IPTV for LG webOS** app with the same idea, made for the remote control.

> **Needs a rooted LG TV** with **Homebrew Channel** (install the `.ipk` from it, or with `ares-install`). Steps and remote keys: **[webos/README.md](webos/README.md)**.

- Playlists by link (on-screen keyboard), from a USB stick or sent from a phone (QR code opens a page on your home network).
- TV guide: third-party XMLTV sources plus the playlist's `url-tvg`, «EPG» badge, search through the guide, archive, «From the start».
- Five channel views, home screen with recent channels, favourites and «On air now», themes Modern / Classic / Glass / Cinema / Midnight, accent colours, background pictures, transparency.
- Sorting of channels (9 modes, your own order) and categories (6 modes, your own order, hidden categories), hidden channels, PIN lock for channels and categories.
- One meaning per colour key (red = guide, green = favourite; yellow / blue depend on the screen); OK, ▲, «Channels» and the colour keys can be changed in Settings → Player → Remote keys. CH+ / CH− in the programme guide go to the next channel on the same day.
- «Reset settings» keeps playlists, favourites, your order, EPG sources and the PIN.
- Player: pause, rewind through the archive, ◀ ▶ previous / next channel, audio track per channel, 4K / FHD / HD / SD badge, «stream is slow» warning, auto-reconnect, mini channel list over the video.
- Languages: Russian, English, Dutch.

### Settings (Windows)

**Playlist source**

| Setting | What it does |
|---|---|
| Source / Refresh / Change | Shows the current playlist; refresh it now or switch to another file or link |
| Refresh playlist | How often the playlist is re-downloaded: every 1/3/6/12 hours, daily (default), every 3 days, weekly |

**Appearance**

| Setting | What it does |
|---|---|
| Language | System, Русский, English, Français, Deutsch, Nederlands, Español, Українська — applied instantly, including the README |
| Theme | System, light or dark — applied instantly, video keeps playing |
| Windows 11 background (Mica) / transparency | Blurred desktop-wallpaper background tinted to the theme; 0–40 % transparency |
| High-contrast text | White (black on light) main text, labels with contrast of at least 7:1 |
| Accent colour | Green, blue, orange, purple or "As in Windows" |
| Line spacing / Channel density | Compact to spacious rows in the guide and the channel list |
| Tile size | Small, medium or large tiles in the tile view |

**Panels over video**

| Setting | What it does |
|---|---|
| Bar / strip transparency | 0–80 % transparency of the control bar and the full-screen channel strip |

**Playback**

| Setting | What it does |
|---|---|
| Open last channel / Return to category | Start on the channel and the category you used last time |
| Video quality (HLS) | Auto, 1080p, 720p or 480p for streams with several variants |
| Network buffer | 0.5–10 s: a bigger buffer means fewer stutters on a slow connection |
| Volume leveling | Quiet and loud channels sound about the same (VLC only) |
| Volume / Aspect ratio per channel | Remember the volume and the picture format for each channel |
| Hide controls after / Keep controls in window | Auto-hide delay of the panels over the video (0.5–5 s) or never hide them in the window |
| Player | Auto (VLC if available), VLC, or the built-in Qt player; the built-in VLC can be downloaded here |
| Program updates | Check GitHub for a newer version at start-up (on by default) |

**Guide and access**

| Setting | What it does |
|---|---|
| Adult channels (with password) | Show 18+ channels behind the parental password |
| TV guide back / ahead, days | How many days of the guide to load |
| Third-party EPG | Extra XMLTV sources for channels without a guide, with channel matching |
| Main EPG | From playlist (`url-tvg`) or third-party: whose guide is shown first, the other fills the gaps |
| Russian guide | If a channel's guide is not in Russian but the third-party one is, take the third-party one |
| Reset parental password | Removes the parental password |

### Privacy

The program collects nothing: no accounts, telemetry, analytics or its own servers. It only plays the playlist you open, downloads the guide links you give it and (Windows) asks GitHub for the latest release. Best IPTV contains and sells no channels.

### Run from source

```
pip install -r requirements.txt
python -m bestiptv
```

Full documentation: [English](bestiptv/assets/readme/README.en.md) · [Русский](bestiptv/assets/readme/README.ru.md) · [Français](bestiptv/assets/readme/README.fr.md) · [Deutsch](bestiptv/assets/readme/README.de.md) · [Nederlands](bestiptv/assets/readme/README.nl.md) · [Español](bestiptv/assets/readme/README.es.md) · [Українська](bestiptv/assets/readme/README.uk.md)

### Build & release (GitHub Actions)

- **CI** (`.github/workflows/ci.yml`) runs the tests on every push.
- **Release** (`.github/workflows/release.yml`): a tag such as `v1.2.1` builds the Windows installer (PyInstaller + NSIS) and the webOS package and publishes a GitHub Release with `BestIPTV-Setup-<version>.exe`, `BestIPTV-webOS-<version>.ipk` and the source archive. The tag must match the version in `bestiptv/__init__.py`.

---

<a id="ru"></a>

<div align="center">

## Русский

<a href="https://github.com/shakhid/BestIPTV-player/releases/latest"><img src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20%D0%A1%D0%BA%D0%B0%D1%87%D0%B0%D1%82%D1%8C%20%D0%B4%D0%BB%D1%8F%20Windows-2ea44f?style=for-the-badge&logo=windows&logoColor=white" alt="Скачать для Windows" height="44"></a>
&nbsp;
<a href="https://github.com/shakhid/BestIPTV-player/releases/latest"><img src="https://img.shields.io/badge/%E2%AC%87%EF%B8%8F%20%D0%A1%D0%BA%D0%B0%D1%87%D0%B0%D1%82%D1%8C%20%D0%B4%D0%BB%D1%8F%20LG%20webOS-a50034?style=for-the-badge&logo=lg&logoColor=white" alt="Скачать для LG webOS" height="44"></a>

Windows 10 1903+ / 11 · 64-бит · телевизоры LG webOS (с root, Homebrew Channel) · [Все выпуски](https://github.com/shakhid/BestIPTV-player/releases)

</div>

Современный IPTV-плеер для Windows и телевизоров LG webOS: ваши плейлисты M3U (файл или ссылка), программа передач (XMLTV), архив, сортировка, темы.

### Скриншоты

<p align="center">
  <img src="docs/screenshots/ru-main.png" width="100%" alt="Главное окно: каналы, плеер, программа">
</p>
<p align="center">
  <img src="docs/screenshots/ru-settings.png" width="60%" alt="Настройки">
</p>

*Названия каналов, передач и логотипы на скриншотах размыты.*

### Скачать

1. Нажмите зелёную кнопку **«Скачать»** выше (или откройте **[Releases → latest](https://github.com/shakhid/BestIPTV-player/releases/latest)**).
2. **Windows:** скачайте **`BestIPTV-Setup-<версия>.exe`** и запустите. В установщике по желанию: *встроенный VLC (≈40 МБ)* для 4K-каналов и *рекомендуемый сторонний EPG*.
   **Галочка EPG по умолчанию снята.** Если в вашем плейлисте нет своей программы передач (нет `url-tvg`), поставьте её при установке или добавьте источник потом в **Настройки → Сторонний EPG** (готовые ссылки — в разделе [Программа передач](#программа-передач-epg) ниже).
3. **Телевизор LG webOS:** скачайте **`BestIPTV-webOS-<версия>.ipk`** из того же выпуска (см. [LG webOS](#lg-webos) ниже).

В программе **нет плейлистов и каналов**: вы добавляете свои.

### Обновления

Версия для Windows при запуске проверяет GitHub. Если вышла новая версия, она спрашивает **«Обновить?»**; нажмите **«Обновить»** — программа скачает новый установщик, закроется и обновится. **«Позже»** — больше не спрашивать про эту версию. Проверку можно выключить: Настройки → Воспроизведение → *Обновления программы*. В приложении для webOS проверки нет: новый `.ipk` ставится вручную.

### Возможности (Windows)

- **Плейлисты:** M3U / M3U8 из файла или по ссылке, несколько сохранённых плейлистов, автообновление (от 1 часа до недели). Понимает `tvg-id`, `tvg-name`, `tvg-logo`, `tvg-chno`, `group-title`, `catchup` / `catchup-source` / `catchup-days` / `tvg-rec`.
- **Плеер:** VLC (установленный в Windows или встроенный — скачивается и проверяется с videolan.org) или встроенный плеер Qt. Аудиодорожки и субтитры (запоминаются для каждого канала), качество HLS, буфер сети, выравнивание громкости, громкость и пропорции для каждого канала, «картинка в картинке», полный экран с лентой каналов.
- **Значок качества:** SD / HD / FHD / 4K рядом с названием канала, обновляется после каждого переключения.
- **Архив и эфир:** архив с таймлайном, «⏮ Сначала» — текущая передача с начала, перемотка ±10 с, предыдущий/следующий канал на панели плеера, пауза прямого эфира, «● В эфире» — назад к трансляции, скорость архива 2×, место в архиве запоминается.
- **Программа передач:** по дням (сколько дней назад / вперёд), ход текущей передачи, поиск по программе всех каналов (Ctrl+K), метка «EPG» у передач из стороннего EPG.
- **Сортировка** (кнопка ⇅ над списком каналов):
  - **Каналы:** как в плейлисте, по названию А → Я / Я → А, **свой порядок** (Ctrl/Shift + клик — выбрать несколько, потом Alt+↑ / Alt+↓ или перетащить мышью), недавно смотрели — сверху, часто смотрите — сверху, избранные — сверху, с архивом — сверху, по номеру канала из плейлиста.
  - **Категории:** как в плейлисте, А → Я / Я → А, свой порядок, по числу каналов, недавно открытые — сначала; **скрыть** категории (их каналы остаются во «Все» и в поиске); «★ Избранное» тоже можно передвинуть.
- **Интерфейс:** список или плитки (3 размера), тёмная / светлая / системная тема, 5 цветов акцента, фон Windows 11 (Mica), высокий контраст текста, отступы и плотность строк, избранное, недавние каналы, родительский пароль для каналов 18+.
- **Надёжность:** автопереподключение, пауза не сбрасывается при обрыве потока, диагностика потока и проверка сети, журнал ошибок, только один экземпляр.
- **7 языков**, переключаются сразу: Русский, English, Français, Deutsch, Nederlands, Español, Українська (и встроенный README, и инструкция).

### Программа передач (EPG)

- **Два вида программы.** Программа **из плейлиста** (ссылка `url-tvg` / `x-tvg-url`, записанная в самом плейлисте) и **сторонние источники XMLTV**, которые вы добавляете в Настройки → Сторонний EPG (Windows) или Настройки → Программа передач (EPG) (webOS). Каналы сопоставляются по `tvg-id` и по названию.
- **Главный EPG** (Windows). Вы выбираете, какая программа главная: *Из плейлиста* (по умолчанию) или *Сторонний*. Главная показывается первой.
- **Пробелы заполняются.** Где в главной программе нет передач (сейчас ничего, дыры в прошлом или будущем), пробел заполняет другая. Такие передачи помечены жёлтой меткой **EPG**.
- **Ищем во всех источниках.** Если канал есть в нескольких сторонних источниках, берётся тот, где архив длиннее (передачи дальше в прошлое) или передача идёт прямо сейчас.
- **Правило русской программы** (Windows). Когда интерфейс на русском: если программа канала не на русском (например, TLC на немецком), а сторонняя на русском — берётся сторонняя (по доле кириллицы в названиях). Можно выключить (*Русская программа*).
- **Архив.** Прошедшие передачи со значком ↺ можно смотреть из архива, если плейлист даёт `catchup`; программа хранится на столько дней назад, сколько вы задали (0–14) и сколько есть в источнике.
- **Обновление.** Сторонние программы скачиваются заново раз в 6 ч / 12 ч / 1 день / 2 дня; каждый источник можно включить или выключить.

Готовые сторонние источники (скопируйте любой):

| # | Ссылка | По умолчанию |
|---|------|------------|
| 1 | `http://epg.one/epg2.xml.gz` | включён |
| 2 | `https://iptvx.one/EPG` | включён |
| 3 | `http://epg.it999.ru/edem.xml.gz` | выключен |
| 4 | `http://epg.it999.ru/ru2.xml.gz` | выключен |
| 5 | `https://epgx.net/epg.xml.gz` | выключен |

<a id="lg-webos"></a>

### LG webOS

Отдельное приложение **Best IPTV для LG webOS** — та же идея, сделано под пульт.

> **Нужен телевизор LG с root** и **Homebrew Channel** (`.ipk` ставится через него или командой `ares-install`). Шаги и кнопки пульта: **[webos/README.md](webos/README.md)**.

- Плейлисты по ссылке (экранная клавиатура), с флешки или с телефона (QR-код открывает страницу в домашней сети).
- Программа передач: сторонние источники XMLTV и `url-tvg` из плейлиста, метка «EPG», поиск по программе, архив, «Сначала».
- Пять видов списка каналов, главный экран с недавними каналами, избранным и «Сейчас в эфире», темы Современная / Классика / Стекло / Кино / Полночь, цвета акцента, фоновые картинки, прозрачность.
- Сортировка каналов (9 вариантов, свой порядок) и категорий (6 вариантов, свой порядок, скрытые категории), скрытые каналы, PIN-код на каналы и категории.
- У каждой цветной кнопки одно значение (красная — программа, зелёная — избранное; жёлтая и синяя — по экрану); OK, ▲, «Каналы» и цветные кнопки меняются в Настройки → Плеер → Кнопки пульта. CH+ / CH− в программе передач — соседний канал в тот же день.
- «Сбросить настройки» оставляет плейлисты, избранное, свой порядок, источники EPG и PIN-код.
- Плеер: пауза, перемотка по архиву, ◀ ▶ предыдущий / следующий канал, аудиодорожка для каждого канала, значок 4K / FHD / HD / SD, предупреждение «Поток тормозит», автопереподключение, мини-список каналов поверх видео.
- Языки: русский, английский, нидерландский.

### Настройки (Windows)

**Источник плейлиста**

| Параметр | Что делает |
|---|---|
| Источник / Обновить / Сменить | Показывает текущий плейлист; обновить его сейчас или перейти на другой файл или ссылку |
| Обновлять плейлист | Как часто плейлист скачивается заново: раз в 1/3/6/12 часов, раз в день (по умолчанию), раз в 3 дня, раз в неделю |

**Внешний вид**

| Параметр | Что делает |
|---|---|
| Язык | Как в системе, Русский, English, Français, Deutsch, Nederlands, Español, Українська — применяется сразу, включая README |
| Тема | Как в системе, светлая или тёмная — применяется сразу, видео не прерывается |
| Фон Windows 11 (Mica) / прозрачность | Размытые обои рабочего стола под цвет темы; прозрачность 0–40 % |
| Высокий контраст текста | Белый (в светлой теме чёрный) основной текст, подписи с контрастом не ниже 7:1 |
| Цвет акцента | Зелёный, синий, оранжевый, фиолетовый или «Как в Windows» |
| Отступ между строками / Плотность каналов | От компактных до просторных строк в программе передач и списке каналов |
| Размер плиток | Мелкие, средние или крупные плитки в режиме плиток |

**Панели над видео**

| Параметр | Что делает |
|---|---|
| Прозрачность панели / ленты | Прозрачность 0–80 % панели управления и ленты каналов в полноэкранном режиме |

**Воспроизведение**

| Параметр | Что делает |
|---|---|
| Открывать последний канал / Возвращаться к категории | При запуске открывается последний канал и последняя категория |
| Качество видео (HLS) | Авто, 1080p, 720p или 480p для потоков с несколькими вариантами |
| Буфер сети | 0,5–10 с: больше буфер — меньше подтормаживаний на медленном соединении |
| Выравнивание громкости | Тихие и громкие каналы звучат примерно одинаково (только VLC) |
| Громкость / Пропорции для каждого канала | Запоминают громкость и формат картинки для каждого канала |
| Скрывать панель через / Не скрывать панель в окне | Через сколько секунд (0,5–5) прячутся панели над видео, или не прятать их в окне совсем |
| Проигрыватель | Авто (VLC, если есть), VLC или встроенный плеер Qt; встроенный VLC можно скачать здесь |
| Обновления программы | При запуске проверять на GitHub, нет ли новой версии (включено по умолчанию) |

**Программа и доступ**

| Параметр | Что делает |
|---|---|
| Каналы для взрослых (с паролем) | Показывать каналы 18+ под родительским паролем |
| Программа назад / вперёд, дней | Сколько дней телепрограммы загружать |
| Сторонний EPG | Дополнительные источники XMLTV для каналов без программы, с сопоставлением каналов |
| Главный EPG | Из плейлиста (`url-tvg`) или сторонний: чья программа показывается первой, другая заполняет пробелы |
| Русская программа | Если программа канала не на русском, а сторонняя на русском — брать стороннюю |
| Сбросить родительский пароль | Удаляет родительский пароль |

### Конфиденциальность

Программа ничего не собирает: нет аккаунтов, телеметрии, аналитики и собственных серверов. Она только играет открытый вами плейлист, скачивает указанные вами ссылки на программу и (Windows) спрашивает у GitHub последний выпуск. Best IPTV не содержит и не продаёт каналов.

### Запуск из исходников

```
pip install -r requirements.txt
python -m bestiptv
```

### Сборка и выпуск (GitHub Actions)

- **CI** (`.github/workflows/ci.yml`) запускает тесты при каждой отправке.
- **Release** (`.github/workflows/release.yml`): тег вида `v1.2.1` собирает установщик Windows (PyInstaller + NSIS) и пакет webOS и публикует выпуск GitHub с `BestIPTV-Setup-<версия>.exe`, `BestIPTV-webOS-<версия>.ipk` и архивом исходников. Тег должен совпадать с версией в `bestiptv/__init__.py`.
