/*
 * Best IPTV for LG webOS: background service.
 *
 * 1) EPG (XMLTV, .xml or .xml.gz): the guide addresses written in the playlist (url-tvg) and the
 *    third-party sources from the settings. Sources are tried in order:
 *    a channel takes its programmes from the first source where its name matches (case, spaces,
 *    punctuation and HD/FHD/4K/+2 suffixes ignored). Files are parsed as a stream (they can be
 *    hundreds of MB); only the wanted channels within the "days back / days forward" window are
 *    kept. The result is cached on disk and refreshed every 12 hours.
 * 2) Playlists: fetches M3U links, lists / reads M3U files on USB sticks, and runs a small web page
 *    on the home network for sending a playlist from a phone.
 *
 * Written in ES5: older webOS TVs run Node.js 0.12.
 */
var Service = require('webos-service');
var http = require('http');
var https = require('https');
var zlib = require('zlib');
var fs = require('fs');
var path = require('path');
var urlmod = require('url');
var StringDecoder = require('string_decoder').StringDecoder;
var os = require('os');

var service = new Service('com.bestiptv.tv.service');

var MAX_AGE = 12 * 3600 * 1000;
var MAX_BYTES = 1200 * 1024 * 1024;      // unpacked size limit per file
var DESC_LIMIT = 160;              // keep memory low on the TV

// ------------------------------------------------------------------ state
var state = {
  busy: false,
  loadedAt: 0,
  loadKey: '',
  progs: {},          // channel key -> [[startMs, stopMs, title, desc], ...]
  match: {},          // channel key -> [sourceId, xmltvChannelId]
  status: {},         // sourceId -> {ok, channels, matched, error, when}
  names: {},          // 1.3.9: channel keys the last load looked for (key -> 1)
  progress: ''
};
var subscribers = {};

function cacheDir() {
  var dirs = [path.join(__dirname, 'cache'), '/tmp/com.bestiptv.tv'];
  for (var i = 0; i < dirs.length; i++) {
    try { fs.mkdirSync(dirs[i]); } catch (e) { /* exists */ }
    try {
      fs.writeFileSync(path.join(dirs[i], '.w'), '1');
      return dirs[i];
    } catch (e2) { /* not writable */ }
  }
  return null;
}
var CACHE = cacheDir();
// 1.3.5: the saved guide is two files. ext_meta.json is small (when, which sources, which channels
// matched) and is read at once, so the app gets an answer from `status` right away. ext_progs.txt has
// one line per channel, "key<TAB>[programmes as JSON]"; it is only split into lines when the guide is
// needed, and a line is parsed when its channel is asked for. Before 1.3.5 the whole guide was one
// JSON file (tens of MB) that had to be parsed before `status` answered: on the TV that took so long,
// or ran out of memory, that Settings showed «Проверка… ожидание ответа фоновой службы» for ever.
var META = CACHE ? path.join(CACHE, 'ext_meta.json') : null;
var PROGS = CACHE ? path.join(CACHE, 'ext_progs.txt') : null;
var SNAPSHOT = PROGS;
try { if (CACHE) fs.unlinkSync(path.join(CACHE, 'ext_snapshot.json')); } catch (e) { /* none: the old one-file guide */ }

function publicStatus() {
  return {
    returnValue: true, busy: state.busy, loadedAt: state.loadedAt, loadKey: state.loadKey,
    matched: Object.keys(state.match).length, status: state.status, progress: state.progress
  };
}

function notify() {
  var s = publicStatus();
  for (var k in subscribers) {
    if (subscribers.hasOwnProperty(k)) {
      try { subscribers[k].respond(s); } catch (e) { delete subscribers[k]; }
    }
  }
}

// ------------------------------------------------------------------ names (port of xmltv.norm)
function norm(s) {
  return String(s || '').toLowerCase().replace(/ё/g, 'е').replace(/[^0-9a-zа-я]+/g, '');
}
function normShort(s) {
  return norm(s).replace(/(fullhd|fhd|uhd|hd|4k|sd|orig|\+\d+)$/, '');
}

var PLACEHOLDER = new RegExp('^[^0-9a-zа-яё]*(?:' +
  '(?:no\\s+)?epg(?:\\s+(?:data|info(?:rmation)?))?(?:\\s+(?:not\\s+)?(?:found|available|missing|unavailable))?' +
  '|no\\s+(?:program(?:me)?|programs|programmes|information|info|data|epg|schedule)(?:\\s+\\w+)?' +
  '|(?:program(?:me)?|schedule|information)\\s+(?:not\\s+)?(?:found|available|unavailable)' +
  '|n\\s*/\\s*a|tba|tbd|unknown|none|null|-+' +
  '|нет\\s+(?:программы|программ|данных|информации|epg|телепрограммы)' +
  '|программа\\s+(?:отсутствует|не\\s+найдена|недоступна)|нет|—' +
  ')[^0-9a-zа-яё]*$', 'i');
function isPlaceholder(t) {
  t = String(t || '').replace(/\s+/g, ' ').trim();
  return !t || PLACEHOLDER.test(t);
}

