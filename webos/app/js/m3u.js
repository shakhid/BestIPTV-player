/* M3U / M3U8 playlists (a link, a USB file, a file from a phone).
 * Parses #EXTM3U / #EXTINF (tvg-id, tvg-name, tvg-logo, tvg-chno, group-title, catchup*, tvg-rec) and
 * #EXTGRP. A channel: {id, name, href, groupId, epgId, pict, adult, playlistId, haveArchive, uid} plus
 * groupTitle, tvgId, num (channel number from the playlist), catchup {type, source, days}. */
(function (g) {
  'use strict';

  function attrs(s) {
    var o = {}, re = /([a-zA-Z0-9_\-]+)\s*=\s*("([^"]*)"|'([^']*)'|([^\s,]+))/g, m;
    while ((m = re.exec(s))) o[m[1].toLowerCase()] = m[3] != null ? m[3] : m[4] != null ? m[4] : m[5];
    return o;
  }
  // the title: after the first comma that is not inside quotes (the name itself may hold commas)
  function titleOf(line) {
    var q = false;
    for (var i = 0; i < line.length; i++) { var ch = line.charAt(i); if (ch === '"') q = !q; else if (ch === ',' && !q) return line.slice(i + 1).trim(); }
    return '';
  }
  function hash(s) { var h = 5381; for (var i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0; return (h >>> 0).toString(36); }

  // text -> {channels, epgUrls, header}
  function parse(text, plId) {
    var isSafe = g.Url.isSafeUrl;
    text = String(text || '').replace(/^\uFEFF/, '');
    var lines = text.split(/\r\n|\r|\n/), out = [], head = {}, epg = [], cur = null, grp = '', seen = {};
    for (var i = 0; i < lines.length; i++) {
      var ln = lines[i].trim(); if (!ln) continue;
      if (/^#EXTM3U/i.test(ln)) {
        head = attrs(ln.slice(7));
        String(head['url-tvg'] || head['x-tvg-url'] || head['tvg-url'] || '').split(/[,\s]+/).forEach(function (u) { if (/^https?:\/\//i.test(u)) epg.push(u); });
        continue;
      }
      if (/^#EXTINF/i.test(ln)) {
        var body = ln.replace(/^#EXTINF\s*:\s*-?\d*(\.\d+)?/i, '');
        var ti = titleOf(body), ci = body.length - ti.length; cur = { a: attrs(body.slice(0, Math.max(0, ci - 1))), title: ti };
        continue;
      }
      if (/^#EXTGRP\s*:/i.test(ln)) { grp = ln.replace(/^#EXTGRP\s*:/i, '').trim(); continue; }
      if (ln.charAt(0) === '#') continue;
      // a stream address
      var a = cur ? cur.a : {}, name = (cur && cur.title) || a['tvg-name'] || ln.replace(/^.*\//, '').slice(0, 60);
      var group = a['group-title'] || grp || '';
      var href = isSafe(ln) ? ln : '';
      var ctype = String(a.catchup || a['catchup-type'] || head.catchup || head['catchup-type'] || '').toLowerCase();
      var csrc = a['catchup-source'] || head['catchup-source'] || '';
      var cdays = parseInt(a['catchup-days'] || a['tvg-rec'] || head['catchup-days'] || head['tvg-rec'] || 0, 10) || 0;
      var hasArch = !!(ctype && ctype !== 'none' && ctype !== 'disabled') || cdays > 0;
      if (hasArch && !ctype) ctype = 'shift';
      var key = (a['tvg-id'] || name).toLowerCase(), uidKey = hash(key);
      if (seen[uidKey]) { seen[uidKey]++; uidKey += '_' + seen[uidKey]; } else seen[uidKey] = 1;
      var num = parseInt(a['tvg-chno'] || a['channel-number'] || a['tvg-num'] || 0, 10) || 0;
      out.push({
        id: out.length + 1, name: name, href: href,
        groupId: 'm:' + (group || '—'), groupTitle: group || '—', epgId: 0,
        pict: a['tvg-logo'] && isSafe(a['tvg-logo'], true) ? a['tvg-logo'] : '',
        adult: /^(1|true|yes)$/i.test(a.adult || '') || /18\+|xxx|adult/i.test(group),
        playlistId: plId, haveArchive: hasArch && !!href,
        catchup: hasArch ? { type: ctype, source: csrc, days: cdays || 7 } : null,
        tvgId: a['tvg-id'] || '', tvgName: a['tvg-name'] || '', num: num,
        uid: plId + ':' + uidKey
      });
      cur = null;
    }
    return { channels: out, epgUrls: epg, header: head };
  }

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  // the archive address of a channel at time ms (catchup="default"/"append"/"shift"/"flussonic")
  function archiveUrl(c, ms) {
    var cu = c.catchup || {}, utc = Math.floor(ms / 1000), now = Math.floor(Date.now() / 1000);
    var dur = Math.max(60, now - utc), d = new Date(ms);
    function fill(t) {
      return t.replace(/\$\{start\}|\{utc\}|\$\{timestamp\}|\{start\}|\{timestamp\}/g, String(utc))
        .replace(/\$\{end\}|\{utcend\}|\{end\}/g, String(utc + dur))
        .replace(/\$\{duration\}|\{duration\}/g, String(dur))
        .replace(/\$\{offset\}|\{offset\}/g, String(now - utc))
        .replace(/\{lutc\}|\$\{now\}|\{now\}/g, String(now))
        .replace(/\{Y\}/g, d.getUTCFullYear()).replace(/\{m\}/g, pad(d.getUTCMonth() + 1)).replace(/\{d\}/g, pad(d.getUTCDate()))
        .replace(/\{H\}/g, pad(d.getUTCHours())).replace(/\{M\}/g, pad(d.getUTCMinutes())).replace(/\{S\}/g, pad(d.getUTCSeconds()))
        .replace(/\$\{start:[^}]*\}|\{utc:[^}]*\}/g, String(utc)).replace(/\$\{end:[^}]*\}|\{utcend:[^}]*\}/g, String(utc + dur));
    }
    if (cu.source) {
      if (/^https?:\/\//i.test(cu.source)) return fill(cu.source);
      return c.href + fill(cu.source);
    }
    if (cu.type === 'flussonic' || cu.type === 'fs' || cu.type === 'flussonic-hls') {
      if (/\/mpegts(\?|$)/.test(c.href)) return c.href.replace(/\/mpegts(\?|$)/, '/timeshift_abs-' + utc + '.ts$1');
      return c.href.replace(/\/(index|video|mono)(\.m3u8|[^\/]*\.m3u8)(\?|$)/, '/$1-' + utc + '-' + dur + '$2$3');
    }
    var sep = c.href.indexOf('?') >= 0 ? '&' : '?';
    return c.href + sep + 'utc=' + utc + '&lutc=' + now;
  }

  g.M3U = { parse: parse, archiveUrl: archiveUrl };
})(window);
