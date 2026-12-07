"""web/panel.js under Node with a small fake DOM (spec 03, 12, 14): the Run, Dry-run plan and Maintainer pass buttons send the right
command with the right confirmation text, are disabled with a reason when commands are blocked or a swarm is busy, the task
choice is remembered, and the maintainer text has no suspend or resume button. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
class Node_ {
  constructor(tag) { this.tag = tag; this.attrs = {}; this.children = []; this.handlers = {}; this.className = ''; this._text = ''; this.disabled = false; this.selected = false; this.value = ''; }
  setAttribute(k, v) { this.attrs[k] = v; if (k === 'value') this.value = v; if (k === 'id') this.id = v; }
  addEventListener(t, f) { this.handlers[t] = f; }
  appendChild(c) { this.children.push(c); if (this.tag === 'select' && c.selected) this.value = c.value; return c; }
  set textContent(v) { this._text = String(v); } get textContent() { return this._text + this.children.map(c => c.textContent || '').join(''); }
}
const box = { String, Array, Object, Number, Date, isFinite, document: { createElement: (t) => new Node_(t), createTextNode: (t) => ({ textContent: String(t) }) } };
vm.createContext(box);
for (const f of ['format.js', 'replay.js', 'parts.js', 'panel.js']) vm.runInContext(fs.readFileSync(WEB + '/' + f, 'utf8'), box);
const P = vm.runInContext('Panel', box);
function all(n, out = []) { out.push(n); (n.children || []).forEach(c => all(c, out)); return out; }
function build(rep, env) { const body = new Node_('div'); P.build(body, rep, Object.assign({ haiku: { used_today: 137, daily_cap: 200 }, left: 63, taskPick: {}, block: '', busy: false, send: () => {}, notice: '' }, env)); return body; }
const find = (body, id) => all(body).find(n => n.id === id);
const dis = (n) => 'disabled' in n.attrs;                        // Fmt.el sets disabled as an attribute
const texts = (body) => all(body).map(n => n._text).filter(Boolean);
const rep = { repo: 'demo/alpha', allowed: true, running: null, maintainer: { mode: 'observe', suspended: true, last_status: 'ok', last_ts: 1 },
  recent: [], tasks: [{ name: 'swarm-example', kind: 'swarm' }, { name: 'other', kind: 'swarm' }] };
const out = {};
let sent = [];
let body = build(rep, { send: (b, q) => sent.push([b, q || null]) });
find(body, 'btn-plan').handlers.click(); find(body, 'btn-run').handlers.click(); find(body, 'btn-maint').handlers.click();
out.sent = sent;
out.enabled = ['btn-plan', 'btn-run', 'btn-maint'].map(i => dis(find(body, i)));
out.buttons = all(body).filter(n => n.tag === 'button').map(n => n.id);
out.maintText = texts(body).filter(t => t.indexOf('make maint-suspend') >= 0);
out.maintState = texts(body).find(t => t.indexOf('maintainer mode') >= 0);
// choosing a task is remembered and used
const pick = {}; sent = [];
body = build(rep, { taskPick: pick, send: (b) => sent.push(b) });
const sel = find(body, 'task-select'); sel.value = 'other'; sel.handlers.change.call(sel);
out.pick = pick;
// blocked: commands off with a reason
body = build(rep, { block: 'Demo mode: commands are off.' });
out.blocked = { disabled: ['btn-plan', 'btn-run', 'btn-maint'].map(i => dis(find(body, i))), title: find(body, 'btn-run').attrs.title, shown: texts(body).includes('Demo mode: commands are off.') };
// busy: plan allowed, run not
body = build(rep, { busy: true });
out.busy = { plan: dis(find(body, 'btn-plan')), run: dis(find(body, 'btn-run')), why: find(body, 'btn-run').attrs.title };
// no tasks
body = build(Object.assign({}, rep, { tasks: [] }), {});
out.noTasks = { run: dis(find(body, 'btn-run')), why: find(body, 'btn-run').attrs.title, list: texts(body).includes('None listed.') };
// unknown run, unknown recent, unknown haiku
body = build({ repo: 'demo/x', running: undefined, recent: undefined, maintainer: {}, tasks: [] }, { haiku: {}, left: null });
out.unknown = texts(body).filter(t => /unknown|Unknown/i.test(t));
// a notice is shown
out.notice = texts(build(rep, { notice: 'Queued plan (id c1).' })).includes('Queued plan (id c1).');
// the dry-run plan button (spec 10)
const plan = (o) => Object.assign({ cmd: { id: 'c1', plan: { steps: [{ id: 'a' }] } }, shown: false, idle: true, toggle: () => { out.toggled = (out.toggled || 0) + 1; } }, o || {});
const pbtn = (b) => find(b, 'btn-show-plan');
out.plan = {
  none: !pbtn(build(rep, {})) && !pbtn(build(rep, { plan: { cmd: null, shown: false, idle: true } })),            // no finished plan: no button
  offer: [pbtn(build(rep, { plan: plan() })).attrs.id, texts(build(rep, { plan: plan() })).includes('Show plan on the board'), dis(pbtn(build(rep, { plan: plan() })))],
  shown: [texts(build(rep, { plan: plan({ shown: true }) })).includes('Hide the plan'), dis(pbtn(build(rep, { plan: plan({ shown: true, idle: false }) })))],
  running: [dis(pbtn(build(rep, { plan: plan({ idle: false }) }))), pbtn(build(rep, { plan: plan({ idle: false }) })).attrs.title]
};
pbtn(build(rep, { plan: plan() })).handlers.click(); out.planToggled = out.toggled;
// history and replay (spec 11)
const runs = [{ run_id: 'r2', task: 'swarm-example', status: 'ok', ts: 2000, has_detail: true }, { run_id: 'r1', task: 'nightly', status: 'failed', ts: 1000, has_detail: false }];
const hcalls = []; const hist = (o) => Object.assign({ runs, replay: null, open: (r) => hcalls.push(['open', r.run_id]), close: () => hcalls.push(['close']), scrub: (t, rel) => hcalls.push(['scrub', t, rel]) }, o || {});
body = build(rep, { history: hist() });
out.pastRuns = { buttons: all(body).filter(n => n.tag === 'button' && n.attrs && n.attrs['aria-label'] && n.attrs['aria-label'].indexOf('Replay run') === 0).map(n => n.attrs['aria-label']), noDetail: texts(body).includes('no detail kept') };
all(body).find(n => n.attrs && n.attrs['aria-label'] === 'Replay run r2').handlers.click(); out.opened = hcalls.slice();
out.states = [undefined, 'error', []].map(r => texts(build(rep, { history: hist({ runs: r }) })).filter(t => ['Loading...', 'History is not available.', 'No past runs.'].includes(t)));
const detail = { run_id: 'r2', start: 100, end: 400, steps: [{ id: 'a', deps: [], finished_ts: 150 }, { id: 'b', deps: ['a'], finished_ts: 300 }] };
hcalls.length = 0;
body = build(rep, { history: hist({ replay: { repo: 'demo/alpha', detail, t: 250 } }) });
const sl = find(body, 'scrub'); const lab = find(body, 'scrub-when');
out.scrubber = { min: sl.attrs.min, max: sl.attrs.max, value: sl.attrs.value, ticks: find(body, 'scrub-ticks').children.map(n => +n.attrs.value), label: lab._text, close: !!find(body, 'btn-close-replay') };
sl.value = '300'; sl.handlers.input.call(sl); out.dragged = { calls: hcalls.slice(), label: lab._text };
hcalls.length = 0; sl.handlers.change.call(sl); out.released = hcalls.slice();
find(body, 'btn-close-replay').handlers.click(); out.closed = hcalls.slice(-1);
body = build(rep, { history: hist({ replay: { repo: 'other/repo', detail, t: 250 } }) });   // a replay of another village does not show here
out.otherRepo = !find(body, 'scrub');
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_buttons_send_the_right_commands_and_ask_before_spending(self):
        s = self.o["sent"]
        self.assertEqual(s[0], [{"verb": "plan", "repo": "demo/alpha", "task": "swarm-example"}, None])
        self.assertEqual(s[1][0], {"verb": "run", "repo": "demo/alpha", "task": "swarm-example"})
        self.assertEqual(s[1][1], 'Run task "swarm-example" in demo/alpha?\nThis spends Haiku calls.\nHaiku calls remaining today: 63.')
        self.assertEqual(s[2][0], {"verb": "maint-run", "repo": "demo/alpha"})
        self.assertIn("Run a manual maintainer pass on demo/alpha?", s[2][1])
        self.assertEqual(self.o["enabled"], [False, False, False])

    def test_there_is_no_suspend_or_resume_button(self):
        self.assertEqual(self.o["buttons"], ["btn-plan", "btn-run", "btn-maint"])
        self.assertEqual(len(self.o["maintText"]), 1)
        self.assertIn("suspended", self.o["maintState"])

    def test_the_chosen_task_is_remembered_per_repo(self):
        self.assertEqual(self.o["pick"], {"demo/alpha": "other"})

    def test_blocked_commands_are_disabled_with_the_reason_shown(self):
        b = self.o["blocked"]
        self.assertEqual(b["disabled"], [True, True, True])
        self.assertEqual(b["title"], "Demo mode: commands are off.")
        self.assertTrue(b["shown"])

    def test_a_busy_swarm_blocks_run_but_not_plan(self):
        b = self.o["busy"]
        self.assertEqual((b["plan"], b["run"]), (False, True))
        self.assertIn("one run at a time", b["why"])

    def test_no_tasks_disables_run_and_says_so(self):
        n = self.o["noTasks"]
        self.assertTrue(n["run"])
        self.assertEqual(n["why"], "No task selected.")
        self.assertTrue(n["list"])

    def test_the_plan_button_appears_only_with_a_finished_plan_and_cannot_hide_a_running_boards_run(self):
        p = self.o["plan"]
        self.assertTrue(p["none"])
        self.assertEqual(p["offer"], ["btn-show-plan", True, False])
        self.assertEqual(p["shown"], [True, False])                                   # a shown plan can always be hidden
        self.assertEqual(p["running"], [True, "A run is in progress: the board shows it."])
        self.assertEqual(self.o["planToggled"], 1)

    def test_past_runs_offer_replay_only_where_detail_was_kept_and_say_when_there_is_no_history(self):
        o = self.o
        self.assertEqual(o["pastRuns"]["buttons"], ["Replay run r2"])
        self.assertTrue(o["pastRuns"]["noDetail"])
        self.assertEqual(o["opened"], [["open", "r2"]])
        self.assertEqual(o["states"], [["Loading..."], ["History is not available."], ["No past runs."]])

    def test_the_scrubber_spans_the_run_and_only_redraws_while_dragging(self):
        s = self.o["scrubber"]
        self.assertEqual((s["min"], s["max"], s["value"]), ("100", "400", "250"))                # attributes are strings
        self.assertEqual(s["ticks"], [150, 300])
        self.assertTrue(s["label"].endswith("150 s into the run"))
        self.assertTrue(s["close"])
        self.assertEqual(self.o["dragged"]["calls"], [["scrub", 300, False]])             # no full render while dragging
        self.assertTrue(self.o["dragged"]["label"].endswith("200 s into the run"))
        self.assertEqual(self.o["released"], [["scrub", 300, True]])                       # one on release
        self.assertEqual(self.o["closed"], [["close"]])
        self.assertTrue(self.o["otherRepo"])

    def test_unknown_values_are_spelled_out_and_the_notice_is_shown(self):
        self.assertTrue(any("run state is not in the snapshot" in t for t in self.o["unknown"]))
        self.assertTrue(any(t == "Unknown." for t in self.o["unknown"]))
        self.assertTrue(any("left: unknown" in t for t in self.o["unknown"]))
        self.assertTrue(self.o["notice"])


if __name__ == "__main__":
    unittest.main()