// ------------------------------------------------------------------ XMLTV text helpers
var ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };
function unescapeXml(t) {
  return t.replace(/&(#x[0-9a-f]+|#\d+|\w+);/gi, function (m, e) {
    if (e.charAt(0) === '#') {
      var n = e.charAt(1).toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
      return isNaN(n) || n > 0xFFFF ? m : String.fromCharCode(n);
    }
    var v = ENTITIES[e.toLowerCase()];
    return v === undefined ? m : v;
  });
}
function text(raw) {
  if (!raw) return '';
  var t = raw.trim();
  if (t.indexOf('<![CDATA[') === 0 && t.slice(-3) === ']]>') return t.slice(9, -3).trim();
  return t.indexOf('&') >= 0 ? unescapeXml(t).trim() : t;
}
function attr(raw, name) {
  var re = new RegExp('\\b' + name + '\\s*=\\s*(?:"([^"]*)"|\'([^\']*)\')');
  var m = re.exec(raw);
  return m ? unescapeXml(m[1] !== undefined ? m[1] : m[2]) : null;
}
// "20261021120000 +0300" -> ms UTC
// V8 keeps a substring as a view into its parent string: a title cut out of the 4 MB text slice
// kept the whole slice alive, so a big XMLTV file ended up entirely in memory and webOS killed
// the service ("... is not running"). own() makes a real copy.
function own(s) { return s ? (' ' + s).slice(1) : ''; }

function parseTime(v) {
  var m = /^\s*(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})?\s*([+-]\d{4})?/.exec(v || '');
  if (!m) return NaN;
  var t = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0));
  if (m[7]) {
    var sign = m[7].charAt(0) === '+' ? 1 : -1;
    t -= sign * (parseInt(m[7].slice(1, 3), 10) * 60 + parseInt(m[7].slice(3, 5), 10)) * 60000;
  }
  return t;
}

// ------------------------------------------------------------------ download (stream)
function openStream(url, insecure, redirects, cb) {
  var u;
  try { u = urlmod.parse(url); } catch (e) { return cb(new Error('bad url')); }
  if (u.protocol !== 'http:' && u.protocol !== 'https:') return cb(new Error('only http/https'));
  var mod = u.protocol === 'https:' ? https : http;
  var opts = {
    hostname: u.hostname, port: u.port, path: u.path, method: 'GET',
    headers: { 'User-Agent': 'BestIPTV-webOS/1.0.2', 'Accept-Encoding': 'gzip' }
  };
  if (u.protocol === 'https:' && insecure) opts.rejectUnauthorized = false;
  var req = mod.request(opts, function (res) {
    if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
      res.resume();
      if (redirects >= 5) return cb(new Error('too many redirects'));
      return openStream(urlmod.resolve(url, res.headers.location), insecure, redirects + 1, cb);
    }
    if (res.statusCode !== 200) {
      res.resume();
      return cb(new Error('HTTP ' + res.statusCode));
    }
    cb(null, res);
  });
  req.setTimeout(90000, function () { req.abort(); });
  req.on('error', function (e) { cb(e); });
  req.end();
}

function download(url, cb) {
  openStream(url, false, 0, function (err, res) {
    // Old webOS (Node 0.12) lacks modern root certificates: the guide is public data, so for
    // EPG downloads only, retry once without checking the certificate.
    if (err && /^https:/i.test(url) && /cert|self.signed|unable to (get|verify)|SSL|TLS/i.test(String(err.message))) {
      return openStream(url, true, 0, cb);
    }
    cb(err, res);
  });
}

// Feed a (maybe gzipped) http response as text chunks to onText; onEnd(err) at the end.
function readText(res, onText, onEnd) {
  var decoder = new StringDecoder('utf8');
  var total = 0;
  var first = true;
  var gunzip = null;
  var finished = false;
  function done(err) {
    if (finished) return;
    finished = true;
    try { res.destroy(); } catch (e) { /* ignore */ }
    onEnd(err);
  }
  function push(buf) {
    total += buf.length;
    if (total > MAX_BYTES) return done(new Error('file too large'));
    try { onText(decoder.write(buf)); } catch (e) { done(e); }
  }
  res.on('data', function (chunk) {
    if (finished) return;
    if (first) {
      first = false;
      if (chunk[0] === 0x1f && chunk[1] === 0x8b) {
        gunzip = zlib.createGunzip();
        gunzip.on('data', function (c) { if (!finished) push(c); });
        gunzip.on('end', function () { if (!finished) { onText(decoder.end()); done(null); } });
        gunzip.on('error', function (e) { done(e); });
      }
    }
    if (gunzip) gunzip.write(chunk);
    else push(chunk);
  });
  res.on('end', function () {
    if (gunzip) gunzip.end();
    else if (!finished) { onText(decoder.end()); done(null); }
  });
  res.on('error', function (e) { done(e); });
}

