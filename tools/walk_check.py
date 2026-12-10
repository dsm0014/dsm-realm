#!/usr/bin/env python3
"""Scripted walks in real Chrome (specs 11, 13, 14). Local only (needs Chrome); `make test` never runs this. Standard library only.

  python3 tools/walk_check.py [--web DIR]

Run by `make a11y`. Each walk loads the page in a same-origin iframe and drives it with synthetic events, so no CDP and no phone are needed:
  keyboard  Tab order (the map is focusable, no positive tabindex), then keys only on the map: arrows move between villages, Enter selects,
            Escape clears, + - 0 zoom, Shift+arrows pan; the List view and its buttons, the zoom buttons and the roster chips.
  touch     PointerEvents (touch type): Ctrl+wheel, two-finger pinch, double tap in and out, one-pointer drag pan with its click swallowed, Fit.
  replay    with the page pretending to be live (token entered, commands enabled) a replay blocks Pause and Stop, a forced click on them sends
            nothing, and the other villages keep their live state.
  nofeat    with EventSource and ResizeObserver deleted before the page loads: the page polls /api/world and follows the window resize event.
Exit 1 on any failed check or when a walk could not run. Owner decision 2026-12-09: only Chrome on this machine is supported, and this plus
`tools/a11y_check.py` replaces the manual screen-reader and phone passes.
"""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import screenshots as S

HELPERS = """
function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
var results = [];
function check(name, ok, detail) { results.push({ name: name, ok: !!ok, detail: ok ? '' : String(detail === undefined ? '' : detail) }); }
function frame(src, w) {
  return new Promise(function (res) {
    var f = document.createElement('iframe'); f.width = w || 1000; f.height = 900; f.style.border = '0';
    f.onload = function () { setTimeout(function () { res(f); }, 800); };
    f.src = src; document.body.appendChild(f);
  });
}
function key(win, el, k, extra) { el.dispatchEvent(new win.KeyboardEvent('keydown', Object.assign({ key: k, bubbles: true, cancelable: true }, extra || {}))); }
function ptr(win, el, type, id, x, y, kind) { el.dispatchEvent(new win.PointerEvent(type, { pointerId: id, pointerType: kind || 'touch', clientX: x, clientY: y, bubbles: true, isPrimary: id === 1 })); }
function finish() { document.getElementById('out').textContent = 'RESULT ' + JSON.stringify(results); }
"""

