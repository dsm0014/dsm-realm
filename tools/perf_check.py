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


def main(argv):
    opts = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    scenarios = opts.get("--scenarios", "many,running").split(",")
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
                body = (WRAP % {"sc": "" if name == "sample" else "&scenario=" + urllib.parse.quote(name), "runs": runs, "frames": 1 if "--frames" in argv else 0, "secs": secs}).encode()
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
