/* UI helpers: DOM builder, SVG icons, time/date formatting, logo tiles. */
(function (g) {
  'use strict';
  var tr = g.I18N.tr;

  function el(tag, cls, html) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  // 24x24 line/solid icons
  var ICON = {
    add: '<svg viewBox="0 0 24 24"><path d="M11 4h2v7h7v2h-7v7h-2v-7H4v-2h7z"/></svg>',
    usb: '<svg viewBox="0 0 24 24"><path d="M9 2h6v6h1a2 2 0 012 2v6a6 6 0 01-12 0v-6a2 2 0 012-2h1V2zm2 2v4h2V4h-2z"/></svg>',
    view: '<svg viewBox="0 0 24 24"><path d="M3 3h8v8H3V3zm10 0h8v4h-8V3zm0 6h8v12h-8V9zM3 13h8v8H3v-8z"/></svg>',
    guide: '<svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 100 20 10 10 0 000-20zm1 10V6h-2v7l5 3 1-1.7-4-2.3z"/></svg>',
    fav: '<svg viewBox="0 0 24 24"><path d="M12 17.3l-6.2 3.7 1.6-7L2 9.2l7.1-.6L12 2l2.9 6.6 7.1.6-5.4 4.8 1.6 7z"/></svg>',
    sort: '<svg viewBox="0 0 24 24"><path d="M3 6h18v2H3V6zm3 5h12v2H6v-2zm3 5h6v2H9v-2z"/></svg>',
    back: '<svg viewBox="0 0 24 24"><path d="M20 11H7.8l5.6-5.6L12 4l-8 8 8 8 1.4-1.4L7.8 13H20v-2z"/></svg>',
    refresh: '<svg viewBox="0 0 24 24"><path d="M17.6 6.4A8 8 0 104 12H2l3.5 4L9 12H6a6 6 0 1110.2 4.2l1.4 1.4A8 8 0 0017.6 6.4z"/></svg>',
    edit: '<svg viewBox="0 0 24 24"><path d="M3 17.3V21h3.7L18 9.7l-3.7-3.7L3 17.3zM20.7 7a1 1 0 000-1.4l-2.3-2.3a1 1 0 00-1.4 0l-1.8 1.8L19 8.8 20.7 7z"/></svg>',
    settings: '<svg viewBox="0 0 24 24"><path d="M19.4 13a7.8 7.8 0 000-2l2-1.6-2-3.4-2.4 1a7.6 7.6 0 00-1.7-1l-.4-2.6H8.9l-.4 2.6a7.6 7.6 0 00-1.7 1l-2.4-1-2 3.4L4.6 11a7.8 7.8 0 000 2l-2 1.6 2 3.4 2.4-1c.5.4 1.1.7 1.7 1l.4 2.6h4.2l.4-2.6c.6-.3 1.2-.6 1.7-1l2.4 1 2-3.4-2-1.6zM12 15.5A3.5 3.5 0 1112 8.5a3.5 3.5 0 010 7z"/></svg>',
    prev: '<svg viewBox="0 0 24 24"><path d="M4 4h10v4H6v8h8v4H4V4zm12 3l5 5-5 5v-3H9v-4h7V7z"/></svg>',
    audio: '<svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 100 20 10 10 0 000-20zm0 3a7 7 0 016.3 10H14v-2h3a5 5 0 10-10 0h3v2H5.7A7 7 0 0112 5z"/></svg>',
    menu: '<svg viewBox="0 0 24 24"><path d="M3 6h18v2H3V6zm0 5h18v2H3v-2zm0 5h18v2H3v-2z"/></svg>',
    play: '<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>',
    restart: '<svg viewBox="0 0 24 24"><path d="M6 5h2v14H6zm3.5 7L19 5v14z"/></svg>',
    pause: '<svg viewBox="0 0 24 24"><path d="M6 5h4v14H6zm8 0h4v14h-4z"/></svg>',
    gen: '<svg viewBox="0 0 24 24"><path d="M19.4 13a7.8 7.8 0 000-2l2-1.6-2-3.4-2.4 1a7.6 7.6 0 00-1.7-1l-.4-2.6H8.9l-.4 2.6a7.6 7.6 0 00-1.7 1l-2.4-1-2 3.4L4.6 11a7.8 7.8 0 000 2l-2 1.6 2 3.4 2.4-1c.5.4 1.1.7 1.7 1l.4 2.6h4.2l.4-2.6c.6-.3 1.2-.6 1.7-1l2.4 1 2-3.4-2-1.6zM12 15.5A3.5 3.5 0 1112 8.5a3.5 3.5 0 010 7z"/></svg>',
    palette: '<svg viewBox="0 0 24 24"><path d="M12 3a9 9 0 000 18c1.7 0 1.5-1.2 1-2-.6-1 .3-2 1.3-2H17a4 4 0 004-4c0-5-4-8-9-8zm-5 9a1.5 1.5 0 110-3 1.5 1.5 0 010 3zm3-4a1.5 1.5 0 110-3 1.5 1.5 0 010 3zm5 0a1.5 1.5 0 110-3 1.5 1.5 0 010 3z"/></svg>',
    lock: '<svg viewBox="0 0 24 24"><path d="M12 1a5 5 0 00-5 5v3H5v12h14V9h-2V6a5 5 0 00-5-5zm3 8H9V6a3 3 0 016 0v3z"/></svg>',
    user: '<svg viewBox="0 0 24 24"><path d="M12 12a5 5 0 100-10 5 5 0 000 10zm0 2c-5 0-9 2.7-9 6v2h18v-2c0-3.3-4-6-9-6z"/></svg>',
    info: '<svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 100 20 10 10 0 000-20zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z"/></svg>',
    list: '<svg viewBox="0 0 24 24"><path d="M3 6h18v2H3V6zm0 5h18v2H3v-2zm0 5h18v2H3v-2z"/></svg>',
    home: '<svg viewBox="0 0 24 24"><path d="M12 3l9 8h-3v9h-5v-6h-2v6H6v-9H3z"/></svg>',
    tv: '<svg viewBox="0 0 24 24"><path d="M3 7h18v12H3V7zm2 2v8h14V9H5zm3-7l4 4 4-4 1.4 1.4L13.8 7h-3.6L6.6 3.4 8 2z"/></svg>',
    grid: '<svg viewBox="0 0 24 24"><path d="M3 4h18v3H3zm0 6h8v3H3zm10 0h8v3h-8zM3 16h12v3H3zm14 0h4v3h-4z"/></svg>',
    search: '<svg viewBox="0 0 24 24"><path d="M10 3a7 7 0 015.6 11.2l5.6 5.6-1.4 1.4-5.6-5.6A7 7 0 1110 3zm0 2a5 5 0 100 10 5 5 0 000-10z"/></svg>'
  };

  var MONTHS = {
    ru: ['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'],
    en: ['January','February','March','April','May','June','July','August','September','October','November','December'],
    nl: ['januari','februari','maart','april','mei','juni','juli','augustus','september','oktober','november','december']
  };
  var DAYS = {
    ru: ['Воскресенье','Понедельник','Вторник','Среда','Четверг','Пятница','Суббота'],
    en: ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],
    nl: ['zondag','maandag','dinsdag','woensdag','donderdag','vrijdag','zaterdag']
  };
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function fmtClock(d) { d = d || new Date(); return pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds()); }
  function fmtHM(ms) { var d = new Date(ms); return pad(d.getHours()) + ':' + pad(d.getMinutes()); }
  function fmtDur(ms) { var m = Math.round(ms / 60000); return Math.floor(m / 60) + ':' + pad(m % 60); }
  function fmtDate(d) {
    d = d || new Date(); var l = g.I18N.cur; var days = DAYS[l] || DAYS.en; var mon = MONTHS[l] || MONTHS.en;
    return days[d.getDay()] + ' ' + d.getDate() + ' ' + mon[d.getMonth()];
  }
  function fmtDayTab(d) { var l = g.I18N.cur; var mon = MONTHS[l] || MONTHS.en; return d.getDate() + ' ' + mon[d.getMonth()]; }
  function remainMin(now) { if (!now) return 0; return Math.max(0, Math.round((now.stop - Date.now()) / 60000)); }
  function progPct(now) { if (!now) return 0; var p = (Date.now() - now.start) / (now.stop - now.start); return Math.max(0, Math.min(1, p)) * 100; }

  // short logo placeholder text from channel name
  function logoText(name) {
    var m = String(name || '').toUpperCase().replace(/[^0-9A-ZА-Я ]/g, '').trim();
    var parts = m.split(/\s+/);
    if (parts.length >= 2) return (parts[0][0] || '') + (parts[1][0] || '') + (parts[2] ? parts[2][0] : '');
    return m.slice(0, 4);
  }
  function logoHtml(ch, cls) {
    if (ch.pict) return '<div class="logo ' + (cls || '') + '"><img src="' + esc(ch.pict) + '" onerror="this.style.display=\'none\'"></div>';
    return '<div class="logo ' + (cls || '') + '">' + esc(logoText(ch.name)) + '</div>';
  }

  g.UI = {
    el: el, esc: esc, ICON: ICON, tr: tr,
    fmtClock: fmtClock, fmtHM: fmtHM, fmtDur: fmtDur, fmtDate: fmtDate, fmtDayTab: fmtDayTab,
    remainMin: remainMin, progPct: progPct, logoText: logoText, logoHtml: logoHtml, pad: pad
  };
})(window);