KEYBOARD = """
async function walk() {
  var f = await frame('/?demo=1&scenario=running'), w = f.contentWindow, d = f.contentDocument, R = w.__realm, map = d.getElementById('map');
  var bad = d.querySelectorAll('[tabindex]:not([tabindex="0"]):not([tabindex="-1"])').length;
  check('the map is focusable and nothing has a positive tabindex', map.tabIndex === 0 && bad === 0, 'tabIndex ' + map.tabIndex + ', other ' + bad);
  var seq = [].slice.call(d.querySelectorAll('button, canvas, input, select, a[href], [tabindex]')).filter(function (e) { return !e.closest('[hidden]') && !e.disabled && e.tabIndex >= 0; });
  check('the map comes after the roster chips in the Tab order and before the panel', seq.indexOf(map) > seq.indexOf(d.querySelector('#roster .chip')) && seq.indexOf(map) < seq.indexOf(d.getElementById('panel-toggle')), 'order');
  map.focus(); check('the map takes keyboard focus', d.activeElement === map);
  var live = d.getElementById('announce');
  key(w, map, 'ArrowRight'); var first = live.textContent;
  check('an arrow key focuses a village and announces it', /./.test(first), first);
  var heard = [first];
  ['ArrowDown', 'ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown'].forEach(function (k) { key(w, map, k); heard.push(live.textContent); });
  check('arrows move between villages and stations', heard.filter(function (t, i) { return i && t !== heard[i - 1]; }).length >= 2 && R.state.selected === null, heard.join(' | '));
  for (var i = 0; i < 6 && R.state.selected === null; i++) { key(w, map, ['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp'][i % 4]); key(w, map, 'Enter'); }
  check('Enter selects the focused village', R.state.selected !== null, R.state.selected);
  check('the panel shows the selected village', d.getElementById('panel-body').textContent.indexOf(R.state.selected) >= 0);
  key(w, map, 'Escape');
  check('Escape clears the selection', R.state.selected === null, R.state.selected);
  key(w, map, '+'); var z1 = R.input.zoom(); key(w, map, '+'); var z2 = R.input.zoom();
  check('+ zooms in, and again', z1 > 1 && z2 > z1, z1 + ' ' + z2);
  key(w, map, 'ArrowRight', { shiftKey: true }); var p1 = R.input.pan();
  key(w, map, 'ArrowDown', { shiftKey: true }); var p2 = R.input.pan();
  check('Shift+Right and Shift+Down pan the zoomed map', p1.x > 0 && p2.y > p1.y, JSON.stringify([p1, p2]));
  key(w, map, 'ArrowLeft', { shiftKey: true }); var p3 = R.input.pan();
  check('Shift+Left pans back', p3.x < p1.x, JSON.stringify([p1, p3]));
  key(w, map, '-'); check('- zooms out', R.input.zoom() < z2, R.input.zoom());
  key(w, map, '0'); check('0 fits the whole map', R.input.zoom() === 1 && R.input.pan().x === 0 && R.input.pan().y === 0);
  key(w, map, 'ArrowRight', { shiftKey: true }); check('Shift+arrow at Fit does nothing', R.input.pan().x === 0);
  var zb = [].slice.call(d.querySelectorAll('.zoombar button'));
  check('the zoom bar has + - Fit as named buttons', zb.length === 3 && zb.every(function (b) { return b.getAttribute('aria-label'); }), zb.length);
  zb[0].click(); check('the + button zooms', R.input.zoom() > 1); zb[2].click(); check('the Fit button resets', R.input.zoom() === 1);
  var chip = d.querySelector('#roster .chip'); chip.focus(); chip.click(); chip = d.querySelector('#roster .chip');
  check('a roster chip selects its village from the keyboard', R.state.selected !== null && chip.getAttribute('aria-pressed') === 'true', R.state.selected);
  var vb = d.getElementById('btn-view'); vb.focus(); vb.click();
  check('the List view button opens the List view', R.state.view === 'list' && !d.getElementById('listview').hidden && d.getElementById('stage').hidden);
  var lb = [].slice.call(d.querySelectorAll('#listview button'));
  check('the List view has a labelled button per village', lb.length >= 3 && lb.every(function (b) { return /^Select /.test(b.getAttribute('aria-label')); }), lb.length);
  R.state.selected = null; lb[1].focus(); lb[1].click();
  check('a List view button selects that village', R.state.selected === lb[1].textContent, R.state.selected);
  check('the List view names the make commands and has no suspend button', /make maint-suspend/.test(d.getElementById('listview').textContent) && !/suspend|resume/i.test(lb.map(function (b) { return b.textContent; }).join(' ')));
  vb.click(); check('the same button returns to the map', R.state.view === 'map' && !d.getElementById('stage').hidden);
  finish();
}
walk();
"""

