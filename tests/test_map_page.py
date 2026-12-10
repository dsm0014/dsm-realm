"""The real web/js/main.js under Node with a fake browser (tests/page_harness.js): specs 04 and 05.
Tooltips on every hit region, selection across refreshes, the command buttons and their reasons, the connection badge and its recovery,
the river, the curfew, the executor badge and the crier. Skipped when node is not installed."""
import functools, json, os, re, shutil, subprocess, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, "tests", "fixtures")

DRIVER = r"""
const { loadPage, WEB } = require(process.argv[1] + '/tests/page_harness.js');
const fs = require('fs'), url = require('url');
const mode = process.argv[2], arg = JSON.parse(process.argv[3] || '{}');
const fix = (n) => JSON.parse(fs.readFileSync(process.argv[1] + '/tests/fixtures/' + n + '.json'));
const clone = (o) => JSON.parse(JSON.stringify(o));
const NOW = Date.now() / 1000;
const fresh = (w) => Object.assign(clone(w), { ts: Math.floor(NOW) - 5 });
const out = {};
const modes = {
  async tips() {
    const names = ['running', 'idle', 'halted', 'kill-switch', 'unknown', 'failures', 'executor-offline', 'many', 'long-names'];
    const kinds = {};
    for (const n of names.concat(['closed'])) {
      let w = n === 'closed' ? fresh(fix('running')) : fresh(fix(n));
      if (n === 'closed') w.repos[1].allowed = false;
      page.realm.setWorld(w);
      page.realm.render();
      out[n] = page.realm.regions().map((r) => r.tip);
    }
    // a hamlet and a pass running
    const w = fresh(fix('running')); w.repos.forEach((r) => { r.maintainer = r.maintainer || {}; });
    w.commands = { recent: [{ id: 'c', verb: 'maint-run', repo: w.repos[0].repo, state: 'running' }] };
    page.realm.setWorld(w); out.pass = page.realm.regions().map((r) => r.tip);
    page.realm.setWorld(Object.assign(fresh(fix('running')), { ts: Math.floor(NOW) - 400 })); out.old = page.realm.regions().map((r) => r.tip);
  },
  async select() {
    const w = fresh(fix('running')), name = w.repos[1].repo;
    page.realm.setWorld(w);
    page.realm.select(name);
    out.before = [page.realm.state.selected, page.els['panel-body'].textContent.indexOf(name) >= 0];
    const w2 = clone(w); w2.ts += 3; w2.global.haiku.used_today += 1;
    page.realm.setWorld(w2);
    out.refreshed = [page.realm.state.selected, page.els['panel-body'].textContent.indexOf(name) >= 0];
    const w3 = clone(w2); w3.ts += 3; w3.repos = w3.repos.filter((r) => r.repo !== name);
    page.realm.setWorld(w3);
    out.gone = [page.realm.state.selected, page.els['panel-body'].textContent.indexOf(name) >= 0, page.els['panel-body'].textContent];
    page.realm.setWorld(w2);
    out.back = page.realm.state.selected;
  },
  async buttons() {
    const S = page.realm.state, R = page.realm;
    const w = fresh(fix('idle')); R.setWorld(w); R.select(w.repos[0].repo);
    const snap = () => ({ pause: [page.els['btn-pause'].disabled, page.els['btn-pause'].title], stop: [page.els['btn-stop'].disabled, page.els['btn-stop'].title],
      plan: btn('btn-plan'), run: btn('btn-run'), maint: btn('btn-maint') });
    const btn = (id) => { const b = page.els['panel-body'].find(id); return b ? [b.disabled, b.title] : null; };
    out.locked = (S.token = null, R.render(), snap());                    // session known and enabled, no token
    S.token = 'tok'; R.render(); out.open = snap();
    S.sessionKnown = false; R.render(); out.unknownSession = snap(); S.sessionKnown = true;
    const dead = fresh(fix('idle')); dead.global.executor = { alive: false }; R.setWorld(dead); out.dead = snap(); out.deadBadge = page.els['exec-badge'].hidden;
    R.setWorld(fresh(fix('idle'))); out.aliveBadge = page.els['exec-badge'].hidden;
    const unk = fresh(fix('idle')); delete unk.global.paused; R.setWorld(unk); out.unknownPause = snap();
    const busy = fresh(fix('running')); R.setWorld(busy); R.select(busy.repos.find((r) => r.running === null).repo); out.busy = snap();
  },
  async conn() {
    const S = page.realm.state, seen = [S.conn], es = page.calls.sources[0];
    const note = () => seen.push(S.conn + '|' + page.els.conn.className + '|' + page.els.conn.textContent);
    out.start = [S.conn, page.polls()];
    es.onopen(); note(); out.liveEarly = page.polls();
    es.onerror(); note(); out.dropPolls = page.polls();
    page.net.world = Object.assign(fresh(fix('idle')), { ts: Math.floor(NOW) + 50 });
    page.calls.timers.filter((t) => t.on && t.ms === 3000)[0].f(); await page.settle(); note(); out.polledWorld = page.realm.state.world.ts;
    page.net.fail = true; page.calls.timers.filter((t) => t.on && t.ms === 3000)[0].f(); await page.settle(); note();
    es.onopen(); note(); out.recoverPolls = page.polls();
    out.seen = seen;
  },
  async polling() {
    out.conn = [page.realm.state.conn, page.els.conn.textContent, page.polls(), page.realm.state.world && page.realm.state.world.repos.length];
  },
  async demo() { out.conn = [page.realm.state.conn, page.els.conn.textContent, page.els['btn-stop'].disabled, page.els['btn-stop'].title]; },
  async river() {
    const R = page.realm, ws = [];
    const unk = fresh(fix('unknown')); R.setWorld(unk); out.unknown = { tips: R.regions().map((r) => r.tip).filter((t) => t.startsWith('River')), texts: page.texts().filter((t) => /GPU|\?/.test(t)) };
    const known = fresh(fix('running')); known.global.gpu = { vram_used_mb: 6000, vram_total_mb: 24000 }; R.setWorld(known);
    out.known = { tips: R.regions().map((r) => r.tip).filter((t) => t.startsWith('River')), texts: page.texts().filter((t) => /GPU/.test(t)) };
  },
  async curfew() {
    const R = page.realm, none = fresh(fix('running')); R.setWorld(none);
    out.calm = { texts: page.texts().filter((t) => /HALTED/.test(t)), tips: R.regions().map((r) => r.tip).filter((t) => /Curfew/.test(t)) };
    const p = fresh(fix('running')); p.global.paused = true; R.setWorld(p);
    out.paused = { texts: page.texts().filter((t) => /HALTED/.test(t)), tips: R.regions().map((r) => r.tip).filter((t) => /Curfew/.test(t)) };
    const k = fresh(fix('running')); k.global.kill_switches = ['no-haiku', 'maint-off']; R.setWorld(k);
    out.kill = { texts: page.texts().filter((t) => /HALTED/.test(t)), tips: R.regions().map((r) => r.tip).filter((t) => /Curfew/.test(t)) };
  },
  async crier() {
    const core = await import(url.pathToFileURL(WEB + '/js/art/core.js').href), art = core.art, R = page.realm;
    let villagers = [], banners = [];
    const dv = art.drawVillager, db = art.drawBanner;
    art.drawVillager = function (c, kind, x, y, t, pose) { if (kind === 'crier') villagers.push(pose); return dv.apply(this, arguments); };
    art.drawBanner = function (c, x, y, w, h, label, color, status) { banners.push([label, color, status]); return db.apply(this, arguments); };
    const run = () => { villagers = []; banners = []; R.paint(0); return { villagers: villagers.slice(), banners: banners.slice() }; };
    const w = fresh(fix('running')); R.setWorld(w); out.quiet = run();
    const ring = clone(w); ring.commands = { recent: [{ verb: 'maint-run', repo: ring.repos[0].repo, state: 'running' }] }; R.setWorld(ring); out.ringing = run();
    const lockHeld = clone(w); lockHeld.repos[0].maintainer.pass_running = true; R.setWorld(lockHeld); out.lockHeld = run();      // a scheduled pass: the server's lock signal
    const lockFree = clone(w); lockFree.repos.forEach((r) => { r.maintainer.pass_running = false; }); R.setWorld(lockFree); out.lockFree = run();
    out.lockFreeTips = R.regions().map((r) => r.tip).filter((t) => t.startsWith('Town crier'));
    const lockNull = clone(w); lockNull.repos.forEach((r) => { r.maintainer.pass_running = null; }); lockNull.commands = { recent: [] }; R.setWorld(lockNull); out.lockNull = run();
    out.lockNullTips = R.regions().map((r) => r.tip).filter((t) => t.startsWith('Town crier'));
    const done = clone(ring); done.commands.recent[0].state = 'done'; R.setWorld(done); out.done = run();
    const other = clone(w); other.commands = { recent: [{ verb: 'run', repo: other.repos[0].repo, state: 'running' }] }; R.setWorld(other); out.otherVerb = run();
    out.statusColors = ['ok', 'failed', 'capped', 'skipped', null].map((s) => art.statusColor(s));
    out.repos = w.repos.map((r) => [r.repo, r.maintainer && r.maintainer.last_status]);
  }
};
(async () => {
  global.page = await loadPage(Object.assign({ world: arg.world ? fresh(fix(arg.world)) : null }, arg.opts || {}));
  await modes[mode]();
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def run(mode, **arg):
    return json.loads(_run(mode, json.dumps(arg, sort_keys=True)))     # cached: each Node start imports the whole page once


@functools.lru_cache(maxsize=None)
def _run(mode, arg):
    p = subprocess.run(["node", "-e", DRIVER, ROOT, mode, arg], capture_output=True, text=True, timeout=60)
    if p.returncode:
        raise AssertionError(p.stderr[-3000:])
    return p.stdout


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class MapPageTests(unittest.TestCase):
    # ---- spec 04 and 05: tooltips
    def test_every_hit_region_of_every_fixture_has_text_with_its_age(self):
        o = run("tips", world="running")
        for name, tips in o.items():
            self.assertTrue(tips, name)
            for t in tips:
                self.assertTrue(t.strip(), "%s: empty tooltip" % name)
                if "Click outside" not in t:
                    self.assertRegex(t, r"data \d+ (s|min) old|data age unknown", "%s: no age in %r" % (name, t))
        self.assertTrue(all(re.search(r"data [67] min old", t) for t in o["old"] if "Click outside" not in t), "a snapshot 400 s old says so")

    def test_every_row_of_the_vocabulary_has_a_tooltip_in_words(self):
        o = run("tips", world="running")
        everything = " | ".join(o["running"] + o["closed"] + o["halted"] + o["unknown"] + o["pass"])
        for word in ["River (GPU memory)", "Mill (local model slots)", "Granary (Haiku daily cap)", "Quest", "Maintainer: mode", "Town crier",
                     "Gate and portcullis", "Guard:", "Open gate", "Curfew bell", " chat ", "state "]:
            self.assertIn(word, everything)
        self.assertTrue(any(t.startswith("Quest board") or t.startswith("Quest:") for t in o["running"]))

    def test_step_tips_name_the_state_and_say_inferred(self):
        o = run("tips", world="running")
        steps = [t for tips in o.values() for t in tips if " · tag " in t and "planned only" not in t]
        self.assertTrue(steps)
        for t in steps:
            self.assertRegex(t, r"state (queued|running|passed|unknown) \(inferred from the run directory\)")

    def test_a_village_tip_says_access_and_work_in_words(self):
        o = run("tips", world="running")
        villages = [t for t in o["closed"] if " · allowed" in t or " · refused" in t]
        self.assertTrue(any("refused (not in the allowlist)" in t for t in villages))
        self.assertTrue(any("running" in t or "idle" in t for t in villages))

    # ---- spec 04: selection
    def test_selection_survives_a_refresh_and_clears_when_the_repo_goes(self):
        o = run("select", world="running")
        self.assertEqual(o["before"][1], True)
        self.assertEqual(o["refreshed"], o["before"])
        self.assertEqual(o["gone"][0], None)
        self.assertFalse(o["gone"][1])
        self.assertIn("Select a village", o["gone"][2])
        self.assertIsNone(o["back"])                    # it does not come back by itself

    # ---- spec 04 and 05: buttons
    def test_buttons_are_disabled_with_a_reason_in_each_case(self):
        o = run("buttons", world="idle")
        self.assertEqual(o["open"]["pause"][0], False)
        self.assertEqual(o["open"]["run"][0], False)
        for key, words in [("locked", "token"), ("unknownSession", "unknown"), ("dead", "executor is offline")]:
            for b in ("pause", "stop", "plan", "run", "maint"):
                self.assertTrue(o[key][b][0], "%s %s should be disabled" % (key, b))
                self.assertIn(words, o[key][b][1], "%s %s" % (key, b))
        self.assertIn("Pause state unknown", o["unknownPause"]["pause"][1])
        self.assertTrue(o["unknownPause"]["pause"][0])
        self.assertFalse(o["unknownPause"]["stop"][0])
        self.assertTrue(o["busy"]["run"][0])
        self.assertIn("Another swarm is running", o["busy"]["run"][1])
        self.assertFalse(o["busy"]["plan"][0])

    def test_a_dead_executor_shows_the_offline_badge_and_a_live_one_hides_it(self):
        o = run("buttons", world="idle")
        self.assertFalse(o["deadBadge"])
        self.assertTrue(o["aliveBadge"])

    # ---- spec 04: connection
    def test_connection_badge_through_an_sse_drop_and_recovery(self):
        o = run("conn", world="idle")
        self.assertEqual(o["start"], ["connecting", 0])
        self.assertEqual(o["liveEarly"], 0)
        live, dropped, polling, failing, back = o["seen"][1:]
        self.assertTrue(live.startswith("live|badge live|live"))
        self.assertTrue(dropped.startswith("disconnected|badge disconnected|disconnected"))
        self.assertEqual(o["dropPolls"], 1)
        self.assertTrue(polling.startswith("polling|badge polling|polling"))       # a poll answered
        self.assertTrue(failing.startswith("disconnected|"))                        # a poll failed
        self.assertTrue(back.startswith("live|"))
        self.assertEqual(o["recoverPolls"], 0)                                      # the stream is back: polling stops
        self.assertGreater(o["polledWorld"], 0)

    def test_without_event_source_the_page_polls(self):
        o = run("polling", world="idle", opts={"noES": True})
        self.assertEqual(o["conn"][:3], ["polling", "polling", 1])
        self.assertTrue(o["conn"][3])

    def test_demo_badge_and_commands_off(self):
        o = run("demo", opts={"search": "?demo=1"})
        self.assertEqual(o["conn"][:2], ["demo", "demo"])
        self.assertTrue(o["conn"][2])
        self.assertIn("Demo mode", o["conn"][3])

    # ---- spec 05: river, curfew, crier
    def test_the_river_shows_a_level_and_is_fogged_when_unknown(self):
        o = run("river", world="unknown")
        self.assertTrue(any("level unknown, fogged" in t for t in o["unknown"]["tips"]))
        self.assertIn("GPU memory: unknown", o["unknown"]["texts"])
        self.assertTrue(any("25% full, 6000 of 24000 MB used" in t for t in o["known"]["tips"]))
        self.assertTrue(any("GPU memory 25% (6000 of 24000 MB)" in t for t in o["known"]["texts"]))

    def test_the_curfew_shows_when_paused_or_a_kill_switch_is_set_with_reasons(self):
        o = run("curfew", world="running")
        self.assertEqual(o["calm"], {"texts": [], "tips": []})
        self.assertEqual(o["paused"]["texts"], ["REALM HALTED: paused"])
        self.assertIn("(paused)", o["paused"]["tips"][0])
        self.assertEqual(o["kill"]["texts"], ["REALM HALTED: no-haiku, maint-off"])
        self.assertIn("(no-haiku, maint-off)", o["kill"]["tips"][0])

    def test_the_crier_rings_only_while_a_pass_runs_and_the_banner_follows_the_last_status(self):
        o = run("crier", world="running")
        self.assertNotIn("bell", o["quiet"]["villagers"])
        self.assertEqual(o["ringing"]["villagers"].count("bell"), 1)               # one village has a pass running
        self.assertEqual(o["lockHeld"]["villagers"].count("bell"), 1)                # the lock is held: rings with no command
        self.assertNotIn("bell", o["lockFree"]["villagers"])
        self.assertTrue(o["lockFreeTips"] and all("quiet, no maintainer pass" in t for t in o["lockFreeTips"]))
        self.assertNotIn("bell", o["lockNull"]["villagers"])                        # unknown does not ring and does not claim idle
        self.assertTrue(o["lockNullTips"] and all("unknown" in t and "quiet" not in t for t in o["lockNullTips"]))
        self.assertNotIn("bell", o["done"]["villagers"])
        self.assertNotIn("bell", o["otherVerb"]["villagers"])
        colour = dict(zip(["ok", "failed", "capped", "skipped", None], o["statusColors"]))
        self.assertEqual(len({colour["ok"], colour["failed"], colour["capped"], colour["skipped"]}), 4)
        for label, c, status in o["quiet"]["banners"]:
            self.assertEqual(c, colour.get(status, colour[None]))


if __name__ == "__main__":
    unittest.main()
