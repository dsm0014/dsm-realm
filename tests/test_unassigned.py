"""The `unassigned` pseudo-repo (runs that belong to no repository) under Node: it is never drawn as a village (no gate, no closed or
refused look), its roster chip, tooltip, List view row and panel say "not tied to a repository" and offer no command.
Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const WEB = process.argv[process.argv.length - 1];
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
(async () => {
class N { constructor(t) { this.tag = t; this.attrs = {}; this.children = []; this.handlers = {}; this._text = ''; }
  setAttribute(k, v) { this.attrs[k] = v; if (k === 'id') this.id = v; } addEventListener(t, f) { this.handlers[t] = f; }
  appendChild(c) { this.children.push(c); return c; } set textContent(v) { this._text = String(v); } get textContent() { return this._text + this.children.map(c => c.textContent || '').join(''); } }
globalThis.document = { createElement: (t) => new N(t), createTextNode: (t) => ({ textContent: String(t) }) };
const W = await imp('world.js'), L = (await imp('listview.js')).ListView, T = (await imp('tooltips.js')).Tips, P = (await imp('panel.js')).Panel;
const D = (await imp('demo.js')).Demo; await imp('scenarios.js');
const world = D.scenario('unassigned'), rep = world.repos[world.repos.length - 1];
const all = (n, o = []) => { o.push(n); (n.children || []).forEach(c => all(c, o)); return o; };
const body = new N('div'); P.build(body, rep, { haiku: {}, left: 1, taskPick: {}, block: '', busy: false, send: () => {}, notice: '' });
const nodes = all(body);
const lm = L.model(world);
console.log(JSON.stringify({
  all: W.repos({ world }).map(r => r.repo), map: W.mapRepos({ world }).map(r => r.repo), chip: W.statusWord(rep), closedChip: W.statusWord({ repo: 'a/b', allowed: false }),
  tip: T.village(rep), row: lm.villages[lm.villages.length - 1], sentence: L.sentence(world), title: L.title(world),
  panelText: nodes.map(n => n._text).filter(Boolean).join(' | '), panelButtons: nodes.filter(n => n.tag === 'button' || n.tag === 'select').length,
}));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class UnassignedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_it_is_not_a_village_on_the_map(self):
        self.assertIn("unassigned", self.o["all"])
        self.assertEqual(self.o["map"], ["demo/alpha", "demo/beta", "demo/locked"])

    def test_chip_and_tooltip_never_say_refused_or_closed(self):
        for text in (self.o["chip"], self.o["tip"], self.o["row"]["state"], self.o["panelText"]):
            low = text.lower()
            self.assertNotIn("refused (not", low)
            self.assertNotIn("closed", low)
            self.assertNotIn("no (refused)", low)
        self.assertEqual(self.o["chip"], "runs, no repository")
        self.assertEqual(self.o["closedChip"], "refused")           # a real closed repo still says so
        self.assertIn("not tied to a repository", self.o["tip"])

    def test_list_view_row_and_sentence(self):
        r = self.o["row"]
        self.assertEqual((r["repo"], r["label"]), ("unassigned", "Runs with no repository"))
        self.assertEqual(r["maintainer"], "not applicable")
        self.assertIn("failed (forced failure) · rehearsal-forced-failure", r["last"])
        self.assertIn("3 villages", self.o["sentence"])
        self.assertIn("runs not tied to a repository", self.o["sentence"])
        self.assertIn("1 closed", self.o["sentence"])               # only the real closed village counts

    def test_panel_lists_runs_and_offers_no_command(self):
        t = self.o["panelText"]
        self.assertIn("Runs with no repository", t)
        self.assertIn("not tied to a repository", t)
        self.assertIn("rehearsal-forced-failure", t)
        self.assertNotIn("Allowed:", t)
        self.assertEqual(self.o["panelButtons"], 0)


if __name__ == "__main__":
    unittest.main()