// ------------------------------------------------------------------ one source
// wanted: [{key, names:[...]}]. cb(err, {channels, matched: {key: xid}, progs: {key: [...]}})
function parseSource(url, wanted, backDays, fwdDays, cb) {
  var now = Date.now();
  var lo = now - backDays * 86400000, hi = now + fwdDays * 86400000;
  var xmlNames = {}, xmlIds = {}, nChannels = 0, nProgs = 0;
  var route = null, matched = {}, out = {};
  var buf = '';
  var CH_RE = /<channel\b([^>]*)>([\s\S]*?)<\/channel>/g;
  var DN_RE = /<display-name\b[^>]*>([\s\S]*?)<\/display-name>/g;
  var PO_RE = /<programme\b([^>]*)>/g;
  var TI_RE = /<title\b[^>]*>([\s\S]*?)<\/title>/;
  var DE_RE = /<desc\b[^>]*>([\s\S]*?)<\/desc>/;

  function buildRoute() {
    var r = {}, lowerIds = {}, id;
    for (id in xmlIds) if (xmlIds.hasOwnProperty(id)) lowerIds[id.toLowerCase()] = id;
    for (var i = 0; i < wanted.length; i++) {
      var w = wanted[i], target = null;
      for (var j = 0; j < w.names.length && !target; j++) {
        var n = w.names[j];
        target = xmlNames[norm(n)] || xmlNames[normShort(n)] || lowerIds[String(n).toLowerCase()] || null;
      }
      if (target) {
        (r[target] = r[target] || []).push(w.key);
        matched[w.key] = target;
      }
    }
    return r;
  }

  function channels(seg) {
    CH_RE.lastIndex = 0;
    var m;
    while ((m = CH_RE.exec(seg))) {
      var cid = attr(m[1], 'id');
      if (!cid) continue;
      cid = own(cid);
      if (!xmlIds[cid]) { xmlIds[cid] = 1; nChannels++; }
      DN_RE.lastIndex = 0;
      var d;
      while ((d = DN_RE.exec(m[2]))) {
        var name = text(d[1]);
        var k1 = norm(name), k2 = normShort(name);
        if (k1 && !xmlNames[k1]) xmlNames[k1] = cid;
        if (k2 && !xmlNames[k2]) xmlNames[k2] = cid;
      }
    }
  }

  function programmes(seg) {
    PO_RE.lastIndex = 0;
    var m;
    while ((m = PO_RE.exec(seg))) {
      nProgs++;
      if (!route) route = buildRoute();
      var raw = m[1];
      if (/\/\s*$/.test(raw)) continue;
      var end = seg.indexOf('</programme>', PO_RE.lastIndex);
      if (end < 0) continue;
      var cid = attr(raw, 'channel') || '';
      var targets = route[cid];
      var bodyStart = PO_RE.lastIndex;
      PO_RE.lastIndex = end + 12;
      if (!targets) continue;
      var start = parseTime(attr(raw, 'start')), stop = parseTime(attr(raw, 'stop'));
      if (!(start && stop && stop > start && stop >= lo && start <= hi)) continue;
      var body = seg.slice(bodyStart, end);
      var t = TI_RE.exec(body), de = DE_RE.exec(body);
      var title = text(t ? t[1] : '').slice(0, 300);
      if (isPlaceholder(title)) continue;
      var p = [start, stop, own(title), own(text(de ? de[1] : '').slice(0, DESC_LIMIT))];
      for (var i = 0; i < targets.length; i++) (out[targets[i]] = out[targets[i]] || []).push(p);
    }
  }

  function process(seg) {
    if (seg.indexOf('<channel') >= 0) channels(seg);
    if (seg.indexOf('<programme') >= 0) programmes(seg);
  }

  var chars = 0, lastNote = 0;
  download(url, function (err, res) {
    if (err) return cb(err);
    readText(res, function (t) {
      buf += t;
      chars += t.length;
      if (Date.now() - lastNote > 2500) {
        lastNote = Date.now();
        state.progress = url + ' · ' + Math.round(chars / 1048576) + ' MB · ' + nProgs;
        notify();
      }
      if (buf.length < 1024 * 1024) return;
      var cut = Math.max(buf.lastIndexOf('</programme>') + 12, buf.lastIndexOf('</channel>') + 10);
      if (cut > 12) {
        process(buf.slice(0, cut));
        buf = buf.slice(cut);
      }
    }, function (err2) {
      if (!err2 || nProgs || nChannels) {
        try { process(buf); } catch (e) { err2 = err2 || e; }
      }
      buf = '';
      if (!route) buildRoute();
      if (!nChannels && !nProgs) return cb(err2 || new Error('not an XMLTV file'));
      for (var k in out) if (out.hasOwnProperty(k)) out[k].sort(function (a, b) { return a[0] - b[0]; });
      cb(null, { channels: nChannels, matched: matched, progs: out });
    });
  });
}

// ------------------------------------------------------------------ load all sources
// descriptions are cut to 300 characters in the saved copy (they were the bulk of the file)
function saveSnapshot() {
  if (!META) return;
  var fd = null;
  try {
    fd = fs.openSync(PROGS + '.tmp', 'w');
    for (var k in state.progs) {
      if (!state.progs.hasOwnProperty(k) || !state.match.hasOwnProperty(k)) continue;
      var arr = state.progs[k].map(function (p) { return p[3] && p[3].length > 300 ? [p[0], p[1], p[2], p[3].slice(0, 300) + '…'] : p; });
      fs.writeSync(fd, k.replace(/[\t\n]/g, ' ') + '\t' + JSON.stringify(arr) + '\n');
    }
    fs.closeSync(fd); fd = null;
    fs.renameSync(PROGS + '.tmp', PROGS);
    fs.writeFileSync(META + '.tmp', JSON.stringify({
      v: 2, loadedAt: state.loadedAt, loadKey: state.loadKey, match: state.match, status: state.status, names: Object.keys(state.names)
    }));
    fs.renameSync(META + '.tmp', META);
  } catch (e) {
    try { if (fd !== null) fs.closeSync(fd); } catch (e2) { /* ignore */ }
  }   /* no space: keep in memory only */
}

