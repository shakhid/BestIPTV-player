/* EPG manager. The guide is XMLTV (the playlist's url-tvg addresses and the third-party sources from
 * the settings), loaded by the background service (bestiptv.tv.service) and matched by channel name /
 * tvg-id. The «main» guide layer below (per-channel, by epgId) is kept for channels that bring their own
 * guide id; playlist channels have epgId 0 and take the XMLTV guide directly. Programmes from XMLTV
 * carry the orange «EPG» badge. Mirrors bestiptv/extepg.py + mainwindow.epg_fetch. */
(function (g) {
  'use strict';

  var PLACEHOLDER = new RegExp('^[^0-9a-zа-яё]*(?:' +
    '(?:no\\s+)?epg(?:\\s+(?:data|info(?:rmation)?))?(?:\\s+(?:not\\s+)?(?:found|available|missing|unavailable))?' +
    '|no\\s+(?:program(?:me)?|programs|programmes|information|info|data|epg|schedule)(?:\\s+\\w+)?' +
    '|(?:program(?:me)?|schedule|information)\\s+(?:not\\s+)?(?:found|available|unavailable)' +
    '|n\\s*/\\s*a|tba|tbd|unknown|none|null|-+' +
    '|нет\\s+(?:программы|программ|данных|информации|epg|телепрограммы)' +
    '|программа\\s+(?:отсутствует|не\\s+найдена|недоступна)|нет|—' +
    ')[^0-9a-zа-яё]*$', 'i');
  function isPlaceholder(t) { t = String(t || '').replace(/\s+/g, ' ').trim(); return !t || PLACEHOLDER.test(t); }

  // 1.1.8: «Дней назад» may be 0 (before, `|| 1` turned 0 into 1)
  function backDays() { var v = g.Store.get('backDays'); return v == null || isNaN(v) ? 1 : Math.max(0, Math.min(7, +v)); }
  function fwdDays() { var v = g.Store.get('fwdDays'); return v == null || isNaN(v) ? 3 : Math.max(1, Math.min(7, +v)); }
  var mainCache = {};     // epgId -> [{start,stop,title,desc}]  (ms, placeholders dropped)
  var mainPending = {};   // epgId -> [cb]
  var extCache = {};     // uid -> [{start,stop,title,desc}]
  var extMatched = {};   // uid -> true (channel found in a third-party source)
  var extLoaded = false;
  var statusListeners = [];

  function tshiftMs() { return (g.Store ? (g.Store.get('tshift') || 0) : 0) * 3600000; }
  function effNow() { return Date.now() - tshiftMs(); }

  function currentIn(arr) {
    if (!arr) return null;
    var n = effNow();
    for (var i = 0; i < arr.length; i++) if (arr[i].start <= n && n < arr[i].stop) return arr[i];
    return null;
  }
  function nextIn(arr, afterTs) {
    if (!arr) return null;
    if (afterTs) { for (var j = 0; j < arr.length; j++) if (arr[j].start >= afterTs) return arr[j]; return null; }
    var n = effNow();
    for (var i = 0; i < arr.length; i++) if (arr[i].start > n) return arr[i];
    return null;
  }

  // ---- main guide (lazy per channel, by epgId) --------------------------------
  // Requests go through a small queue (max 4 at once) so scrolling a big list never floods the
  // TV with hundreds of parallel calls; the focused channel jumps the queue (urgent).
  // 1.2.4: two kinds of request. «lite» (list rows, mini list, home, EPG pane) asks only today ±1
  // day and keeps no descriptions; «full» (guide, archive seek, deep archive in the pane) asks the
  // whole «Дней назад/вперёд» range. Before, every row scrolled past pulled 7+ days with long
  // descriptions (hundreds of KB parsed twice on the TV's main thread, all kept in memory), which
  // froze the channel list. Both caches are size-capped (oldest dropped first).
  var liteCache = {}, liteOrder = [], LITE_MAX = 300, FULL_MAX = 30, fullOrder = [];
  var queue = [], inFlight = 0, MAX_INFLIGHT = 4;
  function qkey(id, lite) { return lite ? 'L' + id : String(id); }
  function cached(id, lite) { return mainCache[id] || (lite ? liteCache[id] : null); }
  function remember(cache, order, max, id, val) {
    if (!cache[id]) order.push(id);
    cache[id] = val;
    while (order.length > max) delete cache[order.shift()];
  }
  function pump() {
    while (inFlight < MAX_INFLIGHT && queue.length) {
      var k = queue.shift(), lite = k.charAt(0) === 'L', id = lite ? k.slice(1) : k;
      if (cached(id, lite)) { flush(k, cached(id, lite)); continue; }
      inFlight++;
      request(id, lite);
    }
  }
  function flush(k, out) {
    var cbs = mainPending[k] || []; delete mainPending[k];
    for (var j = 0; j < cbs.length; j++) try { cbs[j](out); } catch (e) {}
  }
  // a failed request (no network, a time-out) is NOT remembered as «no programme»: it is retried later
  var mainFail = {}, FAIL_RETRY = 10000;
  // the main guide of a channel by its epgId; this build has no such source (playlist channels carry
  // epgId 0), so the answer is always empty
  function mainGuide(epgId, fwd, back, cb) { setTimeout(function () { cb(null, []); }, 0); }
  function request(epgId, lite) {
    var fwd = fwdDays(), back = backDays();
    if (lite) { fwd = Math.min(fwd, 1); back = Math.min(back, 1); }
    mainGuide(epgId, fwd, back, function (err, progs) {
      inFlight--;
      // an error answer (err.apiError) means «no programme» and is remembered; only a failed transport
      // (network, time-out) is retried later
      if (err && !err.apiError) { mainFail[epgId] = Date.now(); flush(qkey(epgId, lite), null); pump(); return; }
      if (err) progs = [];
      delete mainFail[epgId];
      var out = [];
      if (!err && progs) {
        for (var i = 0; i < progs.length; i++) {
          var p = progs[i]; if (isPlaceholder(p.title)) continue;
          out.push(lite ? { title: p.title, start: p.start, stop: p.stop } : p);
        }
      }
      if (lite) remember(liteCache, liteOrder, LITE_MAX, String(epgId), out);
      else {
        remember(mainCache, fullOrder, FULL_MAX, String(epgId), out);
        if (liteCache[epgId]) { delete liteCache[epgId]; liteOrder.splice(liteOrder.indexOf(String(epgId)), 1); }
      }
      indexProgs(epgId, out);
      flush(qkey(epgId, lite), out);
      pump();
    });
  }

  // ---- 1.3.2: search through the programme guide ------------------------------------------
  // Every guide that arrives also goes into a compact index (start, stop, title; only what has not
  // ended yet). Search screen: indexWeek() asks the main guide for 7 days ahead of the sport / film /
  // favourite channels in the background; the third-party guide is searched by the service.
  var sIdx = {}, sIdxOrder = [], SIDX_MAX = 500, sIdxSeen = {}, wq = [], wIn = 0;
  function norm(t) { return String(t || '').toLowerCase().replace(/ё/g, 'е'); }
  function indexProgs(epgId, arr) {
    if (!arr || !arr.length) return;
    var now = Date.now(), old = sIdx[epgId], keep = {}, out = [];
    function put(p) { if (p.stop > now && !keep[p.start]) { keep[p.start] = 1; out.push([p.start, p.stop, p.title]); } }
    arr.forEach(put);
    if (old) old.forEach(function (x) { put({ start: x[0], stop: x[1], title: x[2] }); });
    out.sort(function (a, b) { return a[0] - b[0]; });
    remember(sIdx, sIdxOrder, SIDX_MAX, String(epgId), out);
  }
  function indexWeek(ids, onEach) {
    ids.forEach(function (id) { if (id && !sIdxSeen[id]) { sIdxSeen[id] = 1; wq.push(id); } });
    (function pumpW() {
      while (wIn < 2 && wq.length) {
        var id = wq.shift(); wIn++;
        (function (id) {
          var go = function () {
            mainGuide(id, 7, 0, function (err, progs) {
              wIn--;
              if (!err && progs) indexProgs(id, progs.filter(function (p) { return !isPlaceholder(p.title); }));
              if (onEach) try { onEach(id); } catch (e) {}
              pumpW();
            });
          };
          if (g.whenIdle) g.whenIdle(go, 500); else go();
        })(id);
      }
    })();
  }
  function indexPending() { return wq.length + wIn; }
  // words: lower-case words, all must be in the title. cb({main:[{epgId,start,stop,title}], ext:[{uid,...}]})
  function searchProgs(words, cb) {
    var now = effNow(), res = { main: [], ext: [] };
    function hit(t) { t = norm(t); for (var i = 0; i < words.length; i++) if (t.indexOf(words[i]) < 0) return false; return true; }
    for (var id in sIdx) if (sIdx.hasOwnProperty(id)) sIdx[id].forEach(function (x) { if (x[1] > now && hit(x[2])) res.main.push({ epgId: id, start: x[0], stop: x[1], title: x[2] }); });
    for (var u in extCache) if (extCache.hasOwnProperty(u) && extCache[u]) extCache[u].forEach(function (p) { if (p.stop > now && hit(p.title)) res.ext.push({ uid: u, start: p.start, stop: p.stop, title: p.title }); });
    if (!extLoaded || ext.mode === 'app' || ext.svc !== 'ok' || !g.Luna.hasBridge) { cb(res); return; }
    g.Luna.svc('search', { words: words, from: now, max: 400 }, function (err, o) {
      if (!err && o && o.hits) o.hits.forEach(function (h) { res.ext.push({ uid: h[0], start: h[1], stop: h[2], title: h[3] }); });
      cb(res);
    });
  }
  // lite = true: today ±1 day without descriptions is enough (a full entry also satisfies it)
  function fetchMain(epgId, cb, urgent, lite) {
    if (!epgId) { if (cb) cb([]); return; }
    var c = cached(epgId, lite); if (c) { if (cb) cb(c); return; }
    if (mainFail[epgId] && Date.now() - mainFail[epgId] < FAIL_RETRY) { if (cb) cb(null); return; }
    var k = qkey(epgId, lite);
    if (mainPending[k]) {
      if (cb) mainPending[k].push(cb);
      if (urgent) { var qi = queue.indexOf(k); if (qi > 0) { queue.splice(qi, 1); queue.unshift(k); } }
      return;
    }
    mainPending[k] = cb ? [cb] : [];
    if (urgent) queue.unshift(k); else queue.push(k);
    pump();
  }
  // drop queued (not yet started) background requests, e.g. after the list scrolled away
  function trimQueue(keep) {
    var kk = {}; (keep || []).forEach(function (id) { kk[id] = 1; });
    queue = queue.filter(function (k) {
      var id = k.charAt(0) === 'L' ? k.slice(1) : k;
      if (kk[id]) return true;
      var cbs = mainPending[k]; delete mainPending[k];
      if (cbs) for (var j = 0; j < cbs.length; j++) try { cbs[j](null); } catch (e) {}
      return false;
    });
  }
  function hasMain(epgId) { return !!(mainCache[epgId] || liteCache[epgId]); }
  function hasFull(epgId) { return !!mainCache[epgId]; }
  function clearMain() { mainCache = {}; liteCache = {}; liteOrder = []; fullOrder = []; }

  // ---- third-party fallback via service -------------------------------------
  // The status subscription is opened BEFORE asking the service to load: an open subscription
  // keeps the service process alive while it downloads (it can take minutes), and lets the
  // Settings screen show what is happening.
  var ext = {
    svc: 'unknown',        // unknown | ok | none (no service, e.g. desktop browser) | error
    svcError: '',
    busy: false, progress: '', loadedAt: 0, matched: 0,
    sources: {},           // id -> {ok, channels, matched, error, skipped}
    loadError: '', pulled: 0, wanted: 0, noSources: false
  };
  var curUids = [], curById = {}, extPending = {};
  // channels with no main guide (epgId 0, every playlist channel): their XMLTV guide is pulled up
  // front; the others only on demand, when the main guide has nothing for "now" (like Windows)
  function noIdUids() { return curUids.filter(function (u) { return curById[u] && !curById[u].epgId; }); }
  function extGet(uid, cb) {
    if (extCache[uid] !== undefined) { cb(extCache[uid]); return; }
    if (!extLoaded || ext.mode === 'app' || ext.svc !== 'ok' || !g.Luna.hasBridge) { cb(null); return; }
    if (extPending[uid]) { extPending[uid].push(cb); return; }
    extPending[uid] = [cb];
    g.Luna.svc('get', { keys: [uid] }, function (err, o) {
      var arr = null;
      if (!err && o && o.progs) {
        arr = o.progs[uid] ? o.progs[uid].map(function (p) { return { start: p[0], stop: p[1], title: p[2], desc: p[3] || '' }; }) : [];
        extCache[uid] = arr; if (arr.length) extMatched[uid] = true;
      }
      var cbs = extPending[uid] || []; delete extPending[uid];
      cbs.forEach(function (f) { try { f(arr); } catch (e) {} });
    });
  }

  // ---- fallback: load the XMLTV files inside the app when the service can't run
  // 1.0.4: the in-app result is kept in localStorage (compact, no descriptions) for 12 h, and a
  // load that was cut short by an app restart is not started again by itself (no restart loop).
  var IA_KEY = 'bestiptv.extepg', IA_RUN = 'bestiptv.extepg.running';
  function IA_TTL_() { return ((g.Store && g.Store.get('epgInterval')) || 12) * 3600000; }
  function iaLoadKey() { return g.Store.get('_epgLoadKey') || ''; }
  function iaRestore() {
    try {
      var d = JSON.parse(localStorage.getItem(IA_KEY) || 'null');
      if (!d || d.key !== iaLoadKey() || Date.now() - d.at > IA_TTL_()) return null;
      var cache = {};
      for (var u in d.p) if (d.p.hasOwnProperty(u)) cache[u] = d.p[u].map(function (x) { return { start: x[0], stop: x[1], title: x[2], desc: '' }; });
      return { cache: cache, at: d.at, sources: d.s || {} };
    } catch (e) { return null; }
  }
  function iaSave(cache, srcs) {
    try {
      var p = {}, now = Date.now();
      for (var u in cache) if (cache.hasOwnProperty(u)) p[u] = cache[u].filter(function (x) { return x.stop > now - 6 * 3600000; })
        .map(function (x) { return [x.start, x.stop, x.title.slice(0, 80)]; });
      var js = JSON.stringify({ key: iaLoadKey(), at: now, p: p, s: srcs });
      if (js.length < 2500000) localStorage.setItem(IA_KEY, js); else localStorage.removeItem(IA_KEY);
    } catch (e) { try { localStorage.removeItem(IA_KEY); } catch (e2) {} }
  }
  function loadInApp(force) {
    if (ext.mode === 'app' && (ext.busy || (ext.loadedAt && !force))) return;
    if (!g.XMLTV || !g.XMLTV.supported() || !curUids.length) return;
    var sources = g.Store.activeSources(); if (!sources.length) return;
    ext.mode = 'app';
    if (!force && g.whenIdle && !loadInApp._idle) {   // the saved copy can be 2.5 MB to parse
      loadInApp._idle = true; g.whenIdle(function () { loadInApp(force); }, 1500); return;
    }
    loadInApp._idle = false;
    if (!force) {
      var saved = iaRestore();
      if (saved) {
        extCache = saved.cache; extMatched = {}; var n0 = 0;
        for (var k0 in saved.cache) if (saved.cache.hasOwnProperty(k0)) { extMatched[k0] = true; n0++; }
        ext.busy = false; ext.matched = n0; ext.pulled = n0; ext.loadedAt = saved.at; ext.sources = saved.sources;
        extLoaded = true; fireStatus({ ext: ext, extPulled: true });
        return;
      }
      var run = +(localStorage.getItem(IA_RUN) || 0);
      if (run && Date.now() - run < 6 * 3600000) {
        // the previous in-app load never finished: the app was closed or restarted during it
        ext.busy = false; ext.loadError = g.I18N ? g.I18N.tr('e_restarted') : 'restarted';
        extLoaded = true; fireStatus({ ext: ext });
        return;
      }
    }
    try { localStorage.setItem(IA_RUN, String(Date.now())); } catch (e) {}
    ext.busy = true; ext.progress = ''; ext.sources = {}; ext.loadError = '';
    fireStatus({ ext: ext });
    var back = backDays(), fwd = fwdDays();
    var remaining = curUids.filter(function (u) { return curById[u] && curById[u].name; });
    var cache = {}, matchedN = 0, i = 0;
    (function next() {
      if (i >= sources.length || !remaining.length) {
        for (var j = i; j < sources.length; j++) ext.sources[sources[j].id] = { ok: true, skipped: true };
        extCache = cache; extMatched = {}; for (var k in cache) if (cache.hasOwnProperty(k)) extMatched[k] = true;
        ext.busy = false; ext.progress = ''; ext.matched = matchedN; ext.loadedAt = Date.now();
        extLoaded = true; ext.pulled = matchedN;
        try { localStorage.removeItem(IA_RUN); } catch (e) {}
        setTimeout(function () { iaSave(cache, ext.sources); }, 1500);   // after the UI has redrawn
        fireStatus({ ext: ext, extPulled: true });
        return;
      }
      var src = sources[i++];
      ext.progress = src.url; fireStatus({ ext: ext });
      var wanted = remaining.map(function (u) { return { key: u, name: curById[u].name }; });
      g.XMLTV.parseUrlBg(src.url, wanted, back, fwd, function (mb, n) {
        ext.progress = src.url + ' · ' + mb + ' MB · ' + n; fireStatus({ ext: ext });
      }, function (err, r) {
        if (err) ext.sources[src.id] = { ok: false, error: String(err.message || err) };
        else {
          var n = 0;
          for (var key in r.matched) if (r.matched.hasOwnProperty(key)) { cache[key] = r.progs[key] || []; n++; }
          matchedN += n;
          remaining = remaining.filter(function (u) { return !r.matched.hasOwnProperty(u); });
          ext.sources[src.id] = { ok: true, channels: r.channels, matched: n };
        }
        setTimeout(next, 0);
      });
    })();
  }
  var sub = null;
  // 1.3.5: no answer from the service in 15 s: say so (not «Проверка…» for ever); «Загрузить сейчас»
  // then loads the guide inside the app. A late answer still switches back to the service.
  var SLOW_MS = 15000, slowTimer = null;
  function ensureSub() {
    if (sub || !g.Luna.hasBridge) return;
    if (!slowTimer && ext.svc === 'unknown') slowTimer = setTimeout(function () {
      if (ext.svc === 'unknown') { ext.svc = 'slow'; fireStatus({ ext: ext }); }
    }, SLOW_MS);
    sub = g.Luna.svcSub('status', {}, function (st) {
      if (!st) return;
      if (st.returnValue === false) {
        ext.svc = 'error'; ext.svcError = st.errorText || 'service error';
        sub = null; fireStatus({ ext: ext });
        loadInApp();
        return;
      }
      ext.svc = 'ok'; ext.svcError = '';
      var wasBusy = ext.busy;
      if (ext.mode === 'app') { fireStatus({ ext: ext }); return; }
      if (st.busy) startPing();
      ext.busy = !!st.busy; ext.progress = st.progress || '';
      ext.loadedAt = st.loadedAt || 0; ext.matched = st.matched || 0;
      ext.sources = st.status || {};
      if (!st.busy && st.loadedAt && (wasBusy || !extLoaded || st.loadedAt !== ext._pulledAt)) {
        ext._pulledAt = st.loadedAt;
        extLoaded = true; extCache = {}; extMatched = {}; extPending = {};
        pullExternal(noIdUids());
      }
      fireStatus({ ext: ext });
    });
  }
  // while the service downloads, poke it every 4 s: every request also resets its idle timer
  var pingTimer = null;
  function startPing() {
    if (pingTimer) return;
    pingTimer = setInterval(function () {
      if (!ext.busy || ext.mode === 'app' || ext.svc !== 'ok') { clearInterval(pingTimer); pingTimer = null; return; }
      g.Luna.svc('version', {}, function () {});
    }, 4000);
  }
  function loadExternal(channels, force) {
    var sources = g.Store.activeSources();
    ext.noSources = !sources.length;
    if (!g.Luna.hasBridge) { ext.svc = 'none'; extLoaded = true; fireStatus({ ext: ext }); return; }
    if (!sources.length) { extLoaded = true; fireStatus({ ext: ext }); return; }
    var names = {};
    (channels || []).forEach(function (c) { if (c && c.name) names[c.uid] = c.tvgId ? [c.tvgName || c.name, c.name, c.tvgId] : c.name; });   // 1.3.9: M3U tvg-id / tvg-name match too
    curUids = Object.keys(names);
    curById = {}; (channels || []).forEach(function (c) { if (c) curById[c.uid] = c; });
    ext.wanted = curUids.length;
    // 1.3.9: the key no longer holds the number of channels. The start shows the saved channel list
    // and a moment later the fresh one from the server (or a list with / without hidden channels): a
    // different count made the service download everything a second time after a restart. The service
    // itself now checks how many of the channels are new (see service.js doLoad).
    var loadKey = sources.map(function (s) { return s.url; }).join('|') + '#' + (backDays()) + '/' + (fwdDays()) + '#m2';   // #m2: every source is searched
    g.Store.set('_epgLoadKey', loadKey);
    if (force && ext.svc === 'slow') ext.mode = 'app';     // 1.3.5: the service does not answer
    if (ext.mode === 'app') { loadInApp(force); return; }
    ensureSub();
    ext.loadError = '';
    g.Luna.svc('load', {
      sources: sources, names: names,
      back: backDays(), fwd: fwdDays(),
      loadKey: loadKey, force: !!force, maxAge: ((g.Store.get('epgInterval')) || 12) * 3600000
    }, function (err, o) {
      if (err) {
        ext.loadError = String(err.message || err);
        if (/not.*(exist|found|running)|unknown|denied|permission/i.test(ext.loadError)) { ext.svc = 'error'; ext.svcError = ext.loadError; }
        loadInApp(force);
      } else if (o && o.started) { ext.busy = true; startPing(); }
      // 1.2.4: was pullExternal(all channels) — 800+ channels × 7 days with descriptions parsed in
      // one go right after start (the start-up freeze). Channels with a main guide ask the
      // service one by one only when it has nothing for «now» (nowSync → extGet).
      else if (o && o.fresh && ext.svc === 'ok' && !ext.busy && !ext.pulled) { ext._pulledAt = o.loadedAt || ext._pulledAt; pullExternal(noIdUids()); }
      fireStatus({ ext: ext });
    });
  }
  function pullExternal(uids) {
    if (!g.Luna.hasBridge) return;
    // 1.2.8 fix: even with nothing to pull up front, tell the screens the guide is ready, so rows
    // that had no main programme ask for the XMLTV one (they showed «—» since 1.2.7)
    if (!uids.length) { fireStatus({ ext: ext, extPulled: true }); return; }
    var i = 0, got = 0;
    // 1.2.4: small batches, a pause between them, and only while the remote is not in use
    function later(fn) { setTimeout(function () { if (g.whenIdle) g.whenIdle(fn, 800); else fn(); }, 150); }
    (function step() {
      var batch = uids.slice(i, i + 20); i += 20;
      if (!batch.length) { ext.pulled = got; fireStatus({ ext: ext, extPulled: true }); return; }
      g.Luna.svc('get', { keys: batch }, function (err, o) {
        if (err) { ext.loadError = String(err.message || err); }
        if (!err && o && o.progs) {
          for (var k in o.progs) {
            if (!o.progs.hasOwnProperty(k)) continue;
            extMatched[k] = true; got++;
            extCache[k] = o.progs[k].map(function (p) {
              return { start: p[0], stop: p[1], title: p[2], desc: p[3] || '' };
            });
          }
        }
        later(step);
      });
    })();
  }
  function fireStatus(st) { statusListeners.forEach(function (fn) { try { fn(st); } catch (e) {} }); }
  function onStatus(fn) { statusListeners.push(fn); }

  // ---- resolve a channel's programmes with fallback -------------------------
  // like Windows (extepg.fill_gaps): the third-party guide only FILLS the holes of the main guide
  // (programmes that do not overlap its own are added); the main guide's programmes are never replaced.
  // Programmes taken from the third-party guide carry ext: true (orange «EPG» badge).
  var SLACK = 60000;
  function markExt(arr) { return (arr || []).map(function (p) { return p.ext ? p : { start: p.start, stop: p.stop, title: p.title, desc: p.desc || '', ext: true }; }); }
  function fillGaps(primary, alt) {
    if (!primary || !primary.length) return (alt || []).slice();
    var out = primary.slice();
    (alt || []).forEach(function (p) {
      var a = p.start + SLACK, b = p.stop - SLACK;
      for (var i = 0; i < primary.length; i++) if (primary[i].start < b && primary[i].stop > a) return;
      out.push(p);
    });
    out.sort(function (x, y) { return x.start - y.start; });
    return out;
  }
  var mcache = {};       // uid -> last merge (the list rows ask many times a second)
  // (lite, arch: kept in the signature for the callers, no longer used)
  function merge(uid, main, ex, lite, arch) {
    var mc = mcache[uid];
    if (mc && mc.o === main && mc.e === ex) return mc.r;
    var o = main || [], e = ex && ex.length ? markExt(ex) : [];
    var r = !e.length ? o : (!o.length ? e : fillGaps(o, e));
    mcache[uid] = { o: main, e: ex, r: r };
    return r;
  }

  function result(progs) {
    if (!progs || !progs.length) return { source: 'none', progs: [], badge: false };
    var cur = currentIn(progs);
    return { source: cur && cur.ext ? 'ext' : 'main', progs: progs, badge: !!(cur && cur.ext) };
  }
  // cb({source:'main'|'ext'|'none', progs:[...], badge:bool}) — badge: «now» comes from the third-party guide
  function resolve(channel, cb, lite) {
    if (!channel.epgId) { extGet(channel.uid, function (ep) { cb(result(markExt(ep))); }); return; }
    fetchMain(channel.epgId, function (main) {
      extGet(channel.uid, function (ep) { cb(result(merge(channel.uid, main, ep, lite, !!channel.haveArchive))); });
    }, true, lite);
  }

  // synchronous best-effort "now/next" using whatever is cached (for list rows)
  function nowSync(channel) {
    var main = mainCache[channel.epgId] || liteCache[channel.epgId];
    var ex = extCache[channel.uid];
    if (ex === undefined && extLoaded && (!channel.epgId || main || mainFail[channel.epgId]) && !currentIn(main)) {
      // the main guide has nothing for now: ask for the XMLTV one
      extGet(channel.uid, function (arr) { if (arr && arr.length) fireStatus({ extUid: channel.uid }); });
    }
    var all = merge(channel.uid, main, ex, !mainCache[channel.epgId], !!channel.haveArchive);
    var cur = currentIn(all);
    if (cur) return { source: cur.ext ? 'ext' : 'main', badge: !!cur.ext, now: cur, next: nextIn(all, cur.stop) };
    return null;
  }

  function clearAll() { clearMain(); mcache = {}; mainFail = {}; extCache = {}; extMatched = {}; extLoaded = false; queue = []; mainPending = {}; extPending = {}; ext.pulled = 0; }

  g.EPG = {
    loadExternal: loadExternal, onStatus: onStatus, resolve: resolve, nowSync: nowSync,
    fetchMain: fetchMain, trimQueue: trimQueue, hasMain: hasMain, hasFull: hasFull, extInfo: function () { return ext; }, current: currentIn, next: nextIn, effNow: effNow,
    isPlaceholder: isPlaceholder, clearAll: clearAll, backDays: backDays, fwdDays: fwdDays,
    clearMain: clearMain, searchProgs: searchProgs, indexWeek: indexWeek, indexPending: indexPending, norm: norm,
    extMatchedCount: function () { return Object.keys(extMatched).length; },
    fillGaps: fillGaps, merge: merge, failedRecently: function (id) { return !!(mainFail[id] && Date.now() - mainFail[id] < FAIL_RETRY); },
    get extLoaded() { return extLoaded; }
  };
})(window);
