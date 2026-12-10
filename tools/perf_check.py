#!/usr/bin/env python3
"""Draw-time benchmark in real Chrome (spec 20). Local only (needs Chrome); `make test` never runs this. Standard library only.

  python3 tools/perf_check.py [--scenarios many,running] [--runs 300] [--median 8] [--p95 16] [--frames [--seconds 3]] [--reduced-motion]

--frames counts the animation frames a page requests in --seconds (default 3) instead of timing draws; use `sample` for the animated sample world.

Loads each demo scenario at 1400 x 900, draws the map --runs times through the page's own paint function (each draw is followed by a pixel read-back, because canvas drawing is buffered and would otherwise not be timed), and prints the median
and 95th percentile draw time in milliseconds against the budgets (spec 20: 8 ms median, 16 ms 95th percentile for 8 villages).
Headless Chrome draws in software, so the numbers are a pessimistic guide, not the owner's laptop. Exit 1 over budget or when a
measurement could not be taken.
"""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import screenshots as S

WRAP = """<!doctype html><meta charset=utf-8><body style="margin:0"><iframe id=f src="/?demo=1%(sc)s" width=1400 height=900 style="border:0"></iframe><img src="/_slow" width=1 height=1><script>
document.getElementById('f').onload = function () { setTimeout(function () {
  var w = document.getElementById('f').contentWindow, r = w.__realm, t = [], g = w.document.getElementById('map').getContext('2d');
  function flush() { g.getImageData(0, 0, 1, 1); }                // canvas drawing is buffered: reading a pixel forces the work to finish
  for (var i = 0; i < 20; i++) { r.paint(0); flush(); }          // warm up (the bitmaps are built on the first draws)
  for (i = 0; i < %(runs)d; i++) { var t0 = performance.now(); r.paint(i * 16); flush(); t.push(performance.now() - t0); }
  var mode = '%(mode)s';
  function post(extra, n) { fetch('/_result', { method: 'POST', body: JSON.stringify({ times: [0], frames: n, extra: extra }) }); }
  if (mode === 'hidden') {                                       // a hidden tab (headless Chrome cannot hide one: the page's document is told it is hidden)
    var d = w.document, hid = false, hn = 0, raf2 = w.requestAnimationFrame, fills = 0, fr = w.CanvasRenderingContext2D.prototype.fillRect;
    Object.defineProperty(d, 'hidden', { configurable: true, get: function () { return hid; } });
    w.requestAnimationFrame = function (f) { hn++; return raf2.call(w, f); };
    var frames0 = hn;
    setTimeout(function () {
      var visibleFrames = hn - frames0;
      hid = true; d.dispatchEvent(new w.Event('visibilitychange'));
      var n0 = hn;
      setTimeout(function () {                                   // %(secs)d seconds hidden
        var hiddenFrames = hn - n0;
        w.CanvasRenderingContext2D.prototype.fillRect = function () { fills++; return fr.apply(this, arguments); };
        hid = false; d.dispatchEvent(new w.Event('visibilitychange'));
        var redrawNow = fills;                                   // drawn synchronously on return
        setTimeout(function () { post({ visibleFrames: visibleFrames, hiddenFrames: hiddenFrames, redrawNow: redrawNow, afterFrames: hn - n0 - hiddenFrames }, hiddenFrames); }, 1000);
      }, %(secs)d * 1000);
    }, 1000);
    return;
  }
  if (mode === 'toggle') {                                       // effects and frames after a change, before and after the Motion toggle
    var step = function (id) { var wd = JSON.parse(JSON.stringify(r.state.world)); wd.repos[0].running.steps.forEach(function (s) { if (s.id === id) s.state = 'passed'; }); wd.ts += 1; r.setWorld(wd); };
    step('s2'); var ea = r.effects();
    var btn = w.document.getElementById('btn-motion'), pressed0 = btn.getAttribute('aria-pressed');
    btn.click();
    var pressed1 = btn.getAttribute('aria-pressed');
    step('s4'); var eb = r.effects(), tn = 0, raf3 = w.requestAnimationFrame;
    w.requestAnimationFrame = function (f) { tn++; return raf3.call(w, f); };
    setTimeout(function () { post({ before: ea, after: eb, pressed0: pressed0, pressed1: pressed1, framesAfter: tn }, tn); }, 2000);
    return;
  }
  if (mode === 'ambient') {                                      // idle scenario with its clock running: state pictures equal the still picture, the rest changes
    var cv = w.document.getElementById('map'), g2 = cv.getContext('2d'), k = cv.width / 1000;
    r.paint(0);
    var regs = r.regions(), still = g2.getImageData(0, 0, cv.width, cv.height), rs0 = JSON.stringify(regs);
    var vill = regs.filter(function (q) { return q.w > 0 && /allowed|refused/.test(q.tip) && /idle|running|unknown/.test(q.tip); });
    var mask = new Uint8Array(cv.width * cv.height);
    function mark(q, v) { for (var y = Math.max(0, Math.floor(q.y * k)); y < Math.min(cv.height, Math.ceil((q.y + q.h) * k)); y++) for (var x = Math.max(0, Math.floor(q.x * k)); x < Math.min(cv.width, Math.ceil((q.x + q.w) * k)); x++) mask[y * cv.width + x] = v; }
    regs.forEach(function (q) { if (vill.indexOf(q) < 0 && !/rest at the tavern/.test(q.tip)) mark(q, 1); });
    vill.forEach(function (q) { var s = q.w / 200; mark({ x: q.x + 150 * s, y: q.y + 36 * s, w: 44 * s, h: 28 * s }, 0); });   // the idle crier is a pose, not a status
    var stateCells = 0; mask.forEach(function (v) { stateCells += v; });
    var diffState = 0, diffAll = 0, changes = 0, prev = null, regionsSame = true;
    for (var t = 1000; t <= 4000; t += 125) {
      r.paint(t);
      var im = g2.getImageData(0, 0, cv.width, cv.height), sig = 0, i;
      for (i = 0; i < im.data.length; i += 4) {
        var same = im.data[i] === still.data[i] && im.data[i + 1] === still.data[i + 1] && im.data[i + 2] === still.data[i + 2];
        if (!same) { diffAll++; if (mask[i / 4]) diffState++; }
      }
      var cur = 0;
      for (i = 0; i < im.data.length; i += 4) cur = (cur * 31 + im.data[i] + 7 * im.data[i + 1] + 13 * im.data[i + 2]) | 0;   // a checksum of the whole picture
      if (prev !== null && cur !== prev) changes++;
      prev = cur;
      if (JSON.stringify(r.regions()) !== rs0) regionsSame = false;
    }
    post({ stateCells: stateCells, diffState: diffState, diffAll: diffAll, changes: changes, regionsSame: regionsSame, villages: vill.length }, 0);
    return;
  }
  if (%(frames)d) {                                              // count animation frames requested over %(secs)d seconds
    var n = 0, raf = w.requestAnimationFrame;
    w.requestAnimationFrame = function (f) { n++; return raf.call(w, f); };
    r.render();                                                  // a change: one draw, then the loop must stop unless something moves
    setTimeout(function () { fetch('/_result', { method: 'POST', body: JSON.stringify({ times: [0], frames: n }) }); }, %(secs)d * 1000);
    return;
  }
  fetch('/_result', { method: 'POST', body: JSON.stringify({ times: t }) });
}, 500); };
</script>"""