// the small file at once: `status` answers without waiting for the programmes
(function loadMeta() {
  if (!META) return;
  try {
    var d = JSON.parse(fs.readFileSync(META, 'utf8'));
    if (d && d.v === 2 && d.match) {
      state.loadedAt = d.loadedAt || 0; state.loadKey = d.loadKey || ''; state.match = d.match; state.status = d.status || {};
      state.names = {}; (d.names || Object.keys(d.match)).forEach(function (k) { state.names[k] = 1; });
    }
  } catch (e) { /* none yet */ }
})();

// 1.2.7: the saved guide (can be tens of MB) used to be read and parsed synchronously the moment
// the service process started. Every request of the app goes through this service, and
// webOS restarts the service after a few idle seconds, so right after launch (and again and again)
// the TV spent many seconds parsing it while the app waited — the «heavy first 20–30 s». Now it is
// read only when the EPG is actually asked for (status / load / get), asynchronously.
var snapState = 0, snapWaiters = [], snapCleared = false;   // 0 not read, 1 reading, 2 done
var raw = {};       // channel key -> its line's JSON text, parsed by progsOf() when asked for
function withSnapshot(fn) {
  if (snapState === 2 || !PROGS || !state.loadedAt) { snapState = 2; return fn(); }
  snapWaiters.push(fn);
  if (snapState === 1) return;
  snapState = 1;
  fs.readFile(PROGS, 'utf8', function (err, txt) {
    setImmediate(function () {
      try {
        if (!err && !snapCleared && !Object.keys(state.progs).length) {
          var pos = 0, n = txt.length;
          while (pos < n) {
            var nl = txt.indexOf('\n', pos); if (nl < 0) nl = n;
            var tab = txt.indexOf('\t', pos);
            if (tab > pos && tab < nl) raw[txt.slice(pos, tab)] = txt.slice(tab + 1, nl);
            pos = nl + 1;
          }
        }
      } catch (e) { raw = {}; }
      txt = null;
      snapState = 2;
      var w = snapWaiters; snapWaiters = [];
      w.forEach(function (f) { try { f(); } catch (e) { /* ignore */ } });
    });
  });
}
// 1.4.5: every saved channel parsed (before the saved guide is written again with a few channels added)
function withAllProgs(fn) {
  withSnapshot(function () { for (var k in raw) if (raw.hasOwnProperty(k)) progsOf(k); fn(); });
}
/* a channel's programmes: from the load in this process, or parsed from its saved line */
function progsOf(k) {
  if (state.progs.hasOwnProperty(k)) return state.progs[k];
  if (raw.hasOwnProperty(k)) {
    var arr; try { arr = JSON.parse(raw[k]); } catch (e) { arr = []; }
    delete raw[k];
    state.progs[k] = arr;
    return arr;
  }
  return [];
}

// ------------------------------------------------------------------ keep the process alive
// webos-service exits a JS service a few seconds after its last request was answered. The `load`
// request is answered at once while the download (which can take minutes) goes on, so without
// help the service was killed mid-download and the third-party EPG never arrived (1.0.0 bug).
// Three layers, any one is enough:
//  1) an ActivityManager activity (needs the "activity.operation" permission, see appinfo.json);
//  2) the idle timer of webos-service is held off while busy;
//  3) process.exit() is deferred until the load is finished.
var keepAlive = null;
var holding = false;
var am = service.activityManager;
var origStart = am && typeof am._startTimer === 'function' ? am._startTimer : null;
if (origStart) {
  am._startTimer = function () {
    if (holding) return;
    return origStart.apply(this, arguments);
  };
}
var realExit = process.exit;
var exitWanted = false;
process.exit = function (code) {
  if (holding) { exitWanted = true; return; }
  return realExit.call(process, code);
};
// 1.3.9: a counter — the EPG load, a playlist download and the phone page can hold the service at once
var holdN = 0;
function hold(on) {
  var was = holdN > 0;
  holdN = Math.max(0, holdN + (on ? 1 : -1));
  holding = holdN > 0;
  if (holding === was) return;
  if (on) {
    try { if (am && typeof am._stopTimer === 'function') am._stopTimer(); } catch (e) { /* ignore */ }
    try {
      if (!keepAlive) {
        am.create('bestiptv-epg', function (a) {
          if (a && a.activityId !== undefined) keepAlive = a;
          if (!holding && keepAlive) release();
        });
      }
    } catch (e2) { /* activity manager not available */ }
  } else {
    release();
    try { if (origStart) am._startTimer(); } catch (e3) { /* ignore */ }
    if (exitWanted && !Object.keys(subscribers).length) {
      exitWanted = false;
      setTimeout(function () { if (!holding) realExit.call(process, 0); }, 200);
    }
  }
}
function release() {
  if (!keepAlive) return;
  var a = keepAlive; keepAlive = null;
  try { am.complete(a, function () {}); } catch (e) { /* ignore */ }
}

