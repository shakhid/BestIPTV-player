/* In-app XMLTV loader (1.0.2): a fallback for when the background service can't run on the TV
 * ("... is not running"). Downloads the file with fetch, unpacks .gz with DecompressionStream and
 * parses it in slices, yielding to the UI between slices so the remote stays responsive.
 * Same matching rules as service.js / bestiptv/xmltv.py. */
(function (g) {
  'use strict';
  var DESC_LIMIT = 160;
  var SLICE = typeof window === 'undefined' ? 1024 * 1024 : 256 * 1024;   // worker: big slices; page: small, with pauses
  function norm(s) { return String(s || '').toLowerCase().replace(/ё/g, 'е').replace(/[^0-9a-zа-я]+/g, ''); }
  function normShort(s) { return norm(s).replace(/(fullhd|fhd|uhd|hd|4k|sd|orig|\+\d+)$/, ''); }
  var ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };
  function unesc(t) {
    return t.replace(/&(#x[0-9a-f]+|#\d+|\w+);/gi, function (m, e) {
      if (e.charAt(0) === '#') {
        var n = e.charAt(1).toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
        return isNaN(n) || n > 0xFFFF ? m : String.fromCharCode(n);
      }
      var v = ENT[e.toLowerCase()]; return v === undefined ? m : v;
    });
  }
  function text(raw) {
    if (!raw) return '';
    var t = raw.trim();
    if (t.indexOf('<![CDATA[') === 0 && t.slice(-3) === ']]>') return t.slice(9, -3).trim();
    return t.indexOf('&') >= 0 ? unesc(t).trim() : t;
  }
  function attr(raw, name) {
    var m = new RegExp('\\b' + name + '\\s*=\\s*(?:"([^"]*)"|\'([^\']*)\')').exec(raw);
    return m ? unesc(m[1] !== undefined ? m[1] : m[2]) : null;
  }
  // V8 keeps a substring as a view into its parent string: a title cut out of the 1 MB text slice
  // would keep the whole slice alive, so every kept slice pinned ~1 MB (1.0.3 on the TV: hundreds
  // of MB for a big file -> webOS killed and restarted the app). own() makes a real copy.
  function own(s) { return s ? (' ' + s).slice(1) : ''; }
  function parseTime(v) {
    var m = /^\s*(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})?\s*([+-]\d{4})?/.exec(v || '');
    if (!m) return NaN;
    var t = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0));
    if (m[7]) { var sg = m[7].charAt(0) === '+' ? 1 : -1; t -= sg * (parseInt(m[7].slice(1, 3), 10) * 60 + parseInt(m[7].slice(3, 5), 10)) * 60000; }
    return t;
  }

  // a readable stream of text from url (gzip detected by magic bytes)
  function openText(url) {
    return fetch(url, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      if (!r.body || !r.body.getReader) throw new Error('no stream support');
      var reader = r.body.getReader();
      return reader.read().then(function (first) {
        var head = first.value || new Uint8Array(0);
        var gz = head.length > 1 && head[0] === 0x1f && head[1] === 0x8b;
        var stream = new ReadableStream({
          start: function (c) { if (head.length) c.enqueue(head); if (first.done) c.close(); },
          pull: function (c) { return reader.read().then(function (x) { if (x.done) c.close(); else c.enqueue(x.value); }); },
          cancel: function () { try { reader.cancel(); } catch (e) {} }
        });
        if (gz) {
          if (typeof DecompressionStream === 'undefined') throw new Error('gzip not supported');
          stream = stream.pipeThrough(new DecompressionStream('gzip'));
        }
        return stream.pipeThrough(new TextDecoderStream('utf-8')).getReader();
      });
    });
  }

  // wanted: [{key, name}] ; onProgress(mb, progs) ; cb(err, {channels, matched:{key:xid}, progs:{key:[...]}})
  function parseUrl(url, wanted, backDays, fwdDays, onProgress, cb) {
    var now = Date.now(), lo = now - backDays * 86400000, hi = now + fwdDays * 86400000;
    var xmlNames = {}, xmlIds = {}, nCh = 0, nPr = 0, route = null, matched = {}, out = {}, buf = '', chars = 0;
    var CH = /<channel\b([^>]*)>([\s\S]*?)<\/channel>/g, DN = /<display-name\b[^>]*>([\s\S]*?)<\/display-name>/g;
    var PO = /<programme\b([^>]*)>/g, TI = /<title\b[^>]*>([\s\S]*?)<\/title>/, DE = /<desc\b[^>]*>([\s\S]*?)<\/desc>/;
    function buildRoute() {
      var r = {}, low = {}, id;
      for (id in xmlIds) if (xmlIds.hasOwnProperty(id)) low[id.toLowerCase()] = id;
      wanted.forEach(function (w) {
        var t = xmlNames[norm(w.name)] || xmlNames[normShort(w.name)] || low[String(w.name).toLowerCase()] || null;
        if (t) { (r[t] = r[t] || []).push(w.key); matched[w.key] = t; }
      });
      return r;
    }
    function channels(seg) {
      CH.lastIndex = 0; var m;
      while ((m = CH.exec(seg))) {
        var cid = attr(m[1], 'id'); if (!cid) continue; cid = own(cid);
        if (!xmlIds[cid]) { xmlIds[cid] = 1; nCh++; }
        DN.lastIndex = 0; var d;
        while ((d = DN.exec(m[2]))) {
          var nm = text(d[1]), k1 = norm(nm), k2 = normShort(nm);
          if (k1 && !xmlNames[k1]) xmlNames[k1] = cid;
          if (k2 && !xmlNames[k2]) xmlNames[k2] = cid;
        }
      }
    }
    function programmes(seg) {
      PO.lastIndex = 0; var m;
      while ((m = PO.exec(seg))) {
        nPr++;
        if (!route) route = buildRoute();
        var raw = m[1]; if (/\/\s*$/.test(raw)) continue;
        var end = seg.indexOf('</programme>', PO.lastIndex); if (end < 0) continue;
        var targets = route[attr(raw, 'channel') || ''];
        var bs = PO.lastIndex; PO.lastIndex = end + 12;
        if (!targets) continue;
        var st = parseTime(attr(raw, 'start')), sp = parseTime(attr(raw, 'stop'));
        if (!(st && sp && sp > st && sp >= lo && st <= hi)) continue;
        var body = seg.slice(bs, end), t = TI.exec(body), de = DE.exec(body);
        var title = text(t ? t[1] : '').slice(0, 200);
        if (g.EPG && g.EPG.isPlaceholder(title)) continue;
        var p = { start: st, stop: sp, title: own(title), desc: own(text(de ? de[1] : '').slice(0, DESC_LIMIT)) };
        for (var i = 0; i < targets.length; i++) (out[targets[i]] = out[targets[i]] || []).push(p);
      }
    }
    function proc(seg) { if (seg.indexOf('<channel') >= 0) channels(seg); if (seg.indexOf('<programme') >= 0) programmes(seg); }
    openText(url).then(function (rd) {
      (function step() {
        rd.read().then(function (x) {
          if (x.done) {
            try { proc(buf); } catch (e) { return cb(e); }
            buf = '';
            if (!route) buildRoute();
            if (!nCh && !nPr) return cb(new Error('not an XMLTV file'));
            for (var k in out) if (out.hasOwnProperty(k)) out[k].sort(function (a, b) { return a.start - b.start; });
            return cb(null, { channels: nCh, matched: matched, progs: out });
          }
          buf += x.value; chars += x.value.length;
          if (buf.length >= SLICE) {
            var cut = Math.max(buf.lastIndexOf('</programme>') + 12, buf.lastIndexOf('</channel>') + 10);
            if (cut > 12) { try { proc(buf.slice(0, cut)); } catch (e) { return cb(e); } buf = buf.slice(cut); }
            if (onProgress) onProgress(Math.round(chars / 1048576), nPr);
            setTimeout(step, 0);   // let the remote/UI breathe between slices
          } else step();
        }, function (e) { cb(e); });
      })();
    }, function (e) { cb(e); });
  }
  // 1.0.4: run the download + parsing in a Web Worker so the remote never waits on it (the TV's
  // UI froze while big files were parsed on the main thread). Falls back to the in-page parser
  // (sliced, with pauses) when a worker can't be started.
  function parseUrlBg(url, wanted, backDays, fwdDays, onProgress, cb) {
    var w = null, done = false;
    function inline() { if (!done) { done = true; parseUrl(url, wanted, backDays, fwdDays, onProgress, cb); } }
    try { w = new Worker('js/xmltv-worker.js'); } catch (e) { return inline(); }
    var started = false;
    w.onmessage = function (ev) {
      var d = ev.data || {}; started = true;
      if (d.type === 'progress') { if (onProgress) onProgress(d.mb, d.n); return; }
      if (done) return; done = true;
      try { w.terminate(); } catch (e) {}
      if (d.type === 'error') cb(new Error(d.error)); else cb(null, d.result);
    };
    w.onerror = function (ev) {
      try { w.terminate(); } catch (e) {}
      if (ev && ev.preventDefault) ev.preventDefault();
      if (!started) inline();                       // the worker itself could not load
      else if (!done) { done = true; cb(new Error((ev && ev.message) || 'worker error')); }
    };
    w.postMessage({ url: url, wanted: wanted, back: backDays, fwd: fwdDays });
  }
  g.XMLTV = { parseUrl: parseUrl, parseUrlBg: parseUrlBg, supported: function () {
    return typeof fetch === 'function' && typeof ReadableStream !== 'undefined' && typeof TextDecoderStream !== 'undefined';
  } };
})(typeof window !== 'undefined' ? window : self);
