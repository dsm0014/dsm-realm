"""Spec 12: the panel and the List view say the maintainer's mode, last pass, last status and suspended / running / unknown in words, name the
make commands, and have no suspend or resume button. Rendered under Node with a small fake DOM. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const WEB = process.argv[process.argv.length - 1];
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
(async () => {
class N {
  constructor(tag) { this.tag = tag; this.attrs = {}; this.children = []; this.handlers = {}; this.className = ''; this._text = ''; this.disabled = false; this.value = ''; }
  setAttribute(k, v) { this.attrs[k] = v; if (k === 'id') this.id = v; }
  addEventListener(t, f) { this.handlers[t] = f; }
  appendChild(c) { this.children.push(c); return c; }
  set textContent(v) { this._text = String(v); } get textContent() { return this._text + this.children.map(c => c.textContent || '').join(''); }
}
globalThis.document = { createElement: (t) => new N(t), createTextNode: (t) => ({ textContent: String(t) }) };
const P = (await imp('panel.js')).Panel, Parts = (await imp('parts.js')).Parts, LV = (await imp('listview.js')).ListView;
const all = (n, out = []) => { out.push(n); (n.children || []).forEach(c => all(c, out)); return out; };
const text = (n) => n.textContent;
const panel = (mt) => { const b = new N('div'); P.build(b, { repo: 'demo/x', allowed: true, running: null, recent: [], tasks: [], maintainer: mt },
  { haiku: {}, left: null, taskPick: {}, block: '', busy: false, send() {}, notice: '' }); return b; };
const view = (mt) => { const w = { repos: [{ repo: 'demo/x', allowed: true, running: null, recent: [], maintainer: mt }], global: {} };
  return Parts.listTable(LV.model(w), () => {}); };
const out = {};
for (const [name, mt] of [['suspended', { mode: 'observe', suspended: true, last_status: 'ok', last_ts: 1 }], ['running', { mode: 'merge-and-run', suspended: false, last_status: 'failed', last_ts: 1 }], ['unknown', {}]]) {
  const p = panel(mt), l = view(mt);
  out[name] = { panel: text(p), list: text(l), panelButtons: all(p).filter(n => n.tag === 'button').map(n => n._text), listButtons: all(l).filter(n => n.tag === 'button').map(n => n._text) };
}
console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class MaintainerViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_mode_last_pass_last_status_and_the_switch_state_are_words_in_both_views(self):
        for view in ("panel", "list"):
            self.assertIn("observe", self.o["suspended"][view])
            self.assertIn("suspended", self.o["suspended"][view])
            self.assertIn("last pass", self.o["suspended"][view])
            self.assertIn("ok", self.o["suspended"][view])
            self.assertRegex(self.o["running"][view], r"merge-and-run.* running .*last pass.*failed")
            self.assertIn("suspended or running", self.o["unknown"][view])
            self.assertIn("unknown", self.o["unknown"][view])
            self.assertNotIn("undefined", self.o["unknown"][view])
            self.assertNotIn("null", self.o["unknown"][view])

    def test_both_views_name_the_make_commands(self):
        for name in ("suspended", "running", "unknown"):
            for view in ("panel", "list"):
                self.assertIn("make maint-suspend", self.o[name][view])
                self.assertIn("make maint-resume", self.o[name][view])

    def test_no_suspend_or_resume_button_in_either_view(self):
        for name in ("suspended", "running", "unknown"):
            for b in self.o[name]["panelButtons"] + self.o[name]["listButtons"]:
                self.assertNotRegex(b.lower(), r"suspend|resume")


if __name__ == "__main__":
    unittest.main()