TOUCH = """
async function walk() {
  var f = await frame('/?demo=1&scenario=running', 900), w = f.contentWindow, d = f.contentDocument, R = w.__realm, I = R.input, map = d.getElementById('map');
  var b = map.getBoundingClientRect(), cx = b.left + b.width / 2, cy = b.top + b.height / 2;
  check('at Fit the map lets the page scroll vertically', map.style.touchAction === 'pan-y' && I.zoom() === 1, map.style.touchAction);
  map.dispatchEvent(new w.WheelEvent('wheel', { ctrlKey: true, deltaY: -100, clientX: cx, clientY: cy, bubbles: true, cancelable: true }));
  check('Ctrl+wheel zooms in', I.zoom() > 1, I.zoom());
  d.querySelectorAll('.zoombar button')[2].click(); check('Fit returns to 1x', I.zoom() === 1 && map.style.touchAction === 'pan-y');
  ptr(w, map, 'pointerdown', 1, cx - 50, cy, 'touch'); ptr(w, map, 'pointerdown', 2, cx + 50, cy, 'touch');
  ptr(w, map, 'pointermove', 2, cx + 150, cy, 'touch'); ptr(w, map, 'pointermove', 1, cx - 150, cy, 'touch');
  var pz = I.zoom(); ptr(w, map, 'pointerup', 1, cx - 150, cy, 'touch'); ptr(w, map, 'pointerup', 2, cx + 150, cy, 'touch');
  check('a two-finger pinch zooms in (about 3x here)', pz > 2 && pz <= 4, pz);
  check('a zoomed map takes touch for itself (no page scroll)', map.style.touchAction === 'none');
  var p0 = I.pan(), sel = R.state.selected;
  ptr(w, map, 'pointerdown', 1, cx, cy, 'touch'); ptr(w, map, 'pointermove', 1, cx - 80, cy - 40, 'touch'); ptr(w, map, 'pointerup', 1, cx - 80, cy - 40, 'touch');
  map.dispatchEvent(new w.MouseEvent('click', { clientX: cx - 80, clientY: cy - 40, bubbles: true, cancelable: true }));
  var p1 = I.pan();
  check('a one-finger drag pans', p1.x !== p0.x || p1.y !== p0.y, JSON.stringify([p0, p1]));
  check('the click that ends a drag selects nothing', R.state.selected === sel, R.state.selected);
  d.querySelectorAll('.zoombar button')[2].click(); await sleep(400);
  ptr(w, map, 'pointerdown', 1, cx, cy, 'touch'); ptr(w, map, 'pointerup', 1, cx, cy, 'touch');
  ptr(w, map, 'pointerdown', 1, cx, cy, 'touch'); ptr(w, map, 'pointerup', 1, cx, cy, 'touch');
  check('a double tap zooms in to 2.5x', I.zoom() === 2.5, I.zoom());
  await sleep(400);
  ptr(w, map, 'pointerdown', 1, cx, cy, 'touch'); ptr(w, map, 'pointerup', 1, cx, cy, 'touch');
  ptr(w, map, 'pointerdown', 1, cx, cy, 'touch'); ptr(w, map, 'pointerup', 1, cx, cy, 'touch');
  check('a second double tap zooms back out', I.zoom() === 1, I.zoom());
  map.dispatchEvent(new w.MouseEvent('dblclick', { clientX: cx, clientY: cy, bubbles: true }));
  check('a mouse double click zooms in too', I.zoom() === 2.5, I.zoom());
  d.querySelectorAll('.zoombar button')[2].click(); check('Fit works after all that', I.zoom() === 1 && I.pan().x === 0 && I.pan().y === 0);
  finish();
}
walk();
"""

REPLAY = """
async function walk() {
  var f = await frame('/?demo=1&scenario=running&select=demo/alpha&replay=demo-hist-2&at=0.5'), w = f.contentWindow, d = f.contentDocument, R = w.__realm, S = R.state;
  var posts = [], real = w.fetch; w.fetch = function (u, o) { posts.push([String(u), o && o.method]); return real.apply(w, arguments); };
  var live = JSON.stringify(S.world.repos.filter(function (r) { return r.repo !== 'demo/alpha'; }));
  S.demo = false; S.sessionKnown = true; S.commandsEnabled = true; S.token = 'x'; S.replay = S.replay || null;
  check('the replay opened', !!S.replay && S.replay.repo === 'demo/alpha', JSON.stringify(S.replay && S.replay.repo));
  R.render();
  var note = d.getElementById('replay-note');
  check('the replay, not live banner is shown', !note.hidden && /Replay, not live/.test(note.textContent) && /other villages are live/.test(note.textContent), note.textContent);
  var pause = d.getElementById('btn-pause'), stop = d.getElementById('btn-stop');
  check('Pause and Stop are disabled with the replay reason', pause.disabled && stop.disabled && /Replay/.test(pause.title), pause.title);
  pause.onclick(); stop.onclick();
  check('forcing the handlers sends nothing and says why', posts.filter(function (p) { return /command/.test(p[0]); }).length === 0 && /Replay is not live/.test(S.notice), JSON.stringify([posts, S.notice]));
  var run = d.getElementById('btn-run'), maint = d.getElementById('btn-maint');
  check('the panel Run and Maintainer pass buttons are disabled too', !!run && run.disabled && maint.disabled);
  check('the other villages keep their live state', JSON.stringify(S.world.repos.filter(function (r) { return r.repo !== 'demo/alpha'; })) === live);
  var mid = R.state.world.repos.length;
  S.replay = null; R.render();
  check('closing the replay lifts the block', note.hidden && !pause.disabled && mid > 1, pause.title);
  finish();
}
walk();
"""

