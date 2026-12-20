/* Build the app for packaging: dist/app = app/ with all JS joined and minified into one file and the
 * CSS minified. Pictures are copied as they are. The sources in app/ stay readable.
 *   cd webos/tools && npm install && node build.js
 *   cd .. && ares-package -o <out> dist/app service
 */
'use strict';
var fs = require('fs'), path = require('path');
var Terser = require('terser'), csso = require('csso');

var ROOT = path.resolve(__dirname, '..'), SRC = path.join(ROOT, 'app'), OUT = path.join(ROOT, 'dist', 'app');

function rm(p) { if (fs.existsSync(p)) fs.rmSync(p, { recursive: true, force: true }); }
function copy(a, b) {
  var st = fs.statSync(a);
  if (st.isDirectory()) { fs.mkdirSync(b, { recursive: true }); fs.readdirSync(a).forEach(function (n) { copy(path.join(a, n), path.join(b, n)); }); }
  else fs.copyFileSync(a, b);
}
function size(p) { return fs.statSync(p).size; }

(async function () {
  rm(path.join(ROOT, 'dist'));
  copy(SRC, OUT);
  ['index.test.html'].forEach(function (f) { rm(path.join(OUT, f)); });

  var html = fs.readFileSync(path.join(SRC, 'index.html'), 'utf8');
  var re = /\s*<script src="(js\/[^"]+)"><\/script>/g, m, files = [];
  while ((m = re.exec(html))) files.push(m[1]);
  if (!files.length) throw new Error('no scripts found in index.html');

  var opts = { ecma: 5, compress: { passes: 2 }, mangle: true, output: { comments: false }, safari10: false };
  var code = {}, before = 0;
  files.forEach(function (f) { code[f] = fs.readFileSync(path.join(SRC, f), 'utf8'); before += code[f].length; });
  var js = await Terser.minify(code, opts);
  if (js.error) throw js.error;
  fs.writeFileSync(path.join(OUT, 'js', 'app.min.js'), js.code);
  files.forEach(function (f) { rm(path.join(OUT, f)); });

  // the XMLTV worker is loaded by its own URL: minify it in place
  var wk = path.join(OUT, 'js', 'xmltv-worker.js');
  if (fs.existsSync(wk)) { var w = await Terser.minify(fs.readFileSync(wk, 'utf8'), opts); if (w.error) throw w.error; fs.writeFileSync(wk, w.code); }

  var cssSrc = fs.readFileSync(path.join(SRC, 'css', 'app.css'), 'utf8');
  var css = csso.minify(cssSrc, { restructure: false }).css;
  fs.writeFileSync(path.join(OUT, 'css', 'app.css'), css);

  var first = true;
  html = html.replace(re, function () { if (first) { first = false; return '\n  <script src="js/app.min.js"></script>'; } return ''; });
  fs.writeFileSync(path.join(OUT, 'index.html'), html);

  console.log('JS  ' + files.length + ' files ' + before + ' B -> app.min.js ' + js.code.length + ' B');
  console.log('CSS ' + cssSrc.length + ' B -> ' + css.length + ' B');
})().catch(function (e) { console.error(e); process.exit(1); });
