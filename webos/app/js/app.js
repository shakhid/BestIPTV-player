/* Best IPTV for LG webOS — main controller: screens, remote input, player. */
(function (g) {
  'use strict';
  var UI = g.UI, tr = g.I18N.tr, Store = g.Store, EPG = g.EPG, Luna = g.Luna;
  var $app = document.getElementById('app');
  var $video = document.getElementById('video');
  var $toast = document.getElementById('toast');
  var $spin = document.getElementById('spinner');

  // -------------------------------------------------------------- key map
  var KEY = {};
  (function () {
    var m = {
      37: 'left', 38: 'up', 39: 'right', 40: 'down', 13: 'ok',
      461: 'back', 8: 'back', 27: 'back', 10009: 'back',
      403: 'red', 404: 'green', 405: 'yellow', 406: 'blue',
      427: 'chup', 33: 'chup', 428: 'chdown', 34: 'chdown',
      415: 'play', 19: 'pause', 13250: 'playpause', 463: 'playpause', 413: 'stop',
      417: 'ff', 412: 'rw', 457: 'info', 458: 'guide',
      48: 'd0', 49: 'd1', 50: 'd2', 51: 'd3', 52: 'd4', 53: 'd5', 54: 'd6', 55: 'd7', 56: 'd8', 57: 'd9'
    };
    KEY = m;
  })();

  // -------------------------------------------------------------- state
  var S = {
    screen: 'playlists',
    playlists: [],            // [{id,name,haveArchive}]
    plIndex: 0,               // focus in playlists list (0 = favorites)
    curPlaylist: null,
    channelsAll: [],          // all channels of current playlist
    groups: [],               // [{id,title,count}] incl. "Все" at 0, "Избранное" virtual
    groupIndex: 0,
    channels: [],             // channels filtered by current group
    chIndex: 0,
    view: 1,
    zone: 'list',             // channels screen: 'buttons'|'tabs'|'list'
    btnIndex: 0,
    playChannel: null,
    playIndex: 0,
    osd: false, osdZone: 'chan',
    overlay: null,            // 'minilist'|'chanlist'|'guide'|'audio'|'confirm'|null
    dlg: null,
    settingsSec: 0, settingsOpt: 0, settingsZone: 'menu',
    digits: '', digitsTimer: null,
    prevChannel: null,
    guideDay: 0, guideIndex: 0, guideProgs: [],
    tickTimer: null,
    byUid: {}, gnum: {},      // uid -> channel / global number (position in «Все»)
    bgActive: false,          // the channel keeps playing behind the menus
    fZone: 'grid', fBtn: 0    // folders screen focus: grid | buttons | chip
  };

  // -------------------------------------------------------------- utils
  function clearApp() { $app.innerHTML = ''; if (splashOn) setTimeout(hideSplash, 0); }
  // 1.1.7: the logo splash stays until the first screen is drawn (at least 0.8 s, so it doesn't flash)
  var splashOn = true, splashT0 = Date.now();
  function hideSplash() {
    if (!splashOn) return;
    var wait = 800 - (Date.now() - splashT0);
    if (wait > 0) { setTimeout(hideSplash, wait); return; }
    splashOn = false;
    var sp = document.getElementById('splash'); document.body.classList.remove('splash');
    if (!sp) return;
    sp.classList.add('out');
    setTimeout(function () { if (sp.parentNode) sp.parentNode.removeChild(sp); }, 500);
  }
  function toast(msg) {
    $toast.textContent = msg; $toast.classList.add('show');
    clearTimeout(toast._t); toast._t = setTimeout(function () { $toast.classList.remove('show'); }, 2200);
  }
  function spinner(on, text) {
    if (on) { document.getElementById('spinnerText').textContent = text || tr('loading'); $spin.classList.remove('hidden'); }
    else $spin.classList.add('hidden');
  }
  var THEMES = ['classic', 'hub', 'glass', 'cinema', 'midnight'];
  // 1.0.7 «Современный» (hub): left icon rail, home screen, 3-column channels, bottom-sheet player
  // 1.2.3: «Размер элементов» — rows in the lists 85 / 100 / 115 %
  function elemK() { var e = Store.get('elemSize'); return e === 'small' ? 0.85 : e === 'large' ? 1.15 : 1; }
  function isHub() { return document.body.getAttribute('data-theme') === 'hub'; }
  var ACCENTS = ['mint', 'amber', 'coral', 'lavender', 'blue'];
  var MODERN = { glass: 1, cinema: 1 };
  // background picture behind the menus (1.0.3): "theme" = the theme's own
  var BGS = ['theme', 'sunset', 'aurora', 'ocean', 'mountains', 'graphite', 'black'];
  function applyTheme() {
    var th = Store.get('theme') || 'hub';
    if (THEMES.indexOf(th) < 0) th = 'hub';
    var b = document.body, root = document.documentElement;
    // 1.2.1: every theme except «Классика» has the «Современный» layout and navigation; the theme
    // only chooses the colours (data-palette). «Светлая» is gone.
    var layout = th === 'classic' ? 'classic' : 'hub';
    b.setAttribute('data-theme', layout);
    b.setAttribute('data-palette', th);
    b.classList.remove('modern');
    b.classList.toggle('hub', layout === 'hub');
    if (th === 'hub') b.setAttribute('data-accent', Store.get('accent') || 'mint'); else b.removeAttribute('data-accent');
    b.classList.toggle('noblur', !Store.get('blur'));
    var bg = Store.get('bg') || 'theme';
    if (bg === 'theme') bg = th === 'glass' ? 'sunset' : th === 'cinema' ? 'graphite' : 'none';
    if (layout === 'hub' && Store.get('bg') === 'theme') bg = 'none';
    b.setAttribute('data-bg', bg);
    // pre-blurred copy of the background for the frosted panels (no live blur on the TV)
    var blurOk = !!Store.get('blur') && /^(sunset|aurora|ocean|mountains|graphite)$/.test(bg);
    b.classList.toggle('glassbg', blurOk);
    b.classList.toggle('picbg', /^(sunset|aurora|ocean|mountains|graphite)$/.test(bg));
    root.style.setProperty('--fontscale', Store.get('fontScale') || 1);
    root.style.setProperty('--elemk', elemK()); b.setAttribute('data-elem', Store.get('elemSize') || 'normal');
    var a = Store.get('ovAlpha'); if (typeof a !== 'number') a = 0.4;
    root.style.setProperty('--ov-alpha', a);
    var pa = Store.get('panelAlpha'); if (typeof pa !== 'number') pa = 0.45;
    root.style.setProperty('--pn-alpha', pa);
    var bd = Store.get('bgDim'); if (typeof bd !== 'number') bd = 0.5;
    root.style.setProperty('--bg-dim', bd);
  }
  // menus: with «play in background» the video stays visible (dimmed) behind them
  function menuBody() {
    document.body.classList.toggle('playing', !!S.bgActive);
    document.body.classList.toggle('bgplay', !!S.bgActive);
  }
  // opacity of panels (lower = more transparent), 10 % steps
  var OV_ALPHAS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9];
  // colour key shown under a top button (the remote's coloured button that does the same)
  var BTN_KEY = { guide: 'red', refresh: 'red', fav: 'green', edit: 'green', audio: 'yellow', sort: 'yellow', settings: 'blue', prev: 'blue' };
  function pillBtn(icon, label, focus) {
    var k = BTN_KEY[icon];
    return '<div class="pillbtn' + (focus ? ' focus' : '') + '"' + (k ? ' data-k="' + k + '"' : '') + '>' +
      UI.ICON[icon] + '<span>' + UI.esc(label) + '</span></div>';
  }

  // common topbar for content screens
  function topbar(opts) {
    var t = UI.el('div', 'topbar');
    var logo = UI.el('div', 'logo', '<img src="icon.png" alt="">');
    t.appendChild(logo);
    var tw = UI.el('div', 'titlewrap');
    if (opts.screenTitle) tw.appendChild(UI.el('div', 'screen-title', UI.esc(opts.screenTitle)));
    if (opts.chip && S.bgActive && S.playChannel) { tw.appendChild(backChip(!!opts.chipFocus)); tw.classList.add('withchip'); }
    else {
      tw.appendChild(UI.el('div', 't-title', UI.esc(opts.title || '')));
      if (opts.now != null) tw.appendChild(UI.el('div', 't-now', opts.now));
      if (opts.next != null) tw.appendChild(UI.el('div', 't-next', opts.next));
    }
    t.appendChild(tw);
    var right = UI.el('div', 'rightcol');
    if (opts.buttons) {
      var bwrap = UI.el('div', 'btns');
      opts.buttons.forEach(function (b, i) {
        bwrap.insertAdjacentHTML('beforeend', pillBtn(b.icon, b.label, b.focus));
        bwrap.lastChild.dataset.idx = i;
      });
      right.appendChild(bwrap);
      right.appendChild(UI.el('div', 'colorstrip'));
    }
    var now = new Date();
    right.appendChild(UI.el('div', 'clock', '<span class="date">' + UI.esc(UI.fmtDate(now)) + '</span>' + UI.fmtClock(now)));
    t.appendChild(right);
    return t;
  }

  // «▶ Вернуться к каналу» (1.0.5): shown in menus while the channel plays in the background
  // 1.1.0: hint bar as remote keys — a coloured pill per key with the action written inside
  function keyHint(items) {
    var h = '';
    items.forEach(function (it) {
      if (it[0] === 'play') return;   // 1.1.2: «к каналу» moved onto the blue key
      if (it[0] === 'blue' && S.bgActive && S.playChannel) it = ['blue', 'kh_return'];
      var sym = { left: '◀', play: '▶', ok: 'OK', lr: '◀ ▶', ud: '▲▼' }[it[0]] || '';
      h += '<span class="kh ' + it[0] + '">' + (sym ? '<b>' + sym + '</b>' : '') + UI.esc(tr(it[1])) + '</span>';
    });
    return UI.el('div', 'hint keys', h);
  }
  function backChip(focus) {
    return UI.el('div', 'backchip' + (focus ? ' focus' : ''), UI.ICON.play + '<span>' + UI.esc(tr('return_ch')) + ': ' + UI.esc(S.playChannel.name) + '</span>');
  }
  function setChipFocus(on) { var c = document.querySelector('.topbar .backchip'); if (c) c.classList.toggle('focus', !!on); }
  function returnToChannel() {
    if (!S.bgActive || !S.playChannel) return false;
    S.bgActive = false;
    var gi = groupIndexById(S.playGid); if (gi >= 0) S.groupIndex = gi;
    filterChannels();
    S.playIndex = indexInList(S.playChannel); S.chIndex = S.playIndex;
    S.screen = 'player'; S.overlay = null; S.fromPlayer = false; S.osd = true; S.osdZone = 'chan'; S.fZone = 'grid';
    document.body.classList.remove('bgplay');
    renderPlayer(); autoHideOsd();
    return true;
  }
  function stopVideo() {
    archSave(); S.archKey = null;
    S.bgActive = false; S.archiveStart = 0; S.pauseAt = 0; S.userPaused = false;
    clearTimeout(rc.timer); clearTimeout(rc.stall); rcOverlay(null); hideSlowWarn();
    try { $video.pause(); $video.removeAttribute('src'); $video.load(); } catch (e) {}
    document.body.classList.remove('bgplay');
  }

  // 1.2.3: «Часы в плеере» — a small clock in the corner of the video while the panel is hidden
  function playerClock() {
    var el = document.getElementById('pclock'); if (!el) return;
    var on = !!Store.get('clockInPlayer') && S.screen === 'player' && !S.osd && !S.overlay;
    if (on) el.textContent = UI.fmtClock(new Date()).replace(/<[^>]*>/g, '');
    el.classList.toggle('show', on);
  }
  function startClock() {
    stopClock();
    S.tickTimer = setInterval(function () {
      var c = document.querySelector('.topbar .clock');
      if (c) { var n = new Date(); c.innerHTML = '<span class="date">' + UI.esc(UI.fmtDate(n)) + '</span>' + UI.fmtClock(n); }
      var pc = document.querySelector('.osd-top .clock');
      if (pc) { var n2 = new Date(); pc.innerHTML = '<span class="date">' + UI.esc(UI.fmtDate(n2)) + '</span>' + UI.fmtClock(n2); }
      if (S.screen === 'player' && S.osd) updateSeekBar();
      playerClock();
      if (new Date().getSeconds() === 0) refreshVisibleNow();   // "+min" and progress bars, once a minute
    }, 1000);
  }
  function stopClock() { if (S.tickTimer) { clearInterval(S.tickTimer); S.tickTimer = null; } }

  function startApp() {
    S.playlists = localPlaylists();
    (function () {
      if (isHub() && S.playlists.length) {   // «Современный» starts on the home screen
        var hp = findPlaylist(Store.get('lastPlaylistId')) || S.playlists[0];
        S.homeAfterLoad = true; enterPlaylist(hp, Store.get('resume') ? 'start' : false); return;
      }
      if (Store.get('resume') && Store.get('lastPlaylistId') != null) {
        var pl = findPlaylist(Store.get('lastPlaylistId'));
        if (pl) { enterPlaylist(pl, 'start'); return; }
      }
      showPlaylists();
      // nothing to watch yet: offer to add a playlist at once
      if (!S.playlists.length) openAddPlaylist();
    })();
  }

  // ============================================================== PLAYLISTS
  function loadPlaylists(cb) { S.playlists = localPlaylists(); if (cb) cb(); }
  function findPlaylist(id) { for (var i = 0; i < S.playlists.length; i++) if (S.playlists[i].id === id) return S.playlists[i]; return null; }

  function showPlaylists() {
    S.screen = 'playlists'; menuBody(); clearApp(); startClock();
    addRail('home');
    var buttons = [
      { icon: 'add', label: tr('pl_add_btn'), focus: S.plZone === 'btn' && S.plBtn === 0 },
      { icon: 'refresh', label: tr('refresh'), focus: S.plZone === 'btn' && S.plBtn === 1 },
      { icon: 'edit', label: tr('edit'), focus: S.plZone === 'btn' && S.plBtn === 2 },
      { icon: 'settings', label: tr('settings'), focus: S.plZone === 'btn' && S.plBtn === 3 }
    ];
    $app.appendChild(topbar({ screenTitle: tr('playlists'), buttons: buttons, chip: true }));
    var wrap = UI.el('div', 'pl-wrap');
    var left = UI.el('div', 'pl-left');
    // favorites pseudo + playlists
    var rows = [{ fav: true, name: tr('favorites'), count: Store.favUids().length }]
      .concat(S.playlists.map(function (p) { return { playlist: p, name: p.name, count: p.local ? (p.lp.count || 0) : null }; }));
    rows.forEach(function (r, i) {
      var focus = S.plZone !== 'btn' && i === S.plIndex;
      var ic = r.fav ? '<span class="ic" style="color:#f0c23a">★</span>' : '<span class="ic">' + (r.playlist && r.playlist.local ? (r.playlist.lp.kind === 'url' ? UI.ICON.list : UI.ICON.usb) : UI.ICON.list) + '</span>';
      var cnt = (r.count != null) ? (r.count + ' ' + tr('channelsCount')) : '';
      var it = UI.el('div', 'pl-item' + (focus ? ' focus' : ''),
        '<span class="idx">' + (i + 1) + '</span>' + ic +
        '<span class="pname">' + UI.esc(r.name) + '</span><span class="pcount">' + UI.esc(cnt) + '</span>');
      left.appendChild(it);
    });
    if (!S.playlists.length) left.appendChild(UI.el('div', 'pl-item empty', '<span class="pname">' + UI.esc(tr('pl_none')) + '</span>'));
    wrap.appendChild(left);
    var right = UI.el('div', 'pl-right'); right.id = 'plInfo';
    wrap.appendChild(right);
    $app.appendChild(wrap);
    $app.appendChild(keyHint([['yellow', 'pl_add_btn'], ['green', 'edit'], ['red', 'refresh'], ['blue', 'kh_settings']]));   // 1.3.9
    renderPlaylistInfo();
  }
  function renderPlaylistInfo() {
    var right = document.getElementById('plInfo'); if (!right) return;
    var row = (S.plIndex === 0) ? { fav: true } : { playlist: S.playlists[S.plIndex - 1] };
    right.innerHTML = '';
    if (row.fav) {
      right.appendChild(UI.el('div', 'pr-title', UI.esc(tr('favorites'))));
      right.appendChild(kv(tr('channelsCount'), Store.favUids().length));
      return;
    }
    var p = row.playlist; if (!p) return;
    right.appendChild(UI.el('div', 'pr-title', UI.esc(p.name)));
    {
      var lp = p.lp;
      right.appendChild(kv(tr('pl_kind'), tr(lp.kind === 'url' ? 'pl_kind_url' : 'pl_kind_file')));
      if (lp.url) right.appendChild(kv(tr('pl_link'), shortUrl(lp.url)));
      right.appendChild(kv(tr('channelsCount'), lp.count || 0));
      if (lp.at) right.appendChild(kv(tr('updated'), fmtAgo(lp.at)));
      if (lp.kind === 'url') right.appendChild(kv(tr('o_plref'), plRefTxt(lp.refresh)));
      right.appendChild(UI.el('div', 'kv', '<span class="k">' + UI.esc(tr('pl_edit_hint')) + '</span>'));
    }
  }
  function kv(k, v, rawK) { return UI.el('div', 'kv', '<span class="k">' + (rawK ? k : UI.esc(k)) + '</span><span class="v">' + UI.esc(v) + '</span>'); }

  var groupTitles = null;
  function groupTitleMap() { return groupTitles || {}; }
  function ensureGroups(cb) { if (!groupTitles) groupTitles = {}; cb(); }   // playlists carry their group names

  function playlistsKey(k) {
    if (S.plZone === 'btn') {
      if (k === 'left') S.plBtn = Math.max(0, S.plBtn - 1), showPlaylists();
      else if (k === 'right') S.plBtn = Math.min(3, S.plBtn + 1), showPlaylists();
      else if (k === 'down') { S.plZone = 'list'; showPlaylists(); }
      else if (k === 'ok') {
        if (S.plBtn === 0) openAddPlaylist();
        else if (S.plBtn === 1) { refreshAll(); }
        else if (S.plBtn === 2) editPlaylist();
        else { showSettings(); }
      } else if (k === 'back') { S.plZone = 'list'; showPlaylists(); }
      return;
    }
    var total = 1 + S.playlists.length;
    if (isHub() && k === 'left') { enterRail(); return; }
    if (k === 'up') { if (S.plIndex === 0) { S.plZone = 'btn'; S.plBtn = 0; showPlaylists(); } else { S.plIndex--; showPlaylists(); } }
    else if (k === 'down') { S.plIndex = Math.min(total - 1, S.plIndex + 1); showPlaylists(); }
    else if (k === 'ok') {
      if (S.plIndex === 0) enterFavorites();
      else enterPlaylist(S.playlists[S.plIndex - 1], false);
    }
    else if (k === 'red') refreshAll();
    else if (k === 'green') editPlaylist();
    else if (k === 'yellow') openAddPlaylist();
    else if (k === 'blue') showSettings();
    else if (k === 'back') { if (S.channelsAll.length) { if (isHub()) showHome(); else showFolders(); } }
  }

  function refreshAll() {
    groupTitles = null; EPG.clearAll();
    loadPlaylists(function () { showPlaylists(); toast(tr('refreshing')); });
    var fp = S.playlists[S.plIndex - 1];
    if (fp && fp.local && fp.lp.kind === 'url') localRefresh(fp, false);
  }
  // ============================================================== 1.3.9: OWN PLAYLISTS
  // An M3U playlist by link (typed with the on-screen keyboard or sent from a phone), from a USB stick, or
  // a file sent from a phone. The parsed channels are kept on the TV (localStorage), a link is re-read on
  // its own schedule (every launch / 6 / 12 / 24 / 48 h / only by hand).
  var LPL_KEY = 'bestiptv.lpl.', lplMem = {};
  function localPlaylists() { return (Store.get('localPls') || []).map(function (lp) { return { id: lp.id, name: lp.name, haveArchive: false, local: true, lp: lp }; }); }
  function lpById(id) { var a = Store.get('localPls') || []; for (var i = 0; i < a.length; i++) if (a[i].id === id) return a[i]; return null; }
  function plRefTxt(v) { return v === 'launch' ? tr('ref_launch') : !v ? tr('ref_manual') : hoursTxt(v); }
  function lplSave(id, chans) {
    lplMem[id] = chans;
    try { localStorage.setItem(LPL_KEY + id, JSON.stringify(chans)); return true; }
    catch (e) { try { localStorage.removeItem(LPL_KEY + id); } catch (e2) {} toast(tr('pl_toobig')); return false; }
  }
  function lplLoad(id) {
    if (lplMem[id]) return lplMem[id];
    try { var a = JSON.parse(localStorage.getItem(LPL_KEY + id) || 'null'); if (Array.isArray(a)) { lplMem[id] = a; return a; } } catch (e) {}
    return null;
  }
  function localChannels(pl, cb) {
    var a = lplLoad(pl.id);
    if (a && a.length) { cb(null, a); return; }
    if (pl.lp.kind !== 'url' || !pl.lp.url) { cb(new Error(tr('pl_gone'))); return; }
    fetchPlaylistText(pl.lp.url, function (err, text) {
      if (err) return cb(err);
      var r = g.M3U.parse(text, pl.id);
      if (!r.channels.length) return cb(new Error(tr('pl_empty')));
      lplSave(pl.id, r.channels); pl.lp.count = r.channels.length; pl.lp.at = Date.now(); Store.save();
      addEpgUrls(r.epgUrls);
      cb(null, r.channels);
    });
  }
  // the text behind a link: through the service (no CORS limits, gzip, old certificates), else directly
  function fetchPlaylistText(url, cb) {
    function direct() {
      try {
        var x = new XMLHttpRequest(); x.open('GET', url); x.timeout = 60000;
        x.onload = function () { if (x.status >= 200 && x.status < 300 && x.responseText) cb(null, x.responseText); else cb(new Error('HTTP ' + x.status)); };
        x.onerror = x.ontimeout = function () { cb(new Error(tr('net_err'))); };
        x.send();
      } catch (e) { cb(e); }
    }
    if (!Luna.hasBridge) { direct(); return; }
    Luna.svc('fetchText', { url: url }, function (err, o) {
      if (!err && o && typeof o.text === 'string') cb(null, o.text); else direct();
    }, 180000);
  }
  // the guide addresses written in the playlist (url-tvg) are added to Сторонний EPG once
  function addEpgUrls(urls) {
    if (!urls || !urls.length) return;
    var src = Store.get('epgSources'), gone = Store.get('epgDeleted') || [], added = 0;
    urls.slice(0, 3).forEach(function (u) {
      if (gone.indexOf(u) >= 0) return;            // deleted by hand: a playlist refresh does not bring it back
      if (src.some(function (x) { return x.url === u; })) return;
      var host = u.replace(/^https?:\/\//i, '').split(/[\/?#]/)[0];
      src.push({ id: 'M3U · ' + host, url: u, on: true, custom: true }); added++;
    });
    if (added) { Store.save(); toast(tr('pl_epg_added', added)); }
  }
  // o: {name, url, text}; text missing = download the link
  function importPlaylist(o, cb) {
    var url = (o.url || '').trim(), byText = typeof o.text === 'string' && o.text.length > 0;
    var lps = Store.get('localPls') || [], ex = null;
    if (url && !byText) for (var i = 0; i < lps.length; i++) if (lps[i].url === url) ex = lps[i];
    var id = ex ? ex.id : 'L' + Date.now().toString(36);
    function done(text) {
      var r = g.M3U.parse(text, id);
      if (!r.channels.length) { spinner(false); toast(tr('pl_empty')); if (cb) cb(false); return; }
      lplSave(id, r.channels);
      var host = url ? url.replace(/^https?:\/\//i, '').split(/[\/?#]/)[0] : '';
      var lp = ex || { id: id, name: o.name || host || tr('pl_noname'), kind: byText ? 'file' : 'url', url: byText ? '' : url, refresh: byText ? 0 : 24 };
      if (o.name) lp.name = o.name;
      lp.count = r.channels.length; lp.at = Date.now();
      if (!ex) { lps.push(lp); Store.set('localPls', lps); } else Store.save();
      addEpgUrls(r.epgUrls);
      spinner(false);
      toast(tr('pl_added', lp.name, lp.count));
      S.playlists = S.playlists.filter(function (p) { return p.id !== id; }).concat([{ id: id, name: lp.name, haveArchive: false, local: true, lp: lp }]);
      var pl = findPlaylist(id);
      groupTitles = groupTitles || {};
      S.homeAfterLoad = isHub(); S.groupIndex = 0;
      enterPlaylist(pl, false);
      if (cb) cb(true);
    }
    if (byText) { spinner(true); setTimeout(function () { done(o.text); }, 30); return; }
    if (!/^https?:\/\/[^\s\/]+/i.test(url)) { toast(tr('src_bad')); if (cb) cb(false); return; }
    spinner(true);
    fetchPlaylistText(url, function (err, text) {
      if (err) { spinner(false); toast(tr('pl_err', String(err.message || err))); if (cb) cb(false); return; }
      done(text);
    });
  }
  // re-read a link playlist; quiet: in the background (start, schedule), the screen keeps its place
  function localRefresh(pl, quiet, cb) {
    var lp = pl.lp; if (lp.kind !== 'url' || !lp.url) { if (!quiet) toast(tr('pl_file_noref')); return; }
    if (S.plRefreshing) return;
    S.plRefreshing = true; if (!quiet) toast(tr('refreshing'));
    fetchPlaylistText(lp.url, function (err, text) {
      S.plRefreshing = false;
      if (err) { if (!quiet) toast(tr('pl_err', String(err.message || err))); else S.plLoadedAt = Date.now() - 3600000 * 23; return; }
      var r = g.M3U.parse(text, lp.id);
      if (!r.channels.length) return;
      lplSave(lp.id, r.channels); lp.count = r.channels.length; lp.at = Date.now(); Store.save();
      addEpgUrls(r.epgUrls);
      if (S.curPlaylist && S.curPlaylist.id === lp.id) { S.plLoadedAt = Date.now(); applyFreshChannels(S.curPlaylist, r.channels); }
      else if (S.screen === 'playlists') showPlaylists();
      if (!quiet) toast(tr('pl_updated', lp.count));
      if (cb) cb();
    });
  }
  function localRefreshIfDue(pl, atStart) {
    var lp = pl.lp, h = lp.refresh;
    if (lp.kind !== 'url') return;
    if ((h === 'launch' && atStart) || (h && h !== 'launch' && Date.now() - (lp.at || 0) > h * 3600000)) localRefresh(pl, true);
  }
  function editPlaylist() {
    var p = S.plZone === 'list' ? S.playlists[S.plIndex - 1] : S.playlists[S.plIndex - 1];
    if (!p || !p.local) { toast(tr('pl_edit_pick')); return; }
    var lp = p.lp, items = [];
    if (lp.kind === 'url') { items.push(['upd', tr('pl_upd_now')]); items.push(['ref', tr('o_plref') + ': ' + plRefTxt(lp.refresh)]); }
    items.push(['del', tr('pl_del')]);
    pickDlg(lp.name, items, null, function (v) {
      if (v === 'upd') localRefresh(p, false, function () { if (S.screen === 'playlists') showPlaylists(); });
      else if (v === 'ref') {
        var opts = ['launch', 6, 12, 24, 48, 0].map(function (x) { return [x, plRefTxt(x)]; });
        pickDlg(tr('o_plref'), opts, lp.refresh, function (x) { lp.refresh = x; Store.save(); if (S.screen === 'playlists') showPlaylists(); });
      } else if (v === 'del') confirmDlg(tr('pl_del_q', lp.name), function () {
        Store.set('localPls', (Store.get('localPls') || []).filter(function (x) { return x.id !== lp.id; }));
        try { localStorage.removeItem(LPL_KEY + lp.id); } catch (e) {} delete lplMem[lp.id];
        S.playlists = S.playlists.filter(function (x) { return x.id !== lp.id; });
        if (S.curPlaylist && S.curPlaylist.id === lp.id) { stopVideo(); S.curPlaylist = null; S.channelsAll = []; S.rawChans = null; S.channels = []; S.groups = []; S.playChannel = null; }
        S.plIndex = Math.min(S.plIndex, S.playlists.length); S.plZone = 'list'; showPlaylists(); toast(tr('pl_deleted'));
      });
    });
  }
  // «Добавить плейлист»: link with the on-screen keyboard / USB stick / phone (QR code)
  function openAddPlaylist() {
    var items = [['url', tr('pl_by_url'), '⌨'], ['usb', tr('pl_by_usb'), '⇩'], ['phone', tr('pl_by_phone'), '▦']];
    pickDlg(tr('pl_add'), items, null, function (v) {
      if (v === 'url') openUrlInput('pl');
      else if (v === 'usb') openUsbList();
      else if (v === 'phone') openPhoneDlg();
    }, tr('pl_add_hint'));
  }
  function fmtSize(b) { return b > 1048576 ? (b / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB'; }
  function openUsbList() {
    if (!Luna.hasBridge) { toast(tr('usb_none')); return; }
    spinner(true);
    Luna.svc('usbList', {}, function (err, o) {
      spinner(false);
      var files = (!err && o && o.files) || [];
      if (!files.length) { toast(tr(err ? 'usb_err' : 'usb_none')); return; }
      pickDlg(tr('pl_by_usb'), files.map(function (f) { return [f.path, f.name + ' · ' + fmtSize(f.size)]; }), null, function (path) {
        spinner(true);
        Luna.svc('readFile', { path: path }, function (e2, r) {
          if (e2 || !r || typeof r.text !== 'string') { spinner(false); toast(tr('pl_err', String((e2 && e2.message) || 'read'))); return; }
          var name = path.replace(/^.*\//, '').replace(/\.[^.]+$/, '');
          importPlaylist({ name: name, text: r.text });
        });
      }, tr('usb_hint'));
    });
  }
  // phone: the service runs a small page on the TV's home network; the QR code opens it
  var phoneSub = null;
  function openPhoneDlg() {
    if (!Luna.hasBridge) { toast(tr('phone_na')); return; }
    S.overlay = 'phone';
    var dlg = UI.el('div', 'dialog phonedlg'), box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(tr('pl_by_phone'))));
    var q = UI.el('div', 'qrbox'); q.id = 'qrBox'; q.innerHTML = '<div class="qrt">' + UI.esc(tr('phone_wait')) + '</div>';
    box.appendChild(q);
    box.appendChild(UI.el('div', 'hint cmhint', UI.esc(tr('phone_hint'))));
    dlg.appendChild(box); $app.appendChild(dlg);
    var first = true;
    phoneSub = Luna.svcSub('phone', { lang: g.I18N.cur }, function (m) {
      var qb = document.getElementById('qrBox'); if (!m) return;
      if (m.returnValue === false) { if (qb) qb.innerHTML = '<div class="qrt">' + UI.esc(tr('phone_fail', m.errorText || '')) + '</div>'; return; }
      if (m.port && first) {
        first = false;
        var url = 'http://' + (m.ip || '?') + ':' + m.port + '/?t=' + m.token, img = '';
        try { var qr = g.qrcode(0, 'M'); qr.addData(url); qr.make(); img = qr.createImgTag(8, 2); } catch (e) { img = ''; }
        if (qb) qb.innerHTML = '<div class="qr">' + img + '</div><div class="qrt">' + UI.esc(tr('phone_scan')) + '<b>' + UI.esc(url) + '</b>' + UI.esc(tr('phone_same_net')) + '</div>';
      }
      if (m.item) {
        var it = m.item;
        closePhoneDlg();
        if (it.text) importPlaylist({ name: it.name, text: it.text });
        else importPlaylist({ name: it.name, url: it.url });
      }
    });
  }
  function closePhoneDlg() {
    if (phoneSub) { try { phoneSub(); } catch (e) {} phoneSub = null; }
    var d = document.querySelector('.dialog.phonedlg'); if (d) d.remove();
    if (S.overlay === 'phone') S.overlay = null;
  }
  function phoneKey(k) { if (k === 'back' || k === 'ok') closePhoneDlg(); }

  // ============================================================== RAIL («Современный»)
  var RAIL_BASE = [['home', 'home'], ['tv', 'tv'], ['guide', 'grid'], ['fav', 'fav'], ['search', 'search'], ['settings', 'settings']];
  var RAIL = RAIL_BASE;
  // 1.1.0: while a channel plays in the background the rail starts with a big «▶ back to the channel» item
  function railItems() { RAIL = (S.bgActive && S.playChannel) ? [['live', 'play']].concat(RAIL_BASE) : RAIL_BASE; return RAIL; }
  function railEl(active) {
    var r = UI.el('div', 'rail');
    r.appendChild(UI.el('div', 'rlogo', '<img src="icon.png" alt="">'));
    railItems().forEach(function (it, i) {
      var cls = 'ri' + (it[0] === active ? ' on' : '') + (S.railFocus && S.railIdx === i ? ' focus' : '') + (it[0] === 'settings' ? ' bottom' : '');
      var lbl = it[0] === 'live' ? tr('return_ch') + ': ' + S.playChannel.name : tr('rail_' + it[0]);
      var d = UI.el('div', cls + (it[0] === 'live' ? ' live' : ''), UI.ICON[it[1]] + '<span>' + UI.esc(lbl) + '</span>'); d.dataset.i = i; r.appendChild(d);
    });
    return r;
  }
  function addRail(active) { if (isHub()) { S.railActive = active; $app.appendChild(railEl(active)); document.body.classList.toggle('railon', !!S.railFocus); } }
  function enterRail() {
    S.railFocus = true; var a = 0;
    for (var i = 0; i < RAIL.length; i++) if (RAIL[i][0] === S.railActive) a = i;
    S.railIdx = a; updateRail();
  }
  function leaveRail() { S.railFocus = false; updateRail(); }
  function updateRail() {
    document.body.classList.toggle('railon', !!S.railFocus);
    var it = document.querySelectorAll('.rail .ri');
    for (var i = 0; i < it.length; i++) it[i].classList.toggle('focus', !!S.railFocus && i === S.railIdx);
  }
  function railKey(k) {
    if (k === 'up') { S.railIdx = Math.max(0, S.railIdx - 1); updateRail(); }
    else if (k === 'down') { S.railIdx = Math.min(RAIL.length - 1, S.railIdx + 1); updateRail(); }
    else if (k === 'ok') railGo(S.railIdx);
    else if (k === 'right' || k === 'back') leaveRail();
  }
  function needChannels(then) {
    if (S.channelsAll.length) { then(); return true; }
    if (S.playlists.length) { S.homeAfterLoad = false; enterPlaylist(S.curPlaylist || S.playlists[0], false); }
    return false;
  }
  // 1.5.2: «Каналы» opens the list at once (the categories are its left column; before, the folders came first).
  // The category stays, except Избранное (it has its own item) → «Все»; the highlight is on the playing / last channel
  function railChannels() {
    if (!S.channelsAll.length) { if (S.playlists.length) { S.homeAfterLoad = false; enterPlaylist(S.curPlaylist || S.playlists[0], false, ALL_ID); } return; }
    if (S.screen === 'channels' && !S.favMode) { updateRail(); hubZone('list'); return; }
    if (!S.groups[S.groupIndex] || S.groupIndex === FAV_IDX) S.groupIndex = ALL_IDX;
    openChannelsScreen(false);
    var c = S.playChannel || S.byUid[Store.get('lastChannelUid')], i = c ? indexInList(c) : 0;
    if (i) { S.chIndex = i; showChannels(); }
  }
  function railGo(i) {
    S.railFocus = false; document.body.classList.remove('railon');
    var k = RAIL[i][0];
    if (k === 'live') { returnToChannel(); return; }
    if (k === 'home') showHome();
    else if (k === 'tv') railChannels();
    // 1.2.3: the TV-grid view is gone; «Программа» opens the guide of the playing / last channel
    else if (k === 'guide') needChannels(function () {
      var c = S.playChannel || heroChannel() || S.channelsAll[0]; if (!c) return;
      S.fromPlayer = false; if (S.screen !== 'channels') S.screen = 'home'; openGuide(c);
    });
    else if (k === 'fav') needChannels(function () { if (S.view === 5) S.view = 1; S.groupIndex = FAV_IDX; openChannelsScreen(false); });
    else if (k === 'search') openSearch();
    else showSettings();
  }

  // ============================================================== HOME («Современный»)
  function chColor(c) { var h = 0, s2 = String(c.name || ''); for (var i = 0; i < s2.length; i++) h = (h * 31 + s2.charCodeAt(i)) >>> 0; return FOLDER_COLORS[h % FOLDER_COLORS.length]; }
  function bigLogo(c, cls) {
    return '<div class="' + (cls || 'hlogo') + '" style="background:' + chColor(c) + '">' +
      (c.pict ? '<img src="' + UI.esc(c.pict) + '" onerror="this.remove()">' : '') + '<b>' + UI.esc(UI.logoText(c.name)) + '</b></div>';
  }
  // ---- 1.3.2: «Сейчас в эфире» — matches and films on air now, from the guide -----------------
  var SPORT_CAT = /спорт|sport|футбол|football|хоккей|hockey|матч/i, FILM_CAT = /кинозал|кино|фильм|movie|film|cinema/i;
  var MATCH_T = /\s(?:—|–|-|vs\.?|v)\s|матч|футбол|хоккей|баскетбол|волейбол|теннис|бокс|ufc|mma|формула|лига|кубок|чемпионат|турнир|гран-при|nba|nhl|кхл|нхл|рпл|football|soccer|hockey|basketball|tennis|boxing|league|cup\b|grand prix/i;
  var MATCH_STRONG = /футбол|хоккей|баскетбол|волейбол|теннис|бокс|ufc|формула[ -]?1|лига чемпионов|лига европы|премьер-лига|ла лига|серия а|бундеслига|кхл|нхл|nba|nhl|рпл|чемпионат (?:мира|европы|россии)|champions league|premier league|la liga|serie a|bundesliga/i;
  var NOT_MATCH = /обзор|новост|студия|итоги|превью|магазин|журнал|ток-шоу|интервью|review|news|highlights|magazine|preview/i;
  var FILM_T = /^(?:х\/ф|м\/ф|т\/ф)|\(х\/ф\)|художественный фильм|кинофильм|\bфильм\b|feature film|\bmovie\b/i;
  var live = { at: 0, items: [], kinds: null, fetched: {}, dirty: true, pending: 0 };
  function groupKinds() {
    if (live.kinds && live.kindsFor === S.groups) return live.kinds;
    var m = {}; S.groups.forEach(function (gr) { if (gr.fav || gr.id === ALL_ID) return; m[gr.id] = SPORT_CAT.test(gr.title) ? 'sport' : FILM_CAT.test(gr.title) ? 'film' : ''; });
    live.kinds = m; live.kindsFor = S.groups; return m;
  }
  function liveKind(c, now) {
    var cat = groupKinds()[c.groupId] || '', t = now.title || '', d = String(now.desc || '').slice(0, 160);
    if (!NOT_MATCH.test(t) && ((cat === 'sport' && MATCH_T.test(t)) || (cat !== 'film' && MATCH_STRONG.test(t) && /\s(?:—|–|-|vs\.?)\s/.test(t)))) return 'match';
    if (cat === 'film' || FILM_T.test(t) || FILM_T.test(d)) return 'film';
    return '';
  }
  function liveItems() {
    if (!live.dirty && Date.now() - live.at < 30000) return live.items;
    var out = [], n = EPG.effNow();
    S.channelsAll.forEach(function (c) {
      if (isLocked(c)) return;
      var info = EPG.nowSync(c), now = info && info.now; if (!now) return;
      var k = liveKind(c, now); if (k) out.push({ live: k, c: c, now: now });
    });
    // matches first, then films; the ones that started last first
    out.sort(function (a, b) { return (a.live === b.live ? 0 : a.live === 'match' ? -1 : 1) || (b.now.start - a.now.start); });
    live.items = out.slice(0, 30); live.at = Date.now(); live.dirty = false;
    return live.items;
  }
  // ask the guide (today only, no descriptions) for the sport / film channels and the favourites,
  // a few at a time and only while the remote is quiet
  function liveFetch() {
    var kinds = groupKinds(), want = [], fav = {};
    Store.favUids().forEach(function (u) { fav[u] = 1; });
    S.channelsAll.forEach(function (c) { if (c.epgId && !c.adult && (kinds[c.groupId] || fav[c.uid]) && !live.fetched[c.epgId] && !EPG.hasMain(c.epgId)) want.push(c.epgId); });
    want = want.slice(0, 120);
    want.forEach(function (id) {
      live.fetched[id] = 1; live.pending++;
      whenIdle(function () { EPG.fetchMain(id, function () { live.pending--; live.dirty = true; if (S.screen === 'home') scheduleHome(); }, false, true); }, 600);
    });
  }
  function homeRows() {
    var rows = [], seen = {};
    if (Store.get('homeLive') !== false) {
      liveFetch();
      rows.push({ t: tr('h_live'), items: liveItems(), empty: tr(live.pending > 0 ? 'h_live_wait' : 'h_live_none'), live: true });
    }
    var rec = (Store.get('history') || []).map(function (u) { return S.byUid[u]; }).filter(function (c) { if (!c || seen[c.uid]) return false; seen[c.uid] = 1; return true; }).slice(0, 12);
    if (rec.length) rows.push({ t: tr('h_recent'), items: rec });
    var fv = channelsOfGroup(FAV_IDX).slice(0, 20);
    rows.push({ t: '★ ' + tr('favorites'), items: fv, empty: tr('h_nofav') });
    if (S.playlists.length > 1) rows.push({ t: tr('playlists'), items: S.playlists.map(function (p) { return { pl: p }; }) });
    rows.push({ t: tr('h_cats'), items: S.groups.map(function (gr, i) { return { gr: gr, gi: i }; }).filter(function (x) { return !x.gr.fav; }) });
    return rows;
  }
  function heroChannel() { return S.playChannel || S.byUid[Store.get('lastChannelUid')] || S.channels[0] || S.channelsAll[0]; }
  function cardHtml(it, f) {
    if (it.pl) return '<div class="hcard plcard' + (f ? ' focus' : '') + '"><div class="th" style="background:#2e86de"><div class="hlogo sm" style="background:rgba(0,0,0,.25)">' + UI.ICON.list + '</div></div><div class="b"><div class="n">' + UI.esc(it.pl.name) + '</div><div class="p">' + UI.esc(tr('playlists')) + '</div></div></div>';
    if (it.live) {
      var lc = it.c, ln = it.now;
      return '<div class="hcard lvcard' + (f ? ' focus' : '') + '"><div class="th" style="background:linear-gradient(135deg,' + chColor(lc) + ',#101830)">' + bigLogo(lc, 'hlogo sm') +
        '<span class="lk lk-' + it.live + '">' + UI.esc(tr(it.live === 'match' ? 'h_match' : 'h_film')) + '</span>' +
        '<span class="ll">' + UI.esc(tr('h_left', UI.remainMin(ln))) + '</span></div>' +
        '<div class="b"><div class="n">' + UI.esc(ln.title) + '</div><div class="p">' + UI.esc(lc.name) + ' · ' + UI.fmtHM(ln.start) + ' – ' + UI.fmtHM(ln.stop) + '</div>' +
        '<div class="hbar"><i style="width:' + UI.progPct(ln) + '%"></i></div></div></div>';
    }
    if (it.gr) return '<div class="hcard catcard' + (f ? ' focus' : '') + '">' + catIconHtml(it.gr, 'cicon') + '<div class="b"><div class="n">' + UI.esc(it.gr.title) + '</div><div class="p">' + it.gr.count + ' ' + tr('channelsCount') + '</div></div></div>';
    var c = it, info = EPG.nowSync(c), now = info && info.now;
    return '<div class="hcard' + (f ? ' focus' : '') + '"><div class="th" style="background:linear-gradient(135deg,' + chColor(c) + ',#101830)">' + bigLogo(c, 'hlogo sm') +
      '<span class="no">' + (S.gnum[c.uid] || '') + '</span>' + (Store.isFav(c.uid) ? '<span class="st">★</span>' : '') + '</div>' +
      '<div class="b"><div class="n">' + UI.esc(c.name) + '</div><div class="p">' + (now ? UI.esc(now.title) : '—') + '</div>' +
      '<div class="hbar"><i style="width:' + (now ? UI.progPct(now) : 0) + '%"></i></div></div></div>';
  }
  var homeTimer = null;
  // a programme that arrives redraws Главная, but never right after a key press (1.2.1: that
  // made the remote feel slow) and at most about once a second
  function scheduleHome() {
    clearTimeout(homeTimer);
    homeTimer = setTimeout(function () {
      if (S.screen !== 'home' || S.overlay) return;
      if (Date.now() - keyAt < 1500) { scheduleHome(); return; }
      showHome();
    }, 900);
  }
  function showHome() {
    if (!isHub()) { showPlaylists(); return; }
    if (!S.channelsAll.length) { if (S.playlists.length) { S.homeAfterLoad = true; enterPlaylist(S.curPlaylist || S.playlists[0], false); } else showPlaylists(); return; }
    S.screen = 'home'; S.overlay = null; menuBody(); clearApp(); startClock();
    addRail('home');
    var hc = heroChannel(), rows = homeRows();
    // 1.3.8: Главная never shows the top chip — the hero card is the playing channel and has «Вернуться к каналу»
    $app.appendChild(topbar({ screenTitle: '' }));
    S.homeRows = rows; if (S.hz == null) S.hz = 0; S.hx = S.hx || [];
    if (S.hz > rows.length) S.hz = rows.length;
    var wrap = UI.el('div', 'home');
    if (hc) {
      var info = EPG.nowSync(hc), now = info && info.now, nx = info && info.next;
      var playing = S.bgActive && S.playChannel && S.playChannel.uid === hc.uid;
      var btns = [[playing ? tr('return_ch') : tr('h_watch'), 'play'], [tr('guide'), 'grid'], [Store.isFav(hc.uid) ? tr('h_infav') : tr('h_tofav'), 'fav']];
      var hb = ''; btns.forEach(function (b, i) { hb += '<div class="hbtn' + (i === 0 ? ' pri' : '') + (S.hz === 0 && (S.hx[0] || 0) === i ? ' focus' : '') + '" data-x="' + i + '">' + UI.ICON[b[1]] + '<span>' + UI.esc(b[0]) + '</span></div>'; });
      wrap.appendChild(UI.el('div', 'hero',
        '<div class="hmeta">' + (playing ? '<span class="live">' + UI.esc(tr('h_playing')) + '</span>' : '<span class="pill">' + UI.esc(tr('h_continue')) + '</span>') + '</div>' +
        '<div class="hname">' + bigLogo(hc, 'hlogo') + '<span>' + UI.esc(hc.name) + '</span></div>' +
        '<div class="hnow">' + (now ? '<b>' + UI.esc(now.title) + '</b> · ' + UI.fmtHM(now.start) + ' – ' + UI.fmtHM(now.stop) : UI.esc(tr('noProgram'))) + '</div>' +
        (now && now.desc ? '<div class="hdesc">' + UI.esc(now.desc) + '</div>' : '') +
        (now ? '<div class="hprog"><div class="hbar"><i style="width:' + UI.progPct(now) + '%"></i></div><div class="tt"><span>' + UI.esc(tr('h_left', UI.remainMin(now))) + '</span><span>' + (nx ? UI.esc(tr('next') + ': ' + nx.title) : '') + '</span></div></div>' : '') +
        '<div class="hbtns">' + hb + '</div>'));
      if (hc.epgId && !EPG.hasMain(hc.epgId)) EPG.fetchMain(hc.epgId, scheduleHome, true, true);
    }
    var rw = UI.el('div', 'hrows');
    rows.forEach(function (r, ri) {
      var z = ri + 1, fx = S.hx[z] || 0; if (fx >= r.items.length) fx = S.hx[z] = Math.max(0, r.items.length - 1);
      var h = '<div class="hrt">' + UI.esc(r.t) + '</div>';
      if (!r.items.length) h += '<div class="hempty">' + UI.esc(r.empty || '') + '</div>';
      else {
        var off = Math.max(0, fx - 3), tr2 = '';
        // 1.2.1: only the cards that fit on the screen are built (rows could hold hundreds)
        r.items.forEach(function (it, x) {
          if (x < off || x > off + 6) return;
          tr2 += cardHtml(it, S.hz === z && x === fx).replace('<div class="hcard', '<div data-r="' + z + '" data-x="' + x + '" class="hcard');
          if (!it.pl && !it.gr && it.epgId && !EPG.hasMain(it.epgId) && x < off + 6) EPG.fetchMain(it.epgId, scheduleHome, false, true);
        });
        h += '<div class="htrack">' + tr2 + '</div>';
      }
      var rowEl = UI.el('div', 'hrow' + (r.items.length && r.items[0].gr ? ' cats' : ''), h); rowEl.dataset.r = z;
      rw.appendChild(rowEl);
    });
    // keep the focused row in view
    var shift = Math.max(0, S.hz - 1) * 330;
    rw.style.transform = 'translateY(' + (-shift) + 'px)';
    wrap.appendChild(rw);
    $app.appendChild(wrap);
  }
  function homeOk() {
    var hc = heroChannel();
    if (S.hz === 0) {
      var x = S.hx[0] || 0; if (!hc) return;
      if (x === 0) { if (S.bgActive && S.playChannel && S.playChannel.uid === hc.uid) returnToChannel(); else homePlay(hc); }
      else if (x === 1) openGuide(hc);
      else { toggleFav(hc); showHome(); }
      return;
    }
    var r = S.homeRows[S.hz - 1]; if (!r) return; var it = r.items[S.hx[S.hz] || 0]; if (!it) return;
    if (it.pl) { S.homeAfterLoad = false; enterPlaylist(it.pl, false); }
    else if (it.gr) { S.groupIndex = it.gi; if (S.view === 5) S.view = 1; openChannelsScreen(false); }
    else if (it.live) homePlay(it.c, ALL_IDX);
    else homePlay(it, r.items === channelsOfGroup(FAV_IDX) ? FAV_IDX : ALL_IDX);
  }
  function homePlay(c, gi) {
    S.groupIndex = gi != null ? gi : ALL_IDX; filterChannels();
    if (indexInList(c) === 0 && S.channels[0] !== c && (!S.channels[0] || S.channels[0].uid !== c.uid)) { S.groupIndex = ALL_IDX; filterChannels(); }
    S.chIndex = indexInList(c); playChannel(c);
  }
  function homeKey(k) {
    var rows = S.homeRows || [], z = S.hz || 0;
    var n = z === 0 ? 3 : (rows[z - 1] ? rows[z - 1].items.length : 0);
    var x = S.hx[z] || 0;
    if (k === 'left') { if (x > 0) { S.hx[z] = x - 1; showHome(); } else enterRail(); }
    else if (k === 'right') { if (x < n - 1) { S.hx[z] = x + 1; showHome(); } }
    else if (k === 'up') { if (z > 0) { S.hz = z - 1; showHome(); } }
    else if (k === 'down') { if (z < rows.length) { S.hz = z + 1; showHome(); } }
    else if (k === 'ok') homeOk();
    else if (k === 'green' && z > 0) { var it = rows[z - 1].items[x]; if (it && it.live) it = it.c; if (it && it.uid) { toggleFav(it); showHome(); } }
    else if (k === 'red' && z > 0) { var it2 = rows[z - 1].items[x]; if (it2 && it2.live) it2 = it2.c; if (it2 && it2.uid) openGuide(it2); }
    else if (k === 'red' && z === 0) { if (heroChannel()) openGuide(heroChannel()); }
    else if (k === 'blue') showSettings();
    else if (k === 'yellow') openSearch();
    else if (k === 'back') homeBack();
  }
  // 1.1.9: Back on Главная — leave the app, or (Settings → Общие) return to the channel
  // playing in the background; with nothing playing it always leaves
  function homeBack() {
    if (Store.get('homeBack') === 'channel' && S.bgActive && S.playChannel) { returnToChannel(); return; }
    // 1.2.0: no own question — webOS asks «exit the app?» itself (it was asked twice)
    try { if (g.PalmSystem && g.PalmSystem.platformBack) { g.PalmSystem.platformBack(); return; } } catch (e) {}
    try { stopVideo(); g.close(); } catch (e) {}
  }

  // ============================================================== FOLDERS (groups)
  function enterPlaylist(pl, resume, openGid) {
    S.curPlaylist = pl; Store.set('lastPlaylistId', pl.id);
    spinner(true);
    ensureGroups(function () {
      localChannels(pl, function (err, chans) {
        spinner(false);
        if (err) { toast(tr('pl_err', String(err.message || err))); return; }
        S.rawChans = chans; S.channelsAll = notHidden(chans);
        S.plLoadedAt = pl.lp.at || Date.now(); setTimeout(function () { whenIdle(function () { localRefreshIfDue(pl, true); }); }, 1500);
        // 1.2.2: the third-party EPG (its saved copy is up to 2.5 MB to read back) starts 3 s after the
        // first screen is up, instead of holding up the start
        // 1.3.6: compared with S.channelsAll as it is now. Since 1.3.2 S.channelsAll is notHidden(chans), a new
        // array, so the old test (=== chans) was never true and the guide was never started after a launch:
        // Settings stayed on «Проверка… ожидание ответа фоновой службы» until «Загрузить сейчас»
        var listNow = S.channelsAll;
        setTimeout(function () { whenIdle(function () { if (S.channelsAll === listNow) EPG.loadExternal(listNow); }, 1500); }, 3000);
        buildGroups();
        if (S.homeAfterLoad && isHub()) {
          S.homeAfterLoad = false;
          var lg = groupIndexById(Store.get('lastGroupId')); S.groupIndex = lg >= 0 ? lg : ALL_IDX; filterChannels();
          showHome();
          if (resume === 'start') autoPlayLast();
        } else if (openGid) {
          S.groupIndex = Math.max(0, groupIndexById(openGid)); openChannelsScreen(false);
        } else if (resume && Store.get('lastGroupId') != null) {
          var gi = groupIndexById(Store.get('lastGroupId'));
          S.groupIndex = gi >= 0 ? gi : ALL_IDX;
          openChannelsScreen(resume);
          if (resume === 'start') autoPlayLast();
        } else {
          S.groupIndex = ALL_IDX; showFolders();
        }
      });
    });
  }
  // 1.0.5: with «Возобновлять состояние» on, the app starts straight into the last watched channel
  function autoPlayLast() {
    var uid = Store.get('lastChannelUid'); if (!uid) return;
    var c = S.byUid[uid]; if (!c) return;
    var i = indexInList(c);
    if (!S.channels[i] || S.channels[i].uid !== uid) { S.groupIndex = ALL_IDX; filterChannels(); i = indexInList(c); }
    S.chIndex = i;
    playChannel(c);
  }
  function enterFavorites() {
    if (!S.channelsAll.length && S.playlists.length) { enterPlaylist(S.curPlaylist || S.playlists[0], false, FAV_ID); return; }
    S.curPlaylist = S.curPlaylist || S.playlists[0];
    buildGroups();
    S.groupIndex = FAV_IDX;
    openChannelsScreen(false);
  }
  // groups: «★ Избранное», «Все», then the playlist's categories. 1.3.9: any of them (also Избранное and
  // Все) can be put anywhere (Settings → Плейлист → «Категории»), so FAV_IDX / ALL_IDX are where they are now
  var FAV_ID = '__fav__', ALL_ID = '__all__', FAV_IDX = 0, ALL_IDX = 1;
  function isSpecialGid(id) { return id === FAV_ID || id === ALL_ID; }
  function setLastGroup(id) { Store.set('lastGroupId', id); if (id != null) Store.noteCat(id); }
  function favCount() { var n = 0; Store.favUids().forEach(function (u) { if (S.byUid[u]) n++; }); return n; }
  // category order modes (Settings → Плейлист → «Порядок категорий»)
  var CAT_SORTS = ['playlist', 'az', 'za', 'custom', 'count', 'recent'];
  function catSortMode() { var v = Store.get('catSort'); return CAT_SORTS.indexOf(v) >= 0 ? v : 'playlist'; }
  // all categories in the chosen order; withHidden: also the hidden ones (flag .hidden), for the editor
  function orderedGroups(withHidden) {
    var byG = {}, order = [], gt = {};
    S.channelsAll.forEach(function (c) {
      if (!byG[c.groupId]) { byG[c.groupId] = 0; order.push(c.groupId); if (c.groupTitle) gt[c.groupId] = c.groupTitle; } byG[c.groupId]++;
    });
    if (withHidden && S.rawChans) S.rawChans.forEach(function (c) { if (byG[c.groupId] === undefined) { byG[c.groupId] = 0; order.push(c.groupId); if (c.groupTitle) gt[c.groupId] = c.groupTitle; } });
    var titles = groupTitleMap();
    var fav = { id: FAV_ID, title: tr('favorites'), count: favCount(), fav: true }, all = { id: ALL_ID, title: tr('all'), count: S.channelsAll.length };
    var hcats = Store.get('hiddenCats') || {};
    var cats = order.filter(function (gid) { return withHidden || !hcats[String(gid)]; }).map(function (gid, i) {
      return { id: gid, title: titles[gid] || gt[gid] || String(gid), count: byG[gid], hidden: !!hcats[String(gid)], i: i };
    });
    var cs = catSortMode(), out;
    if (cs === 'custom') {
      var saved = catOrderSaved(), pos = {};
      saved.forEach(function (id, i) { pos[String(id)] = i; });
      // an order saved before 1.3.9 has no Избранное / Все: they stay first
      if (pos[FAV_ID] == null) pos[FAV_ID] = -2;
      if (pos[ALL_ID] == null) pos[ALL_ID] = -1;
      out = [fav, all].concat(cats).map(function (c, i) { return { c: c, k: pos[String(c.id)] != null ? pos[String(c.id)] : 1e6 + i }; })
        .sort(function (a, b) { return a.k - b.k; }).map(function (x) { return x.c; });
    } else {
      var rec = {}; (Store.get('catRecent') || []).forEach(function (id, i) { rec[id] = i; });
      if (cs === 'az') cats.sort(function (a, b) { return a.title.localeCompare(b.title); });
      else if (cs === 'za') cats.sort(function (a, b) { return b.title.localeCompare(a.title); });
      else if (cs === 'count') cats.sort(function (a, b) { return b.count - a.count || a.i - b.i; });
      else if (cs === 'recent') cats.sort(function (a, b) {
        var ra = rec[String(a.id)], rb = rec[String(b.id)];
        if (ra == null && rb == null) return a.i - b.i; if (ra == null) return 1; if (rb == null) return -1; return ra - rb;
      });
      out = [fav, all].concat(cats);
    }
    return out;
  }
  function buildGroups() {
    S.byUid = {}; S.gnum = {};
    S.channelsAll.forEach(function (c, i) { S.byUid[c.uid] = c; S.gnum[c.uid] = i + 1; });
    S.groups = orderedGroups(false);
    FAV_IDX = groupIndexById(FAV_ID); ALL_IDX = groupIndexById(ALL_ID);
  }
  // channel number shown in the lists and used by the digit keys (Settings → Плейлист → Нумерация)
  function chNum(c, i) {
    var m = Store.get('numbering');
    if (m === 'global') return S.gnum[c.uid] || '';
    if (m === 'fav') { var f = Store.favUids().indexOf(c.uid); return f >= 0 ? f + 1 : ''; }
    return i + 1;
  }
  // digit entry: number -> {c, gi} (gi = group to switch to, -1 = the current list)
  function channelByNumber(num) {
    var m = Store.get('numbering');
    if (m === 'global') { var c = S.channelsAll[num - 1]; if (!c) return null; var i = indexInList(c); return { c: c, gi: (S.channels[i] && S.channels[i].uid === c.uid) ? -1 : ALL_IDX }; }
    if (m === 'fav') { var u = Store.favUids().filter(function (x) { return S.byUid[x]; })[num - 1]; if (!u) return null; return { c: S.byUid[u], gi: FAV_IDX }; }
    var cc = S.channels[num - 1]; return cc ? { c: cc, gi: -1 } : null;
  }
  function catOrderKey() { return String((S.curPlaylist && S.curPlaylist.id) || 'pl'); }
  function catOrderSaved() { var m = Store.get('catOrder') || {}; return m[catOrderKey()] || []; }
  // ids: the new order; ids that are not in it (hidden categories) keep coming after them
  function saveCatOrder(ids) {
    ids = (ids || S.groups.map(function (g) { return g.id; })).map(String);
    var have = {}; ids.forEach(function (x) { have[x] = 1; });
    catOrderSaved().forEach(function (x) { if (!have[String(x)]) ids.push(String(x)); });
    var m = Store.get('catOrder') || {}; m[catOrderKey()] = ids;
    Store.set('catOrder', m); Store.set('catSort', 'custom');
  }
  // move the highlighted category by d places (1.3.9: every category, also «Избранное» and «Все»)
  function moveCat(d) {
    var i = S.groupIndex, j = i + d;
    if (j < 0 || j >= S.groups.length) return false;
    var t = S.groups[i]; S.groups[i] = S.groups[j]; S.groups[j] = t; S.groupIndex = j;
    FAV_IDX = groupIndexById(FAV_ID); ALL_IDX = groupIndexById(ALL_ID);
    saveCatOrder(); return true;
  }
  function startMoveCat() { S.moveCat = true; toast(tr('mv_start')); }
  function groupIndexById(id) { for (var i = 0; i < S.groups.length; i++) if (S.groups[i].id === id) return i; return -1; }

  function showFolders() {
    S.screen = 'folders'; menuBody(); clearApp(); startClock();
    addRail('tv');
    if (isHub() && S.fZone === 'buttons') S.fZone = 'grid';
    if (!S.bgActive && S.fZone === 'chip') S.fZone = 'grid';
    S.fZone = S.fZone || 'grid'; S.fBtn = S.fBtn || 0;
    var buttons = [
      { icon: 'fav', label: tr('favorites'), focus: S.fZone === 'buttons' && S.fBtn === 0 },
      { icon: 'search', label: tr('search'), focus: S.fZone === 'buttons' && S.fBtn === 1 },
      { icon: 'settings', label: tr('settings'), focus: S.fZone === 'buttons' && S.fBtn === 2 },
      { icon: 'back', label: tr('back'), focus: S.fZone === 'buttons' && S.fBtn === 3 }
    ];
    $app.appendChild(topbar({ screenTitle: S.curPlaylist ? S.curPlaylist.name : tr('playlists'), buttons: buttons, chip: true, chipFocus: S.fZone === 'chip' }));
    var win = UI.el('div', 'window');
    $app.appendChild(win);
    var asList = Store.get('folderView') === 'list';
    var vp = UI.el('div', asList ? 'chlist' : 'tiles big'); win.appendChild(vp);
    S.fg = new UI.VGrid(vp, {
      n: S.groups.length, cols: asList ? 1 : 5, itemH: asList ? Math.round(92 * elemK()) : 150, gap: asList ? 0 : 18, pad: asList ? 0 : 22,
      focus: S.groupIndex, focusCls: S.fZone === 'grid' ? 'focus' : '',
      cls: function (i) { return (asList ? 'row folder' + (i % 2 ? ' alt' : '') : 'tile folder' + (S.groups[i].fav ? ' favfolder' : '')) + (S.moveCat && i === S.groupIndex ? ' moving' : ''); },
      html: function (i) {
        var gr = S.groups[i];
        if (asList) return '<span class="num">' + (gr.fav ? '★' : i) + '</span>' + catIconHtml(gr, 'ficon sm') +
          '<span class="name">' + UI.esc(gr.title) + '</span><span class="now">' + gr.count + ' ' + tr('channelsCount') + '</span>';
        return catIconHtml(gr) +
          '<div class="ftext"><div class="fname">' + UI.esc(gr.title) + '</div><div class="fcount">' + gr.count + ' ' + tr('channelsCount') + '</div></div>';
      }
    });
    $app.appendChild(keyHint([['green', 'kh_fav'], ['yellow', 'kh_move'], ['blue', 'kh_settings'], ['play', 'kh_return']]));
  }
  // category icon (1.0.7): picture + tile colour by the category's name; unknown names get 📡
  var CAT_ICONS = [
    [/^все$|^all$/i, 'all', '#4b8bff'], [/избран|favor/i, 'fav', '#f0c23a'], [/общ|general|основн|эфир/i, 'home', '#2ed573'],
    [/познав|докум|educat|discover/i, 'globe', '#8b6bff'], [/кинозал|cinema hall/i, 'clapper', '#ff9f43'],
    [/4k|uhd|8k|hdr/i, 'gem', '#26c6da'], [/кино|фильм|movie|film/i, 'popcorn', '#ff9f43'], [/сериал|series/i, 'film', '#e67e22'],
    [/дет|мульт|kid|child|cartoon/i, 'kids', '#ff6bcb'], [/спорт|sport|футбол|football|хоккей/i, 'sport', '#1dd1a1'],
    [/музык|music|радио/i, 'music', '#54a0ff'], [/новост|news|информ/i, 'news', '#ee5253'],
    [/развлек|entertain|шоу|show/i, 'masks', '#a55eea'], [/регион|местн|local|город/i, 'pin', '#2ed573'],
    [/росси|russia|федерал/i, 'russia', '#ff6b81'], [/природ|живот|animal|nature/i, 'paw', '#27ae60'],
    [/путеш|travel|туриз/i, 'plane', '#0abde3'], [/кулин|еда|food|cook|вкус/i, 'food', '#f39c12'],
    [/наук|science|техн|tech/i, 'science', '#5f27cd'], [/бизнес|business|эконом|финанс/i, 'business', '#576574'],
    [/авто|auto|car|мото/i, 'car', '#e74c3c'], [/охот|рыб|fish|hunt/i, 'fish', '#16a085'], [/юмор|комед|comedy|humor/i, 'laugh', '#feca57'],
    [/обуч|learn|школ|образов/i, 'books', '#10ac84'], [/религ|relig|правосл|church/i, 'dove', '#c8d6e5'],
    [/взросл|adult|18\+|xxx|эрот/i, 'adult', '#c0392b'], [/мод|fashion|стиль|beauty|красот/i, 'fashion', '#ff6b81'],
    [/здоров|health|медиц/i, 'health', '#ee5253'], [/магаз|shop|телемаг/i, 'shop', '#ff9ff3'], [/игр|game|кибер/i, 'game', '#341f97'],
    [/погод|weather/i, 'weather', '#48dbfb'], [/истор|history/i, 'history', '#b45309'],
    [/украин|беларус|казах|узбек|азер|армян|грузин|молд|турц|израил|зарубеж|international|world|мир/i, 'world', '#2e86de']
  ];
  function catIcon(gr) {
    if (gr && gr.fav) return { k: 'fav', c: '#f0c23a' };
    var t = (gr && gr.title) || '';
    for (var i = 0; i < CAT_ICONS.length; i++) if (CAT_ICONS[i][0].test(t)) return { k: CAT_ICONS[i][1], c: CAT_ICONS[i][2] };
    return { k: 'sat', c: '#26c6da' };
  }
  function catIconHtml(gr, cls) { var ic = catIcon(gr); return '<div class="' + (cls || 'ficon') + '" style="background:' + ic.c + '"><img src="img/cat/' + ic.k + '.png" alt=""></div>'; }
  var FOLDER_COLORS = ['#3fa9ff', '#ffb02e', '#2ed573', '#8b6bff', '#ff6b81', '#1dd1a1', '#ff9f43', '#ff6bcb', '#54a0ff', '#ee5253', '#a55eea', '#26c6da'];
  function folderLetter(t) { var m = /[0-9A-Za-zА-Яа-яЁё]/.exec(t || ''); return m ? m[0].toUpperCase() : '•'; }
  function applyFolderZone() {
    var pbs = document.querySelectorAll('.topbar .pillbtn');
    for (var i = 0; i < pbs.length; i++) pbs[i].classList.toggle('focus', S.fZone === 'buttons' && i === S.fBtn);
    setChipFocus(S.fZone === 'chip');
    if (S.fg) S.fg.setFocusClass(S.fZone === 'grid' ? 'focus' : '');
  }
  function activateFolderButton(i) {
    if (i === 0) { S.fZone = 'grid'; S.groupIndex = FAV_IDX; openChannelsScreen(false); }
    else if (i === 1) openSearch();
    else if (i === 2) showSettings();
    else showPlaylists();
  }
  function foldersKey(k) {
    var cols = Store.get('folderView') === 'list' ? 1 : 5;
    var n = S.groups.length;
    if (S.moveCat) {
      var d = { left: -1, right: 1, up: -cols, down: cols }[k];
      if (d) { if (moveCat(d)) showFolders(); }
      else if (k === 'ok' || k === 'yellow' || k === 'back') { S.moveCat = false; showFolders(); toast(tr('mv_done')); }
      return;
    }
    if (S.fZone === 'chip') {
      if (k === 'ok') returnToChannel();
      else if (k === 'right' && !isHub()) { S.fZone = 'buttons'; S.fBtn = 0; applyFolderZone(); }
      else if (k === 'down' || k === 'back') { S.fZone = 'grid'; applyFolderZone(); }
      return;
    }
    if (S.fZone === 'buttons') {
      if (k === 'left') { if (S.fBtn > 0) S.fBtn--; else if (S.bgActive) S.fZone = 'chip'; applyFolderZone(); }
      else if (k === 'right') { S.fBtn = Math.min(3, S.fBtn + 1); applyFolderZone(); }
      else if (k === 'down' || k === 'back') { S.fZone = 'grid'; applyFolderZone(); }
      else if (k === 'up') { if (S.bgActive) { S.fZone = 'chip'; applyFolderZone(); } }
      else if (k === 'ok') activateFolderButton(S.fBtn);
      return;
    }
    if (isHub()) {
      if (k === 'left' && S.groupIndex % cols === 0) { enterRail(); return; }
      if (k === 'up' && S.groupIndex < cols) { if (S.bgActive) { S.fZone = 'chip'; applyFolderZone(); } return; }
      if (k === 'back') { showHome(); return; }
    }
    if (k === 'up' && S.groupIndex < cols) { S.fZone = 'buttons'; applyFolderZone(); return; }
    if (k === 'green') { activateFolderButton(0); return; }
    if (k === 'yellow') { startMoveCat(); if (S.moveCat) showFolders(); return; }
    if (k === 'up') S.groupIndex = Math.max(0, S.groupIndex - cols);
    else if (k === 'down') S.groupIndex = Math.min(n - 1, S.groupIndex + cols);
    else if (k === 'left') S.groupIndex = Math.max(0, S.groupIndex - 1);
    else if (k === 'right') S.groupIndex = Math.min(n - 1, S.groupIndex + 1);
    else if (k === 'ok') { openChannelsScreen(false); return; }
    else if (k === 'back') { showPlaylists(); return; }
    else if (k === 'blue') { showSettings(); return; }
    else { return; }
    if (S.fg) S.fg.setFocus(S.groupIndex);
  }

  // ============================================================== CHANNELS
  function currentGroup() { return S.groups[S.groupIndex] || S.groups[0]; }
  function channelsOfGroup(gi) {
    var gr = S.groups[gi] || S.groups[0], list;
    if (!gr) return [];
    if (gr.id === FAV_ID) list = Store.favUids().map(function (u) { return S.byUid[u]; }).filter(Boolean);
    else if (gr.id === ALL_ID) list = S.channelsAll.slice();
    else list = S.channelsAll.filter(function (c) { return c.groupId === gr.id; });
    return sortChannels(list, gr.id);
  }
  // ---- 1.3.9: channel order (Settings → Плейлист → «Сортировка каналов», yellow key in the list)
  var CH_SORTS = ['site', 'az', 'za', 'manual', 'recent', 'often', 'favtop', 'archtop', 'num'];
  function chSortMode() { var v = Store.get('chSort'); return CH_SORTS.indexOf(v) >= 0 ? v : 'site'; }
  function chOrderOf(gid) { var m = Store.get('chOrder') || {}, p = m[catOrderKey()] || {}; return p[String(gid)] || null; }
  function saveChOrder(gid, uids) {
    var m = Store.get('chOrder') || {}, k = catOrderKey(); m[k] = m[k] || {}; m[k][String(gid)] = uids.slice(); Store.set('chOrder', m);
  }
  function siteKey(c) { return c.site != null ? c.site : 0; }
  function sortChannels(list, gid) {
    var mode = chSortMode(), idx = {};
    list.forEach(function (c, i) { idx[c.uid] = i; });
    function stable(f) { list.sort(function (a, b) { return f(a, b) || idx[a.uid] - idx[b.uid]; }); }
    if (gid === FAV_ID && (mode === 'site' || mode === 'manual')) return list;    // Избранное: in its own order
    if (mode === 'site') { if (list.some(function (c) { return c.site != null; })) stable(function (a, b) { return siteKey(a) - siteKey(b); }); }
    else if (mode === 'az') stable(function (a, b) { return a.name.localeCompare(b.name); });
    else if (mode === 'za') stable(function (a, b) { return b.name.localeCompare(a.name); });
    else if (mode === 'num') stable(function (a, b) { return (a.num || 1e9) - (b.num || 1e9); });
    else if (mode === 'favtop') stable(function (a, b) { return (Store.isFav(b.uid) ? 1 : 0) - (Store.isFav(a.uid) ? 1 : 0); });
    else if (mode === 'archtop') stable(function (a, b) { return (b.haveArchive ? 1 : 0) - (a.haveArchive ? 1 : 0); });
    else if (mode === 'often') { var pc = Store.get('playCount') || {}; stable(function (a, b) { return (pc[b.uid] || 0) - (pc[a.uid] || 0); }); }
    else if (mode === 'recent') {
      var h = {}; (Store.get('history') || []).forEach(function (u, i) { h[u] = i; });
      stable(function (a, b) { var ha = h[a.uid], hb = h[b.uid]; if (ha == null && hb == null) return 0; if (ha == null) return 1; if (hb == null) return -1; return ha - hb; });
    } else if (mode === 'manual') {
      var ord = chOrderOf(gid);
      if (ord) { var pos = {}; ord.forEach(function (u, i) { pos[u] = i; }); stable(function (a, b) { var pa = pos[a.uid], pb = pos[b.uid]; return (pa == null ? 1e6 : pa) - (pb == null ? 1e6 : pb); }); }
    }
    return list;
  }
  function filterChannels() {
    var gr = currentGroup();
    S.favMode = !!(gr && gr.id === FAV_ID);
    S.channels = channelsOfGroup(S.groupIndex);
  }
  function openChannelsScreen(resume) {
    filterChannels();
    if (!resume || S.chIndex >= S.channels.length) S.chIndex = 0;
    if (!resume) setLastGroup(currentGroup().id);
    S.screen = 'channels'; S.zone = 'list';
    S.view = S.view || Store.get('defView') || 1;
    showChannels();
  }

  // ---- point-wise updates: a programme that arrives redraws only its own row ----------------
  var dirty = {}, dirtyTimer = null;
  function markDirty(i) {
    dirty[i] = 1;
    if (dirtyTimer) return;
    dirtyTimer = setTimeout(flushDirty, 120);
  }
  function flushDirty() {
    dirtyTimer = null;
    var d = dirty; dirty = {};
    if (S.screen !== 'channels' || !S.vg) return;
    for (var k in d) if (d.hasOwnProperty(k)) S.vg.update(+k);
  }
  // fetch the guide for the rows that are on screen (after the highlight settles)
  function prefetchVisible() {
    if (S.screen !== 'channels' || !S.vg) return;
    var r = S.vg.range(), keep = [];
    var order = [S.chIndex];
    for (var d = 1; S.chIndex - d >= r[0] || S.chIndex + d <= r[1]; d++) {
      if (S.chIndex + d <= r[1]) order.push(S.chIndex + d);
      if (S.chIndex - d >= r[0]) order.push(S.chIndex - d);
    }
    order.forEach(function (i) { var c = S.channels[i]; if (c && c.epgId) keep.push(c.epgId); });
    EPG.trimQueue(keep);
    order.forEach(function (i) {
      var c = S.channels[i];
      if (!c || !c.epgId || EPG.hasMain(c.epgId)) return;
      EPG.fetchMain(c.epgId, function (progs) {
        if (!progs || S.screen !== 'channels' || S.channels[i] !== c) return;
        markDirty(i);
        if (i === S.chIndex && vw() === 1) renderEpgPane();
      }, i === S.chIndex, true);
    });
  }
  var settleTimer = null;
  function afterSettle(delay) {
    clearTimeout(settleTimer);
    settleTimer = setTimeout(function () {
      settleTimer = null;
      if (S.screen !== 'channels') return;
      if (vw() === 1) renderEpgPane();
      prefetchVisible();
    }, delay == null ? 160 : delay);
  }

  function showChannels() {
    if (isHub() && !S.fromPlayer) { showHubChannels(); return; }
    var overVideo = !!S.fromPlayer;
    document.body.classList.toggle('playing', overVideo || !!S.bgActive);
    document.body.classList.toggle('bgplay', !overVideo && !!S.bgActive);
    if (S.zone === 'chip' && (overVideo || !S.bgActive)) S.zone = 'buttons';
    clearApp(); startClock();
    var buttons = [
      { icon: 'view', label: tr('view'), focus: S.zone === 'buttons' && S.btnIndex === 0 },
      { icon: 'guide', label: tr('guide'), focus: S.zone === 'buttons' && S.btnIndex === 1 },
      { icon: 'fav', label: tr('favorites'), focus: S.zone === 'buttons' && S.btnIndex === 2 },
      { icon: 'search', label: tr('search'), focus: S.zone === 'buttons' && S.btnIndex === 3 },
      { icon: 'back', label: tr('back'), focus: S.zone === 'buttons' && S.btnIndex === 4 }
    ];
    if (overVideo && S.playChannel) {
      var pc = S.playChannel, inf = EPG.nowSync(pc);
      $app.appendChild(topbar({
        title: pc.name,
        now: inf && inf.now ? UI.esc(inf.now.title) + (inf.badge ? ' <span class="epg-badge">' + tr('epg_badge') + '</span>' : '') : '',
        next: inf && inf.next ? tr('next') + ': ' + UI.esc(inf.next.title) : '',
        buttons: [{ icon: 'back', label: tr('back'), focus: S.zone === 'buttons' }]
      }));
    } else {
      var title = (S.favMode ? '★ ' : '') + currentGroup().title;
      if (S.groups.length > 1) title = '‹ ' + title + ' ›';   // ◀ ▶ switch the category
      $app.appendChild(topbar({ screenTitle: title, buttons: buttons, chip: true, chipFocus: S.zone === 'chip' }));
    }
    var outer = UI.el('div', 'window' + (vw() === 1 ? ' split' : '') + (vw() === 4 ? ' compact' : ''));
    $app.appendChild(outer);
    // group tabs: compact view, and always over the video
    if (hasTabs()) {
      var tabs = UI.el('div', 'tabs'); tabs.id = 'tabs';
      S.groups.forEach(function (gr, i) {
        var ng = S.groups.length, prv = (S.groupIndex - 1 + ng) % ng, nxt = (S.groupIndex + 1) % ng;
        var cls = 'tab' + (i === S.groupIndex ? ' active' : '') + (S.zone === 'tabs' && i === S.groupIndex ? ' focus' : '') + (i === prv && i !== S.groupIndex ? ' prv' : '') + (i === nxt && i !== S.groupIndex && i !== prv ? ' nxt' : '');
        tabs.appendChild(UI.el('div', cls, (gr.fav ? '★ ' : '') + UI.esc(gr.title)));
      });
      outer.appendChild(tabs);
      scrollTabs();
    }
    var win = UI.el('div', 'wbody'); outer.appendChild(win);
    S.vg = null;
    if (vw() === 1) renderView1(win);
    else if (vw() === 2) renderTiles(win, 'big');
    else if (vw() === 3) renderTiles(win, 'small');
    else if (vw() === 4) renderView1(win, true);
    else renderGrid(win);
    if (S.moveCh) $app.appendChild(moveHint());
    else if (!overVideo) $app.appendChild(keyHint([['red', 'kh_guide'], ['green', 'kh_fav'], ['yellow', 'kh_sort'], ['blue', 'kh_settings'], ['play', 'kh_return']]));
    if (vw() === 1) renderEpgPane();
    afterSettle(0);
  }
  // «Современный»: categories | channels | preview with the programme (or the TV grid)
  function showHubChannels() {
    S.screen = 'channels';
    document.body.classList.toggle('playing', !!S.bgActive); document.body.classList.toggle('bgplay', !!S.bgActive);
    if (S.zone === 'chip' && !S.bgActive) S.zone = S.chipFrom || 'list';
    if (S.zone !== 'cats' && S.zone !== 'chip' && !(S.zone === 'epg' && S.view !== 5)) S.zone = 'list';
    clearApp(); startClock();
    addRail(S.view === 5 ? 'guide' : S.favMode ? 'fav' : 'tv');
    var gr = currentGroup();
    $app.appendChild(topbar({ screenTitle: (S.favMode ? '★ ' : '') + gr.title, chip: true, chipFocus: S.zone === 'chip' }));
    var hub = UI.el('div', 'hubwrap' + (S.view === 5 ? ' gridv' : ''));
    var cats = UI.el('div', 'hcats'); cats.id = 'hcats';
    S.groups.forEach(function (g2, i) {
      var d = UI.el('div', 'hcat' + (i === S.groupIndex ? ' on' : '') + (S.moveCat && i === S.groupIndex ? ' moving' : '') + (S.zone === 'cats' && i === S.groupIndex ? ' focus' : ''),
        catIconHtml(g2, 'cicon sm') + '<span class="t">' + UI.esc(g2.title) + ((Store.get('lockedCats') || {})[String(g2.id)] ? ' <i class="lk">' + UI.ICON.lock + '</i>' : '') + '</span><b>' + g2.count + '</b>');
      d.dataset.i = i; cats.appendChild(d);
    });
    hub.appendChild(cats);
    var mid = UI.el('div', 'hlist');
    mid.appendChild(UI.el('div', 'hltitle', UI.esc(gr.title) + '<span>' + S.channels.length + ' ' + tr('channelsCount') + '</span>'));
    var win = UI.el('div', 'wbody'); mid.appendChild(win); hub.appendChild(mid);
    if (S.view !== 5) { var pv = UI.el('div', 'hprev'); pv.id = 'epgHost'; hub.appendChild(pv); }
    $app.appendChild(hub);
    S.vg = null;
    if (S.view === 5) renderGrid(win); else renderView1(win);
    if (S.vg) S.vg.setFocusClass(S.zone === 'list' ? 'focus' : '');
    var fc = cats.children[S.groupIndex]; if (fc) cats.scrollTop = Math.max(0, fc.offsetTop - 260);
    $app.appendChild(S.moveCh ? moveHint() : keyHint(hubHints()));
    if (S.view !== 5) renderEpgPane();
    afterSettle(0);
  }
  function hubHints() { return [['left', 'kh_cats'], ['red', 'kh_guide'], ['green', 'kh_fav'], ['yellow', S.zone === 'cats' ? 'kh_move' : 'kh_sort'], ['blue', 'kh_settings'], ['play', 'kh_return']]; }
  // 1.2.1: moving between categories / channel list / programme column only moves the highlight;
  // before, every such press (Back too) rebuilt the whole screen, which lags on the TV with «Все»
  function hubZone(z) {
    var cats = document.getElementById('hcats');
    if (!cats || S.screen !== 'channels') { S.zone = z; showChannels(); return; }
    S.zone = z; setChipFocus(z === 'chip');
    for (var i = 0; i < cats.children.length; i++) cats.children[i].classList.toggle('focus', z === 'cats' && i === S.groupIndex);
    if (S.vg) S.vg.setFocusClass(z === 'list' ? 'focus' : '');
    var box = document.getElementById('epList');
    if (box) {
      if (z === 'epg') { if (S.epgSel == null) S.epgSel = S.epgCur || 0; } else S.epgSel = null;
      for (var j = 0; j < box.children.length; j++) box.children[j].classList.toggle('focus', z === 'epg' && j === S.epgSel);
      epgPaneScroll();
    }
    var old = $app.querySelector('.hint.keys'); if (old) old.parentNode.replaceChild(S.moveCh ? moveHint() : keyHint(hubHints()), old);
  }
  function hubChannelsKey(k) {
    if (S.zone === 'cats' && S.moveCat) {
      if (k === 'up' || k === 'down') { if (moveCat(k === 'up' ? -1 : 1)) showChannels(); }
      else if (k === 'ok' || k === 'yellow' || k === 'back') { S.moveCat = false; showChannels(); toast(tr('mv_done')); }
      return;
    }
    // 1.3.8: ▲ from the top of the categories or the channel list reaches «Вернуться к каналу» at the top
    if (S.zone === 'chip') {
      if (k === 'ok' || k === 'play') { returnToChannel(); return; }
      if (k === 'down' || k === 'back') hubZone(S.chipFrom || 'list');
      else if (k === 'left') { hubZone(S.chipFrom || 'list'); enterRail(); }
      return;
    }
    if (S.zone === 'cats') {
      if (k === 'yellow') { startMoveCat(); if (S.moveCat) showChannels(); return; }
      if (k === 'up' || k === 'down') {
        var gi = S.groupIndex + (k === 'up' ? -1 : 1);
        if (gi < 0 && S.bgActive && S.playChannel && document.querySelector('.topbar .backchip')) { S.chipFrom = 'cats'; hubZone('chip'); return; }
        if (gi < 0 || gi >= S.groups.length) return;
        S.groupIndex = gi; filterChannels(); S.chIndex = 0; setLastGroup(currentGroup().id); showChannels();
      }
      else if (k === 'right' || k === 'ok') hubZone('list');
      else if (k === 'left') enterRail();
      else if (k === 'back') { S.zone = 'list'; S.fZone = 'grid'; showHome(); }   // 1.1.9: categories → Главная
      return;
    }
    if (S.zone === 'epg') { epgPaneKey(k); return; }
    if (S.moveCh) { moveChKey(k); return; }
    var n = S.channels.length;
    var rowsPerPage = S.vg ? Math.max(1, Math.floor(S.vg.vpH / (S.vg.itemH + S.vg.gap))) : 10;
    if (k === 'left') hubZone('cats');
    else if (k === 'right') { if (S.view !== 5 && S.channels[S.chIndex] && document.getElementById('epList')) { S.epgSel = null; hubZone('epg'); } }
    else if (k === 'up') { if (S.chIndex > 0) { S.chIndex--; afterChMove(); } else if (S.bgActive && S.playChannel && document.querySelector('.topbar .backchip')) { S.chipFrom = 'list'; hubZone('chip'); } }
    else if (k === 'down') { if (S.chIndex + 1 < n) { S.chIndex++; afterChMove(); } }
    else if (k === 'chup') { if (n) { S.chIndex = Math.max(0, S.chIndex - rowsPerPage); afterChMove(); } }
    else if (k === 'chdown') { if (n) { S.chIndex = Math.min(n - 1, S.chIndex + rowsPerPage); afterChMove(); } }
    else if (k === 'ok') { if (S.channels[S.chIndex]) playChannel(S.channels[S.chIndex]); }
    else if (k === 'red' || k === 'guide') openGuide(S.channels[S.chIndex]);
    else if (k === 'green') toggleFav(S.channels[S.chIndex]);
    else if (k === 'yellow') openSortPick();
    else if (k === 'blue') showSettings();
    else if (k === 'back') hubZone('cats');   // 1.1.9: list → categories column
    else if (k >= 'd0' && k <= 'd9') handleDigit(k);
  }
  function scrollTabs() {
    var tabs = document.getElementById('tabs'); if (!tabs) return;
    var t = tabs.children[S.groupIndex]; if (!t) return;
    var x = Math.max(0, t.offsetLeft - 260);
    tabs.scrollLeft = x;
  }
  // apply S.zone highlight without rebuilding anything
  function applyZone() {
    var pbs = document.querySelectorAll('.topbar .pillbtn');
    for (var i = 0; i < pbs.length; i++) pbs[i].classList.toggle('focus', S.zone === 'buttons' && i === S.btnIndex);
    setChipFocus(S.zone === 'chip');
    var tabs = document.getElementById('tabs');
    if (tabs) for (var j = 0; j < tabs.children.length; j++) tabs.children[j].classList.toggle('focus', S.zone === 'tabs' && j === S.groupIndex);
    if (S.vg) S.vg.setFocusClass(S.zone === 'list' ? 'focus' : '');
  }

  function channelRowHtml(c, i) {
    var info = EPG.nowSync(c);
    var nowTxt = info && info.now ? UI.esc(info.now.title) : '—';
    var badge = info && info.badge ? ' <span class="epg-badge">' + tr('epg_badge') + '</span>' : '';
    var ep = info && info.next ? ' <span class="ep">┊ ' + UI.esc(info.next.title) + '</span>' : '';
    var fav = Store.isFav(c.uid) ? '<span class="fav">★</span>' : '<span class="fav"></span>';
    var remain = '', bar = '';
    if (info && info.now) { remain = '+' + UI.remainMin(info.now) + '′'; bar = '<div class="bar"><i style="width:' + UI.progPct(info.now) + '%"></i></div>'; }
    return '<span class="num">' + chNum(c, i) + '</span>' + UI.logoHtml(c) +
      '<span class="name">' + UI.esc(c.name) + badge + (isLocked(c) && !c.adult ? ' <i class="lk">' + UI.ICON.lock + '</i>' : '') + '</span>' +
      '<span class="now">' + nowTxt + ep + '</span>' + fav +
      '<span class="remain">' + remain + bar + '</span>';
  }
  function renderView1(win, compact) {
    var list = UI.el('div', 'chlist'); win.appendChild(list);
    if (!S.channels.length) { list.appendChild(UI.el('div', 'row', '<span class="now">' + tr('noChannels') + '</span>')); return; }
    S.vg = new UI.VGrid(list, {
      n: S.channels.length, cols: 1, itemH: Math.round((isHub() ? 84 : 72) * elemK()), focus: S.chIndex,
      focusCls: S.zone === 'list' ? 'focus' : '',
      cls: function (i) { return 'row' + (i % 2 ? ' alt' : '') + (S.moveCh && S.moveCh.marked[S.channels[i].uid] ? ' marked' : '') + (S.moveCh ? ' mvmode' : ''); },
      html: function (i) { return channelRowHtml(S.channels[i], i); }
    });
  }
  var paneSeq = 0;
  function renderEpgPane() {
    var win = document.getElementById('epgHost') || document.querySelector('.window.split .wbody'); if (!win) return;
    var pane = win.querySelector('.epgpane');
    if (!pane) { pane = UI.el('div', 'epgpane'); win.appendChild(pane); }
    var c = S.channels[S.chIndex];
    var my = ++paneSeq;
    if (!c) { pane.innerHTML = ''; return; }
    if (pane.dataset.uid !== c.uid) {
      pane.dataset.uid = c.uid;
      pane.innerHTML = '<div class="ep-head">' + UI.esc(c.name) + '</div><div class="ep-sub">' + tr('loading') + '</div>';
    }
    // 1.2.4: today ±1 day is enough for the pane; the whole «Дней назад» range is asked only when
    // ▲ goes past the oldest programme loaded (S.paneFull)
    var lite = S.paneFull !== c.uid;
    EPG.resolve(c, function (r) {
      if (my !== paneSeq || S.channels[S.chIndex] !== c) return;   // highlight moved on meanwhile
      var cur = EPG.current(r.progs);
      var html = '<div class="ep-head">' + UI.esc(c.name) + (r.badge ? ' <span class="epg-badge">' + tr('epg_badge') + '</span>' : '') + '</div>' +
        '<div class="ep-sub">' + (cur ? UI.esc(cur.title) : tr('noProgram')) + '</div>';
      // 1.1.9: past programmes (archive) are listed above the current one, which stays in the
      // middle; ▶ moves into the list, ▲▼ scroll it, OK plays a past one from the archive
      // 1.2.2: only the last S.epgPast past programmes are built (were all of «Дней назад», up to
      // ~150 rows per channel); ▲ at the top of the list adds the next 10
      var now = EPG.effNow(), all = [], aci = -1, after = 0, lo = now - EPG.backDays() * 86400000;
      for (var i = 0; i < r.progs.length && after < 10; i++) {
        var p = r.progs[i]; if (p.stop < lo) continue;
        if (p.start > now) after++;
        if (cur && p.start === cur.start) aci = all.length;
        all.push(p);
      }
      if (aci < 0) { aci = 0; while (aci < all.length - 1 && all[aci].stop < now) aci++; }
      if (S.epgPastUid !== c.uid) { S.epgPastUid = c.uid; S.epgPast = 6; S.epgFromT = null; }
      var from = Math.max(0, aci - S.epgPast), list = all.slice(from), ci = aci - from;
      // rows added on top keep the same one focused (found by start time: a full reload changes indexes)
      var shift = 0;
      if (S.epgFromT != null) for (var q = 0; q < all.length; q++) if (all[q].start === S.epgFromT) { shift = q - from; break; }
      S.epgFromT = list.length ? list[0].start : null;
      S.epgNeedFull = from === 0 && lite && r.source === 'main' && EPG.backDays() > 1 && !EPG.hasFull(c.epgId);
      S.epgMore = from > 0 || S.epgNeedFull;
      S.epgList = list; S.epgCur = ci;
      if (S.zone !== 'epg' || S.epgSel == null) S.epgSel = ci;
      else S.epgSel = Math.max(0, Math.min(list.length - 1, S.epgSel + shift + (S.epgStep || 0)));
      S.epgStep = 0;
      html += '<div class="ep-list" id="epList">';
      list.forEach(function (p, j) {
        var past = p.stop < now, arch = past && c.haveArchive;
        html += '<div class="ep-row' + (j === ci ? ' cur' : '') + (past ? ' past' : '') + (S.zone === 'epg' && j === S.epgSel ? ' focus' : '') + '">' +
          '<span class="tm">' + UI.fmtHM(p.start) + '</span><span class="tt">' + UI.esc(p.title) + '</span>' + (arch ? '<span class="ar">R</span>' : '') + '</div>';
      });
      html += '</div>';
      pane.innerHTML = html;
      epgPaneScroll();
    }, lite);
  }
  // keep the focused (or current) programme in the middle of the pane
  function epgPaneScroll() {
    var box = document.getElementById('epList'); if (!box) return;
    var row = box.children[S.zone === 'epg' ? S.epgSel : S.epgCur]; if (!row) return;
    box.scrollTop = Math.max(0, row.offsetTop - box.offsetTop - (box.clientHeight - row.offsetHeight) / 2);
  }
  function epgPaneKey(k) {
    var list = S.epgList || [], box = document.getElementById('epList');
    if (k === 'up' || k === 'down' || k === 'chup' || k === 'chdown') {
      var d = k === 'up' ? -1 : k === 'down' ? 1 : k === 'chup' ? -6 : 6;
      if (S.epgSel + d < 0 && S.epgMore) {   // more archive above: build 10 more rows
        if (S.epgNeedFull) S.paneFull = (S.channels[S.chIndex] || {}).uid;   // light part used up: ask the whole range
        S.epgPast += 10; S.epgStep = d; renderEpgPane(); return;
      }
      var ni = Math.max(0, Math.min(list.length - 1, S.epgSel + d)); if (ni === S.epgSel) return;
      if (box && box.children[S.epgSel]) box.children[S.epgSel].classList.remove('focus');
      S.epgSel = ni; if (box && box.children[ni]) box.children[ni].classList.add('focus');
      epgPaneScroll();
    }
    else if (k === 'left' || k === 'back') hubZone('list');
    else if (k === 'ok' || k === 'play') {
      var c = S.channels[S.chIndex], p = list[S.epgSel]; if (!c || !p) return;
      if (p.stop < EPG.effNow()) { if (c.haveArchive) playChannel(c, p.start); else toast(tr('archiveNo')); }
      else if (S.epgSel === S.epgCur) playChannel(c);
    }
    else if (k === 'red' || k === 'guide') openGuide(S.channels[S.chIndex]);
  }
  function tileHtml(c, size) {
    var info = EPG.nowSync(c);
    var now = info && info.now ? UI.esc(info.now.title) : '';
    var badge = info && info.badge ? ' <span class="epg-badge">' + tr('epg_badge') + '</span>' : '';
    return (c.pict ? '<div class="logo"><img src="' + UI.esc(c.pict) + '" onerror="this.parentNode.innerHTML=\'<span class=ph>' + UI.esc(UI.logoText(c.name)) + '</span>\'"></div>'
      : '<div class="logo"><span class="ph">' + UI.esc(UI.logoText(c.name)) + '</span></div>') +
      (size === 'small' ? '' : '<div class="tname">' + UI.esc(c.name) + badge + '</div><div class="tnow">' + now + '</div>');
  }
  function renderTiles(win, size) {
    var vp = UI.el('div', 'tiles ' + size); win.appendChild(vp);
    if (!S.channels.length) { vp.appendChild(UI.el('div', 'row', '<span class="now">' + tr('noChannels') + '</span>')); return; }
    S.vg = new UI.VGrid(vp, {
      n: S.channels.length, cols: size === 'small' ? 7 : 5, itemH: size === 'small' ? 108 : 150, gap: 18, pad: 22,
      focus: S.chIndex, focusCls: S.zone === 'list' ? 'focus' : '',
      cls: function () { return 'tile' + (size === 'small' ? ' small' : ''); },
      html: function (i) { return tileHtml(S.channels[i], size); }
    });
  }
  var gridWin = null;
  function gridRowHtml(c) {
    var h = '<div class="gch">' + UI.logoHtml(c) + '<span class="nm">' + UI.esc(c.name) + '</span></div><div class="track">';
    var info = EPG.nowSync(c), progs = [];
    if (info && info.now) progs.push(info.now); if (info && info.next) progs.push(info.next);
    var ws = gridWin[0], we = gridWin[1];
    progs.forEach(function (p) {
      var l = Math.max(0, (p.start - ws) / (we - ws)) * 100;
      var w = Math.min(100 - l, ((Math.min(p.stop, we) - Math.max(p.start, ws)) / (we - ws)) * 100);
      if (w <= 0) return;
      var on = (EPG.current([p]) != null);
      h += '<div class="gprog' + (on ? ' on' : '') + '" style="left:' + l + '%;width:' + w + '%">' + UI.esc(p.title) + '</div>';
    });
    return h + '</div>';
  }
  function renderGrid(win) {
    var grid = UI.el('div', 'grid'); win.appendChild(grid);
    var tl = UI.el('div', 'timeline');
    var base = new Date(); base.setMinutes(0, 0, 0);
    for (var h = 0; h < 4; h++) { var t = new Date(base.getTime() + h * 3600000); tl.appendChild(UI.el('span', null, UI.fmtHM(t.getTime()))); }
    grid.appendChild(tl);
    var rows = UI.el('div', 'rows'); grid.appendChild(rows);
    var winStart = base.getTime(), winEnd = winStart + 4 * 3600000;
    gridWin = [winStart, winEnd];
    var nl = UI.el('div', 'nowline'); grid.appendChild(nl);
    // the red «now» line: measured from the real grid width (the «Современный» grid is narrower)
    var gw = grid.clientWidth || (1920 - 56 - 4), chw = isHub() ? 260 : 230;
    nl.style.left = (chw + ((Date.now() - winStart) / (winEnd - winStart)) * (gw - chw)) + 'px';
    if (!S.channels.length) return;
    S.vg = new UI.VGrid(rows, {
      n: S.channels.length, cols: 1, itemH: Math.round((isHub() ? 84 : 74) * elemK()), focus: S.chIndex, focusCls: S.zone === 'list' ? 'focus' : '',
      cls: function () { return 'grow'; },
      html: function (i) { return gridRowHtml(S.channels[i]); }
    });
  }
  // the programme clock moves: refresh the rows on screen once a minute, ext EPG arrival too
  function refreshVisibleNow() {
    if (S.screen === 'channels' && S.vg) { S.vg.updateAll(); if (vw() === 1) renderEpgPane(); }
    else if (S.screen === 'home' && !S.overlay) { scheduleHome(); }
    else if (S.screen === 'playlists') { renderPlaylistInfo(); }
    else if (S.screen === 'player' && S.overlay === 'minilist') { renderMini(); }
    else if (S.screen === 'player' && S.osd && !S.overlay) { renderPlayerInfo(); }
  }

  function channelsKey(k) {
    if (isHub() && !S.fromPlayer) return hubChannelsKey(k);
    if (S.zone === 'chip') {
      if (k === 'ok') returnToChannel();
      else if (k === 'right') { S.zone = 'buttons'; S.btnIndex = 0; applyZone(); }
      else if (k === 'down') { S.zone = hasTabs() ? 'tabs' : 'list'; applyZone(); }
      else if (k === 'back') { S.zone = 'list'; applyZone(); }
      return;
    }
    if (S.zone === 'buttons') {
      if (k === 'left') { if (S.btnIndex === 0 && S.bgActive && !S.fromPlayer) S.zone = 'chip'; else S.btnIndex = Math.max(0, S.btnIndex - 1); applyZone(); }
      else if (k === 'right') { S.btnIndex = Math.min(S.fromPlayer ? 0 : 4, S.btnIndex + 1); applyZone(); }
      else if (k === 'up') { if (S.bgActive && !S.fromPlayer) { S.zone = 'chip'; applyZone(); } }
      else if (k === 'down') { S.zone = hasTabs() ? 'tabs' : 'list'; applyZone(); }
      else if (k === 'ok') { if (S.fromPlayer) closeChannelOverlay(); else activateChannelButton(S.btnIndex); }
      else if (k === 'back') { backFromChannels(); }
      return;
    }
    if (S.zone === 'tabs') {
      if (k === 'left' || k === 'right') { switchGroup(k === 'left' ? -1 : 1); }
      else if (k === 'up') { S.zone = 'buttons'; applyZone(); }
      else if (k === 'down' || k === 'ok') { S.zone = 'list'; setLastGroup(currentGroup().id); applyZone(); }
      else if (k === 'back') { S.zone = 'buttons'; applyZone(); }
      return;
    }
    // list zone
    if (S.moveCh) { moveChKey(k); return; }
    var cols = (vw() === 2) ? 5 : (vw() === 3) ? 7 : 1;
    var n = S.channels.length;
    var rowsPerPage = S.vg ? Math.max(1, Math.floor(S.vg.vpH / (S.vg.itemH + S.vg.gap))) : 10;
    if (k === 'up') {
      if (S.chIndex < cols) { S.zone = hasTabs() ? 'tabs' : 'buttons'; applyZone(); }
      else { S.chIndex -= cols; afterChMove(); }
    } else if (k === 'down') { if (S.chIndex + cols < n) { S.chIndex += cols; afterChMove(); } }
    // ◀ ▶ : in lists switch the category; in tiles move, and switch the category at the edge
    else if (k === 'left') { if (cols > 1 && S.chIndex % cols > 0) { S.chIndex--; afterChMove(); } else switchGroup(-1); }
    else if (k === 'right') { if (cols > 1 && (S.chIndex % cols) < cols - 1 && S.chIndex + 1 < n) { S.chIndex++; afterChMove(); } else switchGroup(1); }
    else if (k === 'chup') { if (n) { S.chIndex = Math.max(0, S.chIndex - rowsPerPage * cols); afterChMove(); } }   // page up
    else if (k === 'chdown') { if (n) { S.chIndex = Math.min(n - 1, S.chIndex + rowsPerPage * cols); afterChMove(); } } // page down
    else if (k === 'ok') { if (S.channels[S.chIndex]) playChannel(S.channels[S.chIndex]); }
    else if (S.fromPlayer && CK_KEYS[k]) ckRun(k, 'list', S.channels[S.chIndex]);
    else if (k === 'red' || k === 'guide') { openGuide(S.channels[S.chIndex]); }
    else if (k === 'green') { toggleFav(S.channels[S.chIndex]); }
    else if (k === 'yellow') openSortPick();
    else if (k === 'blue') { showSettings(); }
    else if (k === 'back') { backFromChannels(); }
    else if (k >= 'd0' && k <= 'd9') { handleDigit(k); }
  }
  function hasTabs() { return S.groups.length > 1 && vw() === 4; }
  // over the playing video the list is always a single window: group tabs + compact list
  function vw() { return S.fromPlayer ? 4 : isHub() ? (S.view === 5 ? 5 : 1) : S.view; }
  // next/previous category (wraps around); the video, if playing, keeps playing
  function switchGroup(d) {
    if (S.groups.length < 2) return;
    S.groupIndex = (S.groupIndex + d + S.groups.length) % S.groups.length;
    filterChannels(); S.chIndex = 0;
    setLastGroup(currentGroup().id);
    showChannels();
  }
  // ---- 1.3.9: manual channel order with several channels at once («move» mode).
  // OK marks / unmarks the channel under the highlight, ▲▼ move the highlight, ◀ ▶ move the marked
  // channels (or, with none marked, the highlighted one) one place up / down, red = to the top,
  // green = to the bottom, yellow / Back = done. Remembered per playlist and category (Избранное: its
  // own order). Starting it switches the channel order to «Ручная».
  function startMoveCh() {
    if (S.channels.length < 2 || !S.channels[S.chIndex]) return;
    if (!S.favMode && chSortMode() !== 'manual') { if (!chOrderOf(currentGroup().id)) saveChOrder(currentGroup().id, S.channels.map(function (x) { return x.uid; })); Store.set('chSort', 'manual'); var fu = S.channels[S.chIndex].uid; filterChannels(); S.chIndex = indexInList(S.byUid[fu]); }
    S.moveCh = { marked: {} }; S.zone = 'list'; toast(tr('mvc_start')); showChannels();
  }
  var startMoveFav = startMoveCh;
  function moveMarked(ids, sel, op) {
    var a = ids.slice(), i, t;
    if (op === 'top' || op === 'bottom') {
      var on = a.filter(function (x) { return sel[x]; }), off = a.filter(function (x) { return !sel[x]; });
      return op === 'top' ? on.concat(off) : off.concat(on);
    }
    if (op < 0) { for (i = 1; i < a.length; i++) if (sel[a[i]] && !sel[a[i - 1]]) { t = a[i]; a[i] = a[i - 1]; a[i - 1] = t; } }
    else { for (i = a.length - 2; i >= 0; i--) if (sel[a[i]] && !sel[a[i + 1]]) { t = a[i]; a[i] = a[i + 1]; a[i + 1] = t; } }
    return a;
  }
  function applyChOrder(uids) {
    var gid = currentGroup().id;
    if (S.favMode) {
      var seen = {}; uids.forEach(function (u) { seen[u] = 1; });
      Store.set('favList', uids.concat(Store.favUids().filter(function (u) { return !seen[u]; })));
    } else saveChOrder(gid, uids);
    filterChannels();
  }
  function moveChKey(k) {
    var m = S.moveCh, c = S.channels[S.chIndex], n = S.channels.length;
    var cols = (!isHub() && vw() === 2) ? 5 : (!isHub() && vw() === 3) ? 7 : 1;
    if (k === 'up' || k === 'down') { var ni = S.chIndex + (k === 'up' ? -cols : cols); if (ni >= 0 && ni < n) { S.chIndex = ni; afterChMove(); } return; }
    if (k === 'chup' || k === 'chdown') { var rp = S.vg ? Math.max(1, Math.floor(S.vg.vpH / (S.vg.itemH + S.vg.gap))) : 10; S.chIndex = Math.max(0, Math.min(n - 1, S.chIndex + (k === 'chup' ? -rp : rp) * cols)); afterChMove(); return; }
    if (k === 'ok') { if (c) { if (m.marked[c.uid]) delete m.marked[c.uid]; else m.marked[c.uid] = 1; } showChannels(); return; }
    var op = k === 'left' ? -1 : k === 'right' ? 1 : k === 'red' ? 'top' : k === 'green' ? 'bottom' : null;
    if (op != null && c) {
      var sel = m.marked; if (!Object.keys(sel).length) { sel = {}; sel[c.uid] = 1; }
      var uids = S.channels.map(function (x) { return x.uid; });
      applyChOrder(moveMarked(uids, sel, op));
      S.chIndex = indexInList(c); showChannels(); return;
    }
    if (k === 'yellow' || k === 'back') { S.moveCh = null; showChannels(); toast(tr('fmv_done')); }
  }
  function moveHint() { return keyHint([['ok', 'kh_mark'], ['lr', 'kh_updown'], ['red', 'kh_top'], ['green', 'kh_bottom'], ['yellow', 'kh_done']]); }
  // ---- 1.3.9: Settings → Плейлист → «Категории: порядок и скрытие». Every category (Избранное and Все
  // too) can go anywhere; several can be marked and moved together; blue shows / hides a category.
  function openCatEdit() {
    if (!S.channelsAll.length) { toast(tr('ce_nopl')); return; }
    S.ce = { list: orderedGroups(true), i: 0, marked: {} };
    S.ce.was = S.ce.list.map(function (x) { return String(x.id); }).join('|');
    S.overlay = 'catedit'; renderCatEdit();
  }
  function renderCatEdit() {
    var old = document.querySelector('.dialog.catedit'); if (old) old.remove();
    var e = S.ce, dlg = UI.el('div', 'dialog chmenu catedit'), box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(tr('o_catedit'))));
    var N = 9, first = Math.max(0, Math.min(e.i - 4, e.list.length - N));
    e.list.forEach(function (gr, i) {
      if (i < first || i >= first + N) return;
      var d = UI.el('div', 'dlg-item' + (i === e.i ? ' focus' : '') + (e.marked[gr.id] ? ' marked' : '') + (gr.hidden ? ' off' : ''),
        '<b class="cmi">' + (e.marked[gr.id] ? '✓' : gr.hidden ? '⊘' : (i + 1)) + '</b><span>' + (gr.fav ? '★ ' : '') + UI.esc(gr.title) +
        (gr.hidden ? ' · ' + UI.esc(tr('ce_hidden')) : '') + '</span><small>' + gr.count + '</small>');
      d.dataset.i = i; box.appendChild(d);
    });
    box.appendChild(UI.el('div', 'hint cmhint', UI.esc(tr('ce_hint'))));
    dlg.appendChild(box); document.body.appendChild(dlg);
  }
  function catEditKey(k) {
    var e = S.ce, n = e.list.length, gr = e.list[e.i];
    if (k === 'up' || k === 'down') { e.i = Math.max(0, Math.min(n - 1, e.i + (k === 'up' ? -1 : 1))); renderCatEdit(); return; }
    if (k === 'chup' || k === 'chdown') { e.i = Math.max(0, Math.min(n - 1, e.i + (k === 'chup' ? -8 : 8))); renderCatEdit(); return; }
    if (k === 'ok') { if (e.marked[gr.id]) delete e.marked[gr.id]; else e.marked[gr.id] = 1; renderCatEdit(); return; }
    if (k === 'blue') {
      if (isSpecialGid(gr.id)) { toast(tr('ce_nohide')); return; }
      gr.hidden = !gr.hidden; renderCatEdit(); return;
    }
    var op = k === 'left' ? -1 : k === 'right' ? 1 : k === 'red' ? 'top' : k === 'green' ? 'bottom' : null;
    if (op != null) {
      var sel = e.marked; if (!Object.keys(sel).length) { sel = {}; sel[gr.id] = 1; }
      var byId = {}; e.list.forEach(function (x) { byId[x.id] = x; });
      var ids = moveMarked(e.list.map(function (x) { return x.id; }), sel, op);
      e.list = ids.map(function (id) { return byId[id]; });
      e.i = ids.indexOf(gr.id); renderCatEdit(); return;
    }
    if (k === 'yellow' || k === 'back') {
      var d = document.querySelector('.dialog.catedit'); if (d) d.remove(); S.overlay = null;
      // 1.5.1: hidden categories of other playlists stay hidden; the order becomes «Ручная» only when it was changed
      var h = Store.get('hiddenCats') || {}; e.list.forEach(function (x) { if (x.hidden) h[String(x.id)] = x.title; else delete h[String(x.id)]; });
      Store.set('hiddenCats', h);
      var ids2 = e.list.map(function (x) { return String(x.id); });
      if (ids2.join('|') !== e.was) saveCatOrder(ids2);
      if (!S.rawChans) S.rawChans = S.channelsAll.slice();
      reapplyHidden(); S.ce = null; toast(tr('mv_done')); renderSettingsOpts();
    }
  }
  // ---- 1.3.9: small pick list (sort orders, add a playlist, …): ▲▼ OK, Back closes
  function pickDlg(title, items, cur, onPick, hint) {
    S.pick = { title: title, items: items, i: Math.max(0, items.map(function (x) { return x[0]; }).indexOf(cur)), cur: cur, fn: onPick, prev: S.overlay, hint: hint };
    S.overlay = 'pick'; renderPick();
  }
  function renderPick() {
    var old = document.querySelector('.dialog.pickdlg'); if (old) old.remove();
    var p = S.pick, dlg = UI.el('div', 'dialog chmenu pickdlg'), box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(p.title)));
    var first = Math.max(0, Math.min(p.i - 4, p.items.length - 10));
    p.items.forEach(function (x, i) {
      if (i < first || i >= first + 10) return;
      var d = UI.el('div', 'dlg-item' + (i === p.i ? ' focus' : ''), '<b class="cmi">' + (x[0] === p.cur ? '✓' : (x[2] || '')) + '</b><span>' + UI.esc(x[1]) + '</span>');
      d.dataset.i = i; box.appendChild(d);
    });
    if (p.hint) box.appendChild(UI.el('div', 'hint cmhint', UI.esc(p.hint)));
    dlg.appendChild(box); document.body.appendChild(dlg);
  }
  function closePick() { var d = document.querySelector('.dialog.pickdlg'); if (d) d.remove(); S.overlay = S.pick ? S.pick.prev : null; S.pick = null; }
  function pickKey(k) {
    var p = S.pick, n = p.items.length;
    if (k === 'up' || k === 'down') { p.i = (p.i + (k === 'up' ? -1 : 1) + n) % n; renderPick(); }
    else if (k === 'ok') { var v = p.items[p.i][0], fn = p.fn; closePick(); if (fn) fn(v); }
    else if (k === 'back') closePick();
  }
  function openSortPick() {
    if (S.zone !== 'list') return;
    var items = CH_SORTS.map(function (m) { return [m, tr('chs_' + m)]; });
    pickDlg(tr('o_chsort'), items, S.favMode && chSortMode() === 'site' ? 'manual' : chSortMode(), function (v) {
      var fu = S.channels[S.chIndex] && S.channels[S.chIndex].uid;
      if (v === 'manual' && !S.favMode && !chOrderOf(currentGroup().id)) saveChOrder(currentGroup().id, S.channels.map(function (x) { return x.uid; }));   // starts from what is on screen
      Store.set('chSort', v); filterChannels();
      S.chIndex = fu && S.byUid[fu] ? indexInList(S.byUid[fu]) : 0;
      if (v === 'manual') startMoveCh(); else { showChannels(); toast(tr('chs_' + v)); }
    }, tr('chs_hint'));
  }
  function afterChMove() {
    if (S.vg) S.vg.setFocus(S.chIndex);
    afterSettle();
  }
  function activateChannelButton(i) {
    if (i === 0) cycleView();
    else if (i === 1) openGuide(S.channels[S.chIndex]);
    else if (i === 2) toggleFav(S.channels[S.chIndex]);
    else if (i === 3) openSearch();
    else backFromChannels();
  }
  function cycleView() { S.view = S.view % 4 + 1; Store.set('defView', S.view); showChannels(); toast(tr('v' + S.view)); }
  function toggleFav(c) {
    if (!c) return;
    var on = Store.toggleFav(c.uid); toast(on ? tr('added_fav') : tr('removed_fav'));
    if (S.groups[FAV_IDX] && S.groups[FAV_IDX].fav) S.groups[FAV_IDX].count = favCount();
    if (S.screen !== 'channels') return;
    if (S.favMode) { filterChannels(); S.chIndex = Math.max(0, Math.min(S.chIndex, S.channels.length - 1)); showChannels(); }
    else if (S.vg) S.vg.update(S.chIndex);
  }
  function backFromChannels() {
    if (S.fromPlayer) { closeChannelOverlay(); return; }
    S.fZone = 'grid'; showFolders();
  }

  // ============================================================== PLAYER
  // 1.3.3: «Заблокировать PIN-кодом» on a channel or a whole category (hold-OK menu)
  function isLocked(c) { return !!(c && (c.adult || (Store.get('locked') || {})[c.uid] || (Store.get('lockedCats') || {})[String(c.groupId)])); }
  function playChannel(c, at) {
    if (!c) return;
    // 1.2.3: «Запоминать PIN» — asked once until the app is closed
    if (isLocked(c) && Store.get('pin') && !(Store.get('pinRemember') && S.pinOk)) { promptPin(function () { S.pinOk = true; reallyPlay(c, at); }); return; }
    reallyPlay(c, at);
  }
  // at (ms): start this channel from the archive at that moment instead of live (1.1.9)
  // 1.2.3: «Запоминать позицию в архиве» — an archive programme started again (same channel, same
  // start) continues where it was left; the last 40 are kept
  function archSave() {
    if (!S.archKey || !S.archiveStart || !Store.get('resumePos')) return;
    var m = Store.get('archPos') || {}, pos = curPos();
    m[S.archKey] = { pos: pos, t: Date.now() };
    var keys = Object.keys(m); if (keys.length > 40) { keys.sort(function (a, b) { return m[a].t - m[b].t; }); for (var i = 0; i < keys.length - 40; i++) delete m[keys[i]]; }
    Store.set('archPos', m);
  }
  function archResume(c, at) {
    S.archKey = at ? c.uid + '@' + at : null;
    if (!at || !Store.get('resumePos')) return at;
    var r = (Store.get('archPos') || {})[S.archKey];
    if (r && r.pos > at + 30000 && r.pos < Date.now() - 60000) { toast(tr('resumed_at', UI.fmtHM(r.pos))); return r.pos; }
    return at;
  }
  function reallyPlay(c, at) {
    archSave();
    at = archResume(c, at);
    if (S.playChannel && S.playChannel.uid !== c.uid) S.prevChannel = S.playChannel;
    S.bgActive = false; document.body.classList.remove('bgplay');
    S.playChannel = c; S.playIndex = indexInList(c); S.playGid = currentGroup() ? currentGroup().id : null;
    rc.tries = 0;
    Store.set('lastChannelUid', c.uid); Store.pushHistory(c.uid); Store.countPlay(c.uid);
    S.screen = 'player'; S.overlay = null; S.osd = true; S.osdZone = S.keepZone || 'play'; S.keepZone = null;   // 1.3.9: the panel opens on «Пауза» (1.4.1: ◀ ▶ keep their focus)
    document.body.classList.add('playing');
    if (at && c.href) { S.seekPending = null; playAt(at); } else startVideo(c);
    renderPlayer();
    autoHideOsd();
    if (c.epgId) EPG.fetchMain(c.epgId, function () { if (S.screen === 'player') renderPlayerInfo(); });
  }
  function indexInList(c) { for (var i = 0; i < S.channels.length; i++) if (S.channels[i].uid === c.uid) return i; return 0; }
  function startVideo(c) {
    S.archiveStart = 0; S.pauseAt = 0; S.userPaused = false; S.seekPending = null;
    rcOverlay(null); slowReset();
    try {
      if (!c.href) { toast(tr('no_href')); return; }
      $video.pause();
      $video.src = c.href;
      $video.load();
      var p = $video.play(); if (p && p.catch) p.catch(function () {});
    } catch (e) {}
  }
  $video.addEventListener('loadedmetadata', function () { applyAudioPref(); });

  // ---- auto-reconnect (1.0.5): the stream dropped (error / ended live) or stalled for 12 s
  var rc = { tries: 0, timer: null, stall: null };
  function videoActive() { return !!(S.playChannel && $video.getAttribute('src')); }
  function scheduleReconnect(delay) {
    if (!Store.get('reconnect') || !videoActive()) return;
    clearTimeout(rc.timer);
    rc.timer = setTimeout(reconnect, delay);
  }
  function reconnect() {
    if (!Store.get('reconnect') || !videoActive()) return;
    if ($video.paused && S.pauseAt) return;            // the user paused it
    if (rc.tries >= RC_MAX) { rcOverlay('fail'); return; }
    rc.tries++;
    rcOverlay('try');
    var c = S.playChannel;
    if (S.archiveStart) { playAt(curPos()); return; }
    var t = isFinite($video.duration) && $video.duration > 0 ? $video.currentTime : 0;
    try {
      $video.pause(); $video.src = c.href; $video.load();
      if (t) { var once = function () { $video.removeEventListener('loadedmetadata', once); try { $video.currentTime = t; } catch (e) {} }; $video.addEventListener('loadedmetadata', once); }
      var p = $video.play(); if (p && p.catch) p.catch(function () {});
    } catch (e) {}
  }
  // 1.3.2: «Переподключаюсь…» over the video instead of a black screen / toast. mode: 'try' | 'fail' | null
  var RC_MAX = 6;
  function rcOverlay(mode) {
    var el = document.getElementById('reconn'); if (!el) return;
    rc.mode = mode || null;
    if (!mode) { el.classList.remove('show'); return; }
    var c = S.playChannel || {};
    el.className = 'reconn show' + (mode === 'fail' ? ' fail' : '');
    el.querySelector('.rc-ch').textContent = c.name || '';
    el.querySelector('.rc-t').textContent = tr(mode === 'fail' ? 'rc_fail_t' : 'rc_title');
    el.querySelector('.rc-s').textContent = mode === 'fail' ? tr('rc_fail_s') : tr('rc_sub', rc.tries, RC_MAX);
    // 1.3.2: «Нет сигнала» — the retries ran out: «Повторить» / «Следующий канал»
    var bt = el.querySelector('.rc-btns');
    if (mode === 'fail') {
      if (rc.btn == null) rc.btn = 1;
      bt.innerHTML = '<div class="rc-b' + (rc.btn === 0 ? ' focus' : '') + '" data-b="0">' + UI.ICON.restart + '<span>' + UI.esc(tr('rc_retry')) + '</span></div>' +
        '<div class="rc-b' + (rc.btn === 1 ? ' focus' : '') + '" data-b="1"><span>' + UI.esc(tr('rc_next')) + '</span>' + UI.ICON.play + '</div>';
    } else { bt.innerHTML = ''; rc.btn = null; }
  }
  function rcFailKey(k) {
    if (k === 'left' || k === 'right') { rc.btn = k === 'left' ? 0 : 1; rcOverlay('fail'); return true; }
    if (k === 'ok') { if (rc.btn === 0) rcRetry(); else { rcOverlay(null); zapBy(1); } return true; }
    return false;
  }
  function rcRetry() { rc.tries = 0; reconnect(); }
  $video.addEventListener('error', function () {
    if (!videoActive()) return;
    if (!Store.get('reconnect')) { rcOverlay('fail'); return; }
    rcOverlay(rc.tries >= RC_MAX ? 'fail' : 'try');
    scheduleReconnect(Math.min(30000, 2000 * Math.pow(2, rc.tries)));
  });
  $video.addEventListener('ended', function () { if (!isFile()) { if (Store.get('reconnect')) rcOverlay('try'); scheduleReconnect(1000); } });
  function stallWatch() { clearTimeout(rc.stall); if (videoActive() && !$video.paused) rc.stall = setTimeout(function () { reconnect(); }, 12000); }
  $video.addEventListener('waiting', stallWatch);
  $video.addEventListener('stalled', stallWatch);
  $video.addEventListener('playing', function () { clearTimeout(rc.stall); clearTimeout(rc.timer); rc.tries = 0; rcOverlay(null); if (!sw.since) sw.since = Date.now(); });
  $video.addEventListener('playing', function () { if (S.userPaused) { S.userPaused = false; if (S.screen === 'player' && S.osd) autoHideOsd(); } });
  $video.addEventListener('timeupdate', function () { if (rc.stall && $video.readyState >= 3) { clearTimeout(rc.stall); rc.stall = null; } if (rc.mode && $video.readyState >= 3 && !$video.paused) rcOverlay(null); });

  // ---- 1.3.2: stream quality badge (4K / FHD / HD / SD from the decoded picture size) ----------
  function qualityOf(w, h) {
    if (!w || !h) return '';
    if (h >= 2000 || w >= 3600) return '4K';
    if (h >= 1000 || w >= 1800) return 'FHD';
    if (h >= 700 || w >= 1200) return 'HD';
    return 'SD';
  }
  function qbadgeHtml() {
    if (Store.get('showQuality') === false || !videoActive()) return '';
    var q = qualityOf($video.videoWidth, $video.videoHeight);
    return q ? '<span class="qb q-' + q.toLowerCase() + '" title="' + $video.videoWidth + '×' + $video.videoHeight + '">' + q + '</span>' : '';
  }
  function updateQBadge() {
    var t = document.querySelector('#osdTitle .t-title'); if (!t) return;
    var old = t.querySelector('.qb'); if (old) old.remove();
    var h = qbadgeHtml(); if (h) t.insertAdjacentHTML('beforeend', h);
  }
  $video.addEventListener('loadedmetadata', updateQBadge);
  $video.addEventListener('resize', updateQBadge);

  // ---- 1.3.2: «Поток тормозит» — the picture stopped to buffer 2+ times within a minute, or the TV
  // drops many frames. Shown in the corner (panel or not), hides 10 s after the last hiccup.
  var sw = { stalls: [], since: 0, hideT: null, f: null };
  function slowReset() { sw.stalls = []; sw.since = 0; sw.f = null; hideSlowWarn(); }
  function hideSlowWarn() { clearTimeout(sw.hideT); var el = document.getElementById('streamWarn'); if (el) el.classList.remove('show'); }
  function showSlowWarn(why) {
    if (Store.get('slowWarn') === false || rc.mode) return;
    var el = document.getElementById('streamWarn'); if (!el) return;
    el.lastChild.textContent = tr('slow_stream') + (why ? ' · ' + why : '');
    el.classList.add('show');
    clearTimeout(sw.hideT); sw.hideT = setTimeout(hideSlowWarn, 10000);
  }
  $video.addEventListener('waiting', function () {
    // not the start of a channel, a seek or a reconnect
    if (!videoActive() || $video.paused || $video.seeking || rc.mode || !sw.since || Date.now() - sw.since < 5000) return;
    var n = Date.now();
    sw.stalls = sw.stalls.filter(function (t) { return n - t < 60000; }); sw.stalls.push(n);
    if (sw.stalls.length >= 2) showSlowWarn(tr('slow_buf', sw.stalls.length));
  });
  setInterval(function () {
    if (!videoActive() || $video.paused || rc.mode || !$video.getVideoPlaybackQuality) { sw.f = null; return; }
    var q = $video.getVideoPlaybackQuality(), cur = { t: q.totalVideoFrames || 0, d: q.droppedVideoFrames || 0 };
    if (sw.f && cur.t > sw.f.t) {
      var dt = cur.t - sw.f.t, dd = cur.d - sw.f.d;
      if (dt >= 50 && dd / dt > 0.15) showSlowWarn(tr('slow_drop', Math.round(dd / dt * 100)));
    }
    sw.f = cur;
  }, 5000);

  // 1.5.1: Settings → Плеер → «Язык звука по умолчанию»; streams name a language in 2 or 3 letters
  var AUDIO_LANG = { ru: ['Русский', 'rus'], en: ['English', 'eng'], uk: ['Українська', 'ukr'], nl: ['Nederlands', 'nld', 'dut'], de: ['Deutsch', 'deu', 'ger'],
    fr: ['Français', 'fra', 'fre'], es: ['Español', 'spa'], it: ['Italiano', 'ita'], pl: ['Polski', 'pol'], tr: ['Türkçe', 'tur'] };
  var AUDIO_LANGS = [''].concat(Object.keys(AUDIO_LANG));
  function audioLangName(v) { return AUDIO_LANG[v] ? AUDIO_LANG[v][0] : tr('al_stream'); }
  function isAudioLang(trackLang, v) {
    var l = String(trackLang || '').toLowerCase().split(/[-_]/)[0];
    return !!l && (l === v || (AUDIO_LANG[v] || []).indexOf(l, 1) > 0);
  }
  function applyAudioPref() {
    var tracks = $video.audioTracks; if (!tracks || !tracks.length) return;
    var c = S.playChannel; if (!c) return;
    var want = Store.get('audioMem') ? Store.getAudio(c.uid) : -1;
    if (want < 0 && Store.get('audioLang')) {
      for (var i = 0; i < tracks.length; i++) { if (isAudioLang(tracks[i].language, Store.get('audioLang'))) { want = i; break; } }
    }
    if (want >= 0 && want < tracks.length) { for (var j = 0; j < tracks.length; j++) tracks[j].enabled = (j === want); }
  }

  function renderPlayer() {
    document.body.classList.add('playing'); document.body.classList.remove('bgplay');
    clearApp();
    if (S.osd) { renderPlayerOsd(); }
    startClock(); playerClock();
  }
  function renderPlayerOsd() {
    var c = S.playChannel; if (!c) return;
    var top = UI.el('div', 'topbar osd-top');
    top.appendChild(UI.el('div', 'logo', c.pict ? '<img src="' + UI.esc(c.pict) + '">' : UI.esc(UI.logoText(c.name))));
    var tw = UI.el('div', 'titlewrap'); tw.id = 'osdTitle';
    top.appendChild(tw);
    var right = UI.el('div', 'rightcol');
    var btns = UI.el('div', 'btns');
    // the four buttons are the remote's colour keys in order — red, green, yellow, blue (BTN_KEY).
    // 1.5.1: red = programme and green = favourite on every screen; «Назад» left the row (the Back key does it)
    var isF = !!(S.playChannel && Store.isFav(S.playChannel.uid));
    [['guide', tr('guide')], ['fav', tr(isF ? 'h_infav' : 'h_tofav')], ['audio', tr('audio')], ['prev', tr('prevChannel')]].forEach(function (b, i) {
      btns.insertAdjacentHTML('beforeend', pillBtn(b[0], b[1], S.osdZone === 'topbtn' && S.osdBtn === i));
    });
    right.appendChild(btns); right.appendChild(UI.el('div', 'colorstrip'));
    var n = new Date(); right.appendChild(UI.el('div', 'clock', '<span class="date">' + UI.esc(UI.fmtDate(n)) + '</span>' + UI.fmtClock(n)));
    top.appendChild(right); $app.appendChild(top);
    renderPlayerInfo();
    // bottom bar
    var bottom = UI.el('div', 'player-bottom');
    var chBtn = UI.el('div', 'pb-btn pb-chan' + (S.osdZone === 'chan' ? ' focus' : ''), UI.ICON.menu + '<span>' + tr('channels') + '</span>');
    var paused = $video.paused;
    var playBtn = UI.el('div', 'pb-btn pb-play' + (S.osdZone === 'play' ? ' focus' : ''), (paused ? UI.ICON.play : UI.ICON.pause) + '<span>' + (paused ? tr('play') : tr('pause')) + '</span>');
    var seek = UI.el('div', 'pb-seek'); seek.id = 'pbSeek';
    if (S.osdZone === 'seek') { seek.classList.add('focus'); if (S.seekEdit) seek.classList.add('editing'); }
    seek.innerHTML = seekBarHtml();
    // 1.4.1: ◀ ▶ beside Пауза — previous / next channel of the list
    function zapBtn(z, ic) { return UI.el('div', 'pb-btn pb-zap ' + z + (S.osdZone === z ? ' focus' : ''), ic); }
    bottom.appendChild(chBtn); bottom.appendChild(zapBtn('zprev', ZAP_PREV)); bottom.appendChild(playBtn); bottom.appendChild(zapBtn('znext', ZAP_NEXT));
    // 1.3.0: «⏮ Сначала» — the programme on air from its start (archive), only for channels with archive
    if (canShift()) bottom.appendChild(UI.el('div', 'pb-btn pb-start' + (S.osdZone === 'start' ? ' focus' : ''), UI.ICON.restart + '<span>' + UI.esc(tr('from_start')) + '</span>'));
    bottom.appendChild(seek);
    if (behindLive()) bottom.appendChild(UI.el('div', 'pb-live' + (S.osdZone === 'live' ? ' focus' : ''), '<i class="dot"></i><span>' + UI.esc(tr('to_live')) + '</span>'));
    $app.appendChild(bottom);
  }
  var ZAP_PREV = '<svg viewBox="0 0 24 24"><path d="M15.4 4.6L8 12l7.4 7.4 1.6-1.6L11.2 12 17 6.2z"/></svg>';
  var ZAP_NEXT = '<svg viewBox="0 0 24 24"><path d="M8.6 4.6L16 12l-7.4 7.4L7 17.8 12.8 12 7 6.2z"/></svg>';
  function zapOsd(z) { S.keepZone = z; zapBy(z === 'zprev' ? -1 : 1); S.keepZone = null; autoHideOsd(); }   // a PIN dialog may come first: then nothing to keep
  function renderPlayerInfo() {
    var tw = document.getElementById('osdTitle'); if (!tw) return;
    var c = S.playChannel;
    tw.innerHTML = '';
    tw.appendChild(UI.el('div', 't-title', UI.esc(c.name) + qbadgeHtml()));
    EPG.resolve(c, function (r) {
      var cur = EPG.current(r.progs), nx = EPG.next(r.progs);
      var tw2 = document.getElementById('osdTitle'); if (!tw2) return;
      var nowLine = cur ? (UI.esc(cur.title) + (r.badge ? ' <span class="epg-badge">' + tr('epg_badge') + '</span>' : '')) : tr('noProgram');
      var nd = tw2.querySelector('.t-now'); if (nd) nd.remove();
      var xd = tw2.querySelector('.t-next'); if (xd) xd.remove();
      var el1 = UI.el('div', 't-now', nowLine); tw2.appendChild(el1);
      if (nx) tw2.appendChild(UI.el('div', 't-next', tr('next') + ': ' + UI.esc(nx.title)));
    });
  }
  // ---------------------------------------------------------------- rewind / timeshift (1.0.2)
  // Three kinds of stream: a file (finite duration -> currentTime), a live channel with archive
  // (rewind = reopen the stream at "utc=<time>", like the guide's archive playback), and a live
  // channel without archive (no rewind; pause only).
  function isFile() { var d = $video.duration; return isFinite(d) && d > 0 && !S.archiveStart; }
  function canShift() { var c = S.playChannel; return !!(c && c.haveArchive && c.href); }
  // the wall-clock time being watched (ms) for live/archive streams
  function curPos() {
    if (S.archiveStart) return S.archiveStart + ($video.currentTime || 0) * 1000;
    if (S.pauseAt) return S.pauseAt;
    return Date.now();
  }
  function archiveUrl(c, ms) {
    if (c.catchup && g.M3U) return g.M3U.archiveUrl(c, ms);   // 1.3.9: own M3U playlists (catchup=…)
    var sep = c.href.indexOf('?') >= 0 ? '&' : '?';
    return c.href + sep + 'utc=' + Math.floor(ms / 1000) + '&lutc=' + Math.floor(Date.now() / 1000);
  }
  // play the current channel from wall-clock time ms (or live if ms is within 15 s of now)
  function playAt(ms) {
    var c = S.playChannel; if (!c || !c.href) return;
    var live = ms >= Date.now() - 15000;
    S.archiveStart = live ? 0 : ms; S.pauseAt = 0; S.userPaused = false;
    try { $video.pause(); $video.src = live ? c.href : archiveUrl(c, ms); $video.load(); var p = $video.play(); if (p && p.catch) p.catch(function () {}); } catch (e) {}
  }
  function seekStep(n) { return n < 3 ? 15000 : n < 8 ? 60000 : n < 14 ? 300000 : 600000; }
  // ◀ ▶ / RW FF: collect presses, show the target on the bar, jump 0.9 s after the last press
  function seekBy(dir) {
    if (!isFile() && !canShift()) { toast(tr('seek_none')); return; }
    var sp = S.seekPending;
    if (!sp || sp.dir !== dir) sp = S.seekPending = { dir: dir, n: 0, target: isFile() ? $video.currentTime * 1000 : curPos() };
    sp.target += dir * seekStep(sp.n++);
    if (isFile()) sp.target = Math.max(0, Math.min(sp.target, ($video.duration - 1) * 1000));
    else {
      var oldest = Date.now() - 7 * 86400000;
      sp.target = Math.max(oldest, Math.min(sp.target, Date.now()));
    }
    S.seekEdit = true;
    if (!S.osd || S.osdZone !== 'seek') { S.osd = true; S.osdZone = 'seek'; renderPlayer(); } else updateSeekBar();
    autoHideOsd();
    clearTimeout(S.seekTimer);
    S.seekTimer = setTimeout(applySeek, 900);
  }
  function applySeek() {
    var sp = S.seekPending; S.seekPending = null; if (!sp) return;
    if (isFile()) { try { $video.currentTime = sp.target / 1000; } catch (e) {} }
    else playAt(sp.target);
    updateSeekBar();
  }
  // 1.3.0: «Сначала» — restart the programme being watched from its beginning (archive utc = its start)
  function startOver() {
    var c = S.playChannel; if (!c) return;
    if (!canShift()) { toast(tr('seek_none')); return; }
    var pos = curPos(), info = EPG.nowSync(c), prog = progAt(c, pos) || (info && info.now);
    if (!prog || !prog.start) { toast(tr('noProgram')); return; }
    if (prog.start < Date.now() - 7 * 86400000) { toast(tr('seek_none')); return; }
    S.seekPending = null; S.seekEdit = false;
    playAt(prog.start);
    toast(tr('from_start_t', prog.title || ''));
    if (S.screen === 'player' && S.osd && !S.overlay) renderPlayer();
  }
  // watching the archive or a paused/rewound live channel (1.0.6: «● В эфир» button)
  function behindLive() { return !isFile() && !!(S.archiveStart || S.pauseAt); }
  function goLive() {
    if (S.archiveStart || S.pauseAt) { S.seekPending = null; S.seekEdit = false; playAt(Date.now()); toast(tr('seek_live')); }
    if (S.osdZone === 'live') S.osdZone = 'seek';
    if (S.screen === 'player' && S.osd && !S.overlay) renderPlayer();
  }
  function fmtHMS(ms) { var d = new Date(ms); return UI.pad(d.getHours()) + ':' + UI.pad(d.getMinutes()) + ':' + UI.pad(d.getSeconds()); }
  function fmtLen(sec) { sec = Math.max(0, Math.floor(sec)); var h = Math.floor(sec / 3600), m = Math.floor(sec / 60) % 60, s2 = sec % 60; return (h ? h + ':' + UI.pad(m) : m) + ':' + UI.pad(s2); }
  function seekBarHtml() {
    var pct = 100, label = '', cls = '', arch = '';
    var sp = S.seekPending;
    if (isFile()) {
      var t = sp ? sp.target / 1000 : $video.currentTime, d = $video.duration;
      pct = d ? t / d * 100 : 0; label = fmtLen(t) + ' / ' + fmtLen(d);
    } else {
      var pos = sp ? sp.target : curPos();
      var c = S.playChannel, info = c ? EPG.nowSync(c) : null, prog = null;
      var r = c ? progAt(c, pos) : null; prog = r || (info && info.now);
      if (prog) pct = Math.max(0, Math.min(100, (pos - prog.start) / (prog.stop - prog.start) * 100));
      var behind = Date.now() - pos;
      var arch = '';
      if (behind < 20000 && !S.pauseAt) { label = tr('seek_livelabel'); cls = ' live'; }
      else { label = fmtHMS(pos) + '  −' + fmtLen(behind / 1000); arch = '<span class="arch">' + UI.esc(tr('archive_lbl')) + '</span>'; }
      if (!canShift()) label += ' · ' + tr('seek_nolabel');
    }
    if (sp) cls += ' pending';
    return '<div class="track' + cls + '"><i style="width:' + pct.toFixed(2) + '%"></i></div><span class="tm">' + (arch || '') + UI.esc(label) + '</span>';
  }
  function progAt(c, ms) {
    var list = null;
    EPG.resolve(c, function (r) { list = r.progs; });   // sync when cached
    if (!list) return null;
    for (var i = 0; i < list.length; i++) if (list[i].start <= ms && ms < list[i].stop) return list[i];
    return null;
  }
  function updateSeekBar() {
    var el = document.getElementById('pbSeek'); if (!el) return;
    el.innerHTML = seekBarHtml(); el.classList.toggle('focus', S.osdZone === 'seek');
    el.classList.toggle('editing', S.osdZone === 'seek' && !!S.seekEdit);    // 1.1.6: «● В эфир» appears / goes away as soon as the stream leaves / returns to live
    var bottom = el.parentNode, lv = bottom && bottom.querySelector('.pb-live'), need = behindLive();
    if (need && !lv && bottom) bottom.appendChild(UI.el('div', 'pb-live' + (S.osdZone === 'live' ? ' focus' : ''), '<i class="dot"></i><span>' + UI.esc(tr('to_live')) + '</span>'));
    else if (!need && lv) { lv.remove(); if (S.osdZone === 'live') { S.osdZone = 'seek'; el.classList.add('focus'); } }
  }
  // pointer (Magic Remote) click on the bar: jump to that point of the file / programme
  function seekToFrac(f) {
    f = Math.max(0, Math.min(1, f));
    if (isFile()) { try { $video.currentTime = f * $video.duration; } catch (e) {} updateSeekBar(); return; }
    if (!canShift()) { toast(tr('seek_none')); return; }
    var c = S.playChannel, pos = curPos(), info = EPG.nowSync(c), prog = progAt(c, pos) || (info && info.now);
    var t = prog ? prog.start + f * (prog.stop - prog.start) : Date.now() - (1 - f) * 3600000;
    playAt(Math.min(t, Date.now())); updateSeekBar();
  }

  var osdTimer = null;
  // 1.1.0: Settings → Плеер → «Скрывать панель плеера» (3/6/10/15 s or never, default 6)
  function autoHideOsd() {
    clearTimeout(osdTimer);
    var sec = Store.get('osdHide'); if (sec == null) sec = 5; if (!sec) return;
    osdTimer = setTimeout(function () {
      if (S.userPaused && $video.paused) return; // 1.3.8: the bar stays on screen while the programme is paused
      if (S.screen === 'player' && !S.overlay) { S.osd = false; S.seekEdit = false; renderPlayer(); }
    }, sec * 1000);
  }
  function showOsd() { S.osd = true; renderPlayer(); autoHideOsd(); }

  function zapBy(delta) {
    if (!S.channels.length) return;
    var i = (S.playIndex + delta + S.channels.length) % S.channels.length;
    S.playIndex = i; playChannel(S.channels[i]);
  }

  function playerKey(k) {
    if (S.overlay === 'minilist') return miniListKey(k);
    if (S.overlay === 'chanlist') return channelsKey(k); // overlay reuses channels list
    if (S.overlay === 'guide') return guideKey(k);
    if (S.overlay === 'audio') return audioKey(k);
    // no overlay
    if (rc.mode === 'fail' && rcFailKey(k)) return;
    if (k === 'chup') { zapBy(1); return; }
    if (k === 'chdown') { zapBy(-1); return; }
    if (k === 'd0') { if (S.prevChannel) playChannel(S.prevChannel); return; }
    if (k >= 'd1' && k <= 'd9') { handleDigitPlayer(k); return; }
    if (k === 'playpause') { togglePlay(); return; }
    if (k === 'play') { if ($video.paused) togglePlay(); return; }
    if (k === 'pause') { if (!$video.paused) togglePlay(); return; }
    if (k === 'rw') { seekBy(-1); return; }
    if (k === 'ff') { seekBy(1); return; }
    if (k === 'stop') { goLive(); return; }
    if (k === 'guide') { openGuide(S.playChannel); return; }
    // colour keys = the four panel buttons (1.5.1: programme, favourite, audio, previous channel; every theme)
    var ck = ['red', 'green', 'yellow', 'blue'].indexOf(k);
    if (ck >= 0) { osdTopAction(ck); return; }
    if (!S.osd) {
      // 1.0.9: OK opens the channel list over the video (Settings → Плеер → Кнопки пульта → «Кнопка OK в плеере»); Info = panel
      // 1.3.9: the panel always opens with «Пауза» highlighted (was «Каналы»); ◀ ▶ reach «Каналы» and the rest
      if (k === 'ok') { var oa = Store.get('okAction') || 'list'; if (oa === 'list') openChannelOverlay(); else if (oa === 'mini') openMiniList(); else { S.osdZone = 'play'; showOsd(); } return; }
      if (k === 'info') { S.osdZone = 'play'; showOsd(); return; }
      if (k === 'down') { openMiniList(); return; }
      if (k === 'up') {   // Settings → Плеер → Кнопки пульта → «Кнопка ▲ в плеере»
        var ua = Store.get('upAction') || 'mini';
        if (ua === 'mini') openMiniList();
        else if (ua === 'guide') openGuide(S.playChannel);
        else if (ua === 'prev') { if (S.prevChannel) playChannel(S.prevChannel); }
        else if (ua === 'osd') { S.osdZone = 'play'; showOsd(); }
        return;
      }
      if (k === 'back') { backToList(); return; }
      // 1.1.3: the first ◀ ▶ only brings up the panel with the seek bar ready; the next presses rewind
      if (k === 'left' || k === 'right') {
        S.osdZone = 'seek'; S.seekEdit = isFile() || canShift();
        showOsd(); return;
      }
      return;
    }
    // OSD visible
    autoHideOsd();
    // one row of focus stops, left/right walk it in both directions without dead ends:
    // «Каналы» → play/pause → seek bar → top buttons (prev channel, guide, audio, back) → «Каналы».
    // 1.0.4: the seek bar is a normal stop; OK on it starts rewinding (◀ ▶ move the time),
    // OK again or Back ends it. ◀ ▶ with the panel hidden and RW/FF still rewind directly.
    var RING = behindLive() ? ['chan', 'play', 'seek', 'live', 't0', 't1', 't2', 't3'] : ['chan', 'play', 'seek', 't0', 't1', 't2', 't3'];
    // «Современный»: one row of chips (Каналы, Пауза, Прошлый, Программа, Аудио, Назад[, В эфир]), the bar above
    if (isHub()) RING = behindLive() ? ['chan', 'play', 'live', 't0', 't1', 't2', 't3'] : ['chan', 'play', 't0', 't1', 't2', 't3'];
    RING.splice(RING.indexOf('play'), 1, 'zprev', 'play', 'znext');   // 1.4.1
    if (canShift()) RING.splice(RING.indexOf('znext') + 1, 0, 'start');   // 1.3.0: «Сначала» right after play/pause
    var cur = S.osdZone === 'topbtn' ? 't' + (S.osdBtn || 0) : S.osdZone;
    function go(id) { if (id.charAt(0) === 't') { S.osdZone = 'topbtn'; S.osdBtn = +id.charAt(1); } else S.osdZone = id; renderPlayer(); }
    if (cur === 'seek' && S.seekEdit) {
      if (k === 'left' || k === 'right') { seekBy(k === 'left' ? -1 : 1); return; }
      if (k === 'ok' || k === 'back') {
        if (S.seekPending) { clearTimeout(S.seekTimer); applySeek(); }
        S.seekEdit = false; updateSeekBar(); return;
      }
      if (k === 'up' || k === 'down') { S.seekEdit = false; go(isHub() ? (k === 'down' ? (S.lastRing || 'chan') : 'seek') : (k === 'up' ? 't0' : 'play')); return; }
      if (k === 'info') { S.seekEdit = false; S.osd = false; renderPlayer(); }
      return;
    }
    if (cur === 'seek' && k === 'ok') {
      if (!isFile() && !canShift()) { toast(tr('seek_none')); return; }
      S.seekEdit = true; updateSeekBar(); return;
    }
    var ri = RING.indexOf(cur); if (ri < 0) ri = 0;
    if (isHub() && (k === 'up' || k === 'down' || ((k === 'left' || k === 'right') && cur === 'seek'))) {
      if (cur === 'seek') { if (k === 'up') { if (Store.get('seekUpGuide') !== false) openGuide(S.playChannel); } else go(S.lastRing || 'chan'); }   // 1.0.9: ▲ above the bar = programme
      else if (k === 'up') { S.lastRing = cur; go('seek'); }
      else if (k === 'down') openMiniList();     // 1.3.7: ▼ on the buttons = the mini list of channels (▲ = the bar, then the guide)
      return;
    }
    if (k === 'right') { go(RING[(ri + 1) % RING.length]); }
    else if (k === 'left') { go(RING[(ri - 1 + RING.length) % RING.length]); }
    else if (k === 'up') { if (S.osdZone !== 'topbtn') go('t0'); }
    else if (k === 'down') { if (S.osdZone === 'topbtn') go('chan'); else if (cur !== 'live') go('seek'); }
    else if (k === 'ok') {
      if (S.osdZone === 'topbtn') osdTopAction(S.osdBtn);
      else if (cur === 'live') goLive();
      else if (cur === 'start') startOver();
      else if (cur === 'zprev' || cur === 'znext') zapOsd(cur);
      else if (cur === 'chan') { if (Store.get('chanBtn') === 'mini') openMiniList(); else openChannelOverlay(); } else togglePlay();
    }
    else if (k === 'info' || k === 'back') { S.osd = false; renderPlayer(); }
  }
  function osdTopAction(i) {
    if (i === 0) openGuide(S.playChannel);
    else if (i === 1) { toggleFav(S.playChannel); if (S.osd) { renderPlayer(); autoHideOsd(); } }
    else if (i === 2) nextAudio();
    else if (S.prevChannel) playChannel(S.prevChannel);
    else toast(tr('ck_noprev'));
  }
  function togglePlay() {
    try {
      if ($video.paused) {
        S.userPaused = false;
        // live channel paused for a while: continue from where it was paused (archive)
        if (S.pauseAt && canShift() && Date.now() - S.pauseAt > 15000) playAt(S.pauseAt);
        else { S.pauseAt = 0; $video.play(); }
      } else {
        if (!isFile() && !S.archiveStart) S.pauseAt = Date.now();
        S.userPaused = true;
        $video.pause();
      }
    } catch (e) {}
    showOsd();
  }
  // Back from the player: stop the channel, or keep it playing behind the menus (Settings → Плеер)
  function backToList() {
    if (Store.get('backAction') === 'bg' && S.playChannel) S.bgActive = true; else stopVideo();
    clearTimeout(osdTimer);
    S.fromPlayer = false; S.overlay = null; S.screen = 'channels'; S.zone = 'list'; S.chIndex = S.playIndex || S.chIndex; showChannels();
  }

  // mini list (▲▼): shows prev/cur/next 3 channels
  function openMiniList() {
    clearTimeout(osdTimer);
    S.overlay = 'minilist'; S.miniGroup = S.groupIndex; S.miniList = S.channels; S.miniIndex = S.playIndex;
    renderMini(); miniAutoHide();
  }
  // the mini list hides itself after N s without a key press (Settings → Плеер, 0 = never)
  var miniTimer = null;
  function miniAutoHide() {
    clearTimeout(miniTimer);
    var sec = Store.get('miniHide'); if (sec == null) sec = 5;
    if (!sec) return;
    miniTimer = setTimeout(function () {
      if (S.screen === 'player' && S.overlay === 'minilist') { S.overlay = null; S.osd = false; renderPlayer(); }
    }, sec * 1000);
  }
  // ◀ ▶ in the mini list: another category; the strip on top shows it with its neighbours.
  // 1.3.9: no wrapping — it stops at the first / last category (the order of Settings → Плейлист)
  function miniSwitch(d) {
    var n = S.groups.length; if (n < 2) return;
    var ng = S.miniGroup + d; if (ng < 0 || ng >= n) return;
    S.miniGroup = ng;
    S.miniList = channelsOfGroup(S.miniGroup);
    S.miniIndex = 0;
    for (var i = 0; i < S.miniList.length; i++) if (S.playChannel && S.miniList[i].uid === S.playChannel.uid) { S.miniIndex = i; break; }
    renderMini();
  }
  // ---- 1.2.9: colour keys in the programme guide and the mini list over the video. Each key's
  // action is chosen in Settings → Плеер; defaults (1.5.1): red programme ⇄ channel list, green
  // favourite, yellow search, blue previous channel. Also in the full channel list over the video. The keys are shown as a hint bar at the bottom.
  var CK_KEYS = { red: 'ckRed', green: 'ckGreen', yellow: 'ckYellow', blue: 'ckBlue' };
  var CK_ACTIONS = ['search', 'fav', 'prev', 'swap', 'audio', 'none'];
  function ckAct(color) { var v = Store.get(CK_KEYS[color]); return CK_ACTIONS.indexOf(v) >= 0 ? v : 'none'; }
  function ckLabel(act, ctx, c) {
    if (act === 'fav') return tr(c && Store.isFav(c.uid) ? 'ck_unfav' : 'ck_fav');
    if (act === 'swap') return tr(ctx === 'guide' ? 'ck_swap_list' : 'ck_swap_guide');
    return tr('cka_' + act);
  }
  function ckHint(ctx, c) {
    var h = '';
    ['red', 'green', 'yellow', 'blue'].forEach(function (k) {
      var a = ckAct(k); if (a === 'none') return;
      h += '<span class="kh ' + k + '">' + UI.esc(ckLabel(a, ctx, c)) + '</span>';
    });
    if (ctx === 'guide') h += '<span class="kh"><b>CH ±</b>' + UI.esc(tr('kh_chstep')) + '</span>';   // 1.5.2
    return UI.el('div', 'hint keys ckeys ck-' + ctx, h);
  }
  function ckRun(color, ctx, c) {
    var a = ckAct(color);
    if (ctx === 'list') {   // 1.5.1: the full channel list over the video (S.screen is 'channels' there)
      if (a === 'fav') { toggleFav(c); return; }
      if (a === 'swap') { openGuide(c); return; }
      if (a === 'prev' && !S.prevChannel) { toast(tr('ck_noprev')); return; }
      if (a === 'search' || a === 'prev') { clearTimeout(chanlistTimer); S.screen = 'player'; S.fromPlayer = false; }
    }
    if (a === 'search') {
      clearTimeout(miniTimer); clearTimeout(guideTimer);
      S.overlay = null; S.guidePrev = null; openSearch();
    } else if (a === 'fav') {
      if (!c) return; toggleFav(c);
      if (ctx === 'mini') renderMini(); else renderGuide();
    } else if (a === 'prev') {
      if (!S.prevChannel) { toast(tr('ck_noprev')); return; }
      clearTimeout(miniTimer); clearTimeout(guideTimer); S.overlay = null; playChannel(S.prevChannel);
    } else if (a === 'swap') {
      if (ctx === 'guide') { clearTimeout(guideTimer); S.overlay = null; S.guidePrev = null; openMiniList(); }
      else { clearTimeout(miniTimer); S.overlay = null; openGuide(c || S.playChannel); }
    } else if (a === 'audio') nextAudio();
  }
  function miniCount() { var n = parseInt(Store.get('miniCount'), 10); return n >= 3 && n <= 10 ? n : 4; }
  function renderMini() {
    clearApp();
    var mini = UI.el('div', 'mini');
    var n = S.groups.length;
    if (n > 1) {
      var atFirst = S.miniGroup <= 0, atLast = S.miniGroup >= n - 1;
      var h = '<span class="marr' + (atFirst ? ' off' : '') + '" data-d="-1">◀</span>';
      for (var d = -2; d <= 2; d++) {
        var gi = S.miniGroup + d, gr = S.groups[gi]; if (!gr) { h += '<span class="mc' + (Math.abs(d) === 2 ? ' far' : '') + '"></span>'; continue; }
        h += '<span class="mc' + (d === 0 ? ' cur' : Math.abs(d) === 2 ? ' far' : '') + '" data-d="' + d + '">' + (gr.fav ? '★ ' : '') + UI.esc(gr.title) + (d === 0 ? ' <small>' + gr.count + '</small>' : '') + '</span>';
      }
      h += '<span class="marr' + (atLast ? ' off' : '') + '" data-d="1">▶</span>';
      mini.appendChild(UI.el('div', 'mini-cats', h));
    }
    var list = S.miniList || [];
    if (!list.length) mini.appendChild(UI.el('div', 'row', '<span class="now">' + tr('noChannels') + '</span>'));
    // 1.0.9: Settings → Плеер → «Каналов в мини-списке» (3–10, default 4); one above the highlighted
    var cnt = miniCount();
    var first = Math.max(0, Math.min(S.miniIndex - 1, list.length - cnt));
    for (var idx = first; idx < first + cnt && idx < list.length; idx++) {
      var row = UI.el('div', 'row' + (idx === S.miniIndex ? ' focus' : ''), channelRowHtml(list[idx], idx));
      row.dataset.mi = idx;
      mini.appendChild(row);
    }
    mini.appendChild(ckHint('mini', list[S.miniIndex]));
    $app.appendChild(mini);
    miniPrefetch(list, first, cnt);
  }
  // 1.1.7: the mini list asks for the guide of its visible rows (before, rows of
  // channels not yet opened stayed «—»); a reply redraws the list once, if it is still open
  var miniRedraw = null, miniRetry = null;
  function miniPrefetch(list, first, cnt) {
    var keep = [];
    for (var i = first; i < first + cnt && i < list.length; i++) if (list[i].epgId) keep.push(list[i].epgId);
    EPG.trimQueue(keep);
    var cur = (list[S.miniIndex] || {}).epgId;
    keep.forEach(function (id) {
      if (EPG.hasMain(id)) return;
      EPG.fetchMain(id, function (progs) {
        // 1.4.0: a failed request is tried again a little later while the mini list is open
        if (!progs) { if (!miniRetry) miniRetry = setTimeout(function () { miniRetry = null; if (S.screen === 'player' && S.overlay === 'minilist') renderMini(); }, 11000); return; }
        if (S.screen !== 'player' || S.overlay !== 'minilist' || miniRedraw) return;
        miniRedraw = setTimeout(function () { miniRedraw = null; if (S.screen === 'player' && S.overlay === 'minilist') renderMini(); }, 150);
      }, id === cur, true);
    });
  }
  function miniPlay(i) {
    var list = S.miniList || []; if (!list[i]) return;
    if (S.miniGroup !== S.groupIndex) { S.groupIndex = S.miniGroup; filterChannels(); setLastGroup(currentGroup().id); }
    S.overlay = null; playChannel(list[i]);
  }
  function miniListKey(k) {
    miniAutoHide();
    if (CK_KEYS[k]) { ckRun(k, 'mini', (S.miniList || [])[S.miniIndex]); return; }
    var n = (S.miniList || []).length;
    if (k === 'up') { S.miniIndex = Math.max(0, S.miniIndex - 1); renderMini(); }
    else if (k === 'down') { S.miniIndex = Math.min(n - 1, S.miniIndex + 1); renderMini(); }
    else if (k === 'left' || k === 'right') { miniSwitch(k === 'left' ? -1 : 1); }
    else if (k === 'ok') { miniPlay(S.miniIndex); }
    else if (k === 'back') { clearTimeout(miniTimer); S.overlay = null; S.osd = false; renderPlayer(); }
  }
  // channel overlay (OK on «Каналы»): full channels list over the video
  function openChannelOverlay() {
    clearTimeout(osdTimer);
    S.overlay = 'chanlist'; S.screen = 'channels'; S.zone = 'list'; S.fromPlayer = true; S.btnIndex = 0;
    if (S.playChannel) { var i = indexInList(S.playChannel); if (S.channels[i] === S.playChannel || (S.channels[i] && S.channels[i].uid === S.playChannel.uid)) S.chIndex = i; }
    showChannels();
    chanlistAutoHide();
  }
  // 1.0.9: the channel list over the video hides itself after 15 s without a key press
  var chanlistTimer = null;
  function chanlistAutoHide() {
    clearTimeout(chanlistTimer);
    if (!chlHideSec()) return;
    chanlistTimer = setTimeout(function () {
      if (S.overlay === 'chanlist') { S.overlay = null; S.fromPlayer = false; S.screen = 'player'; S.osd = false; renderPlayer(); }
    }, chlHideSec() * 1000);
  }
  function chlHideSec() { var v = Store.get('chlHide'); return v == null ? 15 : v; }
  function closeChannelOverlay() { S.overlay = null; S.fromPlayer = false; S.screen = 'player'; S.osd = true; renderPlayer(); autoHideOsd(); }

  // ============================================================== GUIDE overlay
  // 1.3.2: the guide opened on a given programme (from the programme search); the search index may
  // reach further than «Дней вперёд», its entries fill the days the guide does not have
  function openGuideAt(c, at, fromSearch) {
    if (!c) return;
    S.guidePrev = null; S.guideFromSearch = !!fromSearch;
    S.overlay = 'guide'; S.guideChannel = c; S.guideIndex = -1; S.guideAt = at || 0;
    var day = 0;
    if (at) { var a = new Date(at), t = new Date(); day = Math.round((new Date(a.getFullYear(), a.getMonth(), a.getDate()) - new Date(t.getFullYear(), t.getMonth(), t.getDate())) / 86400000); }
    S.guideDay = day; S.guideFwd = Math.max(EPG.fwdDays(), day);
    var extra = (S.pRes || []).filter(function (p) { return p.c.uid === c.uid; });
    EPG.resolve(c, function (r) {
      if (S.overlay !== 'guide' || S.guideChannel !== c) return;
      var progs = (r.progs || []).slice(), last = progs.length ? progs[progs.length - 1].stop : 0;
      extra.forEach(function (p) { if (p.start >= last) progs.push({ start: p.start, stop: p.stop, title: p.title, desc: '' }); });
      S.guideLoading = false; S.guideProgs = progs; S.guideBadge = r.badge; renderGuide();
    });
  }
  function openGuide(c) {
    if (!c) return;
    S.guideFromSearch = false; S.guideFwd = 0; S.guideAt = 0;
    S.guidePrev = (S.overlay === 'chanlist') ? 'chanlist' : null;
    clearTimeout(osdTimer);
    S.overlay = 'guide'; S.guideChannel = c; S.guideDay = 0; S.guideIndex = -1;
    guideLoad(c);
    guideAutoHide();
  }
  function guideLoad(c) {
    EPG.resolve(c, function (r) {
      if (S.overlay !== 'guide' || S.guideChannel !== c) return;   // closed, or CH± went on to another channel
      if (S.guideLoading) S.guideIndex = -1;                       // stand on the current programme, not on «Загрузка…»
      S.guideLoading = false; S.guideProgs = r.progs; S.guideBadge = r.badge; renderGuide();
    });
  }
  // 1.5.2: CH+ / CH− in the guide: the next / previous channel's guide, same day, same direction as in the player.
  // Goes through the open category; a channel that is not in it (Главная, search) through «Все»
  var guideStepT = null;
  function guideStep(d) {
    var at = function (l) { for (var i = 0; i < l.length; i++) if (l[i].uid === S.guideChannel.uid) return i; return -1; };
    var list = S.channels, i = at(list);
    if (i < 0) { list = S.channelsAll; i = at(list); }
    if (i < 0 || list.length < 2) return;
    var c = S.guideChannel = list[(i + d + list.length) % list.length];
    S.guideIndex = -1; S.guideAt = 0; S.guideProgs = []; S.guideBadge = false; S.guideLoading = true;
    renderGuide();                                                // the name at once, the programmes when the keys rest
    clearTimeout(guideStepT); guideStepT = setTimeout(function () { if (S.overlay === 'guide' && S.guideChannel === c) guideLoad(c); }, 200);
  }
  // 1.2.8: over the video the programme guide hides itself after N s without a key press
  // (Settings → Плеер → «Скрывать программу передач», 0 = never)
  var guideTimer = null;
  function guideAutoHide() {
    clearTimeout(guideTimer);
    if (S.screen !== 'player') return;
    var sec = Store.get('guideHide'); if (sec == null) sec = 10;
    if (!sec) return;
    guideTimer = setTimeout(function () {
      if (S.screen === 'player' && S.overlay === 'guide') { S.overlay = null; S.guidePrev = null; S.osd = false; renderPlayer(); }
    }, sec * 1000);
  }
  function renderGuide() {
    if (S.screen !== 'player') { clearApp(); startClock(); } else { clearApp(); }
    var c = S.guideChannel;
    var top = UI.el('div', S.screen === 'player' ? 'topbar osd-top gtop' : 'topbar gtop');
    top.appendChild(UI.el('div', 'logo', c.pict ? '<img src="' + UI.esc(c.pict) + '">' : UI.esc(UI.logoText(c.name))));
    var tw = UI.el('div', 'titlewrap');
    tw.appendChild(UI.el('div', 't-title', UI.esc(c.name) + (S.guideBadge ? ' <span class="epg-badge">' + tr('epg_badge') + '</span>' : '')));
    top.appendChild(tw);
    var right = UI.el('div', 'rightcol');
    right.appendChild(UI.el('div', 'btns', pillBtn('back', tr('back'), true)));
    right.appendChild(UI.el('div', 'colorstrip'));
    top.appendChild(right); $app.appendChild(top);

    var guide = UI.el('div', 'guide');
    var body = UI.el('div', 'gbody'); body.id = 'scroller';
    // filter progs to selected day
    var day = new Date(); day.setHours(0, 0, 0, 0); day.setDate(day.getDate() + S.guideDay);
    var dayStart = day.getTime(), dayEnd = dayStart + 86400000;
    var list = S.guideProgs.filter(function (p) { return p.stop > dayStart && p.start < dayEnd; });
    if (!list.length) body.appendChild(UI.el('div', 'gi', '<div class="gmain"><div class="tt">' + tr(S.guideLoading ? 'loading' : 'noProgram') + '</div></div>'));
    var cur = EPG.current(S.guideProgs);
    if (S.guideIndex < 0) {
      S.guideIndex = 0;
      for (var ci = 0; ci < list.length; ci++) if (S.guideAt ? list[ci].start === S.guideAt : (cur && list[ci].start === cur.start)) { S.guideIndex = ci; break; }
      S.guideAt = 0;
    }
    list.forEach(function (p, i) {
      var isCur = cur && p.start === cur.start;
      var mark = isCur ? 'L' : (p.stop < EPG.effNow() && c.haveArchive ? 'R' : '');
      var gi = UI.el('div', 'gi' + (i === S.guideIndex ? ' focus' : '') + (isCur && i !== S.guideIndex ? ' cur' : ''),
        '<div class="gt"><div class="hm">' + UI.fmtHM(p.start) + '</div><div class="du">' + UI.fmtDur(p.stop - p.start) + (mark ? ' ' + mark : '') + '</div></div>' +
        '<div class="gmain"><div class="tt">' + UI.esc(p.title) + '</div><div class="ds">' + UI.esc(p.desc || '') + '</div></div>');
      if (isCur) gi.dataset.cur = '1';
      gi.dataset.start = p.start; gi.dataset.archive = (p.stop < EPG.effNow() && c.haveArchive) ? '1' : '';
      body.appendChild(gi);
    });
    guide.appendChild(body);
    // date tabs
    // 1.1.8: the days follow Settings → «Дней назад» / «Дней вперёд» (were fixed at −1…+2);
    // at most 5 tabs are shown, the strip slides with the selected day
    var dt = UI.el('div', 'datetabs'), gr = guideRange();
    var w0 = Math.max(gr[0], Math.min(S.guideDay - 2, gr[1] - 4)), w1 = Math.min(gr[1], w0 + 4);
    for (var d = w0; d <= w1; d++) {
      var dd = new Date(); dd.setDate(dd.getDate() + d);
      // 1.1.9: today is always marked («Сегодня» + outline), so it is easy to find the way back
      var tab = UI.el('div', 'dtab' + (d === S.guideDay ? ' focus' : '') + (d === 0 ? ' today' : '') + (d === w0 && d > gr[0] ? ' more-l' : '') + (d === w1 && d < gr[1] ? ' more-r' : ''), UI.esc(d === 0 ? tr('today') : UI.fmtDayTab(dd)));
      tab.dataset.d = d; dt.appendChild(tab);
    }
    guide.appendChild(dt);
    $app.appendChild(guide);
    if (S.screen === 'player') $app.appendChild(ckHint('guide', S.guideChannel));
    else $app.appendChild(UI.el('div', 'hint', UI.esc(tr('hint_guide'))));
    scrollFocusGuide();
  }
  function guideRange() { return [-EPG.backDays(), Math.max(EPG.fwdDays(), S.guideFwd || 0)]; }
  function guideKey(k) {
    guideAutoHide();
    if (S.screen === 'player' && CK_KEYS[k]) { ckRun(k, 'guide', S.guideChannel); return; }
    if (k === 'chup' || k === 'chdown') { guideStep(k === 'chup' ? 1 : -1); return; }
    var body = document.getElementById('scroller'); var items = body ? body.querySelectorAll('.gi') : [];
    if (k === 'up' || k === 'down') {
      var ni = k === 'up' ? Math.max(0, S.guideIndex - 1) : Math.min(items.length - 1, S.guideIndex + 1);
      if (ni === S.guideIndex || !items[ni]) return;
      items[S.guideIndex].classList.remove('focus');
      if (items[S.guideIndex].dataset.cur) items[S.guideIndex].classList.add('cur');
      S.guideIndex = ni; items[ni].classList.remove('cur'); items[ni].classList.add('focus');
      scrollFocusGuide();
    }
    else if (k === 'left') { if (S.guideDay > guideRange()[0]) { S.guideDay--; S.guideIndex = 0; renderGuide(); } }
    else if (k === 'right') { if (S.guideDay < guideRange()[1]) { S.guideDay++; S.guideIndex = 0; renderGuide(); } }
    else if (k === 'ok') { playArchiveMaybe(items[S.guideIndex]); }
    else if (k === 'back' || k === 'red') { closeGuide(); }
  }
  function playArchiveMaybe(gi) {
    if (!gi) { closeGuide(); return; }
    var c = S.guideChannel;
    if (gi.dataset.archive === '1' && c.haveArchive && c.href) {
      var start = parseInt(gi.dataset.start, 10);
      // 1.5.2: another channel than the one on screen starts like from a list (PIN, previous channel, CH± order)
      if (S.screen !== 'player' || !S.playChannel || S.playChannel.uid !== c.uid) {
        closeGuide();
        if (!S.channels.some(function (x) { return x.uid === c.uid; })) { S.groupIndex = ALL_IDX; filterChannels(); }
        S.chIndex = indexInList(c); S.fromPlayer = false; playChannel(c, start); return;
      }
      S.overlay = null; document.body.classList.add('playing');
      archSave();
      S.playChannel = c; S.osd = true;
      playAt(archResume(c, start));
      renderPlayer(); autoHideOsd();
    } else { closeGuide(); }
  }
  function closeGuide() {
    clearTimeout(guideTimer);
    S.overlay = S.guidePrev || null; S.guidePrev = null;
    if (S.guideFromSearch) { S.guideFromSearch = false; S.guideFwd = 0; openSearch(true); return; }
    if (S.screen === 'player') { S.osd = true; renderPlayer(); autoHideOsd(); }
    else if (S.screen === 'home') showHome();
    else {
      // 1.5.2: the list stands on the channel CH± ended on
      if (S.guideChannel) for (var i = 0; i < S.channels.length; i++) if (S.channels[i].uid === S.guideChannel.uid) S.chIndex = i;
      showChannels();
    }
  }

  // ============================================================== AUDIO dialog
  // 1.1.6: «Аудио» switches straight to the next track (1 → 2 → 3 → 1) and says which one
  function nextAudio() {
    var tracks = $video.audioTracks;
    if (!tracks || tracks.length < 2) { toast(tr('audio_one')); return; }
    var cur = 0; for (var i = 0; i < tracks.length; i++) if (tracks[i].enabled) cur = i;
    var nx = (cur + 1) % tracks.length; selectAudio(nx);
    var t = tracks[nx], name = t.label || t.language || '';
    toast(tr('audio') + ' ' + (nx + 1) + '/' + tracks.length + (name ? ': ' + name : '') + (t.label && t.language ? ' (' + t.language + ')' : ''));
    if (S.osd) autoHideOsd();
  }
  function showAudioDialog() {
    var tracks = $video.audioTracks;
    S.overlay = 'audio'; S.audioIndex = 0; S.audioTracks = [];
    if (tracks && tracks.length) { for (var i = 0; i < tracks.length; i++) S.audioTracks.push({ label: tracks[i].label || tracks[i].language || ('Track ' + (i + 1)), lang: tracks[i].language, enabled: tracks[i].enabled }); }
    for (var j = 0; j < S.audioTracks.length; j++) if (S.audioTracks[j].enabled) S.audioIndex = j;
    renderAudioDialog();
  }
  function renderAudioDialog() {
    var old = document.querySelector('.dialog'); if (old) old.remove();
    var dlg = UI.el('div', 'dialog'); var box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(tr('audio'))));
    if (!S.audioTracks.length) box.appendChild(UI.el('div', 'dlg-item', '—'));
    S.audioTracks.forEach(function (t, i) {
      box.appendChild(UI.el('div', 'dlg-item' + (i === S.audioIndex ? ' focus' : ''), UI.ICON.audio + '<span>' + UI.esc(t.label) + (t.lang ? ' <small>' + UI.esc(t.lang) + '</small>' : '') + '</span>'));
    });
    dlg.appendChild(box); $app.appendChild(dlg);
  }
  function audioKey(k) {
    var n = S.audioTracks.length; if (!n) { if (k === 'back' || k === 'ok') closeAudio(); return; }
    if (k === 'up') { S.audioIndex = (S.audioIndex - 1 + n) % n; renderAudioDialog(); }
    else if (k === 'down') { S.audioIndex = (S.audioIndex + 1) % n; renderAudioDialog(); }
    else if (k === 'ok') { selectAudio(S.audioIndex); closeAudio(); }
    else if (k === 'back') { closeAudio(); }
  }
  function selectAudio(idx) {
    var tracks = $video.audioTracks; if (!tracks) return;
    for (var i = 0; i < tracks.length; i++) tracks[i].enabled = (i === idx);
    if (Store.get('audioMem') && S.playChannel) Store.setAudio(S.playChannel.uid, idx);
  }
  function closeAudio() { S.overlay = null; var d = document.querySelector('.dialog'); if (d) d.remove(); }

  // ============================================================== digits
  function digitTarget(num) {
    var t = channelByNumber(num); if (!t) { toast(tr('no_number', num)); return null; }
    if (t.gi >= 0 && t.gi !== S.groupIndex) { S.groupIndex = t.gi; filterChannels(); }
    return t.c;
  }
  function handleDigit(k) {
    digitBuffer(k, function (num) {
      var g0 = S.groupIndex, c = digitTarget(num); if (!c) return;
      S.chIndex = indexInList(c);
      if (S.groupIndex !== g0) showChannels(); else afterChMove();
    });
  }
  function handleDigitPlayer(k) { digitBuffer(k, function (num) { var c = digitTarget(num); if (c) playChannel(c); }); }
  function digitBuffer(k, done) {
    if (S.digits.length >= 4) S.digits = '';
    S.digits += k.slice(1); clearTimeout(S.digitsTimer); digitPreview();
    S.digitsTimer = setTimeout(function () { var n = parseInt(S.digits, 10); S.digits = ''; digitPreview(); if (!isNaN(n)) done(n); }, 1500);
  }
  // 1.3.0: while digits are typed, show the number, logo and name of the channel that will start
  function digitPreview() {
    var el = document.getElementById('digitPv');
    if (!S.digits) { if (el) el.remove(); return; }
    if (!el) { el = UI.el('div', 'digitpv'); el.id = 'digitPv'; document.body.appendChild(el); }
    var n = parseInt(S.digits, 10), t = isNaN(n) ? null : channelByNumber(n), c = t && t.c;
    var info = c ? EPG.nowSync(c) : null;
    el.className = 'digitpv' + (c ? '' : ' none');
    el.innerHTML = '<span class="dn">' + UI.esc(S.digits) + '<b class="cur"></b></span>' +
      (c ? UI.logoHtml(c) + '<span class="dt"><span class="nm">' + UI.esc(c.name) + '</span>' +
        (info && info.now ? '<span class="pr">' + UI.esc(info.now.title) + '</span>' : '') + '</span>'
        : '<span class="dt"><span class="nm">' + UI.esc(tr('dg_none')) + '</span></span>');
  }

  // ============================================================== SEARCH (1.0.5)
  // channel search by name with an on-screen keyboard; results come from the whole playlist
  var KB = {
    ru: ['АБВГДЕЁЖЗИЙ', 'КЛМНОПРСТУФ', 'ХЦЧШЩЪЫЬЭЮЯ'],
    en: ['ABCDEFGHIJK', 'LMNOPQRSTUV', 'WXYZ.-+&!?\''],
    num: ['1234567890', '()/:,_@#%*=']
  };
  var KB_FN = ['lang', 'space', 'del', 'clear'];
  function kbRows() {
    var rows = KB[S.kbLang].map(function (r) { return r.split(''); });
    if (S.kbLang !== 'num') rows.push('1234567890'.split(''));
    rows.push(KB_FN);
    return rows;
  }
  function openSearch(keep) {
    if (!S.channelsAll.length) { toast(tr('e_noplaylist')); return; }
    if (!keep) { S.searchFrom = S.screen; }
    S.screen = 'search'; S.overlay = null;
    S.kbLang = S.kbLang || (g.I18N.lang && g.I18N.lang() === 'ru' ? 'ru' : (Store.get('lang') === 'ru' ? 'ru' : 'en'));
    S.q = S.q || '';
    if (!keep) { S.kbR = 0; S.kbC = 0; S.sZone = 'kb'; S.sIndex = 0; }
    searchIndexWeek();
    menuBody(); clearApp(); startClock();
    addRail('search');
    $app.appendChild(topbar({ screenTitle: tr('search'), buttons: [{ icon: 'back', label: tr('back'), focus: false }], chip: true }));
    var wrap = UI.el('div', 'search');
    var left = UI.el('div', 'srch-left');
    left.appendChild(UI.el('div', 'srch-q', '')); left.lastChild.id = 'srchQ';
    var kb = UI.el('div', 'kb'); kb.id = 'kb'; left.appendChild(kb);
    left.appendChild(UI.el('div', 'srch-hint', UI.esc(tr('search_hint'))));
    wrap.appendChild(left);
    var right = UI.el('div', 'srch-res'); right.id = 'srchRes';
    wrap.appendChild(right);
    $app.appendChild(wrap);
    renderKb(); runSearch();
    if (keep && S.sZone === 'res' && S.sg) { S.sg.setFocusClass('focus'); S.sg.setFocus(S.sIndex); }
  }
  // ---- 1.3.2: search through the programme guide («Реал» → every match with Real for the week)
  function searchIndexWeek() {
    var kinds = groupKinds(), fav = {}, ids = [], seen = {};
    Store.favUids().forEach(function (u) { fav[u] = 1; });
    var add = function (c) { if (c.epgId && !isLocked(c) && !seen[c.epgId]) { seen[c.epgId] = 1; ids.push(c.epgId); } };
    S.channelsAll.forEach(function (c) { if (fav[c.uid]) add(c); });
    S.channelsAll.forEach(function (c) { if (kinds[c.groupId]) add(c); });
    (Store.get('history') || []).forEach(function (u) { if (S.byUid[u]) add(S.byUid[u]); });
    EPG.indexWeek(ids.slice(0, 200), function () { if (S.screen === 'search' && S.q.trim().length >= 3) { clearTimeout(S.progT); S.progT = setTimeout(progSearch, 1500); } });
  }
  function byEpgId() {
    if (S._byEpg && S._byEpgFor === S.channelsAll) return S._byEpg;
    var m = {}; S.channelsAll.forEach(function (c) { if (c.epgId) (m[c.epgId] = m[c.epgId] || []).push(c); });
    S._byEpg = m; S._byEpgFor = S.channelsAll; return m;
  }
  function progSearch() {
    var q = EPG.norm(S.q.trim()), seq = S.progSeq = (S.progSeq || 0) + 1;
    var words = q.split(/\s+/).filter(function (w) { return w.length >= 2; });
    if (q.length < 3 || !words.length) { S.pRes = []; S.pBusy = false; mergeSearch(); return; }
    S.pBusy = true;
    EPG.searchProgs(words, function (r) {
      if (seq !== S.progSeq || S.screen !== 'search') return;
      var map = byEpgId(), out = [], seen = {};
      var push = function (c, h) {
        if (!c || isLocked(c)) return;
        var k = c.uid + '@' + h.start; if (seen[k]) return; seen[k] = 1;
        out.push({ pr: 1, c: c, start: h.start, stop: h.stop, title: h.title });
      };
      r.main.forEach(function (h) { (map[h.epgId] || []).forEach(function (c) { push(c, h); }); });
      r.ext.forEach(function (h) { push(S.byUid[h.uid], h); });
      out.sort(function (a, b) { return a.start - b.start || a.c.name.localeCompare(b.c.name); });
      S.pRes = out.slice(0, 150); S.pBusy = EPG.indexPending() > 0;
      mergeSearch();
    });
  }
  function mergeSearch() {
    var ch = S.cRes || [], pr = S.pRes || [], res = ch.slice(), cur = S.sRes && S.sRes[S.sIndex];
    if (pr.length || (S.pBusy && S.q.trim().length >= 3)) {
      res.push({ sep: 1, t: pr.length ? tr('ps_found', pr.length) : tr('ps_wait') });
      res = res.concat(pr);
    }
    S.sRes = res;
    // keep the highlight on the same entry when results arrive
    var ni = cur ? res.indexOf(cur) : -1; S.sIndex = ni >= 0 ? ni : Math.min(S.sIndex, Math.max(0, res.length - 1));
    if (res[S.sIndex] && res[S.sIndex].sep) S.sIndex = searchStep(S.sIndex, 1);
    renderSearchRes();
  }
  function searchStep(i, d) {
    var j = i + d;
    while (j >= 0 && j < S.sRes.length && S.sRes[j].sep) j += d;
    return (j >= 0 && j < S.sRes.length) ? j : i;
  }
  function kbLabel(k) {
    if (k === 'lang') return S.kbLang === 'ru' ? 'ENG' : S.kbLang === 'en' ? '123' : 'РУС';
    if (k === 'space') return tr('kb_space');
    if (k === 'del') return '⌫';
    if (k === 'clear') return tr('kb_clear');
    return UI.esc(k);
  }
  function renderKb() {
    var kb = document.getElementById('kb'); if (!kb) return;
    var rows = kbRows(), h = '';
    if (S.kbR >= rows.length) S.kbR = rows.length - 1;
    if (S.kbC >= rows[S.kbR].length) S.kbC = rows[S.kbR].length - 1;
    rows.forEach(function (r, ri) {
      h += '<div class="kbrow' + (ri === rows.length - 1 ? ' fn' : '') + '">';
      r.forEach(function (key, ci) {
        h += '<span class="key' + (S.sZone === 'kb' && ri === S.kbR && ci === S.kbC ? ' focus' : '') + '" data-r="' + ri + '" data-c="' + ci + '">' + kbLabel(key) + '</span>';
      });
      h += '</div>';
    });
    kb.innerHTML = h;
    var q = document.getElementById('srchQ');
    if (q) q.innerHTML = UI.ICON.search + '<span>' + (S.q ? UI.esc(S.q) : '<i>' + UI.esc(tr('search_ph')) + '</i>') + '</span><b class="caret"></b>';
  }
  function runSearch() {
    var q = S.q.trim().toLowerCase().replace(/ё/g, 'е');
    var res = [];
    if (q) {
      var starts = [], inside = [];
      S.channelsAll.forEach(function (c) {
        var n = c.name.toLowerCase().replace(/ё/g, 'е'), p = n.indexOf(q);
        if (p === 0) starts.push(c); else if (p > 0) inside.push(c);
      });
      res = starts.concat(inside);
      // 1.3.0: sound-alike match across alphabets («дискавери» → Discovery, «нэшнл джиографик» → National Geographic)
      // Latin letters written in Russian: «ти эл си» → TLC, «би би си» → BBC
      var lw = q.split(' '), lt = lw.every(function (w) { return LETTERS[w]; }) ? lw.map(function (w) { return LETTERS[w]; }).join('') : '';
      if (lt.length >= 2) S.channelsAll.forEach(function (c) { if (res.indexOf(c) < 0 && (' ' + c.name.toLowerCase()).indexOf(' ' + lt) >= 0) res.push(c); });
      var qp = phonWords(q);
      if (qp.length) S.channelsAll.forEach(function (c) { if (res.indexOf(c) < 0 && phonMatch(qp, chPhon(c))) res.push(c); });
      // 1.2.9: digits also find the channel with that number
      if (/^\d+$/.test(q)) {
        var byNum = S.channelsAll.filter(function (c) { return String(S.gnum[c.uid] || '') === q; });
        res = byNum.concat(res.filter(function (c) { return byNum.indexOf(c) < 0; }));
      }
      res = res.slice(0, 200);
    }
    S.cRes = res; if (!q || q.length < 3) S.pRes = [];
    mergeSearch();
    clearTimeout(S.progT); S.progT = setTimeout(progSearch, 450);
  }
  function renderSearchRes() {
    var box = document.getElementById('srchRes'); if (!box) return;
    box.innerHTML = '';
    var head = S.q.trim() ? ((S.cRes || []).length ? tr('search_found', S.cRes.length) : tr('search_noch')) : tr('search_type');
    box.appendChild(UI.el('div', 'sec-title', UI.esc(head)));
    var list = UI.el('div', 'chlist'); box.appendChild(list);
    S.sg = null;
    if (!S.sRes.length) return;
    S.sg = new UI.VGrid(list, {
      n: S.sRes.length, cols: 1, itemH: Math.round((isHub() ? 84 : 72) * elemK()), focus: S.sIndex, focusCls: S.sZone === 'res' ? 'focus' : '',
      cls: function (i) { var it = S.sRes[i]; return it.sep ? 'row psep' : 'row' + (it.pr ? ' prow' : '') + (i % 2 ? ' alt' : ''); },
      html: function (i) {
        var it = S.sRes[i];
        if (it.sep) return '<span class="name">' + UI.esc(it.t) + '</span>';
        if (it.pr) return progRowHtml(it);
        var c = it, gr = groupTitleMap()[c.groupId] || '';
        var info = EPG.nowSync(c);
        return '<span class="num">' + (S.gnum[c.uid] || '') + '</span>' + UI.logoHtml(c) + '<span class="name">' + UI.esc(c.name) + '</span>' +
          '<span class="now">' + (info && info.now ? UI.esc(info.now.title) : '<i>' + UI.esc(gr) + '</i>') + '</span>' +
          (Store.isFav(c.uid) ? '<span class="fav">★</span>' : '<span class="fav"></span>');
      }
    });
  }
  function progRowHtml(p) {
    var n = EPG.effNow(), onAir = p.start <= n && n < p.stop, d = new Date(p.start), today = new Date();
    var dd = new Date(today.getFullYear(), today.getMonth(), today.getDate()).getTime(), pd = new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
    var dayN = Math.round((pd - dd) / 86400000);
    var day = dayN === 0 ? tr('today') : dayN === 1 ? tr('tomorrow') : (tr('wd' + d.getDay()) + ', ' + UI.fmtDayTab(d));
    return '<span class="num ptm"><b>' + UI.fmtHM(p.start) + '</b></span>' + UI.logoHtml(p.c) +
      '<span class="name">' + UI.esc(p.title) + '</span>' +
      '<span class="now">' + (onAir ? '<em class="onair">' + UI.esc(tr('ps_onair')) + '</em> ' + UI.esc(tr('h_left', Math.max(0, Math.round((p.stop - Date.now()) / 60000)))) : UI.esc(day + ' · ' + UI.fmtHM(p.start) + '–' + UI.fmtHM(p.stop))) +
      ' · ' + UI.esc(p.c.name) + '</span>' +
      (Store.isFav(p.c.uid) ? '<span class="fav">★</span>' : '<span class="fav"></span>');
  }
  function searchType(ch) { if (S.q.length < 40) { S.q += ch; renderKb(); runSearch(); } }
  function kbPress(key) {
    if (key === 'lang') { S.kbLang = S.kbLang === 'ru' ? 'en' : S.kbLang === 'en' ? 'num' : 'ru'; renderKb(); return; }
    if (key === 'space') { searchType(' '); return; }
    if (key === 'del') { S.q = S.q.slice(0, -1); renderKb(); runSearch(); return; }
    if (key === 'clear') { S.q = ''; renderKb(); runSearch(); return; }
    searchType(key.toLowerCase());
  }
  function searchPlay(c) {
    if (!c || c.sep) return;
    if (c.pr) {
      var n = EPG.effNow();
      if (c.start <= n && n < c.stop) c = c.c;    // on air now: watch it
      else { openGuideAt(c.c, c.start, true); return; }   // later: the channel's guide on that programme
    }
    // play inside «Все» so CH± zaps through the whole playlist
    S.groupIndex = ALL_IDX; filterChannels(); S.chIndex = indexInList(c);
    playChannel(c);
  }
  function closeSearch() {
    var from = S.searchFrom; S.searchFrom = null;
    if (from === 'home') showHome();
    else if (from === 'player' && S.playChannel) { S.screen = 'player'; S.overlay = null; S.osd = false; document.body.classList.add('playing'); renderPlayer(); }
    else if (from === 'channels') { S.screen = 'channels'; showChannels(); }
    else if (from === 'playlists') showPlaylists();
    else showFolders();
  }
  function searchKey(k) {
    if (k >= 'd0' && k <= 'd9') { searchType(k.slice(1)); return; }
    if (k === 'back') { if (S.sZone === 'res') { S.sZone = 'kb'; renderKb(); if (S.sg) S.sg.setFocusClass(''); } else closeSearch(); return; }
    if (k === 'green' && S.sZone === 'res') { var fc = S.sRes[S.sIndex]; if (fc && fc.pr) fc = fc.c; if (fc && !fc.sep) { toggleFav(fc); if (S.sg) S.sg.update(S.sIndex); } return; }
    if (k === 'red' && S.sZone === 'res') { var gc = S.sRes[S.sIndex]; if (gc && !gc.sep) { if (gc.pr) openGuideAt(gc.c, gc.start, true); else openGuideAt(gc, 0, true); } return; }
    if (S.sZone === 'res') {
      if (k === 'up') { S.sIndex = searchStep(S.sIndex, -1); S.sg.setFocus(S.sIndex); }
      else if (k === 'down') { S.sIndex = searchStep(S.sIndex, 1); S.sg.setFocus(S.sIndex); }
      else if (k === 'chup') { S.sIndex = searchStep(Math.max(0, S.sIndex - 8) + (S.sRes[Math.max(0, S.sIndex - 8)].sep ? 0 : 1), -1); S.sg.setFocus(S.sIndex); }
      else if (k === 'chdown') { S.sIndex = searchStep(Math.min(S.sRes.length - 1, S.sIndex + 8) - (S.sRes[Math.min(S.sRes.length - 1, S.sIndex + 8)].sep ? 0 : 1), 1); S.sg.setFocus(S.sIndex); }
      else if (k === 'left') { S.sZone = 'kb'; S.sg.setFocusClass(''); renderKb(); }
      else if (k === 'ok') searchPlay(S.sRes[S.sIndex]);
      return;
    }
    var rows = kbRows(), row = rows[S.kbR];
    if (k === 'up') { if (S.kbR > 0) { var f = S.kbC / row.length; S.kbR--; S.kbC = Math.min(rows[S.kbR].length - 1, Math.floor(f * rows[S.kbR].length)); renderKb(); } }
    else if (k === 'down') { if (S.kbR < rows.length - 1) { var f2 = S.kbC / row.length; S.kbR++; S.kbC = Math.min(rows[S.kbR].length - 1, Math.floor(f2 * rows[S.kbR].length)); renderKb(); } }
    else if (k === 'left') { if (S.kbC > 0) { S.kbC--; renderKb(); } else if (isHub()) enterRail(); }
    else if (k === 'right') {
      if (S.kbC < row.length - 1) { S.kbC++; renderKb(); }
      else if (S.sRes.length && S.sg) { S.sZone = 'res'; if (S.sRes[S.sIndex] && S.sRes[S.sIndex].sep) S.sIndex = searchStep(S.sIndex, 1); renderKb(); S.sg.setFocusClass('focus'); S.sg.setFocus(S.sIndex); }
    }
    else if (k === 'ok') kbPress(row[S.kbC]);
    else if (k === 'play' || k === 'playpause') { if (S.sRes.length) searchPlay(S.sRes[S.sIndex]); }
  }
  function searchPointer(target, click) {
    var key = target.closest('.key'), r = target.closest('.vi[data-i]');
    if (key) {
      var ri = +key.dataset.r, ci = +key.dataset.c;
      if (S.sZone !== 'kb' || S.kbR !== ri || S.kbC !== ci) { S.sZone = 'kb'; S.kbR = ri; S.kbC = ci; if (S.sg) S.sg.setFocusClass(''); renderKb(); }
      if (click) kbPress(kbRows()[ri][ci]);
    } else if (r && r.closest('#srchRes')) {
      var i = +r.dataset.i; if (S.sRes[i] && S.sRes[i].sep) return;
      if (S.sZone !== 'res' || S.sIndex !== i) { S.sZone = 'res'; S.sIndex = i; renderKb(); S.sg.setFocusClass('focus'); S.sg.setFocus(i); }
      if (click) searchPlay(S.sRes[i]);
    } else if (click && target.closest('.topbar .pillbtn')) closeSearch();
  }

  // ============================================================== sound-alike search (1.3.0)
  var LETTERS = { 'эй': 'a', 'би': 'b', 'си': 'c', 'ди': 'd', 'и': 'e', 'эф': 'f', 'джи': 'g', 'эйч': 'h', 'ай': 'i', 'джей': 'j', 'кей': 'k', 'эл': 'l',
    'эм': 'm', 'эн': 'n', 'оу': 'o', 'пи': 'p', 'кью': 'q', 'ар': 'r', 'эс': 's', 'ти': 't', 'ю': 'u', 'ви': 'v', 'экс': 'x', 'уай': 'y', 'зед': 'z', 'зет': 'z' };
  // sound-alike keys: Cyrillic → Latin, English spelling folded, vowels dropped («nshnl jgrfk»)
  var TRL = { 'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'i', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sh',
    'ъ': '', 'ы': 'i', 'ь': '', 'э': 'e', 'ю': 'u', 'я': 'a', 'і': 'i', 'ї': 'i', 'є': 'e', 'ґ': 'g' };
  function phonKey(w) {
    var o = '';
    for (var i = 0; i < w.length; i++) { var ch = w.charAt(i), t = TRL[ch]; o += t !== undefined ? t : ch; }
    o = o.replace(/[^a-z0-9]/g, '');
    if (/^\d+$/.test(o)) return o;
    o = o.replace(/dzh/g, 'j').replace(/tion|sion/g, 'shn').replace(/ph/g, 'f').replace(/th/g, 't').replace(/sch/g, 'sh').replace(/ck/g, 'k')
      .replace(/kh/g, 'h').replace(/c(?=[eiy])/g, 's').replace(/g(?=[eiy])/g, 'j').replace(/c/g, 'k').replace(/q/g, 'k').replace(/x/g, 'ks')
      .replace(/w/g, 'v').replace(/ts|tz/g, 's').replace(/z/g, 's').replace(/eu/g, 'ev');
    return o.replace(/[aeiouy]/g, '').replace(/(.)\1+/g, '$1');
  }
  function phonWords(q) { return q.split(/[\s\-_.:/+&!?'"()]+/).map(phonKey).filter(function (x) { return x.length > 0; }); }
  function chPhon(c) { if (!c._ph || c._phn !== c.name) { var w = phonWords(c.name.toLowerCase()); c._ph = { w: w, all: w.join('') }; c._phn = c.name; } return c._ph; }
  function near1(a, b) {   // edit distance ≤ 1
    if (a === b) return true;
    var la = a.length, lb = b.length; if (Math.abs(la - lb) > 1) return false;
    var i = 0, j = 0, d = 0;
    while (i < la && j < lb) { if (a.charAt(i) === b.charAt(j)) { i++; j++; continue; } if (++d > 1) return false; if (la > lb) i++; else if (lb > la) j++; else { i++; j++; } }
    return d + (la - i) + (lb - j) <= 1;
  }
  function phonMatch(qw, ph) {
    var qa = qw.join('');
    if (qa.length >= 3 && ph.all.indexOf(qa) === 0) return true;
    for (var i = 0; i < qw.length; i++) {
      var q = qw[i], ok = false;
      for (var j = 0; j < ph.w.length && !ok; j++) {
        var n = ph.w[j];
        if (n.indexOf(q) === 0) ok = true;
        else if (q.length >= 4 && near1(q, n.slice(0, q.length))) ok = true;
        else if (q.length >= 4 && near1(q, n)) ok = true;
      }
      if (!ok) return false;
    }
    return qa.length >= 2;
  }

  // ============================================================== PIN
  function promptPin(onOk) {
    var code = prompt ? null : null; // no window.prompt on TV; simple dialog
    S.overlay = 'confirm'; S.pinBuf = ''; S.pinCb = onOk;
    var old = document.querySelector('.dialog'); if (old) old.remove();
    var dlg = UI.el('div', 'dialog'); var box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(tr('adultLocked'))));
    box.appendChild(UI.el('div', 'dlg-item', '<span id="pinDots"></span>'));
    dlg.appendChild(box); $app.appendChild(dlg);
  }
  // 1.3.3: Настройки → Родительский контроль → PIN-код: OK sets a new 4-digit PIN (the old one is asked first)
  function setPinFlow(done) {
    S.overlay = 'pinset'; S.pinBuf = ''; S.pinSetCb = done || null;
    var old = document.querySelector('.dialog'); if (old) old.remove();
    var dlg = UI.el('div', 'dialog'); var box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(tr('pin_new'))));
    box.appendChild(UI.el('div', 'dlg-item', '<span id="pinDots">····</span>'));
    box.appendChild(UI.el('div', 'hint cmhint', UI.esc(tr('pin_new_hint'))));
    dlg.appendChild(box); $app.appendChild(dlg);
  }
  function pinSetKey(k) {
    var close = function () { var d = document.querySelector('.dialog'); if (d) d.remove(); S.overlay = null; };
    if (k >= 'd0' && k <= 'd9') {
      S.pinBuf += k.slice(1); document.getElementById('pinDots').textContent = (S.pinBuf.replace(/./g, '•') + '····').slice(0, 4);
      if (S.pinBuf.length >= 4) { Store.set('pin', S.pinBuf); S.pinOk = false; close(); toast(tr('pin_saved')); var cb = S.pinSetCb; S.pinSetCb = null; if (cb) cb(); else if (S.screen === 'settings') renderSettingsOpts(); }
    } else if (k === 'back') { close(); }
  }
  function pinKey(k) {
    if (k >= 'd0' && k <= 'd9') {
      S.pinBuf += k.slice(1); document.getElementById('pinDots').textContent = S.pinBuf.replace(/./g, '•');
      if (S.pinBuf.length >= (Store.get('pin') || '').length) {
        var ok = S.pinBuf === Store.get('pin');
        var d = document.querySelector('.dialog'); if (d) d.remove(); S.overlay = null;
        if (ok) { var cb = S.pinCb; S.pinCb = null; cb && cb(); } else toast(tr('pinWrong'));
      }
    } else if (k === 'back') { var d2 = document.querySelector('.dialog'); if (d2) d2.remove(); S.overlay = null; }
  }

  // ============================================================== third-party EPG status
  function fmtAgo(ts) {
    if (!ts) return '';
    var m = Math.round((Date.now() - ts) / 60000);
    if (m < 1) return tr('e_justnow');
    if (m < 60) return tr('e_minago', m);
    return tr('e_hago', Math.round(m / 60));
  }
  function epgStatusLines() {
    var e = EPG.extInfo();
    var srcOn = Store.activeSources().length;
    if (e.mode === 'app') {   // the service could not run on this TV: the app loads the guide itself
      if (e.busy) return { val: tr('e_loading'), sub: tr('e_inapp') + ' · ' + shortUrl(e.progress), help: tr('e_inapp_help') };
      if (e.loadedAt) return { val: e.matched ? tr('e_ok') : tr('e_nomatch'), sub: tr('e_matched', e.matched, e.wanted || S.channelsAll.length) + ' · ' + fmtAgo(e.loadedAt) + ' · ' + tr('e_inapp'), help: tr('e_inapp_help') };
    }
    if (e.svc === 'none') return { val: tr('e_nosvc_short'), sub: tr('e_nosvc'), help: tr('e_nosvc') };
    if (e.svc === 'error') return { val: tr('e_err_short'), sub: tr('e_svcerr') + ': ' + (e.svcError || e.loadError), help: tr('e_svcerr_help') };
    if (!srcOn) return { val: tr('off'), sub: tr('e_nosrc'), help: tr('e_nosrc') };
    if (!S.channelsAll.length) return { val: '—', sub: tr('e_noplaylist'), help: tr('e_noplaylist') };
    if (e.busy) return { val: tr('e_loading'), sub: shortUrl(e.progress), help: tr('e_loading_help') };
    if (e.loadError && !e.loadedAt) return { val: tr('e_err_short'), sub: e.loadError, help: tr('e_svcerr_help') };
    if (!e.loadedAt) {
      for (var sid in e.sources) if (e.sources.hasOwnProperty(sid) && e.sources[sid].error)
        return { val: tr('e_err_short'), sub: sid + ': ' + e.sources[sid].error, help: tr('e_src_err_help') };
    }
    if (e.loadedAt) {
      var subTxt = tr('e_matched', e.matched, e.wanted || S.channelsAll.length) + ' · ' + fmtAgo(e.loadedAt);
      return { val: e.matched ? tr('e_ok') : tr('e_nomatch'), sub: subTxt, help: tr('e_ok_help') };
    }
    if (e.svc === 'unknown') return { val: tr('e_wait'), sub: tr('e_wait_sub'), help: tr('e_wait_sub') };
    if (e.svc === 'slow') return { val: tr('e_slow'), sub: tr('e_slow_sub'), help: tr('e_slow_sub') };
    return { val: tr('e_notloaded'), sub: '', help: '' };
  }
  function shortUrl(p) { return String(p || '').replace(/^https?:\/\//, ''); }
  function srcStatusText(src) {
    var e = EPG.extInfo(); var st = e.sources && e.sources[src.id || src.url];
    if (!src.on || !st) return '';
    if (st.error) return ' — ' + tr('e_src_err') + ': ' + st.error;
    if (st.skipped) return ' — ' + tr('e_src_skip');
    return ' — ' + tr('e_src_ok', st.channels, st.matched);
  }
  function reloadExtEpg() {
    if (!S.channelsAll.length) { toast(tr('e_noplaylist')); return; }
    EPG.loadExternal(S.channelsAll, true); toast(tr('e_loading'));
    renderSettingsOpts();
  }
  function onEpgStatus(st) {
    epgBusyBadge();
    if (S.screen === 'settings' && SECTIONS[S.settingsSec] === 'epg') renderSettingsOpts();
    if (st && st.extPulled) refreshVisibleNow();
    // 1.2.8 fix: since 1.2.7 the third-party guide arrives per channel (extUid); redraw what is on
    // screen once a few of them came in (before, those rows kept «—» until something else redrew)
    else if (st && st.extUid) { clearTimeout(extRedrawT); extRedrawT = setTimeout(refreshVisibleNow, 300); }
  }
  var extRedrawT = null;

  // 1.2.3: a small «Обновляется программа…» pill top centre while the third-party EPG loads
  // (the app can be a little slower meanwhile, now the user knows why)
  function epgBusyBadge() {
    var el = document.getElementById('epgBusy'); if (!el) return;
    var e = EPG.extInfo() || {}, on = !!e.busy && Store.get('epgBusyShow') !== false;
    if (on) {
      var m = /([\d.]+) MB/.exec(e.progress || '');
      el.lastChild.textContent = tr('epg_updating') + (m ? ' · ' + m[1] + ' MB' : '');
    }
    el.classList.toggle('show', on);
  }

  // ============================================================== SETTINGS
  var SECTIONS = ['general', 'view', 'epg', 'player', 'playlist', 'parental', 'about'];
  var SEC_ICON = { general: 'gen', view: 'palette', epg: 'guide', player: 'play', playlist: 'list', parental: 'lock', about: 'info' };
  function showSettings() {
    S.screen = 'settings'; S.settingsZone = S.settingsZone || 'menu'; menuBody();
    clearApp(); startClock();
    addRail('settings');
    $app.appendChild(topbar({ screenTitle: tr('settings'), buttons: [{ icon: 'back', label: tr('back'), focus: false }], chip: true }));
    var wrap = UI.el('div', 'settings');
    var menu = UI.el('div', 'set-menu');
    SECTIONS.forEach(function (sec, i) {
      var cls = 'set-item' + (i === S.settingsSec ? ' active' : '') + (S.settingsZone === 'menu' && i === S.settingsSec ? ' focus' : '');
      menu.appendChild(UI.el('div', cls, UI.ICON[SEC_ICON[sec]] + '<span>' + UI.esc(secTitle(sec)) + '</span>'));
    });
    wrap.appendChild(menu);
    var opts = UI.el('div', 'set-opts'); opts.id = 'setOpts';
    wrap.appendChild(opts);
    var help = UI.el('div', 'set-help'); help.id = 'setHelp';
    wrap.appendChild(help);
    $app.appendChild(wrap);
    renderSettingsOpts();
  }
  function secTitle(sec) {
    if (sec === 'about') return tr('about');
    if (sec === 'keys') return tr('o_keys');
    return tr('s_' + sec);
  }
  function optionList(sec) {
    var o = [];
    if (sec === 'general') {
      o.push({ k: 'lang', label: tr('o_lang'), val: g.I18N.names[Store.get('lang')], help: '' });
      if (isHub()) o.push({ k: 'homeBack', label: tr('o_homeback'), sub: tr('o_homeback_sub'), val: tr(Store.get('homeBack') === 'channel' ? 'hb_channel' : 'hb_ask'), help: tr('o_homeback_help') });
      if (isHub()) o.push({ k: 'homeLive', label: tr('o_homelive'), sub: tr('o_homelive_sub'), val: Store.get('homeLive') !== false ? tr('on') : tr('off'), help: tr('o_homelive_help') });
      o.push({ k: 'okHold', label: tr('o_okhold'), sub: tr('o_okhold_sub'), val: String(okHoldSec()).replace('.', ',') + ' ' + tr('sec'), help: tr('o_okhold_help') });
      o.push({ k: 'resume', label: tr('o_resume'), sub: tr('o_resume_sub'), val: Store.get('resume') ? tr('on') : tr('off'), help: tr('o_resume_sub') });
    } else if (sec === 'view') {
      o.push({ k: 'theme', label: tr('o_theme'), val: tr('t_' + Store.get('theme')), help: tr('h_' + Store.get('theme')) });
      if (Store.get('theme') === 'hub') o.push({ k: 'accent', label: tr('o_accent'), val: tr('ac_' + (Store.get('accent') || 'mint')), help: tr('o_accent_help') });
      o.push({ k: 'bg', label: tr('o_bg'), sub: tr('o_bg_sub'), val: tr('bg_' + (Store.get('bg') || 'theme')), help: tr('o_bg_help') });
      o.push({ k: 'panelAlpha', label: tr('o_pnalpha'), sub: tr('o_pnalpha_sub'), val: Math.round((1 - Store.get('panelAlpha')) * 100) + ' %', help: tr('o_pnalpha_help') });
      o.push({ k: 'blur', label: tr('o_blur'), sub: tr('o_blur_sub'), val: Store.get('blur') ? tr('on') : tr('off'), help: tr('o_blur_help') });
      o.push({ k: 'folderView', label: tr('o_folderview'), val: Store.get('folderView') === 'list' ? tr('v4') : tr('v2'), help: '' });
      o.push({ k: 'elemSize', label: tr('o_elem'), sub: tr('o_elem_sub'), val: tr(Store.get('elemSize') === 'large' ? 'large' : Store.get('elemSize') === 'small' ? 'small' : 'normal'), help: tr('o_elem_help') });
      o.push({ k: 'fontScale', label: tr('o_font'), val: Math.round(Store.get('fontScale') * 100) + ' %', help: '' });
      o.push({ k: 'ovAlpha', label: tr('o_ovalpha'), sub: tr('o_ovalpha_sub'), val: Math.round((1 - Store.get('ovAlpha')) * 100) + ' %', help: tr('o_ovalpha_help') });
    } else if (sec === 'epg') {
      var ei = epgStatusLines();
      o.push({ k: 'epgStatus', label: tr('e_status'), sub: ei.sub, val: ei.val, info: true, help: ei.help });
      Store.get('epgSources').forEach(function (s, i) {
        o.push({ k: 'src' + i, srcIdx: i, label: s.id || s.url, sub: s.url + srcStatusText(s), val: s.on ? tr('on') : tr('off'), help: tr('o_src_sub') + '. ' + tr('o_src_help') });
      });
      o.push({ k: 'srcAdd', label: tr('src_add'), sub: tr('src_add_sub'), val: '', help: tr('src_add_help') });
      o.push({ k: 'epgReload', label: tr('e_reload'), val: '', help: tr('e_reload_help') });
      o.push({ k: 'epgBusyShow', label: tr('o_epgbusy'), sub: tr('o_epgbusy_sub'), val: Store.get('epgBusyShow') ? tr('on') : tr('off'), help: tr('o_epgbusy_help') });
      o.push({ k: 'epgInterval', label: tr('o_epgint'), sub: tr('o_epgint_sub'), val: hoursTxt(Store.get('epgInterval')), help: tr('o_epgint_help') });
      o.push({ k: 'backDays', label: tr('o_backdays'), val: Store.get('backDays') + ' ' + tr('days'), help: '' });
      o.push({ k: 'fwdDays', label: tr('o_fwddays'), val: Store.get('fwdDays') + ' ' + tr('days'), help: '' });
      o.push({ k: 'tshift', label: tr('o_tshift'), val: (Store.get('tshift') > 0 ? '+' : '') + Store.get('tshift') + ' ' + tr('hr'), help: '' });
    } else if (sec === 'player') {
      o.push({ k: 'keys', label: tr('o_keys'), sub: tr('o_keys_sub'), val: '', help: tr('o_keys_help') });   // 1.5.2: opens the 'keys' page
      o.push({ k: 'resumePos', label: tr('o_resumepos'), sub: tr('o_resumepos_sub'), val: Store.get('resumePos') ? tr('on') : tr('off'), help: tr('o_resumepos_help') });
      o.push({ k: 'audioMem', label: tr('o_audiomem'), val: Store.get('audioMem') ? tr('on') : tr('off'), help: '' });
      o.push({ k: 'audioLang', label: tr('o_audiolang'), sub: tr('o_audiolang_sub'), val: audioLangName(Store.get('audioLang')), help: tr('o_audiolang_help') });
      o.push({ k: 'backAction', label: tr('o_back'), sub: tr('o_back_sub'), val: tr(Store.get('backAction') === 'bg' ? 'ba_bg' : 'ba_stop'), help: tr('o_back_help') });
      if (Store.get('backAction') === 'bg') o.push({ k: 'bgDim', label: tr('o_bgdim'), sub: tr('o_bgdim_sub'), val: Math.round(Store.get('bgDim') * 100) + ' %', help: tr('o_bgdim_help') });
      if (Store.get('backAction') === 'bg') o.push({ k: 'bgIdle', label: tr('o_bgidle'), sub: tr('o_minihide_sub'), val: Store.get('bgIdle') ? Store.get('bgIdle') + ' ' + tr('sec') : tr('never'), help: tr('o_bgidle_help') });
      // 1.5.1: one timer for the four panels over the video (chlHide, osdHide, guideHide, miniHide)
      o.push({ k: 'hideAll', label: tr('o_hideall'), sub: tr('o_minihide_sub'), val: hideAllSec() == null ? tr('hide_mixed') : hideAllSec() ? hideAllSec() + ' ' + tr('sec') : tr('never'), help: tr('o_hideall_help', hideTxt('chlHide'), hideTxt('osdHide'), hideTxt('guideHide'), hideTxt('miniHide')) });
      o.push({ k: 'miniCount', label: tr('o_minicount'), sub: tr('o_minicount_sub'), val: String(miniCount()), help: tr('o_minicount_help') });
      o.push({ k: 'clockInPlayer', label: tr('o_clock'), sub: tr('o_clock_sub'), val: Store.get('clockInPlayer') ? tr('on') : tr('off'), help: tr('o_clock_help') });
      o.push({ k: 'showQuality', label: tr('o_qb'), sub: tr('o_qb_sub'), val: Store.get('showQuality') !== false ? tr('on') : tr('off'), help: tr('o_qb_help') });
      o.push({ k: 'slowWarn', label: tr('o_slow'), sub: tr('o_slow_sub'), val: Store.get('slowWarn') !== false ? tr('on') : tr('off'), help: tr('o_slow_help') });
      o.push({ k: 'reconnect', label: tr('o_rc'), sub: tr('o_rc_sub'), val: Store.get('reconnect') ? tr('on') : tr('off'), help: tr('o_rc_help') });
    } else if (sec === 'keys') {   // Плеер → «Кнопки пульта»
      o.push({ k: 'okAction', label: tr('o_ok'), sub: tr('o_up_sub'), val: tr('ok_' + (Store.get('okAction') || 'list')), help: tr('o_ok_help') });
      o.push({ k: 'upAction', label: tr('o_up'), sub: tr('o_up_sub'), val: tr('ua_' + (Store.get('upAction') || 'mini')), help: tr('o_up_help') });
      o.push({ k: 'seekUpGuide', label: tr('o_sug'), sub: tr('o_sug_sub'), val: Store.get('seekUpGuide') !== false ? tr('on') : tr('off'), help: tr('o_sug_help') });
      o.push({ k: 'chanBtn', label: tr('o_chbtn'), sub: tr('o_chbtn_sub'), val: tr(Store.get('chanBtn') === 'mini' ? 'chb_mini' : 'chb_list'), help: tr('o_chbtn_help') });
      ['red', 'green', 'yellow', 'blue'].forEach(function (col) {
        o.push({ k: CK_KEYS[col], label: tr('o_ck_' + col), sub: tr('o_ck_sub'), val: tr('cka_' + ckAct(col)), help: tr('o_ck_help') });
      });
    } else if (sec === 'playlist') {
      o.push({ k: 'plAdd', label: tr('pl_add'), sub: tr('pl_add_sub'), val: '', help: tr('pl_add_help') });
      o.push({ k: 'plList', label: tr('pl_my'), sub: tr('pl_my_sub', S.playlists.length), val: '', help: tr('pl_my_help') });
      o.push({ k: 'refresh', label: tr('refresh'), val: '', help: '' });
      o.push({ k: 'chSort', label: tr('o_chsort'), sub: tr('o_chsort_sub'), val: tr('chs_' + chSortMode()), help: tr('o_chsort_help') });
      // 1.5.1: one row for the category order: ◀ ▶ = ready-made orders, OK = the editor (own order, hiding)
      o.push({ k: 'catSort', label: tr('o_cats'), sub: tr('o_cats_sub'), val: tr('cs_' + catSortMode()), help: tr('o_cats_help') });
      o.push({ k: 'hiddenCh', label: tr('o_hidden') + ' (' + Object.keys(Store.get('hidden') || {}).length + ')', sub: tr('o_hidden_sub'), val: '', help: tr('o_hidden_help') });
      o.push({ k: 'hiddenCats', label: tr('o_hidcats') + ' (' + Object.keys(Store.get('hiddenCats') || {}).length + ')', sub: tr('o_hidden_sub'), val: '', help: tr('o_hidcats_help') });
      o.push({ k: 'numbering', label: tr('o_num'), sub: tr('o_num_sub'), val: tr('num_' + (Store.get('numbering') || 'group')), help: tr('o_num_help') });
    } else if (sec === 'parental') {
      o.push({ k: 'pin', label: tr('o_pin'), sub: tr('o_pin_sub'), val: Store.get('pin') ? '••••' : '—', help: tr('o_pin_help') });
      if (Store.get('pin')) o.push({ k: 'pinOff', label: tr('pin_off'), val: '', help: tr('o_pin_help') });
      o.push({ k: 'pinRemember', label: tr('o_pin_remember'), sub: tr('o_pin_remember_sub'), val: Store.get('pinRemember') ? tr('on') : tr('off'), help: tr('o_pin_remember_help') });
    } else if (sec === 'about') {
      o.push({ k: 'ver', label: tr('ver'), val: g.APP_VERSION || '', info: true, help: '' });
      o.push({ k: 'dev', label: tr('developer'), val: 'Shax', info: true, help: '' });
      o.push({ k: 'reset', label: tr('o_reset'), sub: tr('o_reset_sub'), val: '', help: tr('o_reset_help') });
    }
    return o;
  }
  function renderSettingsOpts() {
    if (S.settingsZone === 'menu') S.settingsSub = null;
    var sec = S.settingsSub || SECTIONS[S.settingsSec];
    var opts = document.getElementById('setOpts'); if (!opts) return;
    opts.innerHTML = '';
    opts.appendChild(UI.el('div', 'sec-title', UI.esc((S.settingsSub ? secTitle(SECTIONS[S.settingsSec]) + ' › ' : '') + secTitle(sec))));
    var list = optionList(sec); S._opts = list;
    if (S.settingsOpt >= list.length) S.settingsOpt = Math.max(0, list.length - 1);
    list.forEach(function (op, i) {
      var cls = 'opt' + (S.settingsZone === 'opts' && i === S.settingsOpt ? ' focus' : '');
      var lbl = '<div class="lbl">' + UI.esc(op.label) + (op.sub ? '<small>' + UI.esc(op.sub) + '</small>' : '') + '</div>';
      var isTg = isHub() && !op.info && (op.val === tr('on') || op.val === tr('off'));
      var val = op.val === '' ? '' : op.info ? '<div class="val">' + UI.esc(op.val) + '</div>'
        : isTg ? '<div class="val"><span class="tg' + (op.val === tr('on') ? ' on' : '') + '"></span></div>'
        : '<div class="val"><span class="arr">◀</span> ' + UI.esc(op.val) + ' <span class="arr">▶</span></div>';
      opts.appendChild(UI.el('div', cls, lbl + val));
    });
    // 1.1.2: long sections scroll so the highlighted option is always visible; «▼» shows there is more
    var fo = opts.querySelector('.opt.focus');
    if (fo) {
      var top = fo.offsetTop - opts.offsetTop, bottom = top + fo.offsetHeight;
      if (bottom > opts.scrollTop + opts.clientHeight - 30) opts.scrollTop = bottom - opts.clientHeight + 30;
      if (top < opts.scrollTop + 60) opts.scrollTop = Math.max(0, top - 60);
    } else opts.scrollTop = 0;
    var wrap = opts.parentNode;
    var mu = document.getElementById('setMoreUp'), md = document.getElementById('setMoreDn');
    if (!mu) { mu = UI.el('div', 'setmore up', '▲'); mu.id = 'setMoreUp'; wrap.appendChild(mu); }
    if (!md) { md = UI.el('div', 'setmore dn', '▼'); md.id = 'setMoreDn'; wrap.appendChild(md); }
    mu.style.left = md.style.left = (opts.offsetLeft + opts.clientWidth / 2 - 22) + 'px';
    mu.style.top = (opts.offsetTop + 4) + 'px'; md.style.top = (opts.offsetTop + opts.clientHeight - 40) + 'px';
    mu.classList.toggle('hidden', opts.scrollTop <= 2);
    md.classList.toggle('hidden', opts.scrollTop + opts.clientHeight >= opts.scrollHeight - 2);
    var help = document.getElementById('setHelp');
    var cur = list[S.settingsOpt];
    help.innerHTML = cur ? '<h3>' + UI.esc(cur.label) + '</h3><p>' + UI.esc(cur.help || cur.sub || '') + '</p>' : '';
  }
  // 1.5.2: a page inside a section («Плеер» → «Кнопки пульта»); Back / ◀ on its first row return to the row it came from
  function openSetSub(sub) { S.settingsSub = sub; S.settingsSubFrom = S.settingsOpt; S.settingsOpt = 0; renderSettingsOpts(); }
  function closeSetSub() { S.settingsSub = null; S.settingsOpt = S.settingsSubFrom || 0; renderSettingsOpts(); }
  function settingsKey(k) {
    if (S.settingsZone === 'menu') {
      if (k === 'up') { S.settingsSec = Math.max(0, S.settingsSec - 1); S.settingsOpt = 0; showSettings(); }
      else if (k === 'down') { S.settingsSec = Math.min(SECTIONS.length - 1, S.settingsSec + 1); S.settingsOpt = 0; showSettings(); }
      else if (k === 'right' || k === 'ok') { S.settingsZone = 'opts'; S.settingsOpt = 0; showSettings(); }
      else if (k === 'left' && isHub()) { enterRail(); }
      else if (k === 'back') { backFromSettings(); }
      return;
    }
    var list = S._opts || [];
    if (S.settingsSub && (k === 'back' || (k === 'left' && S.settingsOpt === 0))) { closeSetSub(); return; }
    if (k === 'up') { S.settingsOpt = Math.max(0, S.settingsOpt - 1); renderSettingsOpts(); }
    else if (k === 'down') { S.settingsOpt = Math.min(list.length - 1, S.settingsOpt + 1); renderSettingsOpts(); }
    else if (k === 'left') { if (S.settingsOpt === 0 || !list.length) { S.settingsZone = 'menu'; showSettings(); } else changeOption(list[S.settingsOpt], -1); }
    else if (k === 'right') { changeOption(list[S.settingsOpt], +1); }
    else if (k === 'ok') { activateOption(list[S.settingsOpt]); }
    else if (k === 'back') { S.settingsZone = 'menu'; showSettings(); }
  }
  function changeOption(op, dir) {
    if (!op || op.info || op.k === 'epgReload' || op.k === 'srcAdd' || /^(plAdd|plList|refresh)$/.test(op.k)) return;
    var k = op.k;
    if (k === 'keys') { if (dir > 0) openSetSub('keys'); return; }
    if (op.srcIdx != null) { var src = Store.get('epgSources'); src[op.srcIdx].on = !src[op.srcIdx].on; Store.save(); }
    else if (k === 'lang') { var ls = g.I18N.langs; var i = (ls.indexOf(Store.get('lang')) + dir + ls.length) % ls.length; Store.set('lang', ls[i]); g.I18N.setLang(ls[i]); }
    else if (k === 'resume' || k === 'clockInPlayer' || k === 'resumePos' || k === 'audioMem' || k === 'pinRemember' || k === 'reconnect' || k === 'showQuality' || k === 'slowWarn' || k === 'homeLive') { Store.set(k, !Store.get(k)); if (k === 'showQuality') updateQBadge(); if (k === 'slowWarn' && !Store.get(k)) hideSlowWarn(); if (k === 'pinRemember') S.pinOk = false; }
    else if (k === 'homeBack') { Store.set('homeBack', Store.get('homeBack') === 'channel' ? 'ask' : 'channel'); }
    else if (k === 'backAction') { Store.set('backAction', Store.get('backAction') === 'bg' ? 'stop' : 'bg'); if (Store.get('backAction') === 'stop' && S.bgActive) stopVideo(); }
    else if (k === 'bgDim') { var dms = [0, 0.2, 0.35, 0.5, 0.65, 0.8]; Store.set('bgDim', dms[clampIdx(nearestIdx(dms, Store.get('bgDim')) + dir, dms.length)]); applyTheme(); }
    else if (k === 'seekUpGuide') { Store.set('seekUpGuide', Store.get('seekUpGuide') === false); }
    else if (k === 'chanBtn') { Store.set('chanBtn', Store.get('chanBtn') === 'mini' ? 'list' : 'mini'); }
    else if (k === 'okAction') { Store.set('okAction', cycle(['list', 'mini', 'osd'], Store.get('okAction') || 'list', dir)); }
    else if (k === 'upAction') { Store.set('upAction', cycle(['mini', 'osd', 'guide', 'prev', 'none'], Store.get('upAction') || 'mini', dir)); }
    else if (k === 'bgIdle') { Store.set('bgIdle', cycle(SEC_5_20, Store.get('bgIdle'), dir)); }
    else if (k === 'hideAll') { var hs = hideAllSec(), nh = cycle(SEC_HIDE, hs == null ? chlHideSec() : hs, hs == null ? 0 : dir); HIDE_KEYS.forEach(function (x) { Store.set(x, nh); }); }
    else if (k === 'audioLang') { Store.set('audioLang', cycle(AUDIO_LANGS, Store.get('audioLang') || '', dir)); }
    else if (k === 'miniCount') { Store.set('miniCount', cycle([3, 4, 5, 6, 7, 8, 9, 10], miniCount(), dir)); }
    else if (/^ck(Red|Green|Yellow|Blue)$/.test(k)) { Store.set(k, cycle(CK_ACTIONS, Store.get(k), dir)); }
    else if (k === 'okHold') { var hv = Math.round((okHoldSec() + 0.5 * dir) * 2) / 2; Store.set('okHold', Math.max(0.5, Math.min(5, hv))); }
    else if (k === 'epgInterval') { Store.set('epgInterval', cycle([6, 12, 24, 48], Store.get('epgInterval') || 12, dir)); }
    else if (k === 'chSort') { Store.set('chSort', cycle(CH_SORTS, chSortMode(), dir)); if (S.channelsAll.length) filterChannels(); }
    else if (k === 'catSort') { Store.set('catSort', cycle(CAT_SORTS, catSortMode(), dir)); if (S.channelsAll.length) { var gid = currentGroup().id; buildGroups(); var gi = groupIndexById(gid); S.groupIndex = gi < 0 ? 0 : gi; } }
    else if (k === 'numbering') { Store.set('numbering', cycle(['group', 'global', 'fav'], Store.get('numbering') || 'group', dir)); }
    else if (k === 'tshift') { Store.set('tshift', Math.max(-12, Math.min(12, Store.get('tshift') + dir))); }
    else if (k === 'fontScale') { var fs = [0.85, 1, 1.15, 1.3]; var ci = clampIdx(fs.indexOf(roundScale(Store.get('fontScale'))) + dir, fs.length); Store.set('fontScale', fs[ci]); applyTheme(); }
    else if (k === 'elemSize') { var es = ['small', 'normal', 'large']; var ei = clampIdx(es.indexOf(Store.get('elemSize')) + dir, es.length); Store.set('elemSize', es[ei]); applyTheme(); }
    else if (k === 'theme') { var ti = (THEMES.indexOf(Store.get('theme')) + dir + THEMES.length) % THEMES.length; Store.set('theme', THEMES[ti]); S.railFocus = false; applyTheme(); }
    else if (k === 'bg') { var bi = (BGS.indexOf(Store.get('bg')) + dir + BGS.length) % BGS.length; Store.set('bg', BGS[bi]); applyTheme(); }
    else if (k === 'panelAlpha') { var pi = clampIdx(nearestIdx(OV_ALPHAS, Store.get('panelAlpha')) - dir, OV_ALPHAS.length); Store.set('panelAlpha', OV_ALPHAS[pi]); applyTheme(); }
    else if (k === 'epgBusyShow') { Store.set('epgBusyShow', !Store.get('epgBusyShow')); epgBusyBadge(); }
    else if (k === 'blur') { Store.set('blur', !Store.get('blur')); applyTheme(); }
    else if (k === 'accent') { Store.set('accent', cycle(ACCENTS, Store.get('accent') || 'mint', dir)); applyTheme(); }
    else if (k === 'ovAlpha') { var ai = clampIdx(nearestIdx(OV_ALPHAS, Store.get('ovAlpha')) - dir, OV_ALPHAS.length); Store.set('ovAlpha', OV_ALPHAS[ai]); applyTheme(); }
    else if (k === 'folderView') { Store.set('folderView', Store.get('folderView') === 'list' ? 'tiles' : 'list'); }
    else if (k === 'backDays') { Store.set('backDays', Math.max(0, Math.min(7, Store.get('backDays') + dir))); }
    else if (k === 'fwdDays') { Store.set('fwdDays', Math.max(1, Math.min(7, Store.get('fwdDays') + dir))); }
    if (k === 'backDays' || k === 'fwdDays') epgDaysChanged();
    showSettings();
  }
  // 1.1.8: a new day range must reach the guide: drop the programmes fetched with the
  // old range, and download the third-party EPG again (a few seconds after the last change)
  var epgDaysTimer = null;
  function epgDaysChanged() {
    EPG.clearMain();
    clearTimeout(epgDaysTimer);
    epgDaysTimer = setTimeout(function () { if (S.channelsAll.length) EPG.loadExternal(S.channelsAll, true); }, 4000);
  }
  // 1.1.3: auto-hide times step by one second, 1–30 s, then «не скрывать»
  var SEC_5_20 = (function () { var a = []; for (var i = 5; i <= 20; i++) a.push(i); a.push(0); return a; })();
  // 1.5.1: one setting for the channel list, the player panel, the guide and the mini list over the video.
  // Installs with different times keep them («Разное») until the setting is changed; then all four follow it.
  var SEC_HIDE = (function () { var a = []; for (var i = 3; i <= 30; i++) a.push(i); a.push(0); return a; })();
  var HIDE_KEYS = ['chlHide', 'osdHide', 'guideHide', 'miniHide'];
  function hideAllSec() { var v = Store.get(HIDE_KEYS[0]); return HIDE_KEYS.every(function (x) { return Store.get(x) === v; }) ? v : null; }
  function hideTxt(key) { var v = Store.get(key); return v ? v + ' ' + tr('sec') : tr('never').toLowerCase(); }
  function cycle(arr, v, dir) { var i = arr.indexOf(v); if (i < 0) i = 0; else i = (i + dir + arr.length) % arr.length; return arr[i]; }
  function hoursTxt(h) { return h === 48 ? tr('every_2d') : h === 24 ? tr('once_day') : tr('every_h', h); }
  function roundScale(v) { var fs = [0.85, 1, 1.15, 1.3]; var best = 1, bd = 9; fs.forEach(function (x) { if (Math.abs(x - v) < bd) { bd = Math.abs(x - v); best = x; } }); return best; }
  function nearestIdx(arr, v) { var bi = 0; for (var i = 1; i < arr.length; i++) if (Math.abs(arr[i] - v) < Math.abs(arr[bi] - v)) bi = i; return bi; }
  function clampIdx(i, n) { return Math.max(0, Math.min(n - 1, i)); }
  function activateOption(op) {
    if (!op) return;
    if (op.k === 'reset') { confirmReset(); }
    else if (op.k === 'refresh') { refreshAll(); }
    else if (op.k === 'epgReload') { reloadExtEpg(); }
    else if (op.info) { /* status line */ }
    else if (op.srcIdx != null) askDeleteSource(op.srcIdx);
    else if (op.k === 'srcAdd') openUrlInput();
    else if (op.k === 'pin') { if (Store.get('pin')) promptPin(function () { setPinFlow(); }); else setPinFlow(); }
    else if (op.k === 'pinOff') { promptPin(function () { Store.set('pin', ''); toast(tr('pin_removed')); renderSettingsOpts(); }); }
    else if (op.k === 'hiddenCh') openHiddenList(false);
    else if (op.k === 'catSort') openCatEdit();
    else if (op.k === 'plAdd') openAddPlaylist();
    else if (op.k === 'plList') { S.plZone = 'list'; showPlaylists(); }
    else if (op.k === 'hiddenCats') openHiddenList(true);
    else changeOption(op, 1);
  }
  // ---- 1.2.7: own third-party EPG sources (Settings → Сторонний EPG)
  function askDeleteSource(i) {
    var src = Store.get('epgSources'), s0 = src[i]; if (!s0) return;
    confirmDlg(tr('src_del_q', s0.id || s0.url), function () {
      src.splice(i, 1);
      var gone = (Store.get('epgDeleted') || []).filter(function (u) { return u !== s0.url; });
      gone.push(s0.url); Store.set('epgDeleted', gone.slice(-50));
      S.settingsOpt = Math.max(0, S.settingsOpt - 1); renderSettingsOpts(); toast(tr('src_deleted'));
    });
  }
  var URL_KB = [['http://', 'https://', 'www.', '.xml', '.gz', '.com', '.ru'],
    'abcdefghijklm'.split(''), 'nopqrstuvwxyz'.split(''), '1234567890'.split(''), ':/.-_?=&%~+#@'.split(''),
    ['case', 'del', 'clear', 'cancel', 'done']];
  function openUrlInput(mode) {
    S.overlay = 'urlin'; S.urlQ = 'http://'; S.urlR = 1; S.urlC = 0; S.urlUp = false; S.urlMode = mode || 'epg';
    URL_KB[0] = S.urlMode === 'pl' ? ['http://', 'https://', 'www.', '.m3u', '.m3u8', '.com', '.ru', '.tv'] : ['http://', 'https://', 'www.', '.xml', '.gz', '.com', '.ru'];
    var dlg = UI.el('div', 'dialog urlin'); var box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(tr(S.urlMode === 'pl' ? 'pl_url_title' : 'src_add_title'))));
    var f = UI.el('div', 'url-field'); f.id = 'urlField'; box.appendChild(f);
    var kb = UI.el('div', 'kb'); kb.id = 'urlKb'; box.appendChild(kb);
    dlg.appendChild(box); $app.appendChild(dlg);
    renderUrlInput();
  }
  function urlKeyLabel(k) {
    if (k === 'case') return tr('kb_case'); if (k === 'del') return '⌫'; if (k === 'clear') return tr('kb_clear');
    if (k === 'cancel') return tr('kb_cancel'); if (k === 'done') return tr('kb_done');
    return UI.esc(S.urlUp && k.length === 1 ? k.toUpperCase() : k);
  }
  function renderUrlInput() {
    var kb = document.getElementById('urlKb'), f = document.getElementById('urlField'); if (!kb) return;
    var h = '';
    URL_KB.forEach(function (row, ri) {
      h += '<div class="kbrow' + (ri === 0 || ri === URL_KB.length - 1 ? ' fn' : '') + '">';
      row.forEach(function (k, ci) { h += '<span class="key' + (k === 'done' ? ' ok' : '') + (ri === S.urlR && ci === S.urlC ? ' focus' : '') + '" data-r="' + ri + '" data-c="' + ci + '">' + urlKeyLabel(k) + '</span>'; });
      h += '</div>';
    });
    kb.innerHTML = h;
    f.innerHTML = '<span>' + UI.esc(S.urlQ) + '</span><b class="caret"></b>';
    f.scrollLeft = f.scrollWidth;
  }
  function urlType(t) { if (S.urlQ.length < 300) { S.urlQ += t; renderUrlInput(); } }
  function urlPress(k) {
    if (k === 'case') { S.urlUp = !S.urlUp; renderUrlInput(); }
    else if (k === 'del') { S.urlQ = S.urlQ.slice(0, -1); renderUrlInput(); }
    else if (k === 'clear') { S.urlQ = ''; renderUrlInput(); }
    else if (k === 'cancel') closeUrlInput();
    else if (k === 'done') saveUrlInput();
    else urlType(S.urlUp && k.length === 1 ? k.toUpperCase() : k);
  }
  function closeUrlInput() { var d = document.querySelector('.dialog.urlin'); if (d) d.remove(); S.overlay = null; }
  function saveUrlInput() {
    var u = S.urlQ.trim();
    if (S.urlMode === 'pl') {
      if (!/^https?:\/\/[^\s\/]+\.[^\s]+/i.test(u)) { toast(tr('src_bad')); return; }
      closeUrlInput(); importPlaylist({ url: u }); return;
    }
    if (!/^https?:\/\/[^\s\/]+\.[^\s]+/i.test(u)) { toast(tr('src_bad')); return; }
    var src = Store.get('epgSources');
    if (src.some(function (x) { return x.url === u; })) { toast(tr('src_dup')); return; }
    var host = u.replace(/^https?:\/\//i, '').split(/[\/?#]/)[0], id = host, n = 2;
    while (src.some(function (x) { return x.id === id; })) id = host + ' (' + (n++) + ')';
    src.push({ id: id, url: u, on: true, custom: true }); Store.save();
    closeUrlInput(); renderSettingsOpts(); toast(tr('src_added'));
    if (S.channelsAll.length) EPG.loadExternal(S.channelsAll, true);
  }
  function urlInKey(k) {
    if (k >= 'd0' && k <= 'd9') { urlType(k.slice(1)); return; }
    if (k === 'back') { closeUrlInput(); return; }
    var n = URL_KB.length;
    if (k === 'up' || k === 'down') {
      var ratio = (S.urlC + 0.5) / URL_KB[S.urlR].length;
      S.urlR = (S.urlR + (k === 'up' ? -1 : 1) + n) % n;
      S.urlC = Math.min(URL_KB[S.urlR].length - 1, Math.floor(ratio * URL_KB[S.urlR].length));
    } else if (k === 'left') S.urlC = (S.urlC - 1 + URL_KB[S.urlR].length) % URL_KB[S.urlR].length;
    else if (k === 'right') S.urlC = (S.urlC + 1) % URL_KB[S.urlR].length;
    else if (k === 'ok') { urlPress(URL_KB[S.urlR][S.urlC]); return; }
    else if (k === 'red') { urlPress('del'); return; }
    else if (k === 'green' || k === 'play') { saveUrlInput(); return; }
    renderUrlInput();
  }
  // 1.5.2: only the settings go back; favourites, playlists, own lists and the PIN stay. «Нет» is preselected
  function confirmReset() { confirmDlg(tr('confirmReset'), doReset); }
  // yes/no dialog; onYes runs on «Да», «Нет» / Back just close it
  function confirmDlg(text, onYes) {
    S.overlay = 'confirm2'; S.confirmFn = onYes;
    var dlg = UI.el('div', 'dialog'); var box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(text)));
    var row = UI.el('div', 'dlg-row');
    row.appendChild(UI.el('div', 'dlg-btn focus', UI.esc(tr('no'))));
    row.appendChild(UI.el('div', 'dlg-btn', UI.esc(tr('yes'))));
    box.appendChild(row); dlg.appendChild(box); $app.appendChild(dlg);
    S.confirmYes = false;
  }
  function confirm2Key(k) {
    if (k === 'left' || k === 'right') { S.confirmYes = !S.confirmYes; var btns = document.querySelectorAll('.dlg-btn'); btns[0].classList.toggle('focus', !S.confirmYes); btns[1].classList.toggle('focus', S.confirmYes); }
    else if (k === 'ok') { var d = document.querySelector('.dialog'); if (d) d.remove(); S.overlay = null; var fn = S.confirmFn; S.confirmFn = null; if (S.confirmYes && fn) fn(); }
    else if (k === 'back') { var d2 = document.querySelector('.dialog'); if (d2) d2.remove(); S.overlay = null; }
  }
  function doReset() { Store.resetSettings(); location.reload(); }
  function backFromSettings() { S.settingsZone = 'menu'; if (isHub() && S.channelsAll.length) showHome(); else if (S.channelsAll.length) showFolders(); else showPlaylists(); }

  // ============================================================== scroll helpers
  function scrollFocusGuide() {
    var sc = document.getElementById('scroller'); if (!sc) return;
    var focused = sc.querySelector('.focus'); if (!focused) return;
    var ch = sc.clientHeight || 700;
    var top = focused.offsetTop, h = focused.offsetHeight;
    if (top + h > sc.scrollTop + ch) sc.scrollTop = top + h - ch + 20;
    else if (top < sc.scrollTop) sc.scrollTop = Math.max(0, top - 20);
  }

  // ============================================================== input router
  // 1.1.3: menus over a channel playing in the background go back to it after N s without a key
  // (Settings → Плеер → «Возврат к каналу из меню»: 15/30/60 s or never; folders, channels, home)
  var bgIdleTimer = null;
  function bgIdleReset() {
    clearTimeout(bgIdleTimer);
    var sec = Store.get('bgIdle'); if (sec == null) sec = 15; if (!sec) return;
    bgIdleTimer = setTimeout(function () {
      if (S.bgActive && S.playChannel && !S.overlay && !S.moveCat && !S.moveCh && /^(folders|channels|home)$/.test(S.screen)) { S.railFocus = false; document.body.classList.remove('railon'); returnToChannel(); }
    }, sec * 1000);
  }
  function onKey(e) {
    bgIdleReset();
    keyAt = Date.now();
    if (S.screen === 'search' && e.key && e.key.length === 1 && !/[0-9]/.test(e.key)) { e.preventDefault(); searchType(e.key.toLowerCase()); return; }
    if (S.screen === 'search' && e.keyCode === 8 && e.key === 'Backspace') { e.preventDefault(); kbPress('del'); return; }
    if (S.overlay === 'urlin' && e.key && e.key.length === 1 && !(e.keyCode >= 48 && e.keyCode <= 57 && !/[0-9]/.test(e.key))) { e.preventDefault(); urlType(e.key); return; }
    if (S.overlay === 'urlin' && e.keyCode === 8) { e.preventDefault(); urlPress('del'); return; }
    // text fields (addresses, names): the LG keyboard's ⌫ (Backspace 8 / Delete 46), typed
    // characters (digits too) and the ◀ ▶ cursor keys belong to the field, not to «Назад» / navigation
    var t = e.target, inField = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA');
    if (inField && (e.keyCode === 8 || e.keyCode === 46 || (e.key && e.key.length === 1))) return;   // also digits, @, letters
    if (inField && (e.keyCode === 37 || e.keyCode === 39) && t.value && t.type !== 'email' &&
        !(e.keyCode === 37 && t.selectionStart === 0) && !(e.keyCode === 39 && t.selectionStart === t.value.length)) return;
    var k = KEY[e.keyCode]; if (!k) return;
    e.preventDefault();
    // 1.3.2: OK held 1.5 s on a channel opens its menu (favourite / hide); a short press plays it.
    // Only once the TV has shown it sends key-up events (else OK would wait for nothing).
    // 1.3.4: a held OK repeats; with no hold running the repeats are not new presses (they reopened /
    // restarted things in the player)
    if (k === 'ok' && e.repeat && keyupSeen && !okHold) return;
    if (k === 'ok' && (okHold || (keyupSeen && (longOkTarget() || longOkCat() >= 0)))) {
      if (okHold) return;                       // the key repeats while held
      var hc = longOkTarget(), hg = hc ? -1 : longOkCat();
      okHold = { t: setTimeout(function () { if (okHold) okHold.done = true; if (hc) openChMenu(hc); else openCatMenu(hg); }, okHoldSec() * 1000) };
      return;
    }
    try { route(k); } catch (err) { if (g.console) console.error(err); }
  }
  var okHold = null, keyupSeen = false;
  // 1.3.3: Настройки → Общие → «Удержание OK», 0.5–5 s in 0.5 s steps, default 1.5
  function okHoldSec() { var v = +Store.get('okHold'); return v >= 0.5 && v <= 5 ? Math.round(v * 2) / 2 : 1.5; }
  function onKeyUp(e) {
    keyupSeen = true;
    if (KEY[e.keyCode] !== 'ok' || !okHold) return;
    var h = okHold; okHold = null; clearTimeout(h.t);
    if (!h.done) { try { route('ok'); } catch (err) {} }
  }
  // the channel under the highlight where a long OK makes sense
  function longOkTarget() {
    var it = null;
    // 1.3.4: in the player itself (nothing open) a held OK is the menu of the playing channel; a short
    // OK still does what Settings → Плеер says (channel list / mini list / panel)
    if (S.screen === 'player' && !S.overlay && !rc.mode && S.playChannel) return S.playChannel;
    if (S.overlay === 'minilist') it = (S.miniList || [])[S.miniIndex];
    else if (S.screen === 'channels' && S.zone === 'list' && !S.moveCh && !S.moveCat && (!S.overlay || S.overlay === 'chanlist')) it = S.channels[S.chIndex];
    else if (S.screen === 'search' && !S.overlay && S.sZone === 'res') it = S.sRes && S.sRes[S.sIndex];
    else if (S.screen === 'home' && !S.overlay && !S.railFocus && S.hz > 0) { var r = (S.homeRows || [])[S.hz - 1]; it = r && r.items[S.hx[S.hz] || 0]; }
    if (it && (it.pr || it.live)) it = it.c;
    return it && it.uid ? it : null;
  }
  // 1.3.3: the category under the highlight (folders, the categories column, Главная) — not «Избранное» / «Все»
  function longOkCat() {
    var gi = -1;
    if (S.overlay || S.moveCat || S.railFocus) return -1;
    if (S.screen === 'folders' && S.fZone === 'grid') gi = S.groupIndex;
    else if (S.screen === 'channels' && isHub() && S.zone === 'cats') gi = S.groupIndex;
    else if (S.screen === 'home' && S.hz > 0) { var r = (S.homeRows || [])[S.hz - 1], it = r && r.items[S.hx[S.hz] || 0]; if (it && it.gr) gi = it.gi; }
    return gi >= 0 && S.groups[gi] && !isSpecialGid(S.groups[gi].id) ? gi : -1;
  }
  function openCatMenu(gi) {
    var gr = S.groups[gi]; if (!gr) return;
    S.chMenu = { gr: gr, gi: gi, prev: S.overlay, i: 0, home: S.screen === 'home' }; S.overlay = 'chmenu';
    renderChMenu();
  }
  function hideCat(gr) {
    var h = Store.get('hiddenCats') || {}; h[String(gr.id)] = gr.title; Store.set('hiddenCats', h);
    if (!S.rawChans) S.rawChans = S.channelsAll.slice();
    var was = groupIndexById(gr.id), cur = currentGroup() && currentGroup().id === gr.id;
    reapplyHidden();
    if (cur) { S.groupIndex = Math.max(0, Math.min(was, S.groups.length - 1)); if (!S.groups[S.groupIndex]) S.groupIndex = ALL_IDX; filterChannels(); S.chIndex = 0; }
    toast(tr('cm_cathidden', gr.title));
  }
  // ---- channel menu: «В избранное» / «Скрыть канал»
  function openChMenu(c) {
    if (!c) return;
    S.chMenu = { c: c, prev: S.overlay, i: 0 }; S.overlay = 'chmenu';
    renderChMenu();
  }
  // 1.3.3: in «★ Избранное» the menu also has «Переместить» (same as the yellow key)
  function chMenuCanMove() { var m = S.chMenu; return !!(m && S.screen === 'channels' && !m.prev && !S.fromPlayer && S.channels.length > 1 && S.channels[S.chIndex] && S.channels[S.chIndex].uid === m.c.uid); }
  function chMenuItems() {
    if (S.chMenu.gr) {
      var gl = !!(Store.get('lockedCats') || {})[String(S.chMenu.gr.id)];
      return (S.chMenu.home ? [] : [['cmove', tr('cm_move')]]).concat([['clock', tr(gl ? 'cm_unlock' : 'cm_lockcat')], ['chide', tr('cm_hidecat')]]);
    }
    var c = S.chMenu.c, it = [['fav', Store.isFav(c.uid) ? tr('cm_unfav') : tr('cm_fav')], ['guide', tr('cm_guide')]];
    if (canStartOver(c)) it.push(['start', tr('cm_start')]);
    if (chMenuCanMove()) it.push(['move', tr('cm_move')]);
    if (!c.adult) it.push(['lock', tr((Store.get('locked') || {})[c.uid] ? 'cm_unlock' : 'cm_lock')]);
    it.push(['hide', tr('cm_hide')]);
    return it;
  }
  function renderChMenu() {
    var old = document.querySelector('.dialog.chmenu'); if (old) old.remove();
    var m = S.chMenu, dlg = UI.el('div', 'dialog chmenu'), box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(m.gr ? m.gr.title : m.c.name)));
    chMenuItems().forEach(function (x, i) {
      var d = UI.el('div', 'dlg-item' + (i === m.i ? ' focus' : ''), '<b class="cmi">' + (CM_ICON[x[0]] || '⊘') + '</b><span>' + UI.esc(x[1]) + '</span>');
      d.dataset.i = i; box.appendChild(d);
    });
    box.appendChild(UI.el('div', 'hint cmhint', UI.esc(tr('cm_hint'))));
    dlg.appendChild(box); document.body.appendChild(dlg);
  }
  var CM_ICON = { fav: UI.ICON.fav, guide: UI.ICON.guide, start: UI.ICON.restart, move: UI.ICON.sort, cmove: UI.ICON.sort, lock: UI.ICON.lock, clock: UI.ICON.lock, hide: '⊘', chide: '⊘' };
  // «Смотреть с начала»: a programme is on air now and the channel has archive
  function canStartOver(c) { var i = c && c.haveArchive && c.href && EPG.nowSync(c); return !!(i && i.now && i.now.start < Date.now()); }
  // lock / unlock: the PIN is asked first (a new one is set if there is none yet)
  function toggleLock(key, id, label) {
    var m = Store.get(key) || {}, on = !!m[id];
    var go = function () { var m2 = Store.get(key) || {}; if (on) delete m2[id]; else m2[id] = 1; Store.set(key, m2); toast(tr(on ? 'cm_unlocked' : 'cm_locked', label)); redrawAfterMenu(); };
    if (!Store.get('pin')) { setPinFlow(go); return; }
    promptPin(go);
  }
  function closeChMenu() { var d = document.querySelector('.dialog.chmenu'); if (d) d.remove(); S.overlay = S.chMenu ? S.chMenu.prev : null; S.chMenu = null; }
  function chMenuKey(k) {
    var m = S.chMenu, n = chMenuItems().length;
    if (k === 'up' || k === 'down') { m.i = (m.i + (k === 'up' ? -1 : 1) + n) % n; renderChMenu(); }
    else if (k === 'ok') {
      var act = chMenuItems()[m.i][0], c = m.c;
      closeChMenu();
      if (act === 'cmove') { S.groupIndex = m.gi; filterChannels(); startMoveCat(); if (S.screen === 'folders') showFolders(); else showChannels(); return; }
      if (act === 'chide') { hideCat(m.gr); redrawAfterMenu(); return; }
      if (act === 'clock') { toggleLock('lockedCats', String(m.gr.id), m.gr.title); return; }
      if (act === 'lock') { toggleLock('locked', c.uid, c.name); return; }
      if (act === 'guide') { if (S.screen === 'search') openGuideAt(c, 0, true); else { if (S.overlay === 'minilist') { clearTimeout(miniTimer); S.overlay = null; } openGuide(c); } return; }
      if (act === 'start') { var ni = EPG.nowSync(c); if (S.overlay === 'minilist') { clearTimeout(miniTimer); S.overlay = null; } if (ni && ni.now) { if (S.screen === 'search') { S.groupIndex = ALL_IDX; filterChannels(); } S.chIndex = indexInList(c); playChannel(c, ni.now.start); } return; }
      if (act === 'move') { startMoveCh(); return; }
      if (act === 'fav') { var on = Store.toggleFav(c.uid); toast(on ? tr('added_fav') : tr('removed_fav')); if (S.groups[FAV_IDX] && S.groups[FAV_IDX].fav) S.groups[FAV_IDX].count = favCount(); if (S.favMode) { filterChannels(); S.chIndex = Math.max(0, Math.min(S.chIndex, S.channels.length - 1)); } }
      else { hideChannel(c); }
      redrawAfterMenu();
    }
    else if (k === 'back') closeChMenu();
  }
  function redrawAfterMenu() {
    live.dirty = true;
    if (S.overlay === 'minilist') { S.miniList = channelsOfGroup(S.miniGroup); S.miniIndex = Math.min(S.miniIndex, Math.max(0, S.miniList.length - 1)); renderMini(); }
    else if (S.screen === 'channels') showChannels();
    else if (S.screen === 'search') { runSearch(); }
    else if (S.screen === 'home') showHome();
    else if (S.screen === 'folders') showFolders();
  }
  function notHidden(chans) { var h = Store.get('hidden') || {}; return chans.filter(function (c) { return !h[c.uid]; }); }
  function reapplyHidden() {
    var gid = currentGroup() ? currentGroup().id : null, fu = S.channels[S.chIndex] && S.channels[S.chIndex].uid;
    S.channelsAll = notHidden(S.rawChans || S.channelsAll);
    buildGroups();
    var gi = groupIndexById(gid); S.groupIndex = gi >= 0 ? gi : ALL_IDX;
    filterChannels();
    var ni = -1; for (var i = 0; i < S.channels.length; i++) if (S.channels[i].uid === fu) ni = i;
    S.chIndex = ni >= 0 ? ni : Math.min(S.chIndex, Math.max(0, S.channels.length - 1));
    if (S.playChannel) S.playIndex = indexInList(S.playChannel);
    if (S.cRes) S.cRes = S.cRes.filter(function (c) { return S.byUid[c.uid]; });
    if (S.pRes) S.pRes = S.pRes.filter(function (p) { return S.byUid[p.c.uid]; });
    S._byEpg = null;
  }
  function hideChannel(c) {
    var h = Store.get('hidden') || {}; h[c.uid] = c.name; Store.set('hidden', h);
    if (!S.rawChans) S.rawChans = S.channelsAll.slice();
    reapplyHidden(); toast(tr('cm_hidden', c.name));
  }
  // Settings → Плейлист → «Скрытые каналы»: OK on one shows it again
  function hidKey() { return S.hid && S.hid.cat ? 'hiddenCats' : 'hidden'; }
  function openHiddenList(cat) { S.hid = { i: 0, cat: !!cat }; S.overlay = 'hidlist'; renderHiddenList(); }
  function hiddenUids() { var h = Store.get(hidKey()) || {}; return Object.keys(h).sort(function (a, b) { return String(h[a]).localeCompare(String(h[b])); }); }
  function renderHiddenList() {
    var old = document.querySelector('.dialog.hidlist'); if (old) old.remove();
    var h = Store.get(hidKey()) || {}, uids = hiddenUids(), dlg = UI.el('div', 'dialog hidlist'), box = UI.el('div', 'box');
    box.appendChild(UI.el('h3', null, UI.esc(tr(S.hid.cat ? 'o_hidcats' : 'o_hidden'))));
    if (!uids.length) box.appendChild(UI.el('div', 'dlg-item', UI.esc(tr(S.hid.cat ? 'hidc_none' : 'hid_none'))));
    var first = Math.max(0, Math.min(S.hid.i - 4, uids.length - 9));
    uids.forEach(function (u, i) {
      if (i < first || i >= first + 9) return;
      var d = UI.el('div', 'dlg-item' + (i === S.hid.i ? ' focus' : ''), '<b class="cmi">⊘</b><span>' + UI.esc(h[u]) + '</span>'); d.dataset.i = i; box.appendChild(d);
    });
    box.appendChild(UI.el('div', 'hint cmhint', UI.esc(tr(S.hid.cat ? 'hidc_hint' : 'hid_hint'))));
    dlg.appendChild(box); $app.appendChild(dlg);
  }
  function hidListKey(k) {
    var uids = hiddenUids(), n = uids.length;
    if (k === 'back' || !n) { if (k === 'back' || k === 'ok') { var d = document.querySelector('.dialog.hidlist'); if (d) d.remove(); S.overlay = null; renderSettingsOpts(); } return; }
    if (k === 'up') { S.hid.i = Math.max(0, S.hid.i - 1); renderHiddenList(); }
    else if (k === 'down') { S.hid.i = Math.min(n - 1, S.hid.i + 1); renderHiddenList(); }
    else if (k === 'ok') {
      var h = Store.get(hidKey()) || {}, u = uids[S.hid.i], name = h[u]; delete h[u]; Store.set(hidKey(), h);
      if (S.rawChans || S.hid.cat) reapplyHidden();
      toast(tr('hid_shown', name)); S.hid.i = Math.min(S.hid.i, n - 2 < 0 ? 0 : n - 2); renderHiddenList();
    }
  }
  function route(k) {
    if ((k === 'play' || k === 'playpause') && S.bgActive && !S.overlay && !S.moveCh && S.screen !== 'player') { returnToChannel(); return; }
    // 1.1.2: while the channel plays in the background the blue key returns to it (menus with the key hint)
    if (k === 'blue' && S.bgActive && S.playChannel && !S.overlay && !S.moveCh && /^(folders|channels|home)$/.test(S.screen)) { returnToChannel(); return; }
    if (S.overlay === 'pick') return pickKey(k);
    if (S.overlay === 'catedit') return catEditKey(k);
    if (S.overlay === 'chmenu') return chMenuKey(k);
    if (S.overlay === 'hidlist') return hidListKey(k);
    if (S.railFocus && isHub() && S.screen !== 'player' && !S.overlay) return railKey(k);
    if (S.screen === 'home' && !S.overlay) return homeKey(k);
    if (S.screen === 'search' && S.overlay !== 'guide') return searchKey(k);
    // global overlays first
    if (S.overlay === 'confirm') return pinKey(k);
    if (S.overlay === 'pinset') return pinSetKey(k);
    if (S.overlay === 'confirm2') return confirm2Key(k);
    if (S.overlay === 'urlin') return urlInKey(k);
    if (S.overlay === 'phone') return phoneKey(k);
    if (S.overlay === 'audio') return audioKey(k);
    if (S.overlay === 'guide') return guideKey(k);
    switch (S.screen) {
      case 'playlists': return playlistsKey(k);
      case 'folders': return foldersKey(k);
      case 'channels':
        if (S.overlay === 'chanlist') { // overlay over player
          chanlistAutoHide();
          if (k === 'back') { closeChannelOverlay(); return; }
          if (k === 'ok' && S.zone === 'list' && S.channels[S.chIndex]) { S.overlay = null; S.fromPlayer = false; playChannel(S.channels[S.chIndex]); return; }
        }
        return channelsKey(k);
      case 'player': return playerKey(k);
      case 'settings':
        if (S.overlay === 'guide') return guideKey(k);
        return settingsKey(k);
      default: return;
    }
  }

  // ============================================================== pointer (LG Magic Remote / mouse)
  // 1.0.4: hover moves the focus, click = OK, wheel = ▲ ▼. Every target maps onto the same state
  // the remote keys use, so both can be mixed freely.
  function idxIn(el, sel) {
    var p = el.parentNode; if (!p) return -1;
    var all = p.querySelectorAll(':scope > ' + sel);
    for (var i = 0; i < all.length; i++) if (all[i] === el) return i;
    return -1;
  }
  var lastPick = '';
  function pointerPick(target, click, ev) {
    var rb = target && target.closest && target.closest('.rc-b');
    if (rb && rc.mode === 'fail') { rc.btn = +rb.dataset.b; if (click) rcFailKey('ok'); else rcOverlay('fail'); return; }
    var el, i;
    var C = function (sel) { el = target.closest ? target.closest(sel) : null; return el; };
    // dialogs
    if (S.overlay === 'urlin') {
      if (C('.key')) { S.urlR = +el.getAttribute('data-r'); S.urlC = +el.getAttribute('data-c'); renderUrlInput(); if (click) route('ok'); return; }
      if (click && !C('.box')) route('back');
      return;
    }
    if (S.overlay === 'audio' || S.overlay === 'confirm2' || S.overlay === 'confirm') {
      if (C('.dlg-item')) {
        i = idxIn(el, '.dlg-item');
        if (S.overlay === 'audio') { if (S.audioIndex !== i) { S.audioIndex = i; renderAudioDialog(); } }
        if (click) route('ok'); return;
      }
      if (C('.dlg-btn')) {
        if (S.overlay === 'confirm2') { var yes = idxIn(el, '.dlg-btn') === 1; if (S.confirmYes !== yes) route('left'); }
        if (click) route('ok'); return;
      }
      if (click && !C('.box')) route('back');
      return;
    }
    if (S.overlay === 'guide') {
      if (C('.gi')) {
        var items = document.querySelectorAll('#scroller .gi'); i = Array.prototype.indexOf.call(items, el);
        if (i >= 0 && i !== S.guideIndex) { var d = i - S.guideIndex, k = d > 0 ? 'down' : 'up'; for (var n = Math.abs(d); n > 0; n--) guideKey(k); }
        if (click) route('ok'); return;
      }
      if (C('.dtab')) { if (click) { S.guideDay = +el.dataset.d || 0; S.guideIndex = 0; renderGuide(); } return; }
      if (click && C('.pillbtn')) { route('back'); }
      return;
    }
    if (click && C('.topbar .backchip')) { returnToChannel(); return; }
    if (C('.rail .ri')) { if (click) railGo(+el.dataset.i); return; }
    if (S.screen === 'home' && !S.overlay) {
      if (C('.hbtn')) { i = +el.dataset.x; if (S.hz !== 0 || S.hx[0] !== i) { S.hz = 0; S.hx[0] = i; showHome(); } if (click) homeOk(); return; }
      if (C('.hcard[data-r]')) { var hr = +el.dataset.r, hx = +el.dataset.x; if (click) { S.hz = hr; S.hx[hr] = hx; homeOk(); } return; }
      return;
    }
    if (S.screen === 'channels' && C('.hcat[data-i]')) {
      if (click) { i = +el.dataset.i; S.groupIndex = i; filterChannels(); S.chIndex = 0; S.zone = 'cats'; showChannels(); }
      return;
    }
    if (S.overlay === 'minilist') {
      miniAutoHide();
      if (C('.mini .row[data-mi]')) {
        if (click) { S.miniIndex = +el.dataset.mi; miniPlay(S.miniIndex); }
      } else if (C('.mini-cats [data-d]')) { if (click && +el.dataset.d) miniSwitch(+el.dataset.d); }
      else if (click) route('back');
      return;
    }
    if (S.screen === 'search') { searchPointer(target, click); return; }
    switch (S.screen) {
      case 'playlists':
        if (C('.topbar .pillbtn')) {
          i = +el.dataset.idx;
          if (S.plZone !== 'btn' || S.plBtn !== i) { S.plZone = 'btn'; S.plBtn = i; showPlaylists(); }
          if (click) route('ok'); return;
        }
        if (C('.pl-item')) {
          i = idxIn(el, '.pl-item');
          if (S.plZone !== 'list' || S.plIndex !== i) { S.plZone = 'list'; S.plIndex = i; showPlaylists(); }
          if (click) route('ok');
        }
        return;
      case 'folders':
        if (C('.topbar .pillbtn')) {
          i = +el.dataset.idx;
          if (S.fZone !== 'buttons' || S.fBtn !== i) { S.fZone = 'buttons'; S.fBtn = i; applyFolderZone(); }
          if (click) activateFolderButton(i); return;
        }
        if (C('.vi[data-i]')) {
          i = +el.dataset.i;
          if (S.fZone !== 'grid') { S.fZone = 'grid'; applyFolderZone(); }
          if (S.groupIndex !== i) { S.groupIndex = i; if (S.fg) S.fg.setFocus(i); }
          if (click) route('ok');
        }
        return;
      case 'channels':
        if (C('.topbar .pillbtn')) {
          i = +el.dataset.idx;
          if (S.zone !== 'buttons' || S.btnIndex !== i) { S.zone = 'buttons'; S.btnIndex = i; applyZone(); }
          if (click) route('ok'); return;
        }
        if (C('.tab')) {
          if (click) { i = idxIn(el, '.tab'); if (i !== S.groupIndex) { S.zone = 'tabs'; switchGroup(i - S.groupIndex); } }
          return;
        }
        if (C('.vi[data-i]') && el.closest('.chlist, .tiles')) {
          i = +el.dataset.i;
          if (S.zone !== 'list' || S.chIndex !== i) { S.zone = 'list'; S.chIndex = i; applyZone(); afterChMove(); }
          if (click) route('ok');
        }
        return;
      case 'player':
        if (C('.osd-top .pillbtn')) {
          i = idxIn(el, '.pillbtn');
          if (S.osdZone !== 'topbtn' || S.osdBtn !== i) { S.osdZone = 'topbtn'; S.osdBtn = i; S.seekEdit = false; renderPlayer(); }
          autoHideOsd(); if (click) osdTopAction(i); return;
        }
        if (C('.pb-chan') || C('.pb-play')) {
          var z = el.classList.contains('pb-chan') ? 'chan' : 'play';
          if (S.osdZone !== z) { S.osdZone = z; S.seekEdit = false; renderPlayer(); }
          autoHideOsd(); if (click) route('ok'); return;
        }
        if (C('.pb-zap')) {
          var zz = el.classList.contains('zprev') ? 'zprev' : 'znext';
          if (S.osdZone !== zz) { S.osdZone = zz; S.seekEdit = false; renderPlayer(); }
          autoHideOsd(); if (click) zapOsd(zz); return;
        }
        if (C('.pb-start')) {
          if (S.osdZone !== 'start') { S.osdZone = 'start'; S.seekEdit = false; renderPlayer(); }
          autoHideOsd(); if (click) startOver(); return;
        }
        if (C('.pb-live')) {
          if (S.osdZone !== 'live') { S.osdZone = 'live'; S.seekEdit = false; renderPlayer(); }
          autoHideOsd(); if (click) goLive(); return;
        }
        if (C('.pb-seek')) {
          if (S.osdZone !== 'seek') { S.osdZone = 'seek'; renderPlayer(); }
          autoHideOsd();
          if (click) { var tr2 = document.querySelector('#pbSeek .track'); if (tr2) { var r = tr2.getBoundingClientRect(); seekToFrac((ev.clientX - r.left) / (r.width || 1)); } }
          return;
        }
        if (click) { if (S.osd) { S.osd = false; renderPlayer(); } else showOsd(); }
        return;
      case 'settings':
        if (C('.topbar .pillbtn')) { if (click) backFromSettings(); return; }
        if (C('.set-item')) {
          i = idxIn(el, '.set-item');
          if (click || S.settingsZone !== 'menu' || S.settingsSec !== i) {
            if (S.settingsSec !== i) S.settingsOpt = 0;
            S.settingsZone = 'menu'; S.settingsSec = i; showSettings();
          }
          return;
        }
        if (C('.opt')) {
          i = idxIn(el, '.opt'); var op = (S._opts || [])[i];
          if (S.settingsZone !== 'opts' || S.settingsOpt !== i) { S.settingsZone = 'opts'; S.settingsOpt = i; showSettings(); }
          if (click && op) {
            var arr = target.closest('.arr');
            if (arr) changeOption(op, arr.textContent.indexOf('◀') >= 0 ? -1 : 1);
            else if (op.val === '' || op.k === 'catSort') activateOption(op);
            else if (!op.info) changeOption(op, 1);
          }
        }
        return;
    }
  }
  // 1.0.5 flicker fix: when the list scrolls under a resting (or hidden) Magic Remote cursor, Chromium
  // sends mouseover/mousemove at the same screen point and the hover stole the focus back. Hover now
  // counts only when the pointer really moved, is visible, and no remote key was pressed just before.
  // 1.2.4: start-up background work (fresh channel list check, third-party EPG) waits until the
  // remote has been quiet for a moment, so it never lands in the middle of scrolling
  function whenIdle(fn, quiet) {
    quiet = quiet || 1200;
    (function chk() { var w = quiet - (Date.now() - keyAt); if (w > 0) setTimeout(chk, Math.max(200, w)); else fn(); })();
  }
  g.whenIdle = whenIdle;
  var keyAt = 0, ptrX = -1, ptrY = -1, ptrMovedAt = 0, cursorHidden = false;
  function onMove(e) {
    if (e.screenX === ptrX && e.screenY === ptrY) return;
    var first = ptrX < 0;
    ptrX = e.screenX; ptrY = e.screenY;
    if (first) return;
    ptrMovedAt = Date.now(); cursorHidden = false;
    if (Date.now() - keyAt < 600) return;
    onPointer(e, false);
  }
  function onPointer(e, click) {
    var t = e.target; if (!t || !t.closest) return;
    if (!click) {
      if (cursorHidden || Date.now() - keyAt < 600 || Date.now() - ptrMovedAt > 300) return;
      // hover: act only when the pointer is over a different item than last time
      var it = t.closest('.ri,.hbtn,.dlg-item,.dlg-btn,.gi,.pillbtn,.pl-item,.vi,.tab,.pb-chan,.pb-play,.pb-zap,.pb-start,.pb-seek,.pb-live,.set-item,.opt,.fld,.mini .row');
      var key = it ? (it.className.split(' ')[0] + ':' + (it.dataset.i || it.dataset.idx || idxIn(it, '.' + it.className.split(' ')[0]))) : '';
      if (!it || key === lastPick) return;
      lastPick = key;
    }
    try { pointerPick(t, click, e); } catch (err) { if (g.console) console.error(err); }
  }
  var wheelAt = 0;
  function onWheel(e) {
    var now = Date.now(); if (now - wheelAt < 90) return; wheelAt = now;
    if (S.screen === 'player' && !S.overlay) return;
    route(e.deltaY > 0 ? 'down' : 'up');
  }

  // ============================================================== boot
  function boot() {
    document.body.classList.add('splash');
    try { document.getElementById('splashVer').textContent = 'v' + g.APP_VERSION; } catch (e) {}
    setTimeout(hideSplash, 20000);   // never hang on the splash
    Store.load();
    g.I18N.setLang(Store.get('lang') || 'ru');
    applyTheme();
    document.addEventListener('keydown', onKey, false);
    document.addEventListener('keyup', onKeyUp, false);
    document.addEventListener('mousemove', onMove, false);
    document.addEventListener('mousemove', bgIdleReset, false);
    document.addEventListener('mouseover', function (e) { if (e.screenX !== ptrX || e.screenY !== ptrY) onMove(e); }, false);
    // webOS: the Magic Remote cursor disappears when the arrow keys are used
    document.addEventListener('cursorStateChange', function (e) { var v = e.detail && e.detail.visibility; cursorHidden = (v === false); if (cursorHidden) lastPick = ''; }, false);
    document.addEventListener('keydown', function () { lastPick = ''; }, true);
    document.addEventListener('click', function (e) { onPointer(e, true); }, false);
    document.addEventListener('wheel', onWheel, { passive: true });
    EPG.onStatus(onEpgStatus);
    document.addEventListener('visibilitychange', function () {
      // 1.2.7: Home pressed (app sent to the background) — close the app after 6 s, unless the
      // user comes back before that
      clearTimeout(S.hideCloseT); S.hideCloseT = null;
      if (document.hidden) S.hideCloseT = setTimeout(function () {
        if (!document.hidden) return;
        try { stopVideo(); } catch (e) {}
        try { g.close(); } catch (e) {}
      }, 6000);
      if (document.hidden) {
        if ((S.screen === 'player' || S.bgActive) && videoActive() && !$video.paused) { S.hiddenPaused = true; try { $video.pause(); } catch (e) {} }
      } else if (S.hiddenPaused) {
        // back from the LG home screen: live channels continue live, archive/files where they were
        S.hiddenPaused = false;
        if (!videoActive()) return;
        if (!isFile() && !S.archiveStart) { S.pauseAt = 0; playAt(Date.now()); }
        else { try { var p = $video.play(); if (p && p.catch) p.catch(function () {}); } catch (e) {} }
      }
    });
    // 1.0.6: appinfo "handlesRelaunch" — webOS hands the icon click to the running app, which must
    // bring itself to the front (before, nothing happened until the system closed the app)
    document.addEventListener('webOSRelaunch', function () {
      clearTimeout(S.hideCloseT); S.hideCloseT = null;
      try { if (g.PalmSystem && g.PalmSystem.activate) g.PalmSystem.activate(); } catch (e) {}
    }, true);
    setInterval(checkPlaylistRefresh, 5 * 60000);
    // relaunch handler (webOS): keep running
    startApp();
  }
  // ---- playlist auto-refresh (Settings → Плейлист): reload the channels quietly, keep the focus
  function checkPlaylistRefresh() {
    // third-party EPG: download again once the chosen interval has passed (Settings → Сторонний EPG)
    var e = EPG.extInfo(), iv = (Store.get('epgInterval') || 12) * 3600000;
    if (S.channelsAll.length && e.loadedAt && !e.busy && Date.now() - e.loadedAt > iv) EPG.loadExternal(S.channelsAll, true);
    if (S.curPlaylist && S.curPlaylist.local && !S.plRefreshing) localRefreshIfDue(S.curPlaylist, false);
  }
  // a new channel list for the playlist being watched: keep the category, the highlight and the video
  function applyFreshChannels(pl, chans) {
    {
      var same = false; try { same = JSON.stringify(chans) === JSON.stringify(S.rawChans || S.channelsAll); } catch (e) {}
      if (same) return;
      var gid = currentGroup() ? currentGroup().id : null, focusUid = S.channels[S.chIndex] && S.channels[S.chIndex].uid;
      S.rawChans = chans; S.channelsAll = notHidden(chans);
      buildGroups();
      var gi = groupIndexById(gid); S.groupIndex = gi >= 0 ? gi : ALL_IDX;
      filterChannels();
      if (S.playChannel && S.byUid[S.playChannel.uid]) { S.playChannel.href = S.byUid[S.playChannel.uid].href; S.playIndex = indexInList(S.playChannel); }
      if (focusUid && S.byUid[focusUid]) S.chIndex = indexInList(S.byUid[focusUid]);
      if (S.screen === 'channels' && !S.overlay) showChannels();
      else if (S.screen === 'folders') showFolders();
      else if (S.screen === 'home' && !S.overlay) scheduleHome();
      EPG.loadExternal(S.channelsAll);
    }
  }
  g.APP_VERSION = '1.5.3';
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})(window);