var abortLoad = null;
process.on('uncaughtException', function (e) {
  try { console.error('uncaught', e && e.stack || e); } catch (x) { /* ignore */ }
  if (abortLoad) abortLoad(e);
});

var ARCHIVE_TIE = 3600000;
// earliest start of the programmes that already began (not before lo); none → now
function archStart(arr, lo, now) {
  var m = Infinity;
  for (var i = 0; i < arr.length; i++) if (arr[i][0] < now && arr[i][0] < m) m = arr[i][0];
  return m === Infinity ? now : Math.max(m, lo);
}

function runLoad(p) {
  var sources = (p.sources || []).filter(function (s) { return s && s.url && s.id; }).slice(0, 10);
  var names = p.names || {};                       // key -> channel name as in the playlist
  var back = Math.max(0, Math.min(7, p.back == null ? 1 : +p.back || 0)), fwd = Math.max(1, Math.min(7, p.fwd || 3));
  var remaining = Object.keys(names);
  var progs = {}, match = {}, status = {}, best = {};
  var lo = (function () { var d = new Date(); d.setHours(0, 0, 0, 0); return d.getTime() - back * 86400000; })();   // local midnight − days back, as Windows
  state.busy = true;
  state.progress = '';
  hold(true);
  notify();
  var i = 0;
  function next() {
    if (i >= sources.length || !remaining.length) return finish();   // (remaining: all channels, every source is searched)
    var src = sources[i++];
    var st = { ok: false, channels: 0, matched: 0, error: '', when: Date.now() };
    status[src.id] = st;
    var wanted = remaining.map(function (k) { return { key: k, names: [].concat(names[k]).filter(Boolean) }; });   // 1.3.9: name + tvg-id
    state.progress = src.url;
    notify();
    parseSource(src.url, wanted, back, fwd, function (err, r) {
      if (done) return;
      if (err) {
        st.error = String(err.message || err);
      } else {
        // 1.4.9, like Windows 1.1.4+ (extepg.load): a channel is looked for in EVERY source and takes
        // the one with the longest archive (tie < 1 h → the source higher in the list). Before, the
        // first source that knew the name won even when its guide had ended hours ago (Матч ТВ: no
        // «now» on the TV while Windows showed the programme from the next source). Extra rule: a
        // guide that still has programmes from now on beats one that has already ended.
        var n = 0, now = Date.now();
        for (var k in r.matched) {
          if (!r.matched.hasOwnProperty(k)) continue;
          n++;
          var pr = r.progs[k] || [], a = archStart(pr, lo, now), lv = pr.some(function (x) { return x[1] > now; });
          var b = best[k];
          if (b && !((lv && !b.live) || (lv === b.live && pr.length && a + ARCHIVE_TIE <= b.a))) continue;
          match[k] = [src.id, r.matched[k]];
          progs[k] = pr;
          best[k] = { a: a, live: lv };
        }
        st.ok = true; st.channels = r.channels; st.matched = n;
      }
      setTimeout(next, 0);
    });
  }
  abortLoad = function (e) {
    abortLoad = null;
    if (i > 0 && sources[i - 1]) status[sources[i - 1].id] = { ok: false, channels: 0, matched: 0, error: String(e && e.message || e), when: Date.now() };
    finish();
  };
  var done = false;
  function finish() {
    if (done) return;
    done = true;
    abortLoad = null;
    for (var j = i; j < sources.length; j++) {
      status[sources[j].id] = { ok: true, channels: 0, matched: 0, error: '', when: Date.now(), skipped: true };
    }
    var anyOk = false;
    for (var sid in status) if (status.hasOwnProperty(sid) && status[sid].ok && !status[sid].skipped) anyOk = true;
    state.status = status;
    if (p.add && anyOk) {
      // 1.4.5: only new channels were looked for — add them, keep the rest (and its load time)
      withAllProgs(function () {
        for (var k in match) if (match.hasOwnProperty(k)) { state.match[k] = match[k]; state.progs[k] = progs[k]; }
        Object.keys(names).forEach(function (k) { state.names[k] = 1; });
        for (var sid in status) if (status.hasOwnProperty(sid) && state.status[sid] && !status[sid].skipped) state.status[sid].matched = (state.status[sid].matched || 0) + status[sid].matched;
        state.busy = false; state.progress = '';
        saveSnapshot(); hold(false); notify();
      });
      return;
    } else if (p.add) {
      // every source failed: nothing added, the saved guide stays
    } else if (anyOk || !sources.length) {
      state.progs = progs; state.match = match; raw = {};
      state.loadedAt = Date.now(); state.loadKey = p.loadKey || '';
      state.names = {}; Object.keys(names).forEach(function (k) { state.names[k] = 1; });
    } else {
      // every source failed: keep the previous guide (if any) and retry on the next start
      state.loadKey = '';
    }
    state.busy = false; state.progress = '';
    saveSnapshot();
    hold(false);
    notify();
  }
  next();
}

// ------------------------------------------------------------------ luna methods
service.register('status', function (msg) {
  if (msg.isSubscription) subscribers[msg.uniqueToken] = msg;
  msg.respond(publicStatus());      // 1.3.5: at once, from the small file (see META)
}, function (msg) {
  delete subscribers[msg.uniqueToken];
});