NOFEAT = """
async function walk() {
  var f = await frame('/_nofeat', 1000), w = f.contentWindow, d = f.contentDocument;
  check('the test stub removed EventSource and ResizeObserver', w.EventSource === undefined && w.ResizeObserver === undefined);
  await sleep(7000);
  var worlds = w.__fetches.filter(function (u) { return u === '/api/world'; }).length;
  check('without EventSource the page polls /api/world every few seconds', worlds >= 3, worlds + ' fetches: ' + w.__fetches.join(','));
  check('the connection badge says polling', d.getElementById('conn').textContent === 'polling', d.getElementById('conn').textContent);
  var c = d.getElementById('map'), before = c.getBoundingClientRect().width;
  f.width = 620; w.dispatchEvent(new w.Event('resize')); await sleep(600);
  var after = c.getBoundingClientRect().width;
  check('without ResizeObserver the map follows the window resize event', after < before && Math.abs(c.width / (w.devicePixelRatio || 1) - after) < 2, before + ' -> ' + after + ' (backing ' + c.width + ')');
  finish();
}
walk();
"""

STUB = """<script>
delete window.EventSource; delete window.ResizeObserver;
window.__fetches = [];
window.fetch = function (u) {
  window.__fetches.push(String(u));
  var body = String(u) === '/api/session' ? { commands_enabled: false } : { version: 1, ts: Date.now() / 1000, repos: [], global: {} };
  return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
};
</script>"""

WALKS = {"keyboard": KEYBOARD, "touch": TOUCH, "replay": REPLAY, "nofeat": NOFEAT}


def page(name):
    return ("<!doctype html><meta charset=utf-8><body style='margin:0'><pre id=out></pre><script>" + HELPERS + "</script><script>" + WALKS[name] + "</script>").encode()


def run(chrome, port, name):
    url = "http://127.0.0.1:%d/_walk/%s" % (port, name)
    for attempt in range(3):
        if attempt:
            time.sleep(1.5)
        profile = tempfile.mkdtemp(prefix="realm-chrome-", dir=S.windows_temp() if S.is_windows_exe(chrome) else None)
        prof = S.winpath(profile) if S.is_windows_exe(chrome) else profile
        try:
            p = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + prof, "--window-size=1100,950",
                                "--virtual-time-budget=40000", "--dump-dom", url], capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired):
            continue
        finally:
            shutil.rmtree(profile, ignore_errors=True)
        i = p.stdout.find("RESULT ")
        if i >= 0:
            raw = p.stdout[i + 7:p.stdout.find("</pre>", i)]
            return json.loads(raw.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("&quot;", '"'))
    return None


def main(argv):
    opts = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    chrome = S.find_chrome()
    if not chrome:
        print("walk_check: no Chrome found")
        return 1
    web = os.path.abspath(opts["--web"]) if "--web" in opts else os.path.join(os.path.dirname(HERE), "web")

    class H(S.Quiet):
        def send(self, body):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urllib.parse.urlparse(self.path).path
            if path.startswith("/_walk/"):
                return self.send(page(path[7:]))
            if path == "/_nofeat":
                with open(os.path.join(web, "index.html"), encoding="utf-8") as f:
                    return self.send(f.read().replace("<head>", "<head>" + STUB, 1).encode())
            super().do_GET()

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: H(*a, directory=web, **k))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = 0
    try:
        for name in WALKS:
            res = run(chrome, srv.server_address[1], name)
            if res is None:
                print("%s: could not run" % name)
                bad += 1
                continue
            fails = [r for r in res if not r["ok"]]
            print("%s: %d checks, %s" % (name, len(res), "ok" if not fails else "%d failed" % len(fails)))
            for r in fails:
                print("  FAIL %s %s" % (r["name"], r["detail"]))
            bad += 1 if fails or not res else 0
    finally:
        srv.shutdown()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
