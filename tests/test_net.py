"""web/net.js under Node with a fake fetch, EventSource and timers (spec 13 fallbacks): the snapshot and session fetches, the
event stream, and the polling fallback. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const log = [], timers = [];
function mk(withES, fetchImpl) {
  log.length = 0; timers.length = 0;
  class ES { constructor(u) { this.url = u; this.l = {}; ES.last = this; } addEventListener(t, f) { this.l[t] = f; } }
  const box = { JSON, Error, Promise, setInterval: (f, ms) => { timers.push({ f, ms, cleared: false }); return timers.length; },
                clearInterval: (id) => { timers[id - 1].cleared = true; }, fetch: fetchImpl, window: withES ? { EventSource: ES } : {}, EventSource: ES };
  vm.createContext(box);
  vm.runInContext(fs.readFileSync(WEB + '/net.js', 'utf8'), box);
  const net = vm.runInContext('Net', box).create({ setWorld: w => log.push(['world', w]), setConn: s => log.push(['conn', s]), session: (k, e) => log.push(['session', k, e]) });
  return { net, ES, box };
}
const ok = (j) => () => Promise.resolve({ ok: true, json: () => Promise.resolve(j) });
const bad = () => Promise.resolve({ ok: false, status: 500 });
const wait = () => new Promise(r => setTimeout(r, 5));
(async () => {
  const out = {};
  let t = mk(true, ok({ a: 1 })); await t.net.fetchWorld(); out.world = log.slice();
  t = mk(true, bad); await t.net.fetchWorld(); out.worldError = log.slice();
  t = mk(true, ok({ commands_enabled: true })); await t.net.fetchSession(); out.sessionOn = log.slice();
  t = mk(true, ok({ commands_enabled: 'yes' })); await t.net.fetchSession(); out.sessionStrict = log.slice();
  t = mk(true, bad); await t.net.fetchSession(); out.sessionError = log.slice();
  t = mk(false, ok({})); t.net.connectEvents(); out.noES = { log: log.slice(), timers: timers.map(x => x.ms) };
  t = mk(true, ok({})); t.net.connectEvents();
  const es = t.ES.last; out.esUrl = es.url;
  es.l.world({ data: JSON.stringify({ b: 2 }) }); es.l.world({ data: '{broken' });
  es.onopen(); out.afterOpen = log.slice(); log.length = 0;
  es.onerror(); es.onerror(); out.afterError = { log: log.slice(), timers: timers.length };
  es.onopen(); out.reopened = { timer0Cleared: timers[0].cleared, log: log.slice(-1) };
  // postCommand: any HTTP answer resolves with status and body; a non-JSON body becomes {}; a network failure rejects
  let sent = null;
  t = mk(true, (u, o) => { sent = [u, o]; return Promise.resolve({ status: 202, json: () => Promise.resolve({ id: 'c1' }) }); });
  const NetNs = vm.runInContext('Net', t.box);
  out.post = await NetNs.postCommand({ verb: 'stop' }, 'tok'); out.postSent = [sent[0], sent[1].method, sent[1].headers['X-Realm-Token'], sent[1].body];
  t = mk(true, () => Promise.resolve({ status: 403, json: () => Promise.reject(new Error('not json')) }));
  out.postNotJson = await vm.runInContext('Net', t.box).postCommand({ verb: 'stop' }, null);
  t = mk(true, () => Promise.reject(new Error('offline')));
  try { await vm.runInContext('Net', t.box).postCommand({}, 'x'); out.postRejects = false; } catch (e) { out.postRejects = e.message; }
  console.log(JSON.stringify(out));
})();
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class NetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_snapshot_fetch_passes_the_world_on_and_swallows_errors(self):
        self.assertEqual(self.o["world"], [["world", {"a": 1}]])
        self.assertEqual(self.o["worldError"], [])

    def test_session_is_known_only_when_the_fetch_works_and_enabled_only_for_true(self):
        self.assertEqual(self.o["sessionOn"], [["session", True, True]])
        self.assertEqual(self.o["sessionStrict"], [["session", True, False]])
        self.assertEqual(self.o["sessionError"], [["session", False, False]])

    def test_without_event_source_the_page_polls(self):
        self.assertEqual(self.o["noES"], {"log": [["conn", "polling"]], "timers": [3000]})

    def test_post_command_resolves_with_status_and_body_and_rejects_only_on_network_failure(self):
        self.assertEqual(self.o["post"], {"status": 202, "body": {"id": "c1"}})
        self.assertEqual(self.o["postSent"], ["/api/command", "POST", "tok", '{"verb":"stop"}'])
        self.assertEqual(self.o["postNotJson"], {"status": 403, "body": {}})
        self.assertEqual(self.o["postRejects"], "offline")

    def test_event_stream_feeds_worlds_ignores_broken_frames_and_falls_back_to_polling(self):
        self.assertEqual(self.o["esUrl"], "/api/events")
        self.assertEqual(self.o["afterOpen"], [["world", {"b": 2}], ["conn", "live"]])
        self.assertEqual(self.o["afterError"], {"log": [["conn", "disconnected"], ["conn", "disconnected"]], "timers": 1})   # one timer, however many errors
        self.assertEqual(self.o["reopened"], {"timer0Cleared": True, "log": [["conn", "live"]]})


if __name__ == "__main__":
    unittest.main()
