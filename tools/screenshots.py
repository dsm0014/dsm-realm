#!/usr/bin/env python3
"""Render demo scenarios with headless Chrome (spec 18). Standard library only; local use, never run by `make test`.

  python3 tools/screenshots.py [--out DIR] [--scenarios a,b,...] [--size WxH] [--scale N] [--chrome PATH]

Serves web/ on a free local port and opens `?demo=1&scenario=NAME` for each scenario (a named scenario is still and
deterministic). Chrome comes from --chrome, $CHROME, google-chrome / chromium on PATH, or the owner's Windows Chrome when
running under WSL. Every render uses a fresh temporary profile that is deleted afterwards. The page keeps an event stream
open, so there is no virtual-time budget: a plain --timeout is used. Prints one line per file; exit 1 if any render failed.
"""
import argparse, http.server, os, shutil, subprocess, sys, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = ["unknown", "halted", "many", "fleet"]
TALL = {"many": 1300, "fleet": 1500}                # scenarios with hamlet rows need a taller window
WINDOWS_CHROME = "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"


def find_chrome(explicit=None):
    for c in (explicit, os.environ.get("CHROME")):
        if c:
            return c
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(name)
        if p:
            return p
    return WINDOWS_CHROME if os.path.exists(WINDOWS_CHROME) else None


def is_windows_exe(path):
    return path.lower().endswith(".exe")


def windows_temp():
    """The Windows TEMP folder as a WSL path, or None (profiles on the WSL filesystem make chrome.exe flaky)."""
    try:
        win = subprocess.run(["cmd.exe", "/c", "echo %TEMP%"], capture_output=True, text=True, cwd="/mnt/c", timeout=15).stdout.strip()
        path = subprocess.run(["wslpath", "-u", win], capture_output=True, text=True, timeout=15).stdout.strip()
        return path if path and os.path.isdir(path) else None
    except (OSError, subprocess.SubprocessError):
        return None


def winpath(p):
    return subprocess.run(["wslpath", "-w", p], capture_output=True, text=True, check=True).stdout.strip()


def chrome_args(chrome, url, out_png, profile, size, scale):
    shot, prof = (winpath(out_png), winpath(profile)) if is_windows_exe(chrome) else (out_png, profile)
    return [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--user-data-dir=" + prof,
            "--window-size=%d,%d" % size, "--force-device-scale-factor=%s" % scale, "--timeout=5000", "--screenshot=" + shot, url]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = lambda *a, **k: Quiet(*a, directory=os.path.join(ROOT, "web"), **k)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "screenshots"))
    ap.add_argument("--scenarios", default=",".join(DEFAULT))
    ap.add_argument("--size", help="WxH (default 1400x900; taller for many and fleet)")
    ap.add_argument("--scale", default="2")
    ap.add_argument("--chrome")
    a = ap.parse_args(argv)
    chrome = find_chrome(a.chrome)
    if not chrome:
        print("screenshots: no Chrome found (use --chrome, $CHROME, or install google-chrome / chromium)")
        return 1
    try:
        w, h = (int(x) for x in (a.size or "1400x900").lower().split("x"))
    except ValueError:
        print("screenshots: --size must look like 1400x900")
        return 1
    os.makedirs(a.out, exist_ok=True)
    srv = serve()
    bad = 0
    try:
        for name in [s for s in a.scenarios.split(",") if s]:
            out = os.path.abspath(os.path.join(a.out, "scenario-%s.png" % name))
            url = "http://127.0.0.1:%d/?demo=1&scenario=%s" % (srv.server_address[1], name)
            if os.path.exists(out):
                os.remove(out)                            # never report a stale file from an earlier run as this render
            failed = None
            for attempt in range(2):                      # the first start of Chrome is sometimes too slow: one retry
                profile = tempfile.mkdtemp(prefix="realm-chrome-", dir=windows_temp() if is_windows_exe(chrome) else None)
                try:
                    subprocess.run(chrome_args(chrome, url, out, profile, (w, h if a.size else TALL.get(name, h)), a.scale), capture_output=True, timeout=60)
                except (OSError, subprocess.TimeoutExpired) as e:
                    failed = e
                finally:
                    shutil.rmtree(profile, ignore_errors=True)
                if os.path.exists(out) and os.path.getsize(out) > 0:
                    failed = None
                    break
            if failed is not None:
                print("%s: render failed (%s)" % (name, failed))
                bad += 1
                continue
            if os.path.exists(out) and os.path.getsize(out) > 0:
                print("%s: %s (%d bytes)" % (name, out, os.path.getsize(out)))
            else:
                print("%s: no screenshot written" % name)
                bad += 1
    finally:
        srv.shutdown()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
