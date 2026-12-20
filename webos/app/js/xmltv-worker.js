/* Web Worker (1.0.4): downloads and parses one XMLTV file off the UI thread. */
importScripts('xmltv.js');
self.onmessage = function (ev) {
  var d = ev.data || {}, last = 0;
  self.postMessage({ type: 'progress', mb: 0, n: 0 });   // tells the page the worker is alive
  self.XMLTV.parseUrl(d.url, d.wanted || [], d.back == null ? 1 : d.back, d.fwd || 3, function (mb, n) {
    var now = Date.now(); if (now - last < 1000) return; last = now;
    self.postMessage({ type: 'progress', mb: mb, n: n });
  }, function (err, r) {
    if (err) self.postMessage({ type: 'error', error: String(err.message || err) });
    else self.postMessage({ type: 'done', result: r });
  });
};
