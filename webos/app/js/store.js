/* Persistent settings, favorites, per-channel audio track, resume state. localStorage. */
(function (g) {
  'use strict';
  var KEY = 'bestiptv.v1';

  var DEFAULTS = {
    lang: 'ru',
    theme: 'hub', accent: 'mint', miniCount: 4, catSort: 'playlist', catOrder: {}, okAction: 'list', seekUpGuide: true, osdHide: 5, chanBtn: 'list', bgIdle: 15, chlHide: 15, homeBack: 'ask', epgBusyShow: true, archPos: {},
    resume: true,            // reopen last channel/folder on start
    tshift: 0,               // programme time shift, hours
    clockInPlayer: false,
    fontScale: 1,            // 0.85 / 1 / 1.15 / 1.3
    elemSize: 'normal',
    defView: 1,              // 1..5
    ovAlpha: 0.4,            // opacity of panels over video (0.1..0.9)
    panelAlpha: 0.5,         // opacity of menu panels over the background picture (modern themes)
    bg: 'theme',             // background picture: theme | sunset | aurora | ocean | mountains | graphite | black
    blur: true,              // frosted-glass blur behind panels (modern themes)
    folderView: 'tiles',     // tiles | list
    epgSources: [            // XMLTV programme guides (the playlist's own url-tvg is added too)
      { id: 'epg.one', url: 'http://epg.one/epg2.xml.gz', on: true },
      { id: 'iptvx.one', url: 'https://iptvx.one/EPG', on: true },
      { id: 'it999 edem', url: 'http://epg.it999.ru/edem.xml.gz', on: false },   // 1.3.4: off until turned on
      { id: 'epgx.net', url: 'https://epgx.net/epg.xml.gz', on: false }
    ],
    srcAdded134: false,      // 1.3.4: the it999/epgx sources were added once to an existing list
    epgDeleted: [],          // addresses of deleted sources: a playlist's own url-tvg does not come back
    ru2Gone: false,          // the it999 ru2 source was dropped from the app: removed once from an existing list
    backDays: 1, fwdDays: 3,
    resumePos: true,
    audioMem: true,          // remember audio track per channel
    audioLang: '',           // default audio language fallback (e.g. "rus")
    pin: '', pinRemember: false,
    udpProxy: false, udpProxyAddr: '',
    // 1.0.5
    backAction: 'stop',      // Back from the player: stop | bg (keep playing behind the menus)
    bgDim: 0.5,              // darkening of the video behind the menus (bg mode)
    miniHide: 5,             // mini list hides after N s idle, 0 = never
    ckRed: 'swap', ckGreen: 'fav', ckYellow: 'search', ckBlue: 'prev', ck151: false,   // 1.2.9 (new defaults in 1.5.1): colour keys in the guide / mini list over the video
    guideHide: 10,           // 1.2.8: programme guide over the video hides after N s idle, 0 = never
    upAction: 'osd',         // ▲ with the panel hidden: mini | osd | guide | prev | none
    epgInterval: 12,         // third-party EPG refresh, hours
    reconnect: true,
    showQuality: true,       // 1.3.2: 4K / FHD / HD / SD badge next to the channel name in the player
    slowWarn: true,          // 1.3.2: «Поток тормозит» warning
    homeLive: true,
    okHold: 1.5,             // 1.3.3: seconds OK is held for the channel menu (0.5–5)
    hidden: {},
    hiddenCats: {},
    locked: {}, lockedCats: {},   // 1.3.3: channels / categories behind the PIN          // 1.3.3: hidden categories, group id -> title              // 1.3.2: hidden channels, uid -> name (Настройки → Плейлист → Скрытые каналы)          // 1.3.2: «Сейчас в эфире» row on Главная
    favOrder: 'added',       // 1.3.2: favourites order: added | custom (moved with yellow)         // reopen the stream when it drops / stalls
    numbering: 'group',      // group | global | fav
    favList: null,           // favourites in the order they were added
    // 1.3.9
    chSort: 'site',          // channel order: site | az | za | manual | recent | often | favtop | archtop | num
    chOrder: {},             // manual channel order: playlist id -> group id -> [uid]
    playCount: {},           // uid -> times started (for «часто смотрите»)
    catRecent: [],           // category ids, last opened first (for «недавно открытые»)
    localPls: [],            // playlists: [{id, name, kind: url|file, url, refresh, at, count}]
    // state
    lastPlaylistId: null, lastGroupId: null, lastChannelUid: null,
    favorites: {},           // uid -> 1
    audioByChannel: {},      // uid -> track index
    history: []              // recent uids
  };

  var data = clone(DEFAULTS);

  function clone(o) { return JSON.parse(JSON.stringify(o)); }

  function load() {
    try {
      var raw = localStorage.getItem(KEY);
      if (raw) { var o = JSON.parse(raw); for (var k in DEFAULTS) if (o[k] !== undefined) data[k] = o[k]; }
      // 1.0.9: OK now opens the channel list; ▼ already opens the mini list, so ▲ becomes the player panel
      if (raw && o && o.okAction === undefined && data.upAction === 'mini') data.upAction = 'osd';
      // 1.1.3: the hide timers default to 5 s (were 6); only untouched old defaults change
      // 1.2.1: «Светлая» was removed → «Современный»
      if (data.theme === 'light') data.theme = 'hub';
      // 1.3.0: «AMOLED неон» was removed → «Полночь»; only ru/en/nl remain (uk → ru, others → en)
      if (data.theme === 'amoled') data.theme = 'midnight';
      if (data.lang === 'uk') data.lang = 'ru'; else if (['ru', 'en', 'nl'].indexOf(data.lang) < 0) data.lang = 'en';
      // 1.2.3: the TV-grid view (5) was removed
      if (data.defView === 5) data.defView = 1;
      if (raw && o && o.bgIdle === undefined) { if (data.osdHide === 6) data.osdHide = 5; if (data.miniHide === 6) data.miniHide = 5; }
      // 1.5.1: red = programme everywhere. Keys still on their old default get the new one, once; chosen ones stay
      if (raw && o && !data.ck151) {
        if (data.ckRed === 'search') data.ckRed = 'swap';
        if (data.ckYellow === 'prev') data.ckYellow = 'search';
        if (data.ckBlue === 'swap') data.ckBlue = 'prev';
      }
      data.ck151 = true;
    } catch (e) {}
    // ensure sources shape
    if (!Array.isArray(data.epgSources)) data.epgSources = clone(DEFAULTS.epgSources);
    // 1.3.4: existing installs get the it999 and epgx.net sources once, switched off (a source deleted later
    // does not come back)
    if (!data.srcAdded134) {
      DEFAULTS.epgSources.slice(2).forEach(function (d) {
        if (!data.epgSources.some(function (x) { return x.url === d.url; })) data.epgSources.push(clone(d));
      });
      data.srcAdded134 = true;
    }
    // it999 ru2 is no longer offered: take it out once (added by hand later, it stays)
    if (!data.ru2Gone) {
      data.epgSources = data.epgSources.filter(function (x) { return !x || x.url !== 'http://epg.it999.ru/ru2.xml.gz'; });
      data.ru2Gone = true;
    }
    // favourites keep their order (1.0.5); older versions had only the uid map
    if (!Array.isArray(data.favList)) { data.favList = []; for (var f in data.favorites) data.favList.push(f); }
    return data;
  }
  var saveTimer = null;
  function save() {
    if (saveTimer) return;
    saveTimer = setTimeout(function () {
      saveTimer = null;
      try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) {}
    }, 120);
  }
  // 1.5.2: Настройки → О программе → «Сбросить настройки». Not settings, so they stay: playlists and
  // own EPG sources, favourites, everything hidden / locked / put in order by hand, the PIN (else a reset would
  // open the locked channels), and what was watched
  var KEEP = ['localPls', 'epgDeleted',
    'favorites', 'favList', 'favOrder', 'hidden', 'hiddenCats', 'locked', 'lockedCats', 'pin',
    'chSort', 'chOrder', 'catSort', 'catOrder', 'catRecent', 'playCount', 'history', 'archPos', 'audioByChannel',
    'lastPlaylistId', 'lastGroupId', 'lastChannelUid'];
  function resetSettings() {
    var own = data.epgSources.filter(function (s) { return s && !DEFAULTS.epgSources.some(function (d) { return d.url === s.url; }); });
    for (var k in DEFAULTS) if (KEEP.indexOf(k) < 0) data[k] = clone(DEFAULTS[k]);
    data.epgSources = data.epgSources.concat(own);
    data.ck151 = data.srcAdded134 = data.ru2Gone = true;     // the one-time migrations are done
    clearTimeout(saveTimer); saveTimer = null;
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) {}   // now: the page reloads right after
  }
  function get(k) { return data[k]; }
  function set(k, v) { data[k] = v; save(); }

  function isFav(uid) { return !!data.favorites[uid]; }
  function toggleFav(uid) {
    uid = String(uid);
    if (data.favorites[uid]) { delete data.favorites[uid]; data.favList = data.favList.filter(function (x) { return x !== uid; }); }
    else { data.favorites[uid] = 1; data.favList.push(uid); }
    save(); return isFav(uid);
  }
  function favUids() { return data.favList.slice(); }
  // 1.3.2: own order inside Избранное — move a favourite one place up (-1) or down (+1)
  function moveFav(uid, d) {
    var i = data.favList.indexOf(String(uid)), j = i + d;
    if (i < 0 || j < 0 || j >= data.favList.length) return false;
    var t = data.favList[i]; data.favList[i] = data.favList[j]; data.favList[j] = t; save(); return true;
  }

  function setAudio(uid, idx) { data.audioByChannel[uid] = idx; save(); }
  function getAudio(uid) { var v = data.audioByChannel[uid]; return (v === undefined) ? -1 : v; }

  function pushHistory(uid) {
    data.history = data.history.filter(function (x) { return x !== uid; });
    data.history.unshift(uid); if (data.history.length > 40) data.history.length = 40; save();
  }

  // 1.3.9: «часто смотрите» / «недавно открытые»
  function countPlay(uid) {
    var m = data.playCount; m[uid] = (m[uid] || 0) + 1;
    var ks = Object.keys(m); if (ks.length > 600) { ks.sort(function (a, b) { return m[a] - m[b]; }); for (var i = 0; i < 100; i++) delete m[ks[i]]; }
    save();
  }
  function noteCat(gid) {
    gid = String(gid); data.catRecent = data.catRecent.filter(function (x) { return x !== gid; });
    data.catRecent.unshift(gid); if (data.catRecent.length > 60) data.catRecent.length = 60; save();
  }

  function activeSources() {
    return data.epgSources.filter(function (s) { return s && s.on && s.url; })
      .map(function (s) { return { id: s.id || s.url, url: s.url }; });
  }

  g.Store = {
    load: load, save: save, resetSettings: resetSettings, get: get, set: set, all: function () { return data; },
    isFav: isFav, toggleFav: toggleFav, favUids: favUids, moveFav: moveFav,
    setAudio: setAudio, getAudio: getAudio, pushHistory: pushHistory, countPlay: countPlay, noteCat: noteCat,
    activeSources: activeSources, DEFAULTS: DEFAULTS
  };
})(window);
