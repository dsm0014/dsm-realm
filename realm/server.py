"""dsm-realm server: static UI, world snapshot, SSE, and a command endpoint that only WRITES a spool file.
It never executes anything and mounts only the spool read-write. Standard library only."""
import hashlib, hmac, json, mimetypes, os, re, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import state

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
VERBS = {"plan": (1, 1, 0), "run": (1, 1, 1), "stop": (0, 0, 0), "maint-run": (1, 0, 1), "pause": (0, 0, 0), "resume": (0, 0, 0),
         "maint-suspend": (0, 0, 0), "maint-resume": (0, 0, 0)}
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}/[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
MAX_BODY = 2048
RATE_PER_MIN = 20


def make_command(body, cfg, now=None):
    """Validate the shape of a browser command and return (command_dict, None) or (None, (http_status, error))."""
    now = time.time() if now is None else now
    if not isinstance(body, dict):
        return None, (400, "body must be a JSON object")
    verb = body.get("verb")
    if verb not in VERBS:
        return None, (400, "unknown verb")
    needs_repo, needs_task, spends = VERBS[verb]
    cmd = {"id": "c%d-%s" % (int(now), secrets.token_hex(6)), "ts": int(now), "verb": verb}
    if needs_repo:
        if not isinstance(body.get("repo"), str) or not REPO_RE.match(body["repo"]):
            return None, (400, "bad repo")
        cmd["repo"] = body["repo"]
    if needs_task:
        if not isinstance(body.get("task"), str) or not NAME_RE.match(body["task"]):
            return None, (400, "bad task")
        cmd["task"] = body["task"]
    if spends:
        if body.get("confirm") is not True:
            return None, (400, "this verb spends Haiku calls; send confirm:true after asking the owner")
        cmd["confirm"] = True
    return cmd, None


class Realm:
    """Shared state for handlers: config, token, cached snapshot, rate limiter."""
    def __init__(self, cfg=None, token=None, web=WEB):
        self.cfg = cfg or state.config()
        self.token = token if token is not None else os.environ.get("REALM_TOKEN", "")
        self.web = web
        self.lock = threading.Lock()
        self.cache = (0.0, None)
        self.hits = []
        self.interval = float(os.environ.get("REALM_REFRESH", "1.0"))

    def world(self):
        with self.lock:
            t, w = self.cache
            now = time.time()
            if w is None or now - t >= self.interval:
                w = state.build_world(self.cfg, now)
                self.cache = (now, w)
            return w

    def token_ok(self, given):
        return bool(self.token) and isinstance(given, str) and hmac.compare_digest(
            hashlib.sha256(given.encode()).digest(), hashlib.sha256(self.token.encode()).digest())

    def rate_ok(self, now=None):
        now = time.time() if now is None else now
        with self.lock:
            self.hits = [h for h in self.hits if now - h < 60]
            if len(self.hits) >= RATE_PER_MIN:
                return False
            self.hits.append(now)
            return True

    def submit(self, body, token, now=None):
        """Return (status, json_body)."""
        if not self.token:
            return 403, {"error": "commands are disabled (REALM_TOKEN is not set)"}
        if not self.token_ok(token):
            return 403, {"error": "bad token"}
        if not self.rate_ok(now):
            return 429, {"error": "too many commands; wait a minute"}
        cmd, err = make_command(body, self.cfg, now)
        if err:
            return err[0], {"error": err[1]}
        cdir = os.path.join(self.cfg["spool"], "commands")
        os.makedirs(cdir, exist_ok=True)
        tmp = os.path.join(cdir, cmd["id"] + ".tmp")
        with open(tmp, "w") as f:
            json.dump(cmd, f, sort_keys=True)
        os.replace(tmp, os.path.join(cdir, cmd["id"] + ".json"))
        return 202, {"id": cmd["id"], "state": "queued"}


def handler_for(realm):
    class H(BaseHTTPRequestHandler):
        server_version = "dsm-realm"
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *a):  # quiet; no request lines with tokens
            pass

        def send_json(self, status, obj, extra=None):
            data = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/api/health":
                return self.send_json(200, {"ok": True})
            if path == "/api/world":
                return self.send_json(200, realm.world())
            if path == "/api/session":
                return self.send_json(200, {"commands_enabled": bool(realm.token)})
            if path == "/api/events":
                return self.sse()
            return self.static(path)

        def do_POST(self):
            if self.path.split("?", 1)[0] != "/api/command":
                return self.send_json(404, {"error": "not found"})
            if self.headers.get("Origin") and not self.same_origin():
                return self.send_json(403, {"error": "cross-origin command refused"})
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                n = -1
            if n < 0 or n > MAX_BODY:
                return self.send_json(413, {"error": "body too large"})
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self.send_json(400, {"error": "invalid JSON"})
            status, obj = realm.submit(body, self.headers.get("X-Realm-Token", ""))
            self.send_json(status, obj)

        def same_origin(self):
            from urllib.parse import urlparse
            return urlparse(self.headers.get("Origin", "")).netloc == self.headers.get("Host", "")

        def sse(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            last, last_beat = None, 0.0
            try:
                while True:
                    w = realm.world()
                    snap = json.dumps({k: v for k, v in w.items() if k != "ts"}, sort_keys=True)
                    if snap != last:
                        last = snap
                        self.wfile.write(("event: world\ndata: %s\n\n" % json.dumps(w)).encode())
                        self.wfile.flush()
                    elif time.time() - last_beat > 15:
                        self.wfile.write(b": keep-alive\n\n")
                        self.wfile.flush()
                    if time.time() - last_beat > 15:
                        last_beat = time.time()
                    time.sleep(realm.interval)
            except (BrokenPipeError, ConnectionResetError, OSError):
                return

        def static(self, path):
            rel = "index.html" if path in ("", "/") else path.lstrip("/")
            full = os.path.realpath(os.path.join(realm.web, rel))
            if not full.startswith(os.path.realpath(realm.web) + os.sep) or not os.path.isfile(full):
                return self.send_json(404, {"error": "not found"})
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            data = open(full, "rb").read()
            self.send_response(200)
            self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text/") or "javascript" in ctype else ""))
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:")
            self.end_headers()
            self.wfile.write(data)
    return H


def serve(host="0.0.0.0", port=8080, realm=None):
    realm = realm or Realm()
    httpd = ThreadingHTTPServer((host, port), handler_for(realm))
    httpd.daemon_threads = True
    return httpd


def main():
    port = int(os.environ.get("REALM_PORT", "8080"))
    httpd = serve(os.environ.get("REALM_HOST", "0.0.0.0"), port)
    print("dsm-realm on :%d (commands %s)" % (port, "enabled" if os.environ.get("REALM_TOKEN") else "disabled"), flush=True)
    httpd.serve_forever()
