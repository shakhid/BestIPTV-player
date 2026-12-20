/* Thin wrapper over PalmServiceBridge for calling our JS service and system Luna APIs.
 * Works without webOSTV.js. In a desktop browser (no PalmServiceBridge) calls fail gracefully. */
(function (g) {
  'use strict';
  var SERVICE = 'com.bestiptv.tv.service';
  var hasBridge = typeof PalmServiceBridge !== 'undefined';

  // one-shot call to luna://<uri> ; cb(err, obj)
  // 1.4.6: every bridge is kept in `live` until its answer arrives (or a time-out). Before, the only
  // reference to the PalmServiceBridge was a local variable, so the browser could garbage-collect it
  // while the call was running and its answer never came (webOSTV.js keeps them for the same reason).
  // A lost answer of a request kept one of the 4 request slots busy for ever, so
  // after a while nothing more was asked for.
  var live = {}, liveSeq = 0, CALL_TIMEOUT = 60000;
  function call(uri, params, cb, ms) {
    if (!hasBridge) { if (cb) setTimeout(function () { cb(new Error('no-bridge')); }, 0); return; }
    var bridge;
    try { bridge = new PalmServiceBridge(); } catch (e) { if (cb) cb(e); return; }
    var id = ++liveSeq, done = false, timer = null;
    live[id] = bridge;
    function finish(err, o) {
      if (done) return; done = true;
      clearTimeout(timer); delete live[id];
      if (cb) cb(err, o);
    }
    bridge.onservicecallback = function (s) {
      var o; try { o = JSON.parse(s); } catch (e) { o = {}; }
      if (o && o.returnValue === false) finish(new Error(o.errorText || 'luna-error'), o);
      else finish(null, o);
    };
    timer = setTimeout(function () { try { bridge.cancel(); } catch (e) {} finish(new Error('timeout')); }, ms || CALL_TIMEOUT);
    try { bridge.call('luna://' + uri, JSON.stringify(params || {})); }
    catch (e) { finish(e); }
  }

  // subscription: returns a cancel function
  function subscribe(uri, params, onMsg) {
    if (!hasBridge) return function () {};
    var bridge = new PalmServiceBridge(), id = 's' + (++liveSeq);
    live[id] = bridge;   // 1.4.6: kept alive until cancelled (see call)
    bridge.onservicecallback = function (s) {
      var o; try { o = JSON.parse(s); } catch (e) { return; }
      onMsg(o);
    };
    var p = params || {}; p.subscribe = true;
    bridge.call('luna://' + uri, JSON.stringify(p));
    return function () { delete live[id]; try { bridge.cancel(); } catch (e) {} };
  }

  function svc(method, params, cb, ms) { call(SERVICE + '/' + method, params, cb, ms); }
  function svcSub(method, params, onMsg) { return subscribe(SERVICE + '/' + method, params, onMsg); }

  g.Luna = { call: call, svc: svc, svcSub: svcSub, hasBridge: hasBridge };
})(window);