/* Virtual list / grid for remote-control navigation (1.0.1).
 * Only the items near the visible area are in the DOM; moving the highlight toggles two class names
 * and slides one transform, so a keypress never rebuilds the whole list (big playlists stay smooth on
 * the TV's slow CPU). Items are absolutely positioned by index, so swapping the rendered window never
 * makes the content jump. */
(function (g) {
  'use strict';
  // opts: {n, cols, itemH, gap, pad, cls(i)->string, html(i)->string, focus, focusCls}
  function VGrid(viewport, opts) {
    this.vp = viewport; this.o = opts;
    this.cols = opts.cols || 1; this.gap = opts.gap || 0; this.pad = opts.pad || 0;
    // 1.3.3: room above the first row and below the last one, so the focus frame is not cut off
    this.padY = opts.padY != null ? opts.padY : Math.max(this.pad, 8);
    this.itemH = opts.itemH; this.n = opts.n;
    this.focus = Math.max(0, Math.min(this.n - 1, opts.focus || 0));
    this.focusCls = opts.focusCls || 'focus';
    this.from = 0; this.to = -1; this.y = 0; this.els = {};
    this.inner = document.createElement('div');
    this.inner.className = 'vin';
    this.inner.style.height = (this.padY * 2 + this.rows() * (this.itemH + this.gap)) + 'px';
    viewport.appendChild(this.inner);
    this.vpH = viewport.clientHeight || 800;
    this.vpW = viewport.clientWidth || 1800;
    this.cellW = (this.vpW - this.pad * 2 - (this.cols - 1) * this.gap) / this.cols;
    this.ensureVisible(true);
  }
  VGrid.prototype.rows = function () { return Math.ceil(this.n / this.cols); };
  VGrid.prototype.topOf = function (i) { return this.padY + Math.floor(i / this.cols) * (this.itemH + this.gap); };
  VGrid.prototype.itemHtml = function (i) {
    var c = this.o.cls(i) + (i === this.focus && this.focusCls ? ' ' + this.focusCls : '');
    var left = this.pad + (i % this.cols) * (this.cellW + this.gap);
    var style = 'top:' + this.topOf(i) + 'px;height:' + this.itemH + 'px;' +
      (this.cols > 1 ? 'left:' + left + 'px;width:' + this.cellW + 'px' : 'left:' + this.pad + 'px;right:' + this.pad + 'px');
    return '<div class="vi ' + c + '" data-i="' + i + '" style="' + style + '">' + this.o.html(i) + '</div>';
  };
  // render rows [r0, r1] (inclusive)
  VGrid.prototype.renderRange = function (r0, r1) {
    var from = r0 * this.cols, to = Math.min(this.n - 1, (r1 + 1) * this.cols - 1);
    var parts = [];
    for (var i = from; i <= to; i++) parts.push(this.itemHtml(i));
    this.inner.innerHTML = parts.join('');
    this.els = {};
    var ch = this.inner.children;
    for (var j = 0; j < ch.length; j++) this.els[from + j] = ch[j];
    this.from = from; this.to = to;
  };
  VGrid.prototype.ensureVisible = function (force) {
    var rowH = this.itemH + this.gap;
    var top = this.topOf(this.focus), bottom = top + this.itemH;
    var y = this.y, margin = Math.min(rowH, 40);
    if (top < y + margin) y = Math.max(0, top - Math.max(margin, this.padY));
    else if (bottom > y + this.vpH - margin) y = bottom - this.vpH + margin;
    var maxY = Math.max(0, this.padY * 2 + this.rows() * rowH - this.vpH);
    y = Math.max(0, Math.min(y, maxY));
    var moved = (y !== this.y);
    this.y = y;
    var visR0 = Math.floor(y / rowH), visR1 = Math.ceil((y + this.vpH) / rowH);
    var screenRows = Math.max(1, visR1 - visR0);
    var needFrom = visR0 * this.cols, needTo = Math.min(this.n - 1, (visR1 + 1) * this.cols - 1);
    if (force || needFrom < this.from || needTo > this.to) {
      // keep one extra screen above and below so the next pages are already in the DOM
      this.renderRange(Math.max(0, visR0 - screenRows), visR1 + screenRows);
    }
    if (moved || force) this.inner.style.transform = 'translate3d(0,' + (-y) + 'px,0)';
  };
  VGrid.prototype.setFocus = function (i) {
    if (!this.n) return;
    i = Math.max(0, Math.min(this.n - 1, i));
    var old = this.els[this.focus];
    if (old && this.focusCls) old.classList.remove(this.focusCls);
    this.focus = i;
    this.ensureVisible(false);
    var cur = this.els[i];
    if (cur && this.focusCls) cur.classList.add(this.focusCls);
  };
  VGrid.prototype.setFocusClass = function (cls) {
    var el = this.els[this.focus];
    if (el && this.focusCls) el.classList.remove(this.focusCls);
    this.focusCls = cls || '';
    if (el && cls) el.classList.add(cls);
  };
  VGrid.prototype.isRendered = function (i) { return i >= this.from && i <= this.to; };
  // redraw one item's content in place (e.g. its programme arrived)
  VGrid.prototype.update = function (i) {
    var el = this.els[i]; if (!el) return;
    el.innerHTML = this.o.html(i);
  };
  VGrid.prototype.updateAll = function () { for (var i = this.from; i <= this.to; i++) this.update(i); };
  VGrid.prototype.range = function () { return [this.from, this.to]; };
  g.UI.VGrid = VGrid;
})(window);