def stats(times):
    t = sorted(times)
    return t[len(t) // 2], t[min(len(t) - 1, int(len(t) * 0.95))]


def check_mode(mode, name, x, secs):
    """The motion checks (specs 09, 20, 23). Prints the measurements and returns 1 when one is wrong."""
    if mode == "hidden":                       # the tab is hidden for `secs` seconds, then comes back
        ok = x.get("visibleFrames", 0) > 5 and x.get("hiddenFrames", 1) == 0 and x.get("redrawNow", 0) > 0 and x.get("afterFrames", 0) >= 0
    elif mode == "toggle":                     # run with and without --reduced-motion: the toggle flips what a change does
        reduced = bool(x.get("pressed0") == "false")
        ok = (x.get("before", 0) == 0 and x.get("after", 0) > 0 and x.get("framesAfter", 0) > 5) if reduced else \
             (x.get("before", 0) > 0 and x.get("after", 99) <= x.get("before", 0) and x.get("framesAfter", 99) <= 3)   # no new effect after the toggle
        ok = ok and x.get("pressed0") != x.get("pressed1")
    else:                                      # ambient
        ok = x.get("stateCells", 0) > 1000 and x.get("diffState", 1) == 0 and x.get("diffAll", 0) > 0 and x.get("changes", 0) >= 2 and x.get("regionsSame") is True
    print("%s %s: %s: %s" % (mode, name, json.dumps(x, sort_keys=True), "ok" if ok else "WRONG"))
    return 0 if ok else 1


def main(argv):
    opts = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    mode = opts.get("--mode", "")
    scenarios = opts.get("--scenarios", {"hidden": "sample", "toggle": "sample", "ambient": "idle-live"}.get(mode, "many,running")).split(",")
    runs, med_budget, p95_budget = int(opts.get("--runs", 300)), float(opts.get("--median", 8)), float(opts.get("--p95", 16))
    secs = max(1, int(opts.get("--seconds", 3)))
    chrome = S.find_chrome()
    if not chrome:
        print("perf_check: no Chrome found")
        return 1
    result = {}

    class H(S.Quiet):
        def do_GET(self):
            if self.path.startswith("/_bench?"):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                name = q["s"][0]
                sc = "" if name == "sample" else "&scenario=idle&animate=1" if name == "idle-live" else "&scenario=" + urllib.parse.quote(name)
                body = (WRAP % {"sc": sc, "runs": runs, "frames": 1 if "--frames" in argv else 0, "secs": secs, "mode": mode}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/_slow"):             # keeps the page's load event open until the result arrives
                for _ in range(300 + secs * 10):
                    if "times" in result:
                        break
                    time.sleep(0.1)
                self.send_response(204)
                self.end_headers()
                return
            super().do_GET()

        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0"))
            result.update(json.loads(self.rfile.read(n) or b"{}"))
            self.send_response(204)
            self.end_headers()

    web = os.path.join(os.path.dirname(HERE), "web")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: H(*a, directory=web, **k))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = 0
    try:
        for name in scenarios:
            result.clear()
            shot = os.path.join(tempfile.gettempdir(), "realm-perf-%d.png" % os.getpid())
            for attempt in range(4):                      # WSL forwards a new port after a moment
                if "times" in result:
                    break
                if attempt:
                    time.sleep(1.5)
                profile = tempfile.mkdtemp(prefix="realm-chrome-", dir=S.windows_temp() if S.is_windows_exe(chrome) else None)
                try:
                    args = S.chrome_args(chrome, "http://127.0.0.1:%d/_bench?s=%s" % (srv.server_address[1], name), shot, profile, (1400, 900), "1")
                    extra = ["--force-prefers-reduced-motion"] if "--reduced-motion" in argv else []
                    subprocess.run(args[:-1] + extra + ["--timeout=%d" % (30000 + secs * 1000), args[-1]], capture_output=True, timeout=120)
                except (OSError, subprocess.TimeoutExpired):
                    pass
                finally:
                    shutil.rmtree(profile, ignore_errors=True)
            if os.path.exists(shot):
                os.remove(shot)
            if "times" not in result:
                print("%s: could not measure" % name)
                bad += 1
                continue
            if mode:
                bad += check_mode(mode, name, result.get("extra") or {}, secs)
                continue
            if "frames" in result:                          # --frames: animation frames requested in 3 s (the animated sample moves; others must not)
                want_still = name != "sample" or "--reduced-motion" in argv
                ok = result["frames"] <= (3 if want_still else 10 ** 9) and (want_still or result["frames"] > 10 * secs)
                print("%s: %d animation frames in %d s (%s): %s" % (name, result["frames"], secs, "must be about zero" if want_still else "must keep animating", "ok" if ok else "WRONG"))
                bad += 0 if ok else 1
                continue
            med, p95 = stats(result["times"])
            ok = med <= med_budget and p95 <= p95_budget
            print("%s: median %.2f ms, p95 %.2f ms over %d draws (budget %g / %g): %s" % (name, med, p95, len(result["times"]), med_budget, p95_budget, "ok" if ok else "OVER BUDGET"))
            bad += 0 if ok else 1
    finally:
        srv.shutdown()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
