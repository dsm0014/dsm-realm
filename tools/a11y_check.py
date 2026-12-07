#!/usr/bin/env python3
"""An axe-style accessibility audit in real Chrome (spec 14). Local only (needs Chrome); `make test` never runs this. Standard library only.

  python3 tools/a11y_check.py [--scenario running] [--web DIR]

axe-core is not vendored (the repository has no third-party code), so this runs a small set of the same kinds of rules inside the page:
document language and title, one main landmark, a name for every button, input, select, link and canvas, labels on form controls, duplicate ids,
references (aria-labelledby, aria-controls, label for) that point at nothing, positive tabindex, skipped heading levels, and a live region.
Each state is audited: the map view, the List view, a selected village (details panel) and a replay. Exit 1 on any finding or when a
state could not be measured. It is a floor, not a substitute for axe or a screen-reader pass.
"""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import screenshots as S

STATES = {"map": "", "list": "&view=list", "panel": "&select=demo/alpha", "replay": "&select=demo/alpha&replay=demo-hist-2&at=0.5"}

WRAP = """<!doctype html><meta charset=utf-8><body style="margin:0"><iframe id=f src="/?demo=1&scenario=%(scenario)s%(extra)s" width=1000 height=900 style="border:0"></iframe>
<pre id=out></pre><script>
document.getElementById('f').onload = function () { setTimeout(function () {
  var d = document.getElementById('f').contentDocument, bad = [];
  function vis(e) { return !(e.hidden || e.closest('[hidden]')); }
  function name(e) {
    var t = (e.getAttribute('aria-label') || '').trim();
    if (t) return t;
    var by = e.getAttribute('aria-labelledby');
    if (by) { t = by.split(/\\s+/).map(function (i) { var x = d.getElementById(i); return x ? x.textContent : ''; }).join(' ').trim(); if (t) return t; }
    if (e.id) { var l = d.querySelector('label[for="' + e.id + '"]'); if (l && l.textContent.trim()) return l.textContent.trim(); }
    if (e.closest('label') && e.closest('label').textContent.trim()) return e.closest('label').textContent.trim();
    if (e.tagName === 'INPUT' && /^(button|submit)$/.test(e.type) && e.value) return e.value;
    if (e.tagName !== 'INPUT' && e.tagName !== 'SELECT' && e.textContent.trim()) return e.textContent.trim();
    return (e.getAttribute('title') || '').trim();
  }
  if (!d.documentElement.lang) bad.push('html has no lang');
  if (!d.title.trim()) bad.push('document has no title');
  if (d.querySelectorAll('main').length !== 1) bad.push('expected exactly one main landmark, found ' + d.querySelectorAll('main').length);
  if (!d.querySelector('[aria-live]')) bad.push('no aria-live region');
  d.querySelectorAll('button, a[href], input, select, textarea, canvas[role=img], [role=button]').forEach(function (e) {
    if (!vis(e)) return;
    if (!name(e)) bad.push('no accessible name: ' + e.tagName.toLowerCase() + (e.id ? '#' + e.id : ''));
  });
  d.querySelectorAll('img').forEach(function (e) { if (vis(e) && !e.hasAttribute('alt')) bad.push('img without alt: ' + (e.src || '').slice(-30)); });
  var seen = {};
  d.querySelectorAll('[id]').forEach(function (e) { if (seen[e.id]) bad.push('duplicate id: ' + e.id); seen[e.id] = 1; });
  d.querySelectorAll('[aria-labelledby],[aria-controls],[aria-describedby]').forEach(function (e) {
    ['aria-labelledby', 'aria-controls', 'aria-describedby'].forEach(function (a) {
      (e.getAttribute(a) || '').split(/\\s+/).filter(Boolean).forEach(function (i) { if (!d.getElementById(i)) bad.push(a + ' points at a missing id: ' + i); });
    });
  });
  d.querySelectorAll('label[for]').forEach(function (e) { if (!d.getElementById(e.getAttribute('for'))) bad.push('label for a missing id: ' + e.getAttribute('for')); });
  d.querySelectorAll('[tabindex]').forEach(function (e) { if (parseInt(e.getAttribute('tabindex'), 10) > 0) bad.push('positive tabindex on ' + e.tagName.toLowerCase()); });
  var last = 0;
  d.querySelectorAll('h1,h2,h3,h4,h5,h6').forEach(function (e) {
    if (!vis(e)) return;
    var n = parseInt(e.tagName[1], 10);
    if (last && n > last + 1) bad.push('heading level skipped: h' + last + ' to h' + n);
    last = n;
  });
  document.getElementById('out').textContent = 'RESULT ' + JSON.stringify({ bad: bad });
}, 2000); };
</script>"""


def audit(chrome, port, scenario, extra):
    url = "http://127.0.0.1:%d/_audit?scenario=%s&extra=%s" % (port, urllib.parse.quote(scenario), urllib.parse.quote(extra))
    for attempt in range(4):
        if attempt:
            time.sleep(1.5)
        profile = tempfile.mkdtemp(prefix="realm-chrome-", dir=S.windows_temp() if S.is_windows_exe(chrome) else None)
        prof = S.winpath(profile) if S.is_windows_exe(chrome) else profile
        try:
            p = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + prof, "--window-size=1000,900",
                                "--virtual-time-budget=5000", "--dump-dom", url], capture_output=True, text=True, timeout=90)
        except (OSError, subprocess.TimeoutExpired):
            continue
        finally:
            shutil.rmtree(profile, ignore_errors=True)
        i = p.stdout.find("RESULT ")
        if i >= 0:
            return json.loads(p.stdout[i + 7:p.stdout.find("</pre>", i)].replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("&quot;", '"'))["bad"]
    return None


def main(argv):
    opts = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    scenario = opts.get("--scenario", "running")
    chrome = S.find_chrome()
    if not chrome:
        print("a11y_check: no Chrome found")
        return 1

    class H(S.Quiet):
        def do_GET(self):
            if self.path.startswith("/_audit?"):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                body = (WRAP % {"scenario": urllib.parse.quote(q["scenario"][0]), "extra": q.get("extra", [""])[0]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            super().do_GET()

    web = os.path.abspath(opts["--web"]) if "--web" in opts else os.path.join(os.path.dirname(HERE), "web")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: H(*a, directory=web, **k))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = 0
    try:
        for name, extra in STATES.items():
            found = audit(chrome, srv.server_address[1], scenario, extra)
            if found is None:
                print("%s: could not audit" % name)
                bad += 1
            else:
                print("%s: %s" % (name, "; ".join(sorted(set(found))) if found else "ok"))
                bad += 1 if found else 0
    finally:
        srv.shutdown()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
