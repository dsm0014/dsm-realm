"""dsm-realm server: static UI, world snapshot, SSE, and a command endpoint that only WRITES a spool file.
It never executes anything and mounts only the spool read-write. Standard library only."""
import hashlib, hmac, json, mimetypes, os, re, secrets, select, socket, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import history, state

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
VERBS = {"plan": (1, 1, 0), "run": (1, 1, 1), "stop": (0, 0, 0), "maint-run": (1, 0, 1), "pause": (0, 0, 0), "resume": (0, 0, 0),
         "maint-suspend": (0, 0, 0), "maint-resume": (0, 0, 0)}
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}/[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
MAX_BODY = 2048
RATE_PER_MIN = 20
BAD_TOKENS_PER_MIN = 5              # wrong tokens in a minute before every command is refused for a minute (spec 15)
SSE_MAX = int(os.environ.get("REALM_SSE_MAX", "20"))
PERMISSIONS = "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()"
CSP = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"


def safe(value, pattern):
    """A value for a log line: only text that already looks like a verb, repo or task name; anything else is '?'."""
    return value if isinstance(value, str) and pattern.match(value) else "?"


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
        self.bad = []                # times of wrong tokens
        self.locked_until = 0.0
        self.sse = 0                 # open event streams
        self.log = lambda rec: print(json.dumps(rec, sort_keys=True), flush=True)   # JSON lines on standard output (spec 16)
        self.counts = {}             # (verb, outcome) -> commands, for /api/metrics
        self.build_seconds = 0.0     # how long the last snapshot took to build
        self.interval = float(os.environ.get("REALM_REFRESH", "1.0"))

    def world(self):
        with self.lock:
            t, w = self.cache
            now = time.time()
            if w is None or now - t >= self.interval:
                t0 = time.time()
                w = state.build_world(self.cfg, now)
                self.build_seconds = time.time() - t0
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

    def metrics(self):
        """Prometheus text (spec 16). No label comes from user input and no repository name appears."""
        w = self.world()
        g = w.get("global", {}) if isinstance(w, dict) else {}
        ex = g.get("executor") if isinstance(g.get("executor"), dict) else {}
        errs = g.get("source_errors") if isinstance(g.get("source_errors"), list) else []
        out = ["# TYPE realm_up gauge", "realm_up 1",
               "# TYPE realm_world_build_seconds gauge", "realm_world_build_seconds %.6f" % self.build_seconds,
               "# TYPE realm_sse_clients gauge", "realm_sse_clients %d" % self.sse,
               "# TYPE realm_executor_alive gauge", "realm_executor_alive %d" % (1 if ex.get("alive") is True else 0),
               "# TYPE realm_source_errors gauge", "realm_source_errors %d" % len(errs),
               "# TYPE realm_commands_total counter"]
        with self.lock:
            counts = sorted(self.counts.items())
        for (verb, outcome), n in counts:
            out.append('realm_commands_total{verb="%s",outcome="%s"} %d' % (verb, outcome, n))
        return "\n".join(out) + "\n"

    def deep_health(self, now=None):
        """Each check is "ok" or an error string; the plain health route never depends on these."""
        now = time.time() if now is None else now
        spool, checks = self.cfg["spool"], {}
        try:
            os.makedirs(spool, exist_ok=True)
            probe = os.path.join(spool, ".probe-%d" % os.getpid())
            with open(probe, "w") as f:
                f.write("x")
            os.remove(probe)
            checks["spool"] = "ok"
        except OSError as e:
            checks["spool"] = "not writable: %s" % type(e).__name__
        for name, key in (("state", "state"), ("haiku_state", "haiku_state")):
            d = self.cfg.get(key)
            checks[name] = "ok" if d and os.path.isdir(d) and os.access(d, os.R_OK) else "not readable"
        try:
            age = now - os.path.getmtime(os.path.join(spool, "catalog.json"))
            checks["catalog"] = "ok" if age < 60 else "stale (%d s old)" % age
        except OSError:
            checks["catalog"] = "missing"
        return {"ok": True, "checks": checks}

    def token_locked(self, now):
        with self.lock:
            return now < self.locked_until

    def note_bad_token(self, now):
        with self.lock:
            self.bad = [t for t in self.bad if now - t < 60] + [now]
            if len(self.bad) >= BAD_TOKENS_PER_MIN:
                self.locked_until = now + 60
                self.bad = []

    def submit(self, body, token, now=None):
        """Return (status, json_body). One JSON log record per call: verb, repo, task, outcome, duration; never the token or the body."""
        now = time.time() if now is None else now
        t0 = time.time()
        status, obj = self._submit(body, token, now)
        b = body if isinstance(body, dict) else {}
        verb = safe(b.get("verb"), NAME_RE)
        outcome = "accepted" if status == 202 else "refused: %s" % obj.get("error", status)
        with self.lock:
            key = (verb if verb in VERBS else "other", "accepted" if status == 202 else "refused")
            self.counts[key] = self.counts.get(key, 0) + 1
        self.log({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "event": "command", "verb": verb,
                  "repo": safe(b.get("repo"), REPO_RE), "task": safe(b.get("task"), NAME_RE), "status": status,
                  "outcome": outcome, "duration_ms": round((time.time() - t0) * 1000, 1)})
        return status, obj

    def _submit(self, body, token, now):
        if not self.token:
            return 403, {"error": "commands are disabled (REALM_TOKEN is not set)"}
        if self.token_locked(now):                    # a lock refuses even a correct token, so guessing slowly gains nothing
            return 429, {"error": "too many wrong tokens; commands are locked for a minute"}
        if not self.token_ok(token):
            self.note_bad_token(now)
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
                if "deep=1" in self.path.partition("?")[2].split("&"):
                    return self.send_json(200, realm.deep_health())
                return self.send_json(200, {"ok": True})
            if path == "/api/runs" or path.startswith("/api/runs/"):
                from urllib.parse import parse_qs, unquote
                if path == "/api/runs":
                    q = parse_qs(self.path.partition("?")[2])
                    return self.send_json(*history.list_runs(realm.cfg, (q.get("repo") or [""])[0]))
                return self.send_json(*history.run_detail(realm.cfg, unquote(path[len("/api/runs/"):])))
            if path == "/api/metrics":
                data = realm.metrics().encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)
                return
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
                realm.log({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": "error", "status": 403, "outcome": "refused: cross-origin"})
                return self.send_json(403, {"error": "cross-origin command refused"})
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                n = -1
            if n < 0 or n > MAX_BODY:
                realm.log({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": "error", "status": 413, "outcome": "refused: body too large"})
                return self.send_json(413, {"error": "body too large"})
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                realm.log({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": "error", "status": 400, "outcome": "refused: invalid JSON"})
                return self.send_json(400, {"error": "invalid JSON"})
            status, obj = realm.submit(body, self.headers.get("X-Realm-Token", ""))
            self.send_json(status, obj)

        def same_origin(self):
            from urllib.parse import urlparse
            return urlparse(self.headers.get("Origin", "")).netloc == self.headers.get("Host", "")

        def sse(self):
            with realm.lock:
                if realm.sse >= SSE_MAX:
                    full = True
                else:
                    realm.sse += 1
                    full = False
            if full:
                return self.send_json(503, {"error": "too many event streams; the page polls instead"})
            try:
                self.sse_stream()
            finally:
                with realm.lock:
                    realm.sse -= 1

        def client_gone(self):
            """True when the browser closed the stream: its socket is readable and reads end-of-file (so a slot is freed at once)."""
            try:
                if select.select([self.connection], [], [], 0)[0]:
                    return self.connection.recv(1, socket.MSG_PEEK) == b""
            except (OSError, ValueError):
                return True
            return False

        def sse_stream(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            last, last_beat = None, 0.0
            try:
                while not self.client_gone():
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
            with open(full, "rb") as fh:
                data = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text/") or "javascript" in ctype else ""))
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", PERMISSIONS)
            self.end_headers()
            self.wfile.write(data)
    return H


def serve(host="0.0.0.0", port=8080, realm=None):
    realm = realm or Realm()
    httpd = ThreadingHTTPServer((host, port), handler_for(realm))
    httpd.daemon_threads = True
    return httpd


def listen_port(env=None, log=print):
    """The port to listen on: REALM_LISTEN_PORT, else REALM_PORT if it is all digits, else 8080. Kubernetes service links for a Service
    named `realm` set REALM_PORT=tcp://<ip>:8080, so a non-numeric value is ignored (with a log line) rather than crashing."""
    env = os.environ if env is None else env
    for name in ("REALM_LISTEN_PORT", "REALM_PORT"):
        v = (env.get(name) or "").strip()
        if not v:
            continue
        if v.isascii() and v.isdigit() and 0 < int(v) < 65536:
            return int(v)
        log("ignoring %s=%r: not a port number" % (name, v[:40]), flush=True)
    return 8080


def main():
    port = listen_port()
    httpd = serve(os.environ.get("REALM_HOST", "0.0.0.0"), port)
    print("dsm-realm on :%d (commands %s)" % (port, "enabled" if os.environ.get("REALM_TOKEN") else "disabled"), flush=True)
    httpd.serve_forever()