// {sources:[{id,url}], names:{key:name}, back, fwd, loadKey, force}
service.register('load', function (msg) { withSnapshot(function () { doLoad(msg); }); });
function doLoad(msg) {
  var p = msg.payload || {};
  if (state.busy) return msg.respond({ returnValue: true, started: false, busy: true });
  var maxAge = (p.maxAge > 3600000 && p.maxAge <= 7 * 86400000) ? p.maxAge : MAX_AGE;
  // 1.3.9: the same sources and days, not too old, and the channel list has not really changed (a
  // handful of new channels does not justify downloading every source again — that happened after
  // every restart when the saved and the fresh channel lists differed by a few channels)
  var same = state.loadKey && state.loadKey === p.loadKey && Date.now() - state.loadedAt < maxAge;
  var nn = newNames(p.names || {});
  if (same && !nn && !p.force) return msg.respond({ returnValue: true, started: false, fresh: true });
  if (same && nn && !p.force) {
    // 1.4.5: a few channels the last load did not look for (in 1.3.9–1.4.4 they were skipped until the
    // guide got old, so e.g. Матч ТВ had no third-party guide on the TV while Windows had it): look
    // for just those channels and add them to the saved guide, the rest stays as it is
    var only = {}; for (var k in p.names) if (p.names.hasOwnProperty(k) && !state.names[k]) only[k] = p.names[k];
    msg.respond({ returnValue: true, started: true, partial: nn });
    runLoad({ sources: p.sources, names: only, back: p.back, fwd: p.fwd, loadKey: p.loadKey, add: true });
    return;
  }
  msg.respond({ returnValue: true, started: true });
  runLoad(p);
}

function newNames(names) { var n = 0; for (var k in names) if (names.hasOwnProperty(k) && !state.names[k]) n++; return n; }

// {keys:[...]} -> {progs:{key:[[startMs, stopMs, title, desc]]}}  (only keys found in a source)
service.register('get', function (msg) { withSnapshot(function () { doGet(msg); }); });
function doGet(msg) {
  var keys = (msg.payload && msg.payload.keys) || [];
  var res = {};
  for (var i = 0; i < keys.length; i++) {
    if (state.match.hasOwnProperty(keys[i])) res[keys[i]] = progsOf(keys[i]);
  }
  msg.respond({ returnValue: true, progs: res });
}

// 1.3.2: {words:[lower-case], from: ms, max} -> {hits:[[key, startMs, stopMs, title]]} — search through
// the titles of the third-party guide (all words must be in the title), only what has not ended yet
service.register('search', function (msg) { withSnapshot(function () { doSearch(msg); }); });
function doSearch(msg) {
  var p = msg.payload || {}, words = [], from = +p.from || Date.now(), max = Math.min(+p.max || 300, 1000), hits = [];
  (p.words || []).forEach(function (w) { w = String(w || '').toLowerCase().replace(/ё/g, 'е'); if (w) words.push(w); });
  if (!words.length) return msg.respond({ returnValue: true, hits: [] });
  outer:
  for (var k in state.match) {
    if (!state.match.hasOwnProperty(k)) continue;
    var arr = progsOf(k);
    for (var i = 0; i < arr.length; i++) {
      var x = arr[i]; if (x[1] <= from) continue;
      var t = String(x[2] || '').toLowerCase().replace(/ё/g, 'е'), ok = true;
      for (var j = 0; j < words.length; j++) if (t.indexOf(words[j]) < 0) { ok = false; break; }
      if (ok) { hits.push([k, x[0], x[1], x[2]]); if (hits.length >= max) break outer; }
    }
  }
  msg.respond({ returnValue: true, hits: hits });
}

// 1.4.7: diagnostics — the app sends lines, they go to cache/diag.log (cut to the last ~1 MB)
service.register('diag', function (msg) {
  var lines = (msg.payload && msg.payload.lines) || [];
  if (!CACHE || !lines.length) return msg.respond({ returnValue: true });
  var f = path.join(CACHE, 'diag.log');
  try {
    var st = null; try { st = fs.statSync(f); } catch (e) { /* none */ }
    if (st && st.size > 2 * 1024 * 1024) { var keep = fs.readFileSync(f, 'utf8'); fs.writeFileSync(f, keep.slice(-1024 * 1024)); }
    fs.appendFileSync(f, lines.map(function (l) { return String(l).slice(0, 600); }).join('\n') + '\n');
  } catch (e) { /* ignore */ }
  msg.respond({ returnValue: true });
});

service.register('version', function (msg) {
  msg.respond({ returnValue: true, version: '1.5.0', node: process.version, cache: CACHE || '' });
});

service.register('clear', function (msg) {
  snapCleared = true;
  state.progs = {}; state.match = {}; state.status = {}; state.loadedAt = 0; state.loadKey = ''; raw = {};
  try { if (PROGS) fs.unlinkSync(PROGS); } catch (e) { /* none */ }
  try { if (META) fs.unlinkSync(META); } catch (e) { /* none */ }
  notify();
  msg.respond({ returnValue: true });
});

