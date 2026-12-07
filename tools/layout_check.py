#!/usr/bin/env python3
"""Layout checks in real Chrome (spec 13). Local only (needs Chrome); `make test` never runs this. Standard library only.

  python3 tools/layout_check.py [--widths 320,360,390,640,768,1920] [--scenario running]

For each width the demo page is loaded in an iframe of exactly that width and measured: the page must not scroll
horizontally, and below 761 px every visible button, chip, input and select must be at least 44 x 44 CSS pixels (spec 13: the
44 px rule is for touch). Prints one line per width; exit 1 on any failure or when a measurement could not be taken.
"""
import http.server, os, shutil, subprocess, sys, tempfile, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import screenshots as S

WRAP = """<!doctype html><meta charset=utf-8><body style="margin:0"><iframe id=f src="/?demo=1&scenario=%(scenario)s" width=%(w)d height=900 style="border:0"></iframe>
<pre id=out></pre><script>
document.getElementById('f').onload = function () { setTimeout(function () {
  var d = document.getElementById('f').contentDocument, small = [], n = 0;
  d.querySelectorAll('button, .chip, input, select').forEach(function (e) {
    if (e.hidden || e.closest('[hidden]')) return;
    var b = e.getBoundingClientRect();
    if (b.width === 0 && b.height === 0) return;
    n++;
    if (b.width < 44 || b.height < 44) small.push((e.id || e.className || e.tagName) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height));
  });
  document.getElementById('out').textContent = 'RESULT ' + JSON.stringify({ n: n, small: small, scrollW: d.documentElement.scrollWidth, innerW: d.defaultView.innerWidth });
}, 1500); };
</script>"""


def measure(chrome, port, w, scenario):
    url = "http://127.0.0.1:%d/_measure?w=%d&scenario=%s" % (port, w, scenario)
    for attempt in range(4):                       # WSL forwards a new port after a moment
        if attempt:
            time.sleep(1.5)
        profile = tempfile.mkdtemp(prefix="realm-chrome-", dir=S.windows_temp() if S.is_windows_exe(chrome) else None)
        prof = S.winpath(profile) if S.is_windows_exe(chrome) else profile
        try:
            p = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + prof,
                                "--window-size=%d,900" % max(w, S.MIN_WINDOW), "--virtual-time-budget=4000", "--dump-dom", url],
                               capture_output=True, text=True, timeout=90)
        except (OSError, subprocess.TimeoutExpired):
            continue
        finally:
            shutil.rmtree(profile, ignore_errors=True)
        i = p.stdout.find("RESULT ")
        if i >= 0:
            import json
            return json.loads(p.stdout[i + 7:p.stdout.find("</pre>", i)])
    return None


def main(argv):
    opts = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    widths = [int(x) for x in opts.get("--widths", "320,360,390,640,768,1920").split(",")]
    scenario = opts.get("--scenario", "running")
    chrome = S.find_chrome()
    if not chrome:
        print("layout_check: no Chrome found")
        return 1

    class H(S.Quiet):
        def do_GET(self):
            if self.path.startswith("/_measure?"):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                body = (WRAP % {"w": int(q["w"][0]), "scenario": urllib.parse.quote(q["scenario"][0])}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            super().do_GET()

    web = os.path.join(os.path.dirname(HERE), "web")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: H(*a, directory=web, **k))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = 0
    try:
        for w in widths:
            m = measure(chrome, srv.server_address[1], w, scenario)
            if m is None:
                print("%d px: could not measure" % w)
                bad += 1
                continue
            problems = []
            if m["scrollW"] > m["innerW"]:
                problems.append("scrolls horizontally (%d > %d)" % (m["scrollW"], m["innerW"]))
            if w < 761 and m["small"]:
                problems.append("controls under 44 px: " + ", ".join(m["small"]))
            print("%d px: %d controls, %s" % (w, m["n"], "; ".join(problems) if problems else "ok"))
            bad += 1 if problems else 0
    finally:
        srv.shutdown()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
