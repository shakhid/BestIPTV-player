/* Which links from a playlist or a guide may be opened: http(s), rtmp(s), rtsp, rtp, udp, mms only
 * (no file://, smb://, \\server\share or strings starting with «-»); pictures only over http(s). */
(function (g) {
  'use strict';
  var STREAM_SCHEMES = { http: 1, https: 1, rtmp: 1, rtmps: 1, rtsp: 1, rtp: 1, udp: 1, mms: 1, mmsh: 1 };

  function isSafeUrl(u, imgOnly) {
    if (!u || typeof u !== 'string' || u.length > 4096) return false;
    if (/[\r\n\x00]/.test(u) || u.charAt(0) === '-' || u.slice(0, 2) === '\\\\') return false;
    var m = /^([a-z][a-z0-9+.\-]*):\/\/([^\/?#]+)/i.exec(u);
    if (!m) return false;
    var sc = m[1].toLowerCase();
    if (imgOnly) return (sc === 'http' || sc === 'https') && !!m[2];
    return !!STREAM_SCHEMES[sc] && !!m[2];
  }

  g.Url = { isSafeUrl: isSafeUrl };
})(window);