// ================================================================== playlists
// The app plays M3U playlists: an M3U link, a file on a USB stick, or a link /
// file sent from a phone. The app parses the M3U text itself; the service only fetches it (no CORS
// limits, gzip, redirects), lists / reads M3U files on USB sticks, and runs a tiny web page on the TV's
// home network that a phone opens with the QR code.
var TEXT_MAX = 40 * 1024 * 1024;
function fetchText(url, cb) {
  download(url, function (err, res) {
    if (err) return cb(err);
    var parts = [], size = 0, failed = false;
    readText(res, function (t) {
      if (failed) return;
      size += t.length;
      if (size > TEXT_MAX) { failed = true; try { res.destroy(); } catch (e) { /* ignore */ } return cb(new Error('too big')); }
      parts.push(t);
    }, function (e2) { if (!failed) { failed = true; cb(e2 || null, parts.join('')); } });
  });
}
// {url} -> {text}
service.register('fetchText', function (msg) {
  var url = String((msg.payload && msg.payload.url) || '');
  if (!/^https?:\/\//i.test(url)) return msg.respond({ returnValue: false, errorText: 'bad url' });
  hold(true);
  fetchText(url, function (err, text) {
    hold(false);
    if (err) return msg.respond({ returnValue: false, errorText: String(err.message || err) });
    msg.respond({ returnValue: true, text: text });
  });
});

// USB sticks are mounted under /tmp/usb/sdX/sdX1 on webOS; a few other places are checked too
var USB_ROOTS = ['/tmp/usb', '/media', '/mnt/usb', '/run/media', '/mnt/media'];
var PL_EXT = /\.(m3u8?|txt)$/i;
function underUsb(p) {
  var r = path.resolve(p);
  for (var i = 0; i < USB_ROOTS.length; i++) if (r.indexOf(USB_ROOTS[i] + '/') === 0) return true;
  return false;
}
// {} -> {files:[{path, name, size}]}
service.register('usbList', function (msg) {
  var out = [], seen = 0;
  function walk(dir, depth) {
    if (depth > 5 || out.length >= 200 || seen > 5000) return;
    var list; try { list = fs.readdirSync(dir); } catch (e) { return; }
    for (var i = 0; i < list.length; i++) {
      var f = list[i]; seen++;
      if (f.charAt(0) === '.' || f === 'System Volume Information' || f === '$RECYCLE.BIN') continue;
      var p = path.join(dir, f), st;
      try { st = fs.statSync(p); } catch (e) { continue; }
      if (st.isDirectory()) walk(p, depth + 1);
      else if (PL_EXT.test(f) && st.size > 10 && st.size < TEXT_MAX) out.push({ path: p, name: f, size: st.size });
    }
  }
  USB_ROOTS.forEach(function (r) { walk(r, 0); });
  msg.respond({ returnValue: true, files: out });
});
// {path} -> {text}  (only M3U files on a USB stick)
service.register('readFile', function (msg) {
  var p = String((msg.payload && msg.payload.path) || '');
  if (!underUsb(p) || !PL_EXT.test(p)) return msg.respond({ returnValue: false, errorText: 'not allowed' });
  fs.readFile(p, function (err, buf) {
    if (err) return msg.respond({ returnValue: false, errorText: String(err.message || err) });
    if (buf.length > TEXT_MAX) return msg.respond({ returnValue: false, errorText: 'too big' });
    msg.respond({ returnValue: true, text: buf.toString('utf8') });
  });
});

// ---- phone page: http://<TV ip>:<port>/?t=<token>. The phone sends a playlist link or the text of a
// file; the app gets it through the `phone` subscription. The page stops after 20 minutes.
var phone = { server: null, port: 0, token: '', timer: null, subs: {}, lang: 'ru' };
function lanIp() {
  var ifs = os.networkInterfaces(), best = '';
  Object.keys(ifs).forEach(function (n) {
    (ifs[n] || []).forEach(function (a) {
      if (a && (a.family === 'IPv4' || a.family === 4) && !a.internal && !best) best = a.address;
    });
  });
  return best;
}
function phoneNotify(o) {
  for (var k in phone.subs) if (phone.subs.hasOwnProperty(k)) { try { phone.subs[k].respond(o); } catch (e) { /* gone */ } }
}
var PAGE_TXT = {
  ru: { t: 'Best IPTV · плейлист на телевизор', u: 'Ссылка на плейлист (M3U)', n: 'Название (можно пусто)', f: 'Или файл плейлиста (.m3u)', s: 'Отправить на телевизор', ok: 'Готово! Смотрите на экран телевизора.', er: 'Не получилось: ', e1: 'Укажите ссылку или выберите файл.' },
  en: { t: 'Best IPTV · playlist to the TV', u: 'Playlist link (M3U)', n: 'Name (optional)', f: 'Or a playlist file (.m3u)', s: 'Send to the TV', ok: 'Done! Look at the TV screen.', er: 'Failed: ', e1: 'Enter a link or choose a file.' },
  nl: { t: 'Best IPTV · afspeellijst naar de tv', u: 'Link naar afspeellijst (M3U)', n: 'Naam (optioneel)', f: 'Of een afspeellijstbestand (.m3u)', s: 'Naar de tv sturen', ok: 'Klaar! Kijk op het tv-scherm.', er: 'Mislukt: ', e1: 'Vul een link in of kies een bestand.' }
};
function phonePage() {
  var L = PAGE_TXT[phone.lang] || PAGE_TXT.en;
  function e(x) { return String(x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  return '<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<title>Best IPTV</title><style>body{font-family:system-ui,sans-serif;background:#0d1424;color:#eef;margin:0;padding:22px}' +
    'h1{font-size:20px;color:#5fe3c0}label{display:block;margin:18px 0 6px;font-size:15px;color:#aab}' +
    'input{width:100%;box-sizing:border-box;font-size:17px;padding:12px;border-radius:10px;border:1px solid #345;background:#152038;color:#fff}' +
    'button{margin-top:24px;width:100%;font-size:18px;padding:14px;border:0;border-radius:12px;background:#5fe3c0;color:#0d1424;font-weight:700}' +
    '#m{margin-top:18px;font-size:16px}</style></head><body><h1>' + e(L.t) + '</h1>' +
    '<label>' + e(L.u) + '</label><input id="u" type="url" placeholder="http://…/playlist.m3u" autocomplete="off">' +
    '<label>' + e(L.n) + '</label><input id="n" type="text" autocomplete="off">' +
    '<label>' + e(L.f) + '</label><input id="f" type="file" accept=".m3u,.m3u8,.txt,audio/x-mpegurl,application/x-mpegurl,text/plain">' +
    '<button id="b">' + e(L.s) + '</button><div id="m"></div><script>' +
    'var T=' + JSON.stringify(phone.token) + ',L=' + JSON.stringify(L) + ';' +
    'function send(o){var x=new XMLHttpRequest();x.open("POST","/add?t="+encodeURIComponent(T));x.setRequestHeader("Content-Type","application/json");' +
    'x.onload=function(){m.textContent=x.status==200?L.ok:L.er+x.responseText};x.onerror=function(){m.textContent=L.er+"network"};x.send(JSON.stringify(o));}' +
    'var m=document.getElementById("m");document.getElementById("b").onclick=function(){var u=document.getElementById("u").value.trim(),n=document.getElementById("n").value.trim(),f=document.getElementById("f").files[0];' +
    'if(f){var r=new FileReader();r.onload=function(){send({name:n||f.name.replace(/\\.[^.]+$/,""),text:r.result,url:u})};r.readAsText(f);}' +
    'else if(u)send({name:n,url:u});else m.textContent=L.e1;};</script></body></html>';
}
function phoneStop() {
  clearTimeout(phone.timer); phone.timer = null;
  if (phone.server) { try { phone.server.close(); } catch (e) { /* ignore */ } phone.server = null; hold(false); }
}
function phoneStart(lang, cb) {
  phone.lang = lang || phone.lang;
  clearTimeout(phone.timer);
  phone.timer = setTimeout(phoneStop, 20 * 60000);
  if (phone.server) return cb(null);
  phone.token = Math.random().toString(36).slice(2, 10);
  var srv = http.createServer(function (req, res) {
    var u = urlmod.parse(req.url, true);
    if ((u.query && u.query.t) !== phone.token) { res.writeHead(403); return res.end('forbidden'); }
    if (req.method === 'GET' && u.pathname === '/') {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
      return res.end(phonePage());
    }
    if (req.method === 'POST' && u.pathname === '/add') {
      var chunks = [], size = 0, over = false;
      req.on('data', function (c) { size += c.length; if (size > TEXT_MAX) { over = true; req.destroy(); } else chunks.push(c); });
      req.on('end', function () {
        if (over) return;
        var o; try { o = JSON.parse(Buffer.concat(chunks).toString('utf8')); } catch (e) { res.writeHead(400); return res.end('bad data'); }
        var item = { name: String(o.name || '').slice(0, 80), url: String(o.url || '').slice(0, 2000), text: typeof o.text === 'string' ? o.text : '' };
        if (!item.text && !/^https?:\/\//i.test(item.url)) { res.writeHead(400); return res.end('no link'); }
        if (!Object.keys(phone.subs).length) { res.writeHead(503); return res.end('TV app is closed'); }
        phoneNotify({ returnValue: true, item: item });
        res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8' }); res.end('ok');
      });
      return;
    }
    res.writeHead(404); res.end('not found');
  });
  var ports = [8899, 8900, 8901, 8902, 8903], i = 0;
  (function tryPort() {
    var port = ports[i++];
    if (!port) return cb(new Error('no free port'));
    srv.once('error', function () { tryPort(); });
    srv.listen(port, '0.0.0.0', function () { phone.server = srv; phone.port = port; hold(true); cb(null); });
  })();
}
// subscribe: {lang} -> first {ip, port, token}, then {item:{name,url,text}} for every send from a phone
service.register('phone', function (msg) {
  if (msg.isSubscription) phone.subs[msg.uniqueToken] = msg;
  phoneStart(msg.payload && msg.payload.lang, function (err) {
    if (err) return msg.respond({ returnValue: false, errorText: String(err.message || err) });
    msg.respond({ returnValue: true, ip: lanIp(), port: phone.port, token: phone.token });
  });
}, function (msg) {
  delete phone.subs[msg.uniqueToken];
  if (!Object.keys(phone.subs).length) phoneStop();
});
